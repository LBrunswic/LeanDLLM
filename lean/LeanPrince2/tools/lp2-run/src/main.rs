//! lp2-run: the PTX actuator and instrument of LeanPrince2.
//!
//! `lp2-run <plan-dir> --out <log-dir> [--leanptx <dir>] [--ptxas <path>] [--poison-output] [--no-nvml]`
//!
//! Runs `<plan-dir>/plan.txt` (see `plan.rs`) on device 0 through the CUDA driver API and writes
//! `<log-dir>/obs.jsonl` (see `log.rs`): a session header, one `obs` line per instruction, an `end` line. Every
//! launch is of a certified LeanPTX stem: its PTX is assembled with the pinned ptxas and the three shas (ptx, cubin,
//! ptxas) must equal the plan's, else the launch is refused (`refusedSha`); the host contract of the stem is
//! checked with the real device addresses before launching (`refusedContract`). Output buffers are poisoned with
//! 0xcd at allocation. `--poison-output` corrupts one word of every download in the log (a negative control: the
//! replay must then refute).
//!
//! Exit status: 0 iff every instruction gave an observation; 1 if one was refused, faulted or unmeasured; 2 if the
//! GPU or the assembler cannot be set up; 64 usage error.
#![deny(unsafe_code)]

mod cuda;
mod log;
mod nvml;
mod plan;
mod timing;

use std::collections::HashMap;
use std::path::{Path, PathBuf};
use std::process::ExitCode;

use cuda::{Arg, DeviceBuffer, Gpu};
use log::{js, obj, Log};
use plan::{ArgSpec, Instr, Launch};
use ptxcert_common::asm::Ptxas;
use ptxcert_common::sha256;

const DEFAULT_PTXAS: &str = "/home/maxbrain/tools/cuda-13.3.1/nvcc/bin/ptxas";
const DEFAULT_LEANPTX: &str = "/home/maxbrain/LeanPTX";
const POISON: u8 = 0xcd;
const USAGE: &str = "usage: lp2-run <plan-dir> --out <log-dir> [--leanptx <dir>] [--ptxas <path>] [--poison-output] [--no-nvml]";

struct Args {
    plan_dir: PathBuf,
    out: PathBuf,
    leanptx: PathBuf,
    ptxas: PathBuf,
    poison_output: bool,
    no_nvml: bool,
}

fn parse_args(argv: &[String]) -> Result<Args, String> {
    let mut a = Args {
        plan_dir: PathBuf::new(),
        out: PathBuf::new(),
        leanptx: PathBuf::from(DEFAULT_LEANPTX),
        ptxas: PathBuf::from(DEFAULT_PTXAS),
        poison_output: false,
        no_nvml: false,
    };
    let mut plan = None;
    let mut out = None;
    let mut i = 0;
    while i < argv.len() {
        let s = argv[i].as_str();
        let takes_value = matches!(s, "--out" | "--leanptx" | "--ptxas");
        let val = if takes_value {
            i += 1;
            Some(argv.get(i).cloned().ok_or_else(|| format!("{s} needs a value"))?)
        } else {
            None
        };
        match s {
            "--out" => out = val.map(PathBuf::from),
            "--leanptx" => a.leanptx = PathBuf::from(val.unwrap_or_default()),
            "--ptxas" => a.ptxas = PathBuf::from(val.unwrap_or_default()),
            "--poison-output" => a.poison_output = true,
            "--no-nvml" => a.no_nvml = true,
            "-h" | "--help" => return Err(String::new()),
            s if s.starts_with("--") => return Err(format!("unknown flag {s}")),
            s => {
                if plan.is_some() {
                    return Err(format!("unexpected argument {s}"));
                }
                plan = Some(PathBuf::from(s));
            }
        }
        i += 1;
    }
    a.plan_dir = plan.ok_or("missing <plan-dir>")?;
    a.out = out.ok_or("missing --out <log-dir>")?;
    Ok(a)
}

fn hostname() -> String {
    std::fs::read_to_string("/proc/sys/kernel/hostname").map(|s| s.trim().to_string()).unwrap_or_else(|_| "?".into())
}

fn now_unix() -> u64 {
    std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map(|d| d.as_secs()).unwrap_or(0)
}

/// An assembled stem: its cubin and the shas, cached per stem for the session.
struct Asm {
    cubin: Vec<u8>,
    ptx_sha: String,
    cubin_sha: String,
}

struct Session<'g> {
    gpu: &'g Gpu,
    nvml: Option<nvml::Nvml>,
    ptxas: Ptxas,
    leanptx: PathBuf,
    work: PathBuf,
    bufs: HashMap<u32, DeviceBuffer<'g>>,
    asm: HashMap<String, Asm>,
    poison_output: bool,
}

