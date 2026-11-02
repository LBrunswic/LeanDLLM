//! The CUDA driver API, loaded at run time from `libcuda.so.1`. **All `unsafe` code of
//! `ptxcert-run` is in this module** and in `nvml` (the clock sampler of `--bench`, M21 F7); the rest of the crate is `#![deny(unsafe_code)]` and uses the
//! safe wrappers below: [`Gpu`], [`Module`], [`Function`], [`Launch`], [`Event`], [`DeviceBuffer`],
//! [`Arg`].
//!
//! Global safety argument:
//! - Every driver entry point is resolved by `dlsym` from the handle of `libcuda.so.1` and stored
//!   with the exact C prototype from `cuda.h` (CUDA 13); a missing symbol is an error, never a
//!   null function pointer. The handle is never closed, so the pointers stay valid for the process.
//! - Every pointer handed to the driver points to live Rust memory of at least the size the driver
//!   will access, for the duration of the (synchronous) call.
//! - Every `CUresult` is checked; on failure the out-parameters are not used.
//! - Driver objects (context, module, device memory) are owned by RAII wrappers whose lifetimes are
//!   tied to the [`Gpu`] that created them, so they cannot outlive the context.
//! - Kernel launches pass exactly one argument per kernel parameter, with matching sizes, checked
//!   against the kernel's own parameter layout (`cuFuncGetParamInfo`) before launching. What the
//!   kernel does with device memory is the device's business: device faults come back as error codes.
#![allow(unsafe_code)]

use std::ffi::{c_char, c_int, c_uint, c_void, CStr, CString};

type CuResult = c_int;
type CuDevice = c_int;
type CuContext = *mut c_void;
type CuModule = *mut c_void;
type CuFunction = *mut c_void;
type CuStream = *mut c_void;
type CuEvent = *mut c_void;
type CuDevicePtr = u64;

const CUDA_SUCCESS: CuResult = 0;
const CUDA_ERROR_INVALID_VALUE: CuResult = 1;
const CU_DEVICE_ATTRIBUTE_COMPUTE_CAPABILITY_MAJOR: c_int = 75;
const CU_DEVICE_ATTRIBUTE_COMPUTE_CAPABILITY_MINOR: c_int = 76;
const CU_DEVICE_ATTRIBUTE_MEMORY_CLOCK_RATE: c_int = 36;
const CU_DEVICE_ATTRIBUTE_GLOBAL_MEMORY_BUS_WIDTH: c_int = 37;
const CU_DEVICE_ATTRIBUTE_CLOCK_RATE: c_int = 13;
const CU_DEVICE_ATTRIBUTE_MULTIPROCESSOR_COUNT: c_int = 16;
/// FP32 lanes per SM (sm_80 and later consumer parts: 128 FP32 cores per SM).
pub const FP32_LANES_PER_SM: f64 = 128.0;
const CU_EVENT_DEFAULT: c_uint = 0;
const RTLD_NOW: c_int = 2;

// glibc >= 2.34 provides these in libc.so.6, which std already links.
unsafe extern "C" {
    fn dlopen(filename: *const c_char, flag: c_int) -> *mut c_void;
    fn dlsym(handle: *mut c_void, symbol: *const c_char) -> *mut c_void;
    fn dlerror() -> *mut c_char;
}

/// Text of the last `dl*` error on this thread, or `"unknown"`.
fn dl_error() -> String {
    // SAFETY: dlerror has no preconditions. It returns null or a pointer to a NUL-terminated
    // string that stays valid until the next dl* call on this thread; we copy it immediately.
    unsafe {
        let p = dlerror();
        if p.is_null() { "unknown".to_string() } else { CStr::from_ptr(p).to_string_lossy().into_owned() }
    }
}

macro_rules! driver_api {
    ($( $field:ident = $sym:literal : ($($arg:ty),*); )*) => {
        /// Typed driver entry points.
        struct Api {
            $( $field: unsafe extern "C" fn($($arg),*) -> CuResult, )*
        }

        impl Api {
            /// Resolve every entry point.
            ///
            /// # Safety
            /// `handle` must be a live handle returned by `dlopen` for the CUDA driver library.
            unsafe fn load(handle: *mut c_void) -> Result<Api, String> {
                Ok(Api { $( $field: {
                    let name = concat!($sym, "\0");
                    // SAFETY: `handle` is live (caller contract); `name` is NUL-terminated.
                    let p = unsafe { dlsym(handle, name.as_ptr().cast()) };
                    if p.is_null() {
                        return Err(format!("libcuda.so.1 has no symbol {}: {}", $sym, dl_error()));
                    }
                    // SAFETY: `p` is the non-null address of the exported driver function `$sym`,
                    // whose C prototype in cuda.h is exactly this signature (C calling convention,
                    // returns CUresult = int). On Linux x86_64/aarch64, data and function pointers
                    // have the same size and representation.
                    unsafe {
                        std::mem::transmute::<*mut c_void, unsafe extern "C" fn($($arg),*) -> CuResult>(p)
                    }
                }, )* })
            }
        }
    };
}

