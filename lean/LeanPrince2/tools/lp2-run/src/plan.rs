//! The plan file (`LP2.Ptx.Surface.renderPlan`): `lp2 plan 1`, then one instruction per line. Parsed strictly;
//! Lean's `render` is the source of truth for the grammar.

use std::path::Path;

/// One launch argument, in the order of the stem's contract.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum ArgSpec {
    Buf(u32),
    U32(u32),
    F32(u32),
}

/// The measurement condition of a launch (`LP2.Ptx.Meas`).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Meas {
    pub reps: u32,
    pub rounds: u32,
    pub warm_ms: u64,
    pub cool_c: u32,
    pub clk_lo_mhz: u32,
    pub clk_hi_mhz: u32,
    pub throttle_mask: u64,
    pub min_clean: u32,
    pub spread_pct: u32,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Launch {
    pub stem: String,
    pub ptx_sha: String,
    pub cubin_sha: String,
    pub ptxas_sha: String,
    pub grid: [u32; 3],
    pub block: [u32; 3],
    pub dyn_shared: u32,
    pub args: Vec<ArgSpec>,
    pub meas: Meas,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Instr {
    Alloc { b: u32, bytes: u64 },
    /// The words of `in/<b>.hex`, already read.
    Upload { b: u32, words: Vec<u32> },
    Launch(Launch),
    Download { b: u32 },
    Free { b: u32 },
    Sync,
}

/// One line as written (echoed in the log's `input` field).
pub struct Line {
    pub text: String,
    pub instr: Instr,
}

fn field<'a>(toks: &'a [&str], key: &str) -> Result<&'a str, String> {
    let pre = format!("{key}=");
    toks.iter().find_map(|t| t.strip_prefix(pre.as_str())).ok_or_else(|| format!("missing {key}="))
}

fn num<T: std::str::FromStr>(s: &str, what: &str) -> Result<T, String> {
    s.parse().map_err(|_| format!("{what}: {s:?} is not a number"))
}

fn hex_u64(s: &str, what: &str) -> Result<u64, String> {
    u64::from_str_radix(s, 16).map_err(|_| format!("{what}: {s:?} is not hex"))
}

fn parse_meas(s: &str) -> Result<Meas, String> {
    let p: Vec<&str> = s.split(',').collect();
    if p.len() != 9 {
        return Err(format!("meas {s:?}: expected 9 fields"));
    }
    let mask = p[6].strip_prefix("0x").ok_or("meas: mask must be 0x…")?;
    Ok(Meas {
        reps: num(p[0], "meas.reps")?,
        rounds: num(p[1], "meas.rounds")?,
        warm_ms: num(p[2], "meas.warmMs")?,
        cool_c: num(p[3], "meas.coolC")?,
        clk_lo_mhz: num(p[4], "meas.clkLo")?,
        clk_hi_mhz: num(p[5], "meas.clkHi")?,
        throttle_mask: hex_u64(mask, "meas.mask")?,
        min_clean: num(p[7], "meas.minClean")?,
        spread_pct: num(p[8], "meas.spreadPct")?,
    })
}

/// A word file: one 8-hex-digit word per line, most significant digit first.
pub fn read_words(path: &Path) -> Result<Vec<u32>, String> {
    let text = std::fs::read_to_string(path).map_err(|e| format!("{}: {e}", path.display()))?;
    let mut out = Vec::new();
    for (i, line) in text.lines().enumerate() {
        if line.is_empty() {
            continue;
        }
        if line.len() != 8 {
            return Err(format!("{}:{}: not 8 hex digits", path.display(), i + 1));
        }
        out.push(u32::from_str_radix(line, 16).map_err(|_| format!("{}:{}: not hex", path.display(), i + 1))?);
    }
    Ok(out)
}

/// Parse `plan.txt` in `dir`, reading the upload sidecars.
pub fn parse(dir: &Path) -> Result<Vec<Line>, String> {
    let path = dir.join("plan.txt");
    let text = std::fs::read_to_string(&path).map_err(|e| format!("{}: {e}", path.display()))?;
    let mut lines = text.lines().filter(|l| !l.is_empty());
    if lines.next() != Some("lp2 plan 2") {
        return Err("plan.txt: missing header `lp2 plan 2`".into());
    }
    let mut out = Vec::new();
    for (i, l) in lines.enumerate() {
        let toks: Vec<&str> = l.split(' ').filter(|t| !t.is_empty()).collect();
        let err = |m: String| format!("plan.txt line {}: {m}", i + 2);
        let instr = match toks.as_slice() {
            ["alloc", b, n] => Instr::Alloc { b: num(b, "alloc.b").map_err(err)?, bytes: num(n, "alloc.bytes").map_err(err)? },
            ["upload", b, n, f] => {
                let b: u32 = num(b, "upload.b").map_err(err)?;
                let n: usize = num(n, "upload.n").map_err(err)?;
                if *f != format!("in/{b}.hex") {
                    return Err(err(format!("upload sidecar must be in/{b}.hex, not {f}")));
                }
                let words = read_words(&dir.join(f)).map_err(err)?;
                if words.len() != n {
                    return Err(err(format!("in/{b}.hex has {} words, the plan says {n}", words.len())));
                }
                Instr::Upload { b, words }
            }
            ["launch", st, rest @ ..] => {
                let f = |k: &str| field(rest, k).map_err(&err);
                let dim = |k: &str| -> Result<[u32; 3], String> {
                    let v: Vec<&str> = f(k)?.split(',').collect();
                    if v.len() != 3 {
                        return Err(err(format!("{k} needs x,y,z")));
                    }
                    Ok([num(v[0], k).map_err(&err)?, num(v[1], k).map_err(&err)?, num(v[2], k).map_err(&err)?])
                };
                let mut args = Vec::new();
                for a in f("args")?.split(',') {
                    let (c, v) = a.split_at(1);
                    args.push(match c {
                        "b" => ArgSpec::Buf(num(v, "arg").map_err(&err)?),
                        "u" => ArgSpec::U32(hex_u64(v, "arg").map_err(&err)? as u32),
                        "f" => ArgSpec::F32(hex_u64(v, "arg").map_err(&err)? as u32),
                        _ => return Err(err(format!("bad argument {a}"))),
                    });
                }
                Instr::Launch(Launch {
                    stem: st.to_string(),
                    ptx_sha: f("ptx")?.to_string(),
                    cubin_sha: f("cubin")?.to_string(),
                    ptxas_sha: f("ptxas")?.to_string(),
                    grid: dim("grid")?,
                    block: dim("block")?,
                    dyn_shared: num(f("dyn")?, "dyn").map_err(&err)?,
                    args,
                    meas: parse_meas(f("meas")?).map_err(&err)?,
                })
            }
            ["download", b] => Instr::Download { b: num(b, "download.b").map_err(err)? },
            ["free", b] => Instr::Free { b: num(b, "free.b").map_err(err)? },
            ["sync"] => Instr::Sync,
            _ => return Err(err(format!("unreadable instruction {l:?}"))),
        };
        out.push(Line { text: l.to_string(), instr });
    }
    Ok(out)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn meas_roundtrip() {
        let m = parse_meas("20,3,300,0,0,10000,0x0000000000000000,1,100").unwrap();
        assert_eq!(m, Meas { reps: 20, rounds: 3, warm_ms: 300, cool_c: 0, clk_lo_mhz: 0, clk_hi_mhz: 10000, throttle_mask: 0, min_clean: 1, spread_pct: 100 });
        assert!(parse_meas("1,2,3").is_err());
    }
}