impl<'g> Session<'g> {
    fn assemble(&mut self, stem: &str) -> Result<&Asm, String> {
        if !self.asm.contains_key(stem) {
            let ptx = self.leanptx.join("certified").join(format!("{stem}.ptx"));
            if !ptx.is_file() {
                return Err(format!("{}: no such certified stem", ptx.display()));
            }
            let out = self.work.join(format!("{stem}.sm_89.cubin"));
            let a = self.ptxas.assemble("sm_89", &ptx, &out).map_err(|e| format!("ptxas {stem}: {e:?}"))?;
            self.asm.insert(stem.to_string(), Asm { cubin: a.cubin, ptx_sha: a.ptx_sha256, cubin_sha: a.cubin_sha256 });
        }
        Ok(&self.asm[stem])
    }

    fn contract(&self, stem: &str) -> Result<ptxcert_host::Contract, String> {
        let p = self.leanptx.join("certified").join(format!("{stem}.contract"));
        let t = std::fs::read_to_string(&p).map_err(|e| format!("{}: {e}", p.display()))?;
        ptxcert_host::parse(&t).map_err(|e| format!("{}: {e}", p.display()))
    }

    /// One launch: returns the `obs` value and the `aux` value as JSON text.
    fn launch(&mut self, l: &Launch) -> Result<(String, String), String> {
        let mut aux: Vec<(&str, String)> = vec![
            ("grid", format!("[{},{},{}]", l.grid[0], l.grid[1], l.grid[2])),
            ("block", format!("[{},{},{}]", l.block[0], l.block[1], l.block[2])),
            ("dyn_shared", l.dyn_shared.to_string()),
        ];
        let launched = |status: &str, timing: &str| obj(&[("t", js("launched")), ("status", status.to_string()), ("timing", timing.to_string())]);
        // 1. the kernel: assemble, compare the three shas
        let ptxas_sha = self.ptxas.sha256.clone();
        let (cubin, ptx_sha, cubin_sha) = match self.assemble(&l.stem) {
            Ok(a) => (a.cubin.clone(), a.ptx_sha.clone(), a.cubin_sha.clone()),
            Err(e) => {
                aux.push(("why", js(&e)));
                return Ok((launched(&js("refusedSha"), "null"), obj(&aux)));
            }
        };
        aux.push(("asm", obj(&[("ptx_sha256", js(&ptx_sha)), ("cubin_sha256", js(&cubin_sha)), ("ptxas_sha256", js(&ptxas_sha))])));
        if ptx_sha != l.ptx_sha || cubin_sha != l.cubin_sha || ptxas_sha != l.ptxas_sha {
            aux.push(("why", js("the assembled kernel is not the one the plan names")));
            return Ok((launched(&js("refusedSha"), "null"), obj(&aux)));
        }
        // 2. the arguments: every buffer allocated
        let mut values: Vec<u64> = Vec::new();
        let mut args: Vec<Arg> = Vec::new();
        for a in &l.args {
            match *a {
                ArgSpec::Buf(b) => match self.bufs.get(&b) {
                    Some(d) => {
                        values.push(d.address());
                        args.push(Arg::Ptr(d));
                    }
                    None => {
                        aux.push(("why", js(&format!("buffer {b} is not allocated"))));
                        return Ok((launched(&js("refusedContract"), "null"), obj(&aux)));
                    }
                },
                ArgSpec::U32(v) | ArgSpec::F32(v) => {
                    values.push(v as u64);
                    args.push(Arg::U32(v));
                }
            }
        }
        // 3. the host contract, with the real addresses (A5/A6)
        let contract = self.contract(&l.stem)?;
        let hl = ptxcert_host::HostLaunch {
            grid: [l.grid[0] as u64, l.grid[1] as u64, l.grid[2] as u64],
            block: [l.block[0] as u64, l.block[1] as u64, l.block[2] as u64],
            values,
            dyn_shared: l.dyn_shared as u64,
        };
        let allocs: Vec<ptxcert_host::Alloc> = self.bufs.values().map(|d| ptxcert_host::Alloc { base: d.address(), len: d.len() as u64 }).collect();
        if let Err(r) = ptxcert_host::check(&contract, &hl, &allocs) {
            aux.push(("why", js(&format!("contract refused: {}", r.0))));
            return Ok((launched(&js("refusedContract"), "null"), obj(&aux)));
        }
        aux.push(("contract", js("ok")));
        // 4. the checked launch, then the measurement
        let module = self.gpu.load_module(&cubin).map_err(|e| e.to_string())?;
        let function = module.function(&contract.kernel).map_err(|e| e.to_string())?;
        let mut launch = match function.prepare_dyn(l.grid, l.block, l.dyn_shared, &args) {
            Ok(x) => x,
            Err(e) => {
                aux.push(("why", js(&format!("prepare: {e}"))));
                return Ok((launched(&obj(&[("cudaError", "0".into())]), "null"), obj(&aux)));
            }
        };
        if let Err(e) = launch.launch().and_then(|_| self.gpu.synchronize()) {
            aux.push(("why", js(&format!("launch: {e}"))));
            return Ok((launched(&obj(&[("cudaError", "1".into())]), "null"), obj(&aux)));
        }
        let m = timing::measure(self.gpu, self.nvml.as_ref(), &mut launch, &l.meas).map_err(|e| e.to_string())?;
        let rounds: Vec<String> = m
            .rounds
            .iter()
            .map(|r| {
                obj(&[
                    ("ns", format!("{:.0}", r.ns_per_launch)),
                    ("clean", r.clean.to_string()),
                    ("why", js(&r.why)),
                    ("samples", r.samples.len().to_string()),
                    ("sm_mhz", format!("[{}]", r.samples.iter().map(|s| s.sm_mhz.to_string()).collect::<Vec<_>>().join(","))),
                    ("reasons", js(&format!("0x{:x}", r.samples.iter().fold(0u64, |a, s| a | s.reasons)))),
                ])
            })
            .collect();
        aux.push(("rounds", format!("[{}]", rounds.join(","))));
        aux.push(("cool_timed_out", m.cool_timed_out.to_string()));
        match m.timing {
            Some(t) => {
                let tj = obj(&[
                    ("ns_med", t.ns_med.to_string()),
                    ("ns_min", t.ns_min.to_string()),
                    ("rounds_clean", t.rounds_clean.to_string()),
                    ("sm_khz_mean", t.sm_khz_mean.to_string()),
                    ("sm_khz_min", t.sm_khz_min.to_string()),
                    ("sm_khz_max", t.sm_khz_max.to_string()),
                    ("mem_khz_mean", t.mem_khz_mean.to_string()),
                    ("throttle", js(&format!("0x{:x}", t.throttle))),
                    ("temp_start_c", t.temp_start_c.to_string()),
                    ("temp_max_c", t.temp_max_c.to_string()),
                    ("samples", t.samples.to_string()),
                ]);
                Ok((launched(&js("ok"), &tj), obj(&aux)))
            }
            None => {
                aux.push(("why", js(&m.why)));
                Ok((format!("null,\"why\":{}", js(&m.why)), obj(&aux)))
            }
        }
    }