driver_api! {
    init = "cuInit": (c_uint);
    driver_get_version = "cuDriverGetVersion": (*mut c_int);
    device_get_count = "cuDeviceGetCount": (*mut c_int);
    device_get = "cuDeviceGet": (*mut CuDevice, c_int);
    device_get_name = "cuDeviceGetName": (*mut c_char, c_int, CuDevice);
    device_get_attribute = "cuDeviceGetAttribute": (*mut c_int, c_int, CuDevice);
    primary_ctx_retain = "cuDevicePrimaryCtxRetain": (*mut CuContext, CuDevice);
    primary_ctx_release = "cuDevicePrimaryCtxRelease_v2": (CuDevice);
    ctx_set_current = "cuCtxSetCurrent": (CuContext);
    ctx_synchronize = "cuCtxSynchronize": ();
    module_load_data = "cuModuleLoadData": (*mut CuModule, *const c_void);
    module_unload = "cuModuleUnload": (CuModule);
    module_get_function = "cuModuleGetFunction": (*mut CuFunction, CuModule, *const c_char);
    func_get_param_info = "cuFuncGetParamInfo": (CuFunction, usize, *mut usize, *mut usize);
    func_set_attribute = "cuFuncSetAttribute": (CuFunction, c_int, c_int);
    mem_alloc = "cuMemAlloc_v2": (*mut CuDevicePtr, usize);
    mem_free = "cuMemFree_v2": (CuDevicePtr);
    memcpy_htod = "cuMemcpyHtoD_v2": (CuDevicePtr, *const c_void, usize);
    memcpy_dtoh = "cuMemcpyDtoH_v2": (*mut c_void, CuDevicePtr, usize);
    memset_d8 = "cuMemsetD8_v2": (CuDevicePtr, u8, usize);
    launch_kernel = "cuLaunchKernel": (
        CuFunction, c_uint, c_uint, c_uint, c_uint, c_uint, c_uint, c_uint, CuStream,
        *mut *mut c_void, *mut *mut c_void
    );
    get_error_name = "cuGetErrorName": (CuResult, *mut *const c_char);
    event_create = "cuEventCreate": (*mut CuEvent, c_uint);
    event_record = "cuEventRecord": (CuEvent, CuStream);
    event_synchronize = "cuEventSynchronize": (CuEvent);
    // CUDA 13's cuda.h maps cuEventElapsedTime to the _v2 entry point (same prototype).
    event_elapsed_time = "cuEventElapsedTime_v2": (*mut f32, CuEvent, CuEvent);
    event_destroy = "cuEventDestroy_v2": (CuEvent);
}

/// A failed driver call, or a request the safe wrapper refused.
#[derive(Clone, Debug)]
pub enum GpuError {
    /// A driver call returned an error code.
    Cuda {
        /// Driver function name.
        call: &'static str,
        /// `CUresult` value.
        code: i32,
        /// `cuGetErrorName` of the code.
        name: String,
    },
    /// Rejected before calling the driver (size or parameter mismatch, malformed image).
    Invalid(String),
}

impl std::fmt::Display for GpuError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            GpuError::Cuda { call, code, name } => write!(f, "{call}: {name} ({code})"),
            GpuError::Invalid(m) => write!(f, "{m}"),
        }
    }
}

impl Api {
    fn error_name(&self, code: CuResult) -> String {
        let mut p: *const c_char = std::ptr::null();
        // SAFETY: `p` is a valid out-pointer. On success the driver stores a pointer to a static
        // NUL-terminated string, which we copy.
        let r = unsafe { (self.get_error_name)(code, &mut p) };
        if r == CUDA_SUCCESS && !p.is_null() {
            // SAFETY: see above; non-null, static, NUL-terminated.
            unsafe { CStr::from_ptr(p) }.to_string_lossy().into_owned()
        } else {
            format!("CUDA_ERROR_{code}")
        }
    }

    fn check(&self, call: &'static str, r: CuResult) -> Result<(), GpuError> {
        if r == CUDA_SUCCESS { Ok(()) } else { Err(GpuError::Cuda { call, code: r, name: self.error_name(r) }) }
    }
}

/// The first CUDA device with its retained primary context, current on this thread.
pub struct Gpu {
    api: Api,
    dev: CuDevice,
    ctx: CuContext,
    /// Device name (`cuDeviceGetName`).
    pub name: String,
    /// Compute capability (major, minor).
    pub cc: (i32, i32),
    /// `cuDriverGetVersion` (e.g. 13030 for 13.3).
    pub driver_version: i32,
    /// Peak DRAM bandwidth in GB/s: 2 transfers per memory clock (kHz) times the bus width (bits) / 8;
    /// `None` if the driver does not report the two attributes.
    pub peak_gbps: Option<f64>,
    /// Peak FP32 throughput in TFLOP/s: SM count times the SM clock (kHz, `CLOCK_RATE`, the boost clock the
    /// driver reports) times [`FP32_LANES_PER_SM`] times 2 (an fma is two flops); `None` if either attribute is
    /// not reported.
    pub peak_tflops: Option<f64>,
    /// SM count (`MULTIPROCESSOR_COUNT`) and memory bus width in bits (`GLOBAL_MEMORY_BUS_WIDTH`), for the peaks at
    /// the clocks NVML measures during a timed loop (`crate::nvml`); `None` if not reported.
    pub sms: Option<i32>,
    pub bus_bits: Option<i32>,
}

/// Peak FP32 TFLOP/s from the SM count and the SM clock in kHz (`None` unless both are positive).
pub fn peak_tflops_of(sms: i32, clock_khz: i32) -> Option<f64> {
    if sms > 0 && clock_khz > 0 {
        Some(sms as f64 * clock_khz as f64 * 1e3 * FP32_LANES_PER_SM * 2.0 / 1e12)
    } else {
        None
    }
}

