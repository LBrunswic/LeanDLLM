//! NVML (`libnvidia-ml.so.1`), loaded at run time: the SM and memory clocks, the GPU temperature and the clock
//! event (throttle) reasons, sampled during a benchmark's timed loop (M21 F7). The RTX 4090 Laptop throttles from
//! about 2.0 GHz to about 1.0 GHz within seconds of sustained load (reason `0x20`, software thermal slowdown), so a
//! fixed peak from the driver's `CLOCK_RATE` misstates the bound; `FLOPLINE` and `ROOFLINE` also report the peaks at
//! the clocks measured during the loop.
//!
//! Safety argument (the only `unsafe` code of `ptxcert-run` besides [`crate::cuda`]):
//! - every entry point is resolved by `dlsym` from the handle of `libnvidia-ml.so.1` and stored with its exact C
//!   prototype from `nvml.h`; a missing symbol makes [`Nvml::open`] return `None`, never a null function pointer;
//!   the handle is never closed, so the pointers stay valid for the process;
//! - every out-pointer passed points to a live local of the declared type;
//! - NVML is documented thread-safe, so one [`Nvml`] is shared by the sampling thread (`Send`, `Sync`).
#![allow(unsafe_code)]

use std::ffi::{c_char, c_int, c_uint, c_void};
use std::sync::atomic::{AtomicBool, Ordering};
use std::time::Duration;

type NvmlReturn = c_int;
type NvmlDevice = *mut c_void;
const NVML_SUCCESS: NvmlReturn = 0;
const NVML_CLOCK_SM: c_int = 1;
const NVML_CLOCK_MEM: c_int = 2;
const NVML_TEMPERATURE_GPU: c_int = 0;
const RTLD_NOW: c_int = 2;

// glibc >= 2.34 provides these in libc.so.6, which std already links.
unsafe extern "C" {
    fn dlopen(filename: *const c_char, flag: c_int) -> *mut c_void;
    fn dlsym(handle: *mut c_void, symbol: *const c_char) -> *mut c_void;
}

struct Api {
    clock_info: unsafe extern "C" fn(NvmlDevice, c_int, *mut c_uint) -> NvmlReturn,
    temperature: unsafe extern "C" fn(NvmlDevice, c_int, *mut c_uint) -> NvmlReturn,
    reasons: unsafe extern "C" fn(NvmlDevice, *mut u64) -> NvmlReturn,
}

/// An initialised NVML with device 0's handle.
pub struct Nvml {
    api: Api,
    dev: NvmlDevice,
}

// SAFETY: NVML's API is thread-safe (nvml.h); the device handle is an opaque token valid for the process.
unsafe impl Send for Nvml {}
// SAFETY: as above; every method only reads through NVML calls.
unsafe impl Sync for Nvml {}

/// One sample: SM and memory clocks (MHz), GPU temperature (°C), the active clock event reasons (bit mask).
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Sample {
    pub sm_mhz: u32,
    pub mem_mhz: u32,
    pub temp_c: u32,
    pub reasons: u64,
}

/// What a timed loop saw: the mean SM and memory clocks, the maximum temperature, every reason that was active.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Stats {
    pub samples: usize,
    pub sm_mhz: f64,
    pub mem_mhz: f64,
    pub temp_max_c: u32,
    pub reasons: u64,
}

/// The statistics of `samples` (`None` if there are none).
pub fn summarize(samples: &[Sample]) -> Option<Stats> {
    if samples.is_empty() {
        return None;
    }
    let n = samples.len() as f64;
    Some(Stats {
        samples: samples.len(),
        sm_mhz: samples.iter().map(|s| s.sm_mhz as f64).sum::<f64>() / n,
        mem_mhz: samples.iter().map(|s| s.mem_mhz as f64).sum::<f64>() / n,
        temp_max_c: samples.iter().map(|s| s.temp_c).max().unwrap_or(0),
        reasons: samples.iter().fold(0, |a, s| a | s.reasons),
    })
}

