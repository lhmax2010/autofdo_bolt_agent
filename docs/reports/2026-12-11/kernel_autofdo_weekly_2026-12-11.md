# Linux Kernel AutoFDO on 32-bit ARM: Weekly Report

*Week of 2026-12-07 to 2026-12-11. Status as of 2026-12-10.*

## 1. Summary

This week answered the two robustness questions for the exact-count (selective GCOV) profile: does it work for workloads it was not trained on, and does it survive a kernel patch update?

- **The profile does not transfer to workloads that were not in training.** A profile trained without pipe makes pipe only **0.95%** faster, against **7.11%** with pipe in training. That is 13% of the gain. Benchmarks that were in training for both profiles (tmpfs, system calls) show the same gain with either profile.
- **After a kernel patch update, the old profile is still safe and still helps, but about half of the gain is lost.** On 6.12.87 (seven stable releases after 6.12.80), the old profile still applies to the same 2,142 functions with no stale-profile warnings, and pipe is **3.85%** faster than the new baseline. A second, independent measurement gave **3.86%**.
- **Retraining on the new patch level recovers part of the loss.** A profile retrained on 6.12.87 makes pipe **5.44%** faster, **1.64%** faster than the old profile. This is 77% of the original gain. The remaining 1.7 points cannot be separated further: the new kernels have their drivers built in rather than loaded as modules, and they were measured on a different day.
- **Rules for products:** the training set must cover the target workloads; the profile should be retrained when the kernel is updated; an old profile can be kept in the meantime without risk.
- **No regressions** were measured in any of the three tests: secondary benchmarks are faster or equivalent.

## 2. Platform and Method

- **Board:** Raspberry Pi 4 (Cortex-A72), 32-bit ARM, Clang/LLD 22.1.8. Kernels are switched with the firmware's one-time boot (`tryboot`).
- **Protocol:** 10 paired blocks per test, each block runs every kernel once in a pre-registered order; bootstrap and t 95% CI.
- **Verdict:** "faster" requires the whole CI below −1%; "equivalent" requires the whole CI within ±1%; otherwise inconclusive.
- **Benchmarks:** pipe (pre-registered primary), tmpfs, system calls, memory faults, video decode (ToS).
- **Patch-level kernels (6.12.87):** the board's module partition is read-only, so the drivers needed for boot and measurement are built in. All 6.12.87 kernels use the same configuration. Two known differences from the platform kernel, the same in every 6.12.87 kernel: Wi-Fi is unavailable (as on the platform kernel), and the Bluetooth controller patch is not loaded because the built-in driver requests it before the root file system is mounted.
- **Host activity during timing:** host builds no longer invalidate a block; they are recorded, and the analysis is repeated per stratum. This change was based on a check of 11 earlier attempts that had been invalidated for host build overlap: the median pipe difference from accepted blocks was +0.05% to +0.25%, far below the effects measured.

## 3. Results This Week

### 3.1 Leave-one-out: training without the evaluated benchmark (6.12.80)

Kernels: baseline (K-BASE), full exact-count profile (FULL), and the same profile with all pipe training runs removed (LOO).

| Benchmark | FULL vs BASE | LOO vs BASE | LOO vs FULL |
|---|---:|---:|---:|
| **pipe** | **−7.11%** [−7.26, −6.95] faster | **−0.95%** [−1.09, −0.80] inconclusive | **+6.63%** [+6.32, +6.94] slower |
| tmpfs | −2.10% faster | −2.37% faster | −0.28% equivalent |
| system calls | −1.59% faster | −1.75% faster | −0.16% equivalent |
| memory faults | −1.21% inconclusive | −0.90% inconclusive | +0.32% equivalent |
| video decode | +0.03% equivalent | −0.09% equivalent | −0.11% equivalent |

- LOO keeps 13.35% of the pipe gain. Removing pipe from training removes nearly all of its benefit.
- In the LOO profile, 43 of the original top-50 pipe functions are still hot. Even so, most of the gain is lost. The likely reason is that the block layout and branch weights inside these functions come from pipe's own counts, which function-level hotness does not replace.

### 3.2 Patch update with the old profile (6.12.80 → 6.12.87)