impl Gpu {
    /// Load the driver, initialise it and make device 0's primary context current.
    /// `Err` is the reason the GPU is unavailable.
    pub fn open() -> Result<Gpu, String> {
        // SAFETY: the argument is a NUL-terminated string; dlopen has no other precondition.
        let handle = unsafe { dlopen(c"libcuda.so.1".as_ptr(), RTLD_NOW) };
        if handle.is_null() {
            return Err(format!("cannot load libcuda.so.1: {}", dl_error()));
        }
        // SAFETY: `handle` was just returned non-null by dlopen and is never closed.
        let api = unsafe { Api::load(handle) }?;
        let fail = |e: GpuError| e.to_string();
        // SAFETY: cuInit takes flags by value; 0 is the only valid value.
        api.check("cuInit", unsafe { (api.init)(0) }).map_err(fail)?;
        let mut driver_version: c_int = 0;
        // SAFETY: valid out-pointer to a c_int.
        api.check("cuDriverGetVersion", unsafe { (api.driver_get_version)(&mut driver_version) }).map_err(fail)?;
        let mut count: c_int = 0;
        // SAFETY: valid out-pointer to a c_int.
        api.check("cuDeviceGetCount", unsafe { (api.device_get_count)(&mut count) }).map_err(fail)?;
        if count < 1 {
            return Err("no CUDA device".to_string());
        }
        let mut dev: CuDevice = 0;
        // SAFETY: valid out-pointer; ordinal 0 < count.
        api.check("cuDeviceGet", unsafe { (api.device_get)(&mut dev, 0) }).map_err(fail)?;
        let mut buf = [0 as c_char; 256];
        // SAFETY: `buf` is writable for its full length, which is passed; the driver writes a
        // NUL-terminated string of at most that many bytes.
        api.check("cuDeviceGetName", unsafe { (api.device_get_name)(buf.as_mut_ptr(), buf.len() as c_int, dev) })
            .map_err(fail)?;
        buf[buf.len() - 1] = 0; // guarantee termination regardless
        // SAFETY: `buf` is NUL-terminated (last byte forced to 0) and lives across the call.
        let name = unsafe { CStr::from_ptr(buf.as_ptr()) }.to_string_lossy().into_owned();
        let attr = |a: c_int| -> Result<i32, String> {
            let mut v: c_int = 0;
            // SAFETY: valid out-pointer; `dev` is a valid device handle.
            api.check("cuDeviceGetAttribute", unsafe { (api.device_get_attribute)(&mut v, a, dev) }).map_err(fail)?;
            Ok(v)
        };
        let cc = (attr(CU_DEVICE_ATTRIBUTE_COMPUTE_CAPABILITY_MAJOR)?, attr(CU_DEVICE_ATTRIBUTE_COMPUTE_CAPABILITY_MINOR)?);
        let peak_gbps = match (attr(CU_DEVICE_ATTRIBUTE_MEMORY_CLOCK_RATE), attr(CU_DEVICE_ATTRIBUTE_GLOBAL_MEMORY_BUS_WIDTH)) {
            (Ok(khz), Ok(bits)) if khz > 0 && bits > 0 => Some(2.0 * khz as f64 * 1e3 * (bits as f64 / 8.0) / 1e9),
            _ => None,
        };
        let peak_tflops = match (attr(CU_DEVICE_ATTRIBUTE_MULTIPROCESSOR_COUNT), attr(CU_DEVICE_ATTRIBUTE_CLOCK_RATE)) {
            (Ok(sms), Ok(khz)) => peak_tflops_of(sms, khz),
            _ => None,
        };
        let sms = attr(CU_DEVICE_ATTRIBUTE_MULTIPROCESSOR_COUNT).ok().filter(|&v| v > 0);
        let bus_bits = attr(CU_DEVICE_ATTRIBUTE_GLOBAL_MEMORY_BUS_WIDTH).ok().filter(|&v| v > 0);
        let mut ctx: CuContext = std::ptr::null_mut();
        // SAFETY: valid out-pointer; `dev` is a valid device handle.
        api.check("cuDevicePrimaryCtxRetain", unsafe { (api.primary_ctx_retain)(&mut ctx, dev) }).map_err(fail)?;
        // SAFETY: `ctx` was just retained successfully.
        if let Err(e) = api.check("cuCtxSetCurrent", unsafe { (api.ctx_set_current)(ctx) }) {
            // SAFETY: balances the successful retain above.
            unsafe { (api.primary_ctx_release)(dev) };
            return Err(e.to_string());
        }
        Ok(Gpu { api, dev, ctx, name, cc, driver_version, peak_gbps, peak_tflops, sms, bus_bits })
    }

    /// Wait for all work in the context; reports asynchronous (kernel) errors. After a device
    /// fault (a "sticky" error such as `CUDA_ERROR_ILLEGAL_ADDRESS`) this and every later driver
    /// call fail with the same code: per the CUDA documentation the process must be restarted
    /// (`cuDevicePrimaryCtxReset` does not recover it; tried on driver 13.3).
    pub fn synchronize(&self) -> Result<(), GpuError> {
        // SAFETY: no arguments; the context is current.
        self.api.check("cuCtxSynchronize", unsafe { (self.api.ctx_synchronize)() })
    }

    /// Load a cubin (ELF image) as a module.
    pub fn load_module(&self, image: &[u8]) -> Result<Module<'_>, GpuError> {
        check_elf(image).map_err(|m| GpuError::Invalid(format!("not a loadable cubin: {m}")))?;
        let mut raw: CuModule = std::ptr::null_mut();
        // SAFETY: valid out-pointer. `image` is a complete 64-bit little-endian ELF whose headers
        // and section contents all lie inside the slice (checked by `check_elf`), so the driver,
        // which sizes the image from its ELF headers, reads only within `image`. The driver copies
        // the image; `image` need not outlive the call.
        self.api.check("cuModuleLoadData", unsafe { (self.api.module_load_data)(&mut raw, image.as_ptr().cast()) })?;
        Ok(Module { gpu: self, raw })
    }

    /// Allocate `bytes > 0` bytes of device memory.
    pub fn alloc(&self, bytes: usize) -> Result<DeviceBuffer<'_>, GpuError> {
        if bytes == 0 {
            return Err(GpuError::Invalid("zero-byte allocation".into()));
        }
        let mut ptr: CuDevicePtr = 0;
        // SAFETY: valid out-pointer; context is current.
        self.api.check("cuMemAlloc_v2", unsafe { (self.api.mem_alloc)(&mut ptr, bytes) })?;
        Ok(DeviceBuffer { gpu: self, ptr, bytes })
    }

    /// Create a timing event (`CU_EVENT_DEFAULT`).
    pub fn event(&self) -> Result<Event<'_>, GpuError> {
        let mut raw: CuEvent = std::ptr::null_mut();
        // SAFETY: valid out-pointer; the flags are a valid CUevent_flags value; context is current.
        self.api.check("cuEventCreate", unsafe { (self.api.event_create)(&mut raw, CU_EVENT_DEFAULT) })?;
        Ok(Event { gpu: self, raw })
    }
}

