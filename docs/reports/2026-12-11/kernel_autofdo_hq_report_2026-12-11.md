# AutoFDO for the Linux Kernel on 32-bit ARM: Modifications and Results

*Status as of 2026-12-11. Research platform: Raspberry Pi 4 (Cortex-A72), 32-bit ARM kernel 6.12, Clang/LLD 22.1.8.*

## 1. Summary

- **Upstream kernel AutoFDO does not work on 32-bit ARM as is.** Upstream support assumes x86 features: hardware branch records for profiling, machine function splitting and basic-block sections in the compiler. None of these is available for 32-bit ARM.
- **We adapted the whole chain to 32-bit ARM:**
  - LLVM's profile generator can now build profiles from instruction-pointer samples, including kernel samples;
  - Clang AutoFDO support was backported to the 6.12 kernel and adapted to ARM;
  - a lab-count profile route based on selective GCOV was added, with a converter to AutoFDO profiles.
- **Performance:** with the lab-count profile, kernel IPC-bound paths become clearly faster:

  | Benchmark | Change vs the same kernel without profile |
  |---|---:|
  | pipe | **−7.0%** |
  | fork/exec (not used for training) | −3.2% |
  | tmpfs, system calls, memory faults | −1.3% to −1.7% |
  | video decode | no change |

  Hardware counters on pipe: kernel cycles −5.3%, L1 instruction-cache refills −23.6%, branch mispredictions −27.7%.
- **Memory and size:** kernel memory is unchanged (same 2 MiB footprint step, MemTotal +4 KiB). Kernel `.text` +0.47%, compressed image +0.06%.
- **Robustness:**
  - The gain only applies to workloads in the training set.
  - After a kernel patch update, an old profile is still safe and keeps about half of the gain; retraining on the new kernel recovers most of it.
- **Recommended product route:** train with exact counts from a selectively instrumented kernel on a lab device; ship an uninstrumented Clang kernel built with the profile; retrain for each kernel update.

## 2. Why Upstream Kernel AutoFDO Does Not Fit 32-bit ARM

| Upstream assumption | Situation on 32-bit ARM |
|---|---|
| Profiles from hardware branch records (Intel LBR, ARM ETM/BRBE) | These Cortex-A cores have no branch record buffer, and ETM trace is not exposed on the product TV board we checked. In practice only instruction-pointer (IP) samples from the PMU are available. |
| Machine function splitting and basic-block sections | Not supported for 32-bit ARM by LLVM 22. The upstream AutoFDO build flags fail as is. |
| PMU interrupts as NMIs | On 32-bit ARM the PMU overflow is an ordinary interrupt. Code that runs with interrupts disabled is not sampled where it runs: its samples land on the instruction that re-enables interrupts. |
| Kernel AutoFDO Kconfig | Introduced upstream after 6.12 (in 6.13), x86 only. |

## 3. Modifications

### 3.1 LLVM profile generator (llvm-profgen): IP-sample mode

Upstream `llvm-profgen` builds AutoFDO profiles from branch records. We added a mode that builds line-level profiles from IP samples, for user space and for the kernel (10 patches, with tests):

| Patch | Content |
|---|---|
| 1 | Test inputs for IP-sample mode |
| 2 | IP-sample reader and address conversion (file offset to link address) |
| 3 | Build-ID identity checks between samples, binaries and debug files |
| 4 | Line-level profiles from IP samples, using DWARF line tables, inline information and discriminators |
| 5 | On-demand enumeration of instruction boundaries (for ARM/Thumb mixed code) |
| 6 | Quality reports and explicit failure rules (unmapped samples, identity mismatches) |
| 7 | Documentation, final options and reports |
| 8 | Normalization of Thumb DWARF addresses produced by the GNU assembler |
| 9 | Exclusion of samples whose non-leaf frames cannot be resolved |
| 10 | **Kernel IP samples:** kernel image selection, runtime-to-link address conversion with relocation anchors, identity checks, and exclusion of special sections (exception vectors, data mapping symbols, init/exit code) |

Patches 1–9 are used by the user-space AutoFDO workflow. Patch 10 is used for the kernel.

### 3.2 Kernel: AutoFDO build support backported and adapted to 32-bit ARM (9 patches)

| Patch | Origin | Content |
|---|---|---|
| 0001 | upstream (6.13) | kbuild: Clang AutoFDO configuration, compiler flags, training and profile-use entry points |
| 0002 | upstream | Linker script: place hot/unlikely text before general text |
| 0003 | upstream | Linker script: markers for hot and unlikely text ranges |
| 0004 | upstream | `-ffunction-sections` for AutoFDO builds (the ARM exception is in 0006) |
| 0005 | upstream | Machine function splitting framework (restricted to x86 by 0006) |
| 0006 | **new, ARM adaptation** | ARM selects `ARCH_SUPPORTS_AUTOFDO_CLANG`; function sections and machine function splitting stay x86-only, so the ARM build uses only profile-guided code generation and hot/cold text placement |
| 0007 | **new** | Board configuration for training and profile-use builds |
| 0008 | **new** | Packaging: optional profile input, verified by hash; profile-use flags passed to the build |
| 0009 | **new** | Packaging: optional symbol ordering for `vmlinux` |

