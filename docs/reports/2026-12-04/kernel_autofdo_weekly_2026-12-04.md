# Linux Kernel AutoFDO on 32-bit ARM: Weekly Report

*Week of 2026-11-30. Status as of 2026-12-03.*

## 1. Summary

- **The corrected hybrid profile (HYB-v2) makes the kernel faster, but less so than exact counts alone.** On the board, pipe is **3.19% faster** and tmpfs **2.17% faster** than the baseline kernel. The GCOV-only profile remains the best result (pipe −7.03%, fork/exec −3.17%).
- **Why sampling cannot close the gap on 32-bit ARM:** most hot kernel code receives almost no samples. 47 of the 64 branches whose direction exact counts can determine receive no samples on either side. 98.8% of branch-type samples land in two interrupt-restore helpers. Samples are largely missing rather than wrong.
- **Adding sampled weights to the exact counts costs about half of the gain.** The sampled part moves three functions on the pipe path into the hot region, and pipe I-cache misses rise (+14.0%, against −23.6% with exact counts only).
- **Full-kernel GCOV is not worthwhile.** It would add at most 8.6 points of coverage, and the instrumented image (about 23 MB) exceeds the 15.9 MB image budget.
- **Conclusion: the product route is exact lab counts on selected directories, with no sampling.** The next tests check that this profile is robust: a profile trained without the benchmark it is evaluated on, then a kernel patch update.
- Kernel memory is unchanged with every profile: all stay in the same 2 MiB step.

## 2. Platform and Method (unchanged)

- **Board:** Raspberry Pi 4 (Cortex-A72), 32-bit ARM kernel 6.12.80, Clang/LLD 22.1.8. The kernel is switched with the firmware's one-time boot (`tryboot`).
- **Baseline and protocol:** the same baseline kernel (K-BASE) for every candidate, 10 formal pairs plus 3 mechanism-counter pairs, paired AB/BA blocks, bootstrap 95% CI.
- **Verdict:** "faster" requires the whole CI below −1%.
- **Benchmarks:** pipe (pre-registered primary), memory faults, tmpfs, system calls, fork/exec (held out from training), video decode.

## 3. Results This Week

### 3.1 Corrected hybrid profile (HYB-v2)

Last week's hybrid (HYB-v1) scaled exact counts down to sample scale and rounded them, which erased the branch information in 64% of the instrumented functions. HYB-v2 scales the samples **up** instead:
- the GCOV part is kept exactly, line by line;
- the sampled part is multiplied by an integer factor of 99,004.

| Profile | Outer functions | Hot threshold | GCOV top-200 entries classified non-hot |
|---|---:|---:|---:|
| K-AFDO-GCOV (exact counts only) | 2,151 | 267,764 | 0 |
| HYB-v1 (counts scaled down) | 2,997 | **2** | 0 |
| **HYB-v2 (samples scaled up)** | 2,997 | 220,564 | **0** |

### 3.2 Board measurement of HYB-v2 (N = 10 pairs)

| Benchmark | Change vs K-BASE | 95% CI | Verdict |
|---|---:|---|---|
| **pipe (primary)** | **−3.19%** | −3.45% … −2.94% | **faster** |
| memory faults | −1.23% | −1.82% … −0.60% | inconclusive |
| tmpfs | **−2.17%** | −2.88% … −1.56% | **faster** |
| system calls | −1.04% | −1.16% … −0.91% | inconclusive |
| fork/exec (held out) | +0.13% | −0.32% … +0.60% | equivalent |
| video decode | +0.12% | −0.18% … +0.47% | equivalent |

### 3.3 All profiles on the same baseline

| Benchmark | K-AFDO (sampling) | **K-AFDO-GCOV** | K-AFDO-R1 | K-AFDO-HYB | HYB-v2 | Layout only |
|---|---:|---:|---:|---:|---:|---:|
| **pipe** | −0.08% | **−7.03%** | −1.11% | +0.18% | −3.19% | +1.45% |
| memory faults | −1.98% | −1.29% | −0.74% | +0.05% | −1.23% | +0.27% |
| tmpfs | −1.43% | −1.69% | −0.57% | −0.95% | −2.17% | +0.50% |
| system calls | −1.56% | −1.62% | −1.91% | +0.86% | −1.04% | −0.74% |
| fork/exec | +0.11% | **−3.17%** | +1.35% | +1.15% | +0.13% | +0.50% |
| video decode | −0.27% | −0.04% | +0.23% | +0.07% | +0.12% | +0.09% |

Mechanism counters on pipe (kernel mode, paired change):

