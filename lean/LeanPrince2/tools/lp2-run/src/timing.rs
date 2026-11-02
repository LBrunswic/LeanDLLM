//! Measuring one launch under a `Meas` condition (LeanPTX `docs/FLASH.md` §7h protocol, made per launch).
//!
//! Cool to `cool_c` (NVML), warm up for `warm_ms` (batches of 8 launches, then a synchronize, as ptxcert-run does:
//! NVML's clock reading lags by up to about a second), then `rounds` timed rounds of `reps` launches between two
//! CUDA events, NVML sampled every 10 ms during each round. A round is clean iff every sample's SM clock is inside
//! the band and none of its clock event reasons is in the mask. The reported timing is over the clean rounds;
//! fewer than `min_clean` clean rounds is no observation.

use std::sync::atomic::{AtomicBool, Ordering};
use std::time::{Duration, Instant};

use crate::cuda::{Gpu, GpuError, Launch};
use crate::nvml::{Nvml, Sample};
use crate::plan::Meas;

/// One timed round.
#[derive(Clone, Debug)]
pub struct Round {
    pub ns_per_launch: f64,
    pub samples: Vec<Sample>,
    pub clean: bool,
    pub why: String,
}

/// What a measured launch reports (`LP2.Ptx.Timing`).
#[derive(Clone, Debug)]
pub struct Timing {
    pub ns_med: u64,
    pub ns_min: u64,
    pub rounds_clean: u32,
    pub sm_khz_mean: u64,
    pub sm_khz_min: u64,
    pub sm_khz_max: u64,
    pub mem_khz_mean: u64,
    pub throttle: u64,
    pub temp_start_c: u32,
    pub temp_max_c: u32,
    pub samples: u64,
}

pub struct Measured {
    pub timing: Option<Timing>,
    pub why: String,
    pub rounds: Vec<Round>,
    pub temp_start_c: Option<u32>,
    pub cool_timed_out: bool,
}

const COOL_TIMEOUT_S: u64 = 600;

/// `body` with NVML sampled every `every` on another thread; every sample is kept.
fn sampled<T>(nvml: Option<&Nvml>, every: Duration, body: impl FnOnce() -> T) -> (T, Vec<Sample>) {
    let Some(n) = nvml else { return (body(), Vec::new()) };
    let stop = AtomicBool::new(false);
    std::thread::scope(|s| {
        let h = s.spawn(|| {
            let mut v = Vec::new();
            while !stop.load(Ordering::Relaxed) {
                if let Some(x) = n.sample() {
                    v.push(x);
                }
                std::thread::sleep(every);
            }
            v
        });
        let r = body();
        stop.store(true, Ordering::Relaxed);
        let v = h.join().unwrap_or_default();
        (r, v)
    })
}

fn judge(m: &Meas, samples: &[Sample]) -> (bool, String) {
    if samples.is_empty() {
        return (m.clk_lo_mhz == 0 && m.throttle_mask == 0, "no NVML samples".into());
    }
    let lo = samples.iter().map(|s| s.sm_mhz).min().unwrap_or(0);
    let hi = samples.iter().map(|s| s.sm_mhz).max().unwrap_or(0);
    if (hi - lo) * 100 > lo * m.spread_pct {
        return (false, format!("SM clock not steady: {lo}–{hi} MHz, more than {}% apart", m.spread_pct));
    }
    for s in samples {
        if s.sm_mhz < m.clk_lo_mhz || s.sm_mhz > m.clk_hi_mhz {
            return (false, format!("SM clock {} MHz outside [{}, {}]", s.sm_mhz, m.clk_lo_mhz, m.clk_hi_mhz));
        }
        if s.reasons & m.throttle_mask != 0 {
            return (false, format!("throttle reasons 0x{:x} meet mask 0x{:x}", s.reasons, m.throttle_mask));
        }
    }
    (true, String::new())
}

/// Measure `launch` under `m`. The launch must already have run once (the checked launch).
pub fn measure(gpu: &Gpu, nvml: Option<&Nvml>, launch: &mut Launch<'_>, m: &Meas) -> Result<Measured, GpuError> {
    let mut temp_start = None;
    let mut cool_timed_out = false;
    if m.cool_c > 0 {
        if let Some(n) = nvml {
            let (t, to) = n.cool(m.cool_c, Duration::from_secs(COOL_TIMEOUT_S));
            temp_start = t;
            cool_timed_out = to;
        }
    } else if let Some(n) = nvml {
        temp_start = n.temp_c();
    }
    if m.warm_ms > 0 {
        let t0 = Instant::now();
        while t0.elapsed() < Duration::from_millis(m.warm_ms) {
            for _ in 0..8 {
                launch.launch()?;
            }
            gpu.synchronize()?;
        }
    }
    let (start, end) = (gpu.event()?, gpu.event()?);
    let mut rounds = Vec::new();
    for _ in 0..m.rounds {
        let timed = || -> Result<f64, GpuError> {
            start.record()?;
            for _ in 0..m.reps {
                launch.launch()?;
            }
            end.record()?;
            end.synchronize()?;
            gpu.synchronize()?;
            Ok(end.elapsed_since(&start)? as f64 * 1e6 / m.reps as f64)
        };
        let (r, samples) = sampled(nvml, Duration::from_millis(10), timed);
        let ns = r?;
        let (clean, why) = judge(m, &samples);
        rounds.push(Round { ns_per_launch: ns, samples, clean, why });
    }
    let clean: Vec<&Round> = rounds.iter().filter(|r| r.clean).collect();
    if (clean.len() as u32) < m.min_clean {
        let why = format!(
            "unmeasured: {}/{} clean rounds ({})",
            clean.len(),
            rounds.len(),
            rounds.iter().filter(|r| !r.clean).map(|r| r.why.as_str()).collect::<Vec<_>>().join("; ")
        );
        return Ok(Measured { timing: None, why, rounds, temp_start_c: temp_start, cool_timed_out });
    }
    let mut ns: Vec<u64> = clean.iter().map(|r| r.ns_per_launch.round() as u64).collect();
    ns.sort_unstable();
    let ns_med = ns[ns.len() / 2];
    let ns_min = ns[0];
    let all: Vec<&Sample> = clean.iter().flat_map(|r| r.samples.iter()).collect();
    let (sm_khz_mean, sm_khz_min, sm_khz_max, mem_khz_mean, throttle, temp_max_c) = if all.is_empty() {
        (0, 0, 0, 0, 0, 0)
    } else {
        let n = all.len() as f64;
        let mean = |f: &dyn Fn(&Sample) -> f64| (all.iter().map(|s| f(s)).sum::<f64>() / n).round() as u64;
        (
            mean(&|s| s.sm_mhz as f64 * 1000.0),
            all.iter().map(|s| s.sm_mhz as u64 * 1000).min().unwrap_or(0),
            all.iter().map(|s| s.sm_mhz as u64 * 1000).max().unwrap_or(0),
            mean(&|s| s.mem_mhz as f64 * 1000.0),
            all.iter().fold(0u64, |a, s| a | s.reasons),
            all.iter().map(|s| s.temp_c).max().unwrap_or(0),
        )
    };
    let timing = Timing {
        ns_med,
        ns_min,
        rounds_clean: clean.len() as u32,
        sm_khz_mean,
        sm_khz_min,
        sm_khz_max,
        mem_khz_mean,
        throttle,
        temp_start_c: temp_start.unwrap_or(0),
        temp_max_c,
        samples: all.len() as u64,
    };
    Ok(Measured { timing: Some(timing), why: String::new(), rounds, temp_start_c: temp_start, cool_timed_out })
}