    /// Execute one instruction: `(obs JSON or "null,\"why\":…", aux JSON, ok)`.
    fn exec(&mut self, n: usize, instr: &Instr) -> Result<(String, String, bool), String> {
        let ok = obj(&[("t", js("ok"))]);
        let fault = |why: &str| (obj(&[("t", js("fault"))]), obj(&[("why", js(why))]), false);
        match instr {
            Instr::Alloc { b, bytes } => {
                if self.bufs.contains_key(b) || *bytes == 0 || bytes % 4 != 0 {
                    return Ok(fault("alloc: handle in use or bad size"));
                }
                let mut d = self.gpu.alloc(*bytes as usize).map_err(|e| e.to_string())?;
                d.fill(POISON).map_err(|e| e.to_string())?;
                let addr = d.address();
                self.bufs.insert(*b, d);
                Ok((ok, obj(&[("addr", js(&format!("0x{addr:x}")))]), true))
            }
            Instr::Upload { b, words } => {
                let Some(d) = self.bufs.get_mut(b) else { return Ok(fault("upload: not allocated")) };
                if words.len() * 4 != d.len() {
                    return Ok(fault("upload: size mismatch"));
                }
                let bytes = log::bytes_of(words);
                d.upload(&bytes).map_err(|e| e.to_string())?;
                Ok((ok, obj(&[("sha256", js(&sha256::hex_digest(&bytes)))]), true))
            }
            Instr::Launch(l) => {
                let (o, aux) = self.launch(l)?;
                let fine = o.contains("\"status\":\"ok\"") && !o.starts_with("null");
                Ok((o, aux, fine))
            }
            Instr::Download { b } => {
                let Some(d) = self.bufs.get(b) else { return Ok(fault("download: not allocated")) };
                let bytes = d.download().map_err(|e| e.to_string())?;
                let mut words = log::words_of(&bytes);
                let sha = sha256::hex_digest(&bytes);
                let path = self.work.join(format!("obs-{n}.hex"));
                let mut text = String::with_capacity(words.len() * 9);
                for w in &words {
                    text.push_str(&format!("{w:08x}\n"));
                }
                std::fs::write(&path, text).map_err(|e| format!("{}: {e}", path.display()))?;
                let mut aux = vec![("file", js(&path.display().to_string())), ("sha256", js(&sha))];
                if self.poison_output && !words.is_empty() {
                    words[0] ^= 1;
                    aux.push(("poisoned", js("word 0 flipped (negative control)")));
                }
                let o = obj(&[("t", js("data")), ("words", words.len().to_string()), ("sha256", js(&sha256::hex_digest(&log::bytes_of(&words)))), ("hex", js(&log::words_hex(&words)))]);
                Ok((o, obj(&aux), true))
            }
            Instr::Free { b } => {
                if self.bufs.remove(b).is_none() {
                    return Ok(fault("free: not allocated"));
                }
                Ok((ok, "{}".into(), true))
            }
            Instr::Sync => {
                self.gpu.synchronize().map_err(|e| e.to_string())?;
                Ok((ok, "{}".into(), true))
            }
        }
    }
}