**Build check:**
- The stable series from 6.12.80 to 6.12.120 changes 9,439 files and conflicts with board-specific code from 6.12.88 on. The first seven stable releases (to 6.12.87) apply without conflicts and were used.
- With the old profile, the set of functions with applied samples is identical: 2,142 in both cases, with zero stale-profile warnings.
- Image 15,215,056 bytes, within the 15,880,192-byte budget. Two independent builds are byte-identical.
- One build fix was needed for Clang: two driver objects pass a GCC-only warning option (`-Wno-error=missing-attributes`), which fails under `-Werror=unknown-warning-option`. The option is now passed only when compiling with GCC.

**Measurement (old profile vs new baseline on 6.12.87):**

| Benchmark | Change | 95% CI | Verdict |
|---|---:|---|---|
| **pipe** | **−3.85%** | [−4.21, −3.53] | faster |
| tmpfs | −1.31% | [−1.81, −0.83] | inconclusive |
| system calls | −1.44% | [−1.75, −1.15] | faster |
| memory faults | −1.26% | [−2.05, −0.44] | inconclusive |
| video decode | −0.33% | [−0.61, −0.04] | equivalent |

The old profile keeps about 54% of the original pipe gain (reference only; the two measurements differ in configuration and time).

### 3.3 Retraining on the new patch level (6.12.87)

A selective-GCOV kernel was built on 6.12.87 with the same instrumented objects as before (327/327), the same training workloads were run on the board (15 runs), and a new profile (NEW) was generated with the same converter. Three kernels were measured together: baseline (BASE), old profile (OLD), new profile (NEW).

| Comparison (pipe) | Change | 95% CI | Verdict |
|---|---:|---|---|
| NEW vs BASE | **−5.44%** | [−5.65, −5.20] | faster |
| NEW vs OLD | **−1.64%** | [−1.83, −1.47] | faster |
| OLD vs BASE (repeat of 3.2) | −3.86% | [−4.00, −3.71] | faster |

- Secondary benchmarks: NEW and OLD are equivalent on tmpfs, system calls, memory faults and video decode.
- NEW keeps 76.5% of the original gain on 6.12.80. Retraining recovers part of the loss, and the rest cannot be attributed to profile age alone.
- The OLD result reproduces section 3.2 within 0.01 points, measured on a different day.

### 3.4 Overview

| Kernel and profile | pipe vs its own baseline | Share of the original gain |
|---|---:|---:|
| 6.12.80, trained with pipe | −7.11% | 100% |
| 6.12.80, trained without pipe | −0.95% | 13% |
| 6.12.87, old profile | −3.85% / −3.86% | about 54% |
| 6.12.87, retrained profile | −5.44% | about 77% |

## 4. Product Route (updated draft)

1. **Profile source:** exact counts from a selectively instrumented (GCOV) kernel, run on a lab device. No sampling: on 32-bit ARM, sampling misses code that runs with interrupts disabled.
2. **Training set:** must contain the workloads that matter for the product. The gain does not carry over to workloads outside the training set.
3. **Kernel updates:** retrain for each kernel update. An old profile is safe to keep until then: it still gives about half of the gain, and no regressions were measured.
4. **Build integration:** the kernel builds with Clang and the profile; two GCC-only warning options must be limited to GCC builds; the image stays within the budget.

## 5. Status

| Item | Status |
|---|---|
| Sampling, hybrid profiles, diagnosis | Done: exact counts only |
| Leave-one-out robustness | **Done:** gain does not transfer to untrained workloads |
| Patch-update robustness, old profile | **Done:** about half of the gain kept, no regressions |
| Retraining after patch update | **Done:** recovers to about 77% of the original gain |
| Product route write-up | Updated with all measured results |

## 6. Next Steps

1. **Define the product training set** with the product teams: which kernel workloads matter on TV products, so that the profile covers them.
2. **Separate the remaining 1.7 points:** measure the 6.12.80 kernels with the same built-in driver configuration, to see whether the configuration or the measurement period explains the gap between 77% and 100%.
3. **Finalize the product route document:** instrumentation scope, training workloads, conversion, refresh rule, build integration.