| Profile | Cycles | Instructions | L1 I-cache refills | L1 I-TLB refills | Branch mispredictions |
|---|---:|---:|---:|---:|---:|
| K-AFDO | −0.1% | −1.3% | +15.6% | −34.8% | −2.5% |
| **K-AFDO-GCOV** | **−5.3%** | **−5.8%** | **−23.6%** | −28.3% | −27.7% |
| K-AFDO-R1 | +0.8% | −0.9% | +15.0% | −25.2% | −11.4% |
| K-AFDO-HYB | +0.3% | −5.3% | +6.5% | −27.2% | −19.0% |
| HYB-v2 | −2.0% | −4.9% | +14.0% | −38.5% | −32.0% |

Every profile that carries sampled weights in the pipe hot path increases I-cache refills. Only exact counts reduce them.

**Size:**
- HYB-v2 `.text`: +110,200 B. zImage: +66,184 B. Both still in 2 MiB step 20.
- MemTotal differs by 4 KiB.

### 3.4 Why sampling falls short on 32-bit ARM

Offline comparison of sampled profiles with exact counts, for the 50 hottest pipe functions:

| Finding | Value |
|---|---|
| Rank agreement of function hotness (Spearman ρ, sampling vs counts) | 0.234 (shadow-corrected: 0.213) |
| Rank agreement of lines inside a function (median ρ) | 0.553 |
| Branches with a clear direction in exact counts | 64 |
| …with **no samples on either side** | **47 (73%)** |
| …same direction where both sides are sampled | 13 of 17 |
| Branch-type samples in two interrupt-restore helpers | 98.8% |
| Load/store sample weight relative to other ALU instructions | about 4.1× |

On 32-bit ARM the performance-monitor interrupt cannot be a non-maskable interrupt. Code that runs with interrupts disabled is therefore close to invisible to sampling, and much of the hot pipe path runs with interrupts disabled (spinlock regions). Shadow correction can move samples back to the right function, but it cannot recover which lines and branches ran inside those regions.

### 3.5 Where the hybrid loses its gain

- The 50 hottest exact-count functions keep their hot classification and their place in both profiles.
- The sampled part moves three functions on the pipe path (`arm_copy_from_user`, `rcu_all_qs`, `set_ptes`) from ordinary `.text` into the hot region.
- The pipe path becomes slightly more compact (51 → 47 pages, 22 → 19 windows of 64 KiB). Yet I-cache refills rise from −23.6% to +14.0%, so this is not a simple page-count effect. Code generation, layout and instruction fetch all change, and the current data cannot separate their contributions.

### 3.6 Coverage options for exact counts

| Option | Extra coverage of pipe C-line weight | Instrumented image | Decision |
|---|---|---|---|
| Full-kernel GCOV (`CONFIG_GCOV_PROFILE_ALL`, supported on 6.12 ARM32) | At most +8.6 points | About 23.1–23.7 MB (budget 15.9 MB) | Not pursued |
| Two extra objects (`kernel/rcu/tree.o`, `arch/arm/mm/mmu.o`) | 91.21% → 91.57% (+0.36 points) | About 11.6–13.7 MB | Deferred: gain too small |

### 3.7 Robustness test prepared: training without the evaluated benchmark

- A leave-one-out profile was built from the archived exact counts, with all pipe training runs removed. Replaying all 15 segments reproduces the original profile byte for byte.
- Without pipe, outer functions go from 2,151 to 2,063, and the hot threshold from 267,764 to 174,772.
- Of the original top-50 pipe functions, 43 remain hot and 7 become warm; none is lost.
- **Kernel built and verified.** All compile commands match the full-profile build except the profile itself, and there are no stale-profile warnings. The functions with an applied profile go from 2,142 to 2,054; the 88 removed are exactly the functions left out by the profile, and none is added. The image is 14,960,552 bytes, 919,640 bytes below the image budget. Two independent builds are byte-identical.
- **Board measurement in progress:** baseline, full profile and leave-one-out profile, 10 blocks, pipe as the primary benchmark. A clear pipe gain with the leave-one-out profile would show that the lab-count route does not depend on training with the exact benchmark.

## 4. Status

| Item | Status |
|---|---|
| Sampling profile, shadow correction, hybrids | Done: exact counts only is the best profile |
| Diagnosis of the sampling gap | Done: missing samples in interrupts-disabled code |
| Full-kernel instrumentation | Not pursued (image size) |
| Leave-one-out robustness test | Kernel built and verified; board measurement in progress |
| Kernel patch-update robustness | Planned after the leave-one-out test |

## 5. Next Steps

1. Complete the leave-one-out board measurement against the same baseline (pipe primary, other benchmarks as before) and report the result.
2. Apply the current exact-count profile to a newer kernel patch level and measure how much of the gain remains, to set the profile refresh rule for products.
3. Write up the lab-count product route: which directories to instrument, the training workloads, how to convert counts to a profile, and when to refresh it.