impl Drop for Gpu {
    fn drop(&mut self) {
        if self.ctx.is_null() {
            return;
        }
        // SAFETY: balances our retain of the primary context; all borrowing objects are gone.
        let r = unsafe { (self.api.primary_ctx_release)(self.dev) };
        if let Err(e) = self.api.check("cuDevicePrimaryCtxRelease_v2", r) {
            eprintln!("warning: {e}");
        }
    }
}

/// Basic structural check of a 64-bit little-endian ELF image: header, program header table,
/// section header table and every section with file contents lie inside `image`.
pub fn check_elf(image: &[u8]) -> Result<(), String> {
    let u16_at = |o: usize| image.get(o..o + 2).map(|b| u16::from_le_bytes([b[0], b[1]]) as u64);
    let u32_at = |o: usize| image.get(o..o + 4).map(|b| u32::from_le_bytes(b.try_into().expect("4")) as u64);
    let u64_at = |o: usize| image.get(o..o + 8).map(|b| u64::from_le_bytes(b.try_into().expect("8")));
    if image.len() < 64 || &image[..4] != b"\x7fELF" || image[4] != 2 || image[5] != 1 {
        return Err("no 64-bit little-endian ELF header".into());
    }
    let len = image.len() as u64;
    let short = || "truncated ELF header".to_string();
    let table = |off: u64, num: u64, ent: u64, what: &str| -> Result<(), String> {
        match num.checked_mul(ent).and_then(|s| s.checked_add(off)) {
            Some(end) if end <= len => Ok(()),
            _ => Err(format!("{what} table outside the image")),
        }
    };
    let (phoff, phent, phnum) = (u64_at(0x20).ok_or_else(short)?, u16_at(0x36).ok_or_else(short)?, u16_at(0x38).ok_or_else(short)?);
    let (shoff, shent, shnum) = (u64_at(0x28).ok_or_else(short)?, u16_at(0x3a).ok_or_else(short)?, u16_at(0x3c).ok_or_else(short)?);
    table(phoff, phnum, phent, "program header")?;
    table(shoff, shnum, shent, "section header")?;
    if shnum > 0 && shent < 0x40 {
        return Err("section header entries too small".into());
    }
    const SHT_NOBITS: u64 = 8;
    for k in 0..shnum {
        let h = (shoff + k * shent) as usize;
        let ty = u32_at(h + 4).ok_or_else(short)?;
        let (off, size) = (u64_at(h + 0x18).ok_or_else(short)?, u64_at(h + 0x20).ok_or_else(short)?);
        if ty != SHT_NOBITS && off.checked_add(size).is_none_or(|end| end > len) {
            return Err(format!("section {k} outside the image"));
        }
    }
    Ok(())
}

/// A loaded module; unloaded on drop.
pub struct Module<'g> {
    gpu: &'g Gpu,
    raw: CuModule,
}

impl<'g> Module<'g> {
    /// Look up a kernel entry by name.
    pub fn function(&self, name: &str) -> Result<Function<'_, 'g>, GpuError> {
        let cname = CString::new(name).map_err(|_| GpuError::Invalid(format!("entry name {name:?} contains NUL")))?;
        let mut raw: CuFunction = std::ptr::null_mut();
        let api = &self.gpu.api;
        // SAFETY: valid out-pointer; `self.raw` is a live module; `cname` is NUL-terminated.
        api.check("cuModuleGetFunction", unsafe { (api.module_get_function)(&mut raw, self.raw, cname.as_ptr()) })?;
        Ok(Function { module: self, raw })
    }
}

impl Drop for Module<'_> {
    fn drop(&mut self) {
        let api = &self.gpu.api;
        // SAFETY: `self.raw` is a live module loaded by us and unloaded only here.
        if let Err(e) = api.check("cuModuleUnload", unsafe { (api.module_unload)(self.raw) }) {
            eprintln!("warning: {e}");
        }
    }
}

/// A kernel entry of a live module.
pub struct Function<'m, 'g> {
    module: &'m Module<'g>,
    raw: CuFunction,
}

/// A kernel argument.
pub enum Arg<'a, 'g> {
    /// A device pointer (`.u64` parameter).
    Ptr(&'a DeviceBuffer<'g>),
    /// A 32-bit scalar (`.u32`, `.s32`, `.b32` or `.f32` parameter, as its bits).
    U32(u32),
    /// A 64-bit scalar (`.u64`, `.s64` or `.b64` parameter).
    U64(u64),
}

/// One parameter slot, 8-byte aligned, holding the parameter's bytes (little-endian).
#[repr(C, align(8))]
struct Slot([u8; 8]);

impl Function<'_, '_> {
    /// Sizes in bytes of the kernel's parameters, in order (`cuFuncGetParamInfo`).
    pub fn param_sizes(&self) -> Result<Vec<usize>, GpuError> {
        let api = &self.module.gpu.api;
        let mut sizes = Vec::new();
        for index in 0..4096usize {
            let (mut off, mut size) = (0usize, 0usize);
            // SAFETY: valid out-pointers; `self.raw` is a function of a live module.
            let r = unsafe { (api.func_get_param_info)(self.raw, index, &mut off, &mut size) };
            if r == CUDA_ERROR_INVALID_VALUE {
                return Ok(sizes); // index past the last parameter
            }
            api.check("cuFuncGetParamInfo", r)?;
            sizes.push(size);
        }
        Err(GpuError::Invalid("kernel has more than 4096 parameters".into()))
    }

    /// Check the arguments against the kernel's parameters and pack them into a [`Launch`], which
    /// can then be launched any number of times without re-querying the parameter layout. The
    /// arguments must match the kernel's parameters exactly in number and size, else this fails and
    /// nothing can be launched. The device buffers stay borrowed while the [`Launch`] lives.
    pub fn prepare<'l>(&'l self, grid: [u32; 3], block: [u32; 3], args: &'l [Arg<'l, 'l>]) -> Result<Launch<'l>, GpuError> {
        self.prepare_dyn(grid, block, 0, args)
    }

