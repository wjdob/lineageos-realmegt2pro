// Reviewed recovery ABI from Native28. Fail closed if any dependency changes.
struct RecoveryBinding { const char* path; const char* sha256; };
static constexpr RecoveryBinding kRecoveryBindings[] = {
    {"/system/bin/linker64", "1bf597e47ba38c09f40e9a463d980c0c99d2b055a23b885335fd3361f3b39ee5"},
    {"/system/bin/recovery", "384f725a9be56b06f29415d3f78b6cb66a50bb0cf2bc62b3e025735f4d973e5b"},
    {"/system/lib64/ld-android.so", "a9ee26a92b3fec388646916b899ddf1d55b2a196438fc08c04bd82f0c8b068c6"},
    {"/system/lib64/libc++.so", "b3f9261acf0dc87a012eb19a1d632dab5a78a0991aa3c0ff7af351b28eb38953"},
    {"/system/lib64/libc.so", "220674e943e0b3db3f98b69c3f55084e50464e3fc5a81a6d21c351b9efc45f5f"},
    {"/system/lib64/libcrypto.so", "1e3c4471e23647d60e2fcb1ffc2ae95ba326c4899afb0472aee5d531535ed2bb"},
    {"/system/lib64/libdl.so", "c2da8013b21b19994cf5ccf5ece6e5576182b97e81cadb08fea11e36d9275002"},
    {"/system/lib64/libm.so", "8355dec90bd678a7717239af08d6acf413cb7a49c35e42b8c999e8ddc84e3b1b"},
};