### 3.3 Profile sources investigated

| Profile | How it is collected | Result on pipe |
|---|---|---:|
| IP sampling (K-AFDO) | `perf` cycle samples on the board, converted by patch 10 | −0.1% (no gain) |
| IP sampling with interrupt-shadow correction (R1) | Samples on interrupt-enable instructions moved to the calling function, using recorded call stacks | −1.1% (inconclusive) |
| **Exact counts (K-AFDO-GCOV)** | Selectively instrumented GCOV kernel run on a lab device; counts converted to an AutoFDO profile | **−7.0%** |
| Hybrid of counts and samples (HYB, HYB-v2) | Counts plus sampled weights | +0.2% / −3.2% |

**Why sampling falls short (diagnosis):**
- 98.8% of branch-type samples on the pipe path land in two interrupt-restore helpers.
- Of the 64 two-way branches whose direction the exact counts decide, sampling gives no information on 47.
- 48% of all kernel samples fall in interrupt-enable windows. Only about two thirds of them can be moved back to a caller.

The samples are mostly missing, not wrong, so no correction can recover them. Exact counts are required on this architecture.

### 3.4 Selective GCOV training kernel and count converter

- **Instrumentation scope:** six directories (`kernel/sched`, `kernel/locking`, `fs`, `mm`, `lib`, `kernel`), covering 91.4% of the sampled kernel C-line weight; 327 instrumented objects. Entry code, `noinstr` code, the decompressor and the vDSO stay excluded.
- **Image size:** the selective training image is 11.4 MB (budget 15.9 MB). Full-kernel GCOV would be about 23 MB and does not fit.
- **Training kernel isolation:** GCOV changes the module layout CRC, so the training kernel uses its own release name and module set (or built-in drivers).
- **Training run:** pipe, memory faults, tmpfs, system calls and video decode, three boots, 15 count exports. Each export covers all 327 objects; completeness is checked per run.
- **Converter:** GCOV counts decoded with `llvm-cov gcov`, aligned to functions by ELF linkage name, DWARF file and start line; function entry counts as head counts; line counts as body weights. Output: a standard AutoFDO text/binary profile with 2,151 functions. The conversion is reproducible byte for byte.
- **Build checks for every profile-use kernel:** zero stale-profile warnings; number of functions with applied samples; placement of the hottest functions (hot/normal/unlikely text); image budget; two independent builds byte-identical.

### 3.5 Measurement method

- Paired blocks: every kernel under test runs once per block, in a pre-registered random order, switched with the firmware one-time boot; 10 blocks per experiment.
- Verdicts: "faster" only if the whole 95% interval is below −1%; "equivalent" if the whole interval is within ±1%.
- Platform state verified before and after each run (kernel identity, boot files, modules, user mode, CPU governor).

## 4. Results

### 4.1 Performance (change vs the same kernel without profile)

| Benchmark | IP sampling | Sampling + correction | **Exact counts** | Hybrid v2 |
|---|---:|---:|---:|---:|
| pipe (primary) | −0.08% | −1.11% | **−7.03%** | −3.19% |
| fork/exec (not trained) | +0.11% | +1.35% | **−3.17%** | — |
| tmpfs | −1.43% | −0.57% | −1.69% | −2.17% |
| system calls | −1.56% | −1.91% | −1.62% | — |
| memory faults | −1.98% | −0.74% | −1.29% | — |
| video decode | −0.27% | +0.23% | −0.04% | — |

### 4.2 Hardware counters, pipe (kernel mode)

| Counter | IP sampling | **Exact counts** |
|---|---:|---:|
| Cycles | −0.1% | **−5.3%** |
| Instructions | −1.3% | **−5.8%** |
| L1 instruction-cache refills | +15.6% | **−23.6%** |
| L1 instruction-TLB refills | −34.8% | **−28.3%** |
| Branch mispredictions | −2.5% | **−27.7%** |

With exact counts, the hot kernel path executes fewer instructions, fetches code more efficiently and predicts branches better.

### 4.3 Memory and size

| Item | Without profile | Exact-count profile | Change |
|---|---:|---:|---:|
| Kernel `.text` | 20,049,052 B | 20,143,444 B | +94,392 B (+0.47%) |
| Compressed image (zImage) | 14,965,104 B | 14,973,432 B | +8,328 B (+0.06%) |
| Kernel footprint (2 MiB steps) | 20 | 20 | unchanged |
| MemTotal | 3,976,472 KiB | — | +4 KiB (measured with the sampled profile) |

No runtime memory cost: the kernel stays in the same 2 MiB step, and the measured memory counters differ only within run-to-run noise.

### 4.4 Robustness