    /// [`Function::prepare`] with `dyn_shared` bytes of dynamic shared memory per CTA. A positive value is
    /// first set as the function's `CU_FUNC_ATTRIBUTE_MAX_DYNAMIC_SHARED_SIZE_BYTES` (the opt-in needed above
    /// 48 KB; the driver refuses a value past the device's limit, which is reported here).
    pub fn prepare_dyn<'l>(&'l self, grid: [u32; 3], block: [u32; 3], dyn_shared: u32, args: &'l [Arg<'l, 'l>])
        -> Result<Launch<'l>, GpuError> {
        if dyn_shared > 0 {
            let v = c_int::try_from(dyn_shared).map_err(|_| GpuError::Invalid(format!("dynshared {dyn_shared} too large")))?;
            let api = &self.module.gpu.api;
            // SAFETY: `self.raw` is a function of a live module; attribute 8 is
            // CU_FUNC_ATTRIBUTE_MAX_DYNAMIC_SHARED_SIZE_BYTES, which takes an int by value.
            api.check("cuFuncSetAttribute", unsafe { (api.func_set_attribute)(self.raw, 8, v) })?;
        }
        let sizes = self.param_sizes()?;
        let ours: Vec<usize> = args.iter().map(|a| match a { Arg::Ptr(_) | Arg::U64(_) => 8, Arg::U32(_) => 4 }).collect();
        if sizes != ours {
            return Err(GpuError::Invalid(format!("kernel parameter sizes {sizes:?}, launch supplies {ours:?}")));
        }
        let slots: Vec<Slot> = args
            .iter()
            .map(|a| {
                let mut s = [0u8; 8];
                match a {
                    Arg::Ptr(b) => s.copy_from_slice(&b.ptr.to_le_bytes()),
                    Arg::U32(v) => s[..4].copy_from_slice(&v.to_le_bytes()),
                    Arg::U64(v) => s.copy_from_slice(&v.to_le_bytes()),
                }
                Slot(s)
            })
            .collect();
        Ok(Launch { api: &self.module.gpu.api, raw: self.raw, grid, block, dyn_shared, slots, _args: args })
    }
}

/// A launch whose arguments were checked against the kernel's parameters ([`Function::prepare`]).
pub struct Launch<'l> {
    api: &'l Api,
    raw: CuFunction,
    grid: [u32; 3],
    block: [u32; 3],
    /// Dynamic shared memory per CTA in bytes (`sharedMemBytes`).
    dyn_shared: u32,
    /// One packed slot per kernel parameter, in order.
    slots: Vec<Slot>,
    /// Keeps the device buffers named by the slots borrowed (alive) as long as the launch.
    _args: &'l [Arg<'l, 'l>],
}

impl Launch<'_> {
    /// Launch on the legacy default stream with the prepared dynamic shared memory. Returns once the launch
    /// is queued; call [`Gpu::synchronize`] to wait for it.
    pub fn launch(&mut self) -> Result<(), GpuError> {
        let mut params: Vec<*mut c_void> = self.slots.iter_mut().map(|s| s.0.as_mut_ptr().cast()).collect();
        let (grid, block) = (self.grid, self.block);
        // SAFETY: `self.raw` is a function of a live module (the module outlives 'l). `params`
        // holds exactly one pointer per kernel parameter (count and sizes checked against
        // cuFuncGetParamInfo in `prepare`); each points to an 8-byte-aligned slot of 8 bytes, at
        // least the parameter's size, alive until after the call (the driver copies parameter
        // values during cuLaunchKernel). `extra` is null, the stream is the legacy default stream,
        // dynamic shared memory is `dyn_shared` (opted in by `prepare_dyn`). Device pointers in the slots are live allocations borrowed
        // through `_args` for as long as `self` lives; the caller synchronizes before freeing them
        // (the borrow checker forbids dropping them while borrowed, and DeviceBuffer's drop uses
        // cuMemFree, which synchronizes with outstanding work on the buffer).
        let r = unsafe {
            (self.api.launch_kernel)(
                self.raw,
                grid[0],
                grid[1],
                grid[2],
                block[0],
                block[1],
                block[2],
                self.dyn_shared,
                std::ptr::null_mut(),
                params.as_mut_ptr(),
                std::ptr::null_mut(),
            )
        };
        self.api.check("cuLaunchKernel", r)
    }
}

/// A CUDA event, for timing work on the default stream; destroyed on drop.
pub struct Event<'g> {
    gpu: &'g Gpu,
    raw: CuEvent,
}

impl Event<'_> {
    /// Record the event on the legacy default stream (after all work queued so far).
    pub fn record(&self) -> Result<(), GpuError> {
        let api = &self.gpu.api;
        // SAFETY: `self.raw` is a live event of the current context; the stream is the legacy
        // default stream (null).
        api.check("cuEventRecord", unsafe { (api.event_record)(self.raw, std::ptr::null_mut()) })
    }

    /// Wait until the work recorded before the event has completed.
    pub fn synchronize(&self) -> Result<(), GpuError> {
        let api = &self.gpu.api;
        // SAFETY: `self.raw` is a live event.
        api.check("cuEventSynchronize", unsafe { (api.event_synchronize)(self.raw) })
    }

    /// Milliseconds from `start` to this event; both must have been recorded and completed.
    pub fn elapsed_since(&self, start: &Event<'_>) -> Result<f32, GpuError> {
        let api = &self.gpu.api;
        let mut ms: f32 = 0.0;
        // SAFETY: valid out-pointer to an f32; both events are live events of the same context.
        api.check("cuEventElapsedTime_v2", unsafe { (api.event_elapsed_time)(&mut ms, start.raw, self.raw) })?;
        Ok(ms)
    }
}

impl Drop for Event<'_> {
    fn drop(&mut self) {
        let api = &self.gpu.api;
        // SAFETY: `self.raw` is a live event created by us and destroyed only here.
        if let Err(e) = api.check("cuEventDestroy_v2", unsafe { (api.event_destroy)(self.raw) }) {
            eprintln!("warning: {e}");
        }
    }
}

/// Device memory of a fixed size; freed on drop.
pub struct DeviceBuffer<'g> {
    gpu: &'g Gpu,
    ptr: CuDevicePtr,
    bytes: usize,
}