impl Nvml {
    /// Load and initialise NVML; `None` if the library, a symbol or device 0 is unavailable (the bench lines then
    /// report the measured fields as `unknown`).
    pub fn open() -> Option<Nvml> {
        // SAFETY: the argument is a NUL-terminated string; dlopen has no other precondition.
        let h = unsafe { dlopen(c"libnvidia-ml.so.1".as_ptr(), RTLD_NOW) };
        if h.is_null() {
            return None;
        }
        let sym = |name: &std::ffi::CStr| -> Option<*mut c_void> {
            // SAFETY: `h` is a live dlopen handle; `name` is NUL-terminated.
            let p = unsafe { dlsym(h, name.as_ptr()) };
            if p.is_null() { None } else { Some(p) }
        };
        let (init, by_index, clock, temp, reasons) = (
            sym(c"nvmlInit_v2")?,
            sym(c"nvmlDeviceGetHandleByIndex_v2")?,
            sym(c"nvmlDeviceGetClockInfo")?,
            sym(c"nvmlDeviceGetTemperature")?,
            sym(c"nvmlDeviceGetCurrentClocksThrottleReasons")?,
        );
        // SAFETY (each transmute): the pointer is the non-null address of the exported NVML function of that name,
        // whose C prototype in nvml.h is exactly this signature (returns nvmlReturn_t = int); on Linux x86_64 and
        // aarch64 data and function pointers have the same size and representation.
        let init: unsafe extern "C" fn() -> NvmlReturn = unsafe { std::mem::transmute(init) };
        let by_index: unsafe extern "C" fn(c_uint, *mut NvmlDevice) -> NvmlReturn = unsafe { std::mem::transmute(by_index) };
        let api = Api {
            clock_info: unsafe { std::mem::transmute(clock) },
            temperature: unsafe { std::mem::transmute(temp) },
            reasons: unsafe { std::mem::transmute(reasons) },
        };
        // SAFETY: nvmlInit_v2 takes no arguments.
        if unsafe { init() } != NVML_SUCCESS {
            return None;
        }
        let mut dev: NvmlDevice = std::ptr::null_mut();
        // SAFETY: valid out-pointer to a device handle; index 0.
        if unsafe { by_index(0, &mut dev) } != NVML_SUCCESS {
            return None;
        }
        Some(Nvml { api, dev })
    }

    fn uint(&self, f: unsafe extern "C" fn(NvmlDevice, c_int, *mut c_uint) -> NvmlReturn, which: c_int) -> Option<u32> {
        let mut v: c_uint = 0;
        // SAFETY: `dev` is a valid handle (from open); valid out-pointer to a c_uint.
        if unsafe { f(self.dev, which, &mut v) } == NVML_SUCCESS { Some(v) } else { None }
    }

    /// The current GPU temperature (°C).
    pub fn temp_c(&self) -> Option<u32> {
        self.uint(self.api.temperature, NVML_TEMPERATURE_GPU)
    }

    /// One sample, or `None` if NVML refuses a query.
    pub fn sample(&self) -> Option<Sample> {
        let mut reasons: u64 = 0;
        // SAFETY: `dev` is a valid handle; valid out-pointer to a u64.
        if unsafe { (self.api.reasons)(self.dev, &mut reasons) } != NVML_SUCCESS {
            return None;
        }
        Some(Sample {
            sm_mhz: self.uint(self.api.clock_info, NVML_CLOCK_SM)?,
            mem_mhz: self.uint(self.api.clock_info, NVML_CLOCK_MEM)?,
            temp_c: self.temp_c()?,
            reasons,
        })
    }

    /// Wait (polling every second) until the GPU is at most `max_c` °C, at most `timeout`; a failing query ends the
    /// wait. Returns the temperature the timed loop starts at and whether the wait timed out (the caller warns).
    pub fn cool(&self, max_c: u32, timeout: Duration) -> (Option<u32>, bool) {
        let t0 = std::time::Instant::now();
        loop {
            let t = self.temp_c();
            match t {
                Some(c) if c > max_c => {
                    if t0.elapsed() >= timeout {
                        return (t, true);
                    }
                    std::thread::sleep(Duration::from_secs(1));
                }
                _ => return (t, false),
            }
        }
    }

    /// Run `body` while a scoped thread samples every `every`; the statistics of the samples taken.
    pub fn sampled<T>(&self, every: Duration, body: impl FnOnce() -> T) -> (T, Option<Stats>) {
        /// Sets `stop` when dropped, so a panic in `body` still ends the sampling thread (and `thread::scope`).
        struct Stop<'a>(&'a AtomicBool);
        impl Drop for Stop<'_> {
            fn drop(&mut self) {
                self.0.store(true, Ordering::Relaxed);
            }
        }
        let stop = AtomicBool::new(false);
        std::thread::scope(|sc| {
            let h = sc.spawn(|| {
                let mut v = Vec::new();
                while !stop.load(Ordering::Relaxed) {
                    if let Some(s) = self.sample() {
                        v.push(s);
                    }
                    std::thread::sleep(every);
                }
                v
            });
            let out = {
                let _guard = Stop(&stop);
                body()
            };
            let v = h.join().unwrap_or_default();
            (out, summarize(&v))
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn summarize_samples() {
        assert_eq!(summarize(&[]), None);
        let s = |sm, mem, t, r| Sample { sm_mhz: sm, mem_mhz: mem, temp_c: t, reasons: r };
        let st = summarize(&[s(2040, 9001, 70, 0x1), s(1020, 9001, 84, 0x20)]).unwrap();
        assert_eq!(st, Stats { samples: 2, sm_mhz: 1530.0, mem_mhz: 9001.0, temp_max_c: 84, reasons: 0x21 });
    }
}