fn run(a: &Args) -> Result<bool, (u8, String)> {
    let plan_lines = plan::parse(&a.plan_dir).map_err(|e| (64, e))?;
    let plan_text = std::fs::read(a.plan_dir.join("plan.txt")).map_err(|e| (64, e.to_string()))?;
    std::fs::create_dir_all(&a.out).map_err(|e| (2, format!("{}: {e}", a.out.display())))?;
    let work = a.out.join("work");
    std::fs::create_dir_all(&work).map_err(|e| (2, e.to_string()))?;
    let mut log = Log::create(&a.out.join("obs.jsonl")).map_err(|e| (2, e))?;
    let ptxas = Ptxas::open(&a.ptxas).map_err(|e| (2, e))?;
    let gpu = Gpu::open().map_err(|e| (2, e))?;
    let nvml = if a.no_nvml { None } else { nvml::Nvml::open() };
    let session = obj(&[
        ("kind", js("session")),
        ("lp2", "1".into()),
        ("started", js(&format!("unix:{}", now_unix()))),
        ("hostname", js(&hostname())),
        ("gpu", js(&gpu.name)),
        ("cc", format!("[{},{}]", gpu.cc.0, gpu.cc.1)),
        ("driver", gpu.driver_version.to_string()),
        ("sms", gpu.sms.unwrap_or(0).to_string()),
        ("nvml", nvml.is_some().to_string()),
        ("ptxas", obj(&[("path", js(&ptxas.path.display().to_string())), ("version", js(&ptxas.version)), ("sha256", js(&ptxas.sha256))])),
        ("plan", obj(&[("path", js(&a.plan_dir.display().to_string())), ("sha256", js(&sha256::hex_digest(&plan_text)))])),
        ("poison_output", a.poison_output.to_string()),
    ]);
    log.line(&session).map_err(|e| (2, e))?;
    let mut s = Session { gpu: &gpu, nvml, ptxas, leanptx: a.leanptx.clone(), work, bufs: HashMap::new(), asm: HashMap::new(), poison_output: a.poison_output };
    let mut all_ok = true;
    for (n, line) in plan_lines.iter().enumerate() {
        let (o, aux, fine) = s.exec(n, &line.instr).map_err(|e| (1, e))?;
        all_ok &= fine;
        let l = format!("{{\"kind\":\"obs\",\"n\":{n},\"input\":{},\"obs\":{o},\"aux\":{aux}}}", js(&line.text));
        log.line(&l).map_err(|e| (2, e))?;
        eprintln!("lp2-run: {n} {} {}", if fine { "ok" } else { "NOT OK" }, line.text.chars().take(70).collect::<String>());
    }
    log.line(&obj(&[("kind", js("end")), ("ok", all_ok.to_string()), ("n", plan_lines.len().to_string()), ("finished", js(&format!("unix:{}", now_unix())))]))
        .map_err(|e| (2, e))?;
    Ok(all_ok)
}

fn main() -> ExitCode {
    let argv: Vec<String> = std::env::args().skip(1).collect();
    let a = match parse_args(&argv) {
        Ok(a) => a,
        Err(e) => {
            if !e.is_empty() {
                eprintln!("lp2-run: {e}");
            }
            eprintln!("{USAGE}");
            return ExitCode::from(64);
        }
    };
    match run(&a) {
        Ok(true) => ExitCode::SUCCESS,
        Ok(false) => ExitCode::from(1),
        Err((code, e)) => {
            eprintln!("lp2-run: {e}");
            ExitCode::from(code)
        }
    }
}

#[allow(dead_code)]
fn _unused(_: &Path) {}