impl DeviceBuffer<'_> {
    /// The device address of the buffer.
    pub fn address(&self) -> u64 {
        self.ptr
    }

    /// Its size in bytes.
    pub fn len(&self) -> usize {
        self.bytes
    }

    /// Copy `data` (exactly the buffer's size) to the device.
    pub fn upload(&mut self, data: &[u8]) -> Result<(), GpuError> {
        if data.len() != self.bytes {
            return Err(GpuError::Invalid(format!("upload of {} bytes into a {}-byte buffer", data.len(), self.bytes)));
        }
        let api = &self.gpu.api;
        // SAFETY: `data` is readable for `self.bytes` bytes; the destination is our allocation
        // of exactly `self.bytes` bytes. The copy is synchronous for pageable host memory.
        api.check("cuMemcpyHtoD_v2", unsafe { (api.memcpy_htod)(self.ptr, data.as_ptr().cast(), self.bytes) })
    }

    /// Set every byte of the buffer to `byte`.
    pub fn fill(&mut self, byte: u8) -> Result<(), GpuError> {
        let api = &self.gpu.api;
        // SAFETY: writes exactly our allocation of `self.bytes` bytes.
        api.check("cuMemsetD8_v2", unsafe { (api.memset_d8)(self.ptr, byte, self.bytes) })
    }

    /// Copy the buffer to the host (waits for preceding work on the default stream).
    pub fn download(&self) -> Result<Vec<u8>, GpuError> {
        let mut out = vec![0u8; self.bytes];
        let api = &self.gpu.api;
        // SAFETY: `out` is writable for `self.bytes` bytes; the source is our allocation of
        // exactly `self.bytes` bytes.
        api.check("cuMemcpyDtoH_v2", unsafe { (api.memcpy_dtoh)(out.as_mut_ptr().cast(), self.ptr, self.bytes) })?;
        Ok(out)
    }
}

impl Drop for DeviceBuffer<'_> {
    fn drop(&mut self) {
        let api = &self.gpu.api;
        // SAFETY: `self.ptr` is a live allocation made by us and freed only here.
        if let Err(e) = api.check("cuMemFree_v2", unsafe { (api.mem_free)(self.ptr) }) {
            eprintln!("warning: {e}");
        }
    }
}

/// NVRTC (CUDA C++ → PTX), loaded at run time from an explicit library path. Used only to build
/// **uncertified baseline** kernels for benchmarks (`ptxcert-run nvrtc`); never on a certified path.
///
/// Safety argument: as for the driver API above. Every entry point is resolved by `dlsym` with its
/// exact `nvrtc.h` prototype (returns `nvrtcResult = int`), every result is checked, buffers handed
/// to NVRTC are sized from NVRTC's own size queries, and the program handle is destroyed on every
/// path. The library handles are never closed.
pub struct NvrtcOutput {
    /// The PTX text.
    pub ptx: String,
    /// The compilation log (warnings), possibly empty.
    pub log: String,
    /// `nvrtcVersion`: (major, minor).
    pub version: (i32, i32),
}