| Test | pipe | Share of the original gain |
|---|---:|---:|
| Trained with pipe (6.12.80) | −7.11% | 100% |
| Trained without pipe (leave-one-out) | −0.95% | 13% |
| Kernel patch update to 6.12.87, old profile (two runs) | −3.85% / −3.86% | about 54% |
| Kernel patch update, profile retrained on 6.12.87 | −5.44% | about 77% |

- The old profile still applies to the same 2,142 functions after the patch update, with no stale-profile warnings and no regressions on any benchmark.
- Retraining is 1.64% faster than the old profile on the new kernel.

## 5. Recommended Product Route

1. **Lab training:** build a selectively instrumented (GCOV) kernel from the product source; run the product's target workloads on a lab device; export and convert the counts to an AutoFDO profile.
2. **Product build:** build the uninstrumented Clang kernel with `-fprofile-sample-use` and `-fdebug-info-for-profiling`, using the adapted kernel AutoFDO support; apply the build checks in section 3.4.
3. **Training set:** must contain every workload that should gain; the profile does not generalize to others.
4. **Refresh:** retrain for each kernel update; an old profile is safe in the meantime.
5. **Prerequisite:** the kernel must be built with Clang.

## 6. Next Step: Verification on the Product TV Kernel

All results above come from a research board. We plan to verify them on a product TV board (Novatek NT72671D, 32-bit kernel 6.12.60), which already runs Clang-built kernels:

1. **Feasibility check (read-only):** kernel configuration (debugfs, GCOV), partition limits, deployment and recovery.
2. **Training build:** a test-only kernel package with selective GCOV, run on the board with product workloads (boot, application launch, 4K playback, pipe and file I/O).
3. **Profile-use build and measurement:** a baseline and a profile-use kernel built in the same batch with identical configuration, measured with the existing board benchmark flow.

The result will show the gain on the product kernel and the product workloads, which is the basis for a product decision.

## 7. Further Enhancements Under Consideration

### 7.1 Kernel

| Priority | Enhancement | Expected benefit | Effort |
|---|---|---|---|
| High | **Product TV kernel verification** (section 6) | Measured gain on the product kernel and workloads; basis for the product decision | Medium: each iteration needs a test package build and a full-image flash |
| High | **Profiles for kernel modules** | Today the profile is applied to `vmlinux` only. Product kernels spend much of their time in driver modules (display, decoder, tuner, network); GCOV supports module instrumentation, and modules can be built with the same profile flags | Low to medium |
| High | **Split instrumentation across training kernels** | Full-kernel GCOV does not fit the image budget (about 23 MB vs 15.9 MB). Instrumenting two or three directory groups in separate training kernels and merging the counts can reach close to full coverage within the budget | Low |
| High | **Better count conversion** | The converter has no inline context and no FS discriminators, and takes the maximum count when a line has several blocks. Adding these makes the profile more precise and may extend the gain to more workloads | Medium |
| Medium | **Instrumented PGO for the kernel** | Training already runs in the lab, so Clang instrumentation PGO can provide exact block-level counts instead of line counts. In user space on the same board, PGO is 3.8% faster than AutoFDO. Kernel support for Clang PGO was removed upstream and would have to be maintained locally | High |
| Medium | **Kernel function ordering** | Ordering hot kernel functions together (symbol ordering is already supported by the packaging) to reduce instruction-cache and TLB misses | Low |
| Medium | **Profile-guided size optimization** | Optimizing cold code for size can reduce kernel code size, which matters for products with 1 GB of memory. The saving needs to be measured first | Low |
| Next milestone | **64-bit (AArch64) kernels** | AArch64 offers pseudo-NMI and, on newer cores, branch records (BRBE) or SPE. Sampling-based AutoFDO and Propeller layout may become viable there, which avoids instrumented training | Medium |
| Productization | **Pipeline automation** | Instrumented build, lab training, conversion, profile build and checks integrated into the product build system, with automatic detection of stale profiles after kernel updates | Medium |

### 7.2 User Space

| Enhancement | Expected benefit |
|---|---|
| **Close the gap between AutoFDO and PGO** | On RPi4, PGO is 3.8% faster than AutoFDO, mainly through fewer instruction-cache misses. Options: better IP-sample profiles (more samples, call-stack context, skid correction), or PGO for packages that can be trained in the lab |
| **Profile robustness for user-space packages** | Measure how much of the gain remains after a source update, to set the refresh rule as was done for the kernel |
| **Upstream submission** | llvm-profgen IP-sample mode (10 patches), the call-graph intrinsic fix and the LLD balanced-partitioning fix. Upstream acceptance removes the need for long-term local maintenance |

### 7.3 Suggested Order

1. Product TV kernel verification.
2. Profiles for kernel modules.
3. Split instrumentation and better count conversion.
4. Instrumented PGO for the kernel, after the product verification succeeds.

The first three build on the existing tools and need little new development. Instrumented PGO has the largest potential gain, and also the largest effort.