/// Compile `src` (named `name`) with `options` using `<lib_dir>/libnvrtc.so.<major>`. The
/// builtins library `libnvrtc-builtins.so.*` in the same directory is loaded first (globally), so
/// NVRTC finds it without `LD_LIBRARY_PATH`.
pub fn nvrtc_compile(lib_dir: &std::path::Path, major: u32, src: &str, name: &str, options: &[String]) -> Result<NvrtcOutput, String> {
    const RTLD_GLOBAL: c_int = 0x100;
    type Prog = *mut c_void;
    let open = |file: &std::path::Path, flags: c_int| -> Result<*mut c_void, String> {
        let c = CString::new(file.to_string_lossy().as_bytes()).map_err(|e| e.to_string())?;
        // SAFETY: `c` is a NUL-terminated path; dlopen has no other preconditions.
        let h = unsafe { dlopen(c.as_ptr(), flags) };
        if h.is_null() { Err(format!("dlopen {}: {}", file.display(), dl_error())) } else { Ok(h) }
    };
    // The builtins: the newest `libnvrtc-builtins.so.<major>.<minor>` (versioned, not the dev symlink).
    let mut builtins: Vec<std::path::PathBuf> = std::fs::read_dir(lib_dir)
        .map_err(|e| format!("{}: {e}", lib_dir.display()))?
        .filter_map(|e| e.ok().map(|e| e.path()))
        .filter(|p| p.file_name().and_then(|n| n.to_str())
            .is_some_and(|n| n.starts_with(&format!("libnvrtc-builtins.so.{major}."))))
        .collect();
    builtins.sort();
    let b = builtins.last().ok_or_else(|| format!("no libnvrtc-builtins.so.{major}.* in {}", lib_dir.display()))?;
    open(b, RTLD_NOW | RTLD_GLOBAL)?;
    let h = open(&lib_dir.join(format!("libnvrtc.so.{major}")), RTLD_NOW)?;
    let sym = |s: &str| -> Result<*mut c_void, String> {
        let c = CString::new(s).map_err(|e| e.to_string())?;
        // SAFETY: `h` is a live dlopen handle; `c` is NUL-terminated.
        let p = unsafe { dlsym(h, c.as_ptr()) };
        if p.is_null() { Err(format!("libnvrtc has no symbol {s}: {}", dl_error())) } else { Ok(p) }
    };
    // SAFETY (all transmutes below): each pointer is the non-null address of the named NVRTC
    // function, whose nvrtc.h prototype is exactly the given signature (C ABI, returns int).
    let version: unsafe extern "C" fn(*mut c_int, *mut c_int) -> c_int = unsafe { std::mem::transmute(sym("nvrtcVersion")?) };
    let create: unsafe extern "C" fn(*mut Prog, *const c_char, *const c_char, c_int, *const *const c_char, *const *const c_char) -> c_int =
        unsafe { std::mem::transmute(sym("nvrtcCreateProgram")?) };
    let compile: unsafe extern "C" fn(Prog, c_int, *const *const c_char) -> c_int = unsafe { std::mem::transmute(sym("nvrtcCompileProgram")?) };
    let log_size: unsafe extern "C" fn(Prog, *mut usize) -> c_int = unsafe { std::mem::transmute(sym("nvrtcGetProgramLogSize")?) };
    let get_log: unsafe extern "C" fn(Prog, *mut c_char) -> c_int = unsafe { std::mem::transmute(sym("nvrtcGetProgramLog")?) };
    let ptx_size: unsafe extern "C" fn(Prog, *mut usize) -> c_int = unsafe { std::mem::transmute(sym("nvrtcGetPTXSize")?) };
    let get_ptx: unsafe extern "C" fn(Prog, *mut c_char) -> c_int = unsafe { std::mem::transmute(sym("nvrtcGetPTX")?) };
    let destroy: unsafe extern "C" fn(*mut Prog) -> c_int = unsafe { std::mem::transmute(sym("nvrtcDestroyProgram")?) };
    let check = |call: &str, r: c_int| if r == 0 { Ok(()) } else { Err(format!("{call} failed: nvrtcResult {r}")) };

    let (mut maj, mut min) = (0, 0);
    // SAFETY: two live c_int out-parameters.
    check("nvrtcVersion", unsafe { version(&mut maj, &mut min) })?;
    let c_src = CString::new(src).map_err(|e| e.to_string())?;
    let c_name = CString::new(name).map_err(|e| e.to_string())?;
    let c_opts: Vec<CString> = options.iter().map(|o| CString::new(o.as_str())).collect::<Result<_, _>>().map_err(|e| e.to_string())?;
    let p_opts: Vec<*const c_char> = c_opts.iter().map(|o| o.as_ptr()).collect();
    let mut prog: Prog = std::ptr::null_mut();
    // SAFETY: out-parameter is live; source and name are NUL-terminated; no headers.
    check("nvrtcCreateProgram", unsafe { create(&mut prog, c_src.as_ptr(), c_name.as_ptr(), 0, std::ptr::null(), std::ptr::null()) })?;
    let result = (|| {
        // SAFETY: `prog` is live; `p_opts` holds `p_opts.len()` NUL-terminated strings kept alive by `c_opts`.
        let rc = unsafe { compile(prog, p_opts.len() as c_int, p_opts.as_ptr()) };
        let mut n = 0usize;
        // SAFETY: `prog` is live; `n` is a live out-parameter.
        check("nvrtcGetProgramLogSize", unsafe { log_size(prog, &mut n) })?;
        let mut buf = vec![0u8; n.max(1)];
        // SAFETY: `buf` has the size NVRTC asked for (including the NUL).
        check("nvrtcGetProgramLog", unsafe { get_log(prog, buf.as_mut_ptr().cast()) })?;
        let log = String::from_utf8_lossy(&buf[..buf.iter().position(|&c| c == 0).unwrap_or(buf.len())]).into_owned();
        if rc != 0 {
            return Err(format!("nvrtcCompileProgram failed: nvrtcResult {rc}\n{log}"));
        }
        // SAFETY: as above, for the PTX.
        check("nvrtcGetPTXSize", unsafe { ptx_size(prog, &mut n) })?;
        let mut buf = vec![0u8; n.max(1)];
        // SAFETY: `buf` has the size NVRTC asked for.
        check("nvrtcGetPTX", unsafe { get_ptx(prog, buf.as_mut_ptr().cast()) })?;
        let ptx = String::from_utf8_lossy(&buf[..buf.iter().position(|&c| c == 0).unwrap_or(buf.len())]).into_owned();
        Ok(NvrtcOutput { ptx, log, version: (maj, min) })
    })();
    // SAFETY: `prog` was created above and is destroyed exactly once.
    let _ = unsafe { destroy(&mut prog) };
    result
}

/// cuBLAS, loaded at run time from an explicit directory, for **measurement baselines only** (it
/// is never part of a certified run). `libcublasLt.so.<major>` is loaded first (globally), then
/// `libcublas.so.<major>`; the handle uses the primary context that [`Gpu`] made current.
///
/// Safety argument: as for the driver API above. Every entry point is resolved by `dlsym` with its
/// exact `cublas_v2.h` prototype (returns `cublasStatus_t = int`), every status is checked, the
/// matrices are [`DeviceBuffer`]s of the [`Gpu`] whose sizes are checked against the dimensions
/// before the call, and the handle is destroyed on drop. The library handles are never closed.
pub struct Cublas<'g> {
    _gpu: &'g Gpu,
    handle: *mut c_void,
    sgemm: unsafe extern "C" fn(*mut c_void, c_int, c_int, c_int, c_int, c_int, *const f32, u64, c_int, u64, c_int,
        *const f32, u64, c_int) -> c_int,
    destroy: unsafe extern "C" fn(*mut c_void) -> c_int,
    /// `cublasGetVersion`.
    pub version: i32,
}

impl<'g> Cublas<'g> {
    /// Load cuBLAS from `lib_dir` and create a handle on `gpu`'s context.
    pub fn open(gpu: &'g Gpu, lib_dir: &std::path::Path, major: u32) -> Result<Cublas<'g>, String> {
        const RTLD_GLOBAL: c_int = 0x100;
        let open = |file: &std::path::Path, flags: c_int| -> Result<*mut c_void, String> {
            let c = CString::new(file.to_string_lossy().as_bytes()).map_err(|e| e.to_string())?;
            // SAFETY: `c` is a NUL-terminated path; dlopen has no other preconditions.
            let h = unsafe { dlopen(c.as_ptr(), flags) };
            if h.is_null() { Err(format!("dlopen {}: {}", file.display(), dl_error())) } else { Ok(h) }
        };
        open(&lib_dir.join(format!("libcublasLt.so.{major}")), RTLD_NOW | RTLD_GLOBAL)?;
        let h = open(&lib_dir.join(format!("libcublas.so.{major}")), RTLD_NOW)?;
        let sym = |s: &str| -> Result<*mut c_void, String> {
            let c = CString::new(s).map_err(|e| e.to_string())?;
            // SAFETY: `h` is a live dlopen handle; `c` is NUL-terminated.
            let p = unsafe { dlsym(h, c.as_ptr()) };
            if p.is_null() { Err(format!("libcublas has no symbol {s}: {}", dl_error())) } else { Ok(p) }
        };
        // SAFETY (all transmutes below): each pointer is the non-null address of the named cuBLAS
        // function, whose cublas_v2.h prototype is exactly the given signature (C ABI, returns int;
        // device pointers are passed as their 64-bit addresses).
        let create: unsafe extern "C" fn(*mut *mut c_void) -> c_int = unsafe { std::mem::transmute(sym("cublasCreate_v2")?) };
        let destroy: unsafe extern "C" fn(*mut c_void) -> c_int = unsafe { std::mem::transmute(sym("cublasDestroy_v2")?) };
        let get_version: unsafe extern "C" fn(*mut c_void, *mut c_int) -> c_int =
            unsafe { std::mem::transmute(sym("cublasGetVersion_v2")?) };
        let sgemm = unsafe { std::mem::transmute::<*mut c_void, unsafe extern "C" fn(*mut c_void, c_int, c_int, c_int, c_int,
            c_int, *const f32, u64, c_int, u64, c_int, *const f32, u64, c_int) -> c_int>(sym("cublasSgemm_v2")?) };
        let mut handle: *mut c_void = std::ptr::null_mut();
        // SAFETY: live out-parameter; the primary context is current (made so by `Gpu::open`).
        let r = unsafe { create(&mut handle) };
        if r != 0 { return Err(format!("cublasCreate_v2 failed: cublasStatus {r}")); }
        let mut version: c_int = 0;
        // SAFETY: `handle` is live; live out-parameter.
        let r = unsafe { get_version(handle, &mut version) };
        if r != 0 {
            // SAFETY: `handle` was created above and is destroyed exactly once.
            let _ = unsafe { destroy(handle) };
            return Err(format!("cublasGetVersion_v2 failed: cublasStatus {r}"));
        }
        Ok(Cublas { _gpu: gpu, handle, sgemm, destroy, version })
    }

    /// Row-major `C (m×n) = A (m×k) · B (k×n)` in fp32, queued on the legacy default stream: the
    /// column-major `Cᵀ = Bᵀ Aᵀ` (`cublasSgemm`, no transposes, `lda = k`, `ldb = ldc = n`).
    pub fn sgemm_rowmajor(&self, m: usize, k: usize, n: usize, a: &DeviceBuffer<'_>, b: &DeviceBuffer<'_>,
        c: &mut DeviceBuffer<'_>) -> Result<(), String> {
        let fits = |x: usize| c_int::try_from(x).map_err(|_| format!("dimension {x} does not fit an int"));
        let (mi, ki, ni) = (fits(m)?, fits(k)?, fits(n)?);
        let need = |rows: usize, cols: usize| rows.checked_mul(cols).and_then(|e| e.checked_mul(4));
        if need(m, k) != Some(a.len()) || need(k, n) != Some(b.len()) || need(m, n) != Some(c.len()) {
            return Err(format!("buffer sizes do not match {m}x{k}x{n}"));
        }
        let (alpha, beta) = (1.0f32, 0.0f32);
        // SAFETY: `self.handle` is live; alpha/beta point to live host floats (host pointer mode);
        // the three device buffers are live allocations of exactly the sizes cuBLAS will access
        // (checked above); dimensions and leading dimensions are positive ints.
        let r = unsafe {
            (self.sgemm)(self.handle, 0, 0, ni, mi, ki, &alpha, b.address(), ni, a.address(), ki, &beta, c.address(), ni)
        };
        if r != 0 { Err(format!("cublasSgemm_v2 failed: cublasStatus {r}")) } else { Ok(()) }
    }
}

impl Drop for Cublas<'_> {
    fn drop(&mut self) {
        // SAFETY: `self.handle` was created by `open` and is destroyed exactly once, here.
        let r = unsafe { (self.destroy)(self.handle) };
        if r != 0 { eprintln!("warning: cublasDestroy_v2 failed: cublasStatus {r}"); }
    }
}

#[cfg(test)]
mod tests {
    use super::check_elf;

    fn minimal_elf() -> Vec<u8> {
        let mut e = vec![0u8; 64 + 64 * 2 + 16];
        e[..4].copy_from_slice(b"\x7fELF");
        e[4] = 2; // 64-bit
        e[5] = 1; // little-endian
        e[0x28..0x30].copy_from_slice(&64u64.to_le_bytes()); // shoff
        e[0x3a..0x3c].copy_from_slice(&64u16.to_le_bytes()); // shentsize
        e[0x3c..0x3e].copy_from_slice(&2u16.to_le_bytes()); // shnum
        // section 1: PROGBITS at offset 192, size 16
        let h = 64 + 64;
        e[h + 4..h + 8].copy_from_slice(&1u32.to_le_bytes());
        e[h + 0x18..h + 0x20].copy_from_slice(&192u64.to_le_bytes());
        e[h + 0x20..h + 0x28].copy_from_slice(&16u64.to_le_bytes());
        e
    }

    #[test]
    fn elf_ok() {
        check_elf(&minimal_elf()).unwrap();
    }

    #[test]
    fn elf_rejects() {
        assert!(check_elf(b"//\n.version 8.0\n").is_err());
        let e = minimal_elf();
        assert!(check_elf(&e[..e.len() - 1]).is_err()); // section 1 runs past the end
        let mut bad = e.clone();
        bad[0x3c..0x3e].copy_from_slice(&3u16.to_le_bytes()); // section table past the end
        assert!(check_elf(&bad).is_err());
        let mut bad = e.clone();
        bad[4] = 1; // 32-bit
        assert!(check_elf(&bad).is_err());
        let mut nobits = e.clone();
        let h = 64 + 64;
        nobits[h + 4..h + 8].copy_from_slice(&8u32.to_le_bytes());
        nobits[h + 0x20..h + 0x28].copy_from_slice(&u64::MAX.to_le_bytes()); // .bss-like: no file data
        check_elf(&nobits).unwrap();
    }
}
