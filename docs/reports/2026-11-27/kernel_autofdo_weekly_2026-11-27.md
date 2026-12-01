# Linux Kernel AutoFDO on 32-bit ARM: Weekly Report

Week of 2026-11-23 to 2026-11-27 (status as of 2026-11-28)

## 1. Summary

- **First measured kernel AutoFDO results on 32-bit ARM (RPi4, Cortex-A72, linux-rpi 6.12, Clang 22.1.8).** The full chain works on the board: collect profile, convert with `llvm-profgen`, build the optimized kernel, deploy, run a paired measurement.
- **A profile from plain PMU sampling gives modest gains.** Memory faults −1.98% and system calls −1.56%; the primary benchmark (pipe) shows no change. The cause is the **IRQ shadow** of 32-bit ARM sampling.
- **A profile from exact execution counts (GCOV, lab-only) makes the same kernel much faster:** **pipe −7.03%**, the held-out fork/exec benchmark −3.17%, system calls −1.62%, kernel instructions −5.8%. This proves a large gain is available once the profile is accurate.
- **All four profile types are now measured on the same baseline.** The sampling correction (R1) gives pipe −1.11%, inconclusive against the 1% margin. The hybrid profile (HYB) is equivalent to the baseline. Analysis found the hybrid's count-to-sample scaling rounded away most of the GCOV branch information, so a corrected hybrid is the next candidate.
- **Conclusion:** the gain depends on **execution-frequency accuracy**, and exact counts deliver it. A lab-count profile is now the leading product route. Closing the gap from sampling is the main `llvm-profgen` research target.
- **Kernel memory is unchanged:** all optimized kernels stay in the same 2 MiB memory step as the baseline.
- **Many more profile-guided methods apply to the 32-bit ARM kernel.** Section 8 maps them: 8 ways to obtain the profile (2 verified, 2 measured) and 6 ways to use it for speed and memory (1 verified), plus 3 supporting studies, each tied to evidence from this week's data.

## 2. Platform and Method

| Item | Setting |
|---|---|
| Board | Raspberry Pi 4, Cortex-A72, 32-bit kernel (A32), fixed 1.5 GHz during timing |
| Kernel | linux-rpi 6.12 with 5 backported upstream AutoFDO patches + 4 ARM32 and packaging patches (Gerrit sandbox `sandbox/lhmax2025/afdo_kernel_arm32`) |
| Profile tool | `llvm-profgen` with kernel IP-sample mode (Gerrit sandbox `sandbox/lhmax2025/afdo_profgen`) |
| Baseline | K-BASE: same source and configuration with AutoFDO build support, no profile |
| Switching | Firmware one-time boot (tryboot); the original kernel is never modified, and a power cycle always returns to it |
| Training | 3 independent boots × 5 workloads (pipe, memory faults, tmpfs, system calls, video decode); ~1.0 M kernel samples |
| Measurement | Paired AB/BA blocks across reboots, 6 benchmarks per boot, 3 timed runs each; 20,000-resample block bootstrap; equivalence margin ε = 1% |
| Gates per boot | Kernel identity, command line, normalized device tree, module set, quiet system (< 2.91% busy for 30 s), start temperature ≤ 60 °C, no host build activity |

Benchmarks: **pipe** (scheduler/IPC, pre-registered primary), memory faults (secondary), tmpfs, system calls, fork/exec (held out, not used in training), video decode (control, mostly user space).

## 3. Measurement Validity

### 3.1 A/A pilot (baseline against itself, 8 blocks)

| Benchmark | Change | 95% CI |
|---|---:|---|
| pipe | +0.18% | −0.05% … +0.38% |
| memory faults | −0.16% | −0.54% … +0.24% |
| system calls | +0.02% | −0.14% … +0.21% |
| video decode | +0.10% | −0.17% … +0.39% |
| fork/exec | +0.46% | **+0.16% … +0.81%** (small boot-order bias; reported with this caveat) |

No bias on the primary benchmark. Required number of blocks: **N = 10** (pre-registered).

### 3.2 Layout control (baseline vs the same kernel with randomly reordered code)

32-bit ARM has no kernel address randomization, so code layout is fixed per build. A control kernel with a random function order measures how much layout alone changes performance:

| Benchmark | Layout-only change | 95% CI |
|---|---:|---|
| pipe | **+1.45%** | +1.19% … +1.73% |
| system calls | **−0.74%** | −0.86% … −0.61% |
| memory faults | +0.27% | +0.03% … +0.57% |
| tmpfs | +0.50% | −0.16% … +1.22% |
| fork/exec | +0.50% | +0.09% … +0.87% |
| video decode | +0.09% | −0.11% … +0.28% |

Layout alone can move pipe by about 1.5%, so effects of that size cannot be attributed to the profile alone. All results below are shown next to this reference.

## 4. Sampling Accuracy on 32-bit ARM

| Finding | Data |
|---|---|
| **IRQ shadow:** the PMU interrupt is an ordinary IRQ (no NMI), so samples taken while interrupts are disabled are delayed to the re-enable point | Share of kernel samples on an IRQ re-enable instruction or the next one: pipe 56%, system calls 60%, memory faults 47%, video decode 40%, tmpfs 35%. Training profile overall: 48.4% |
| Share of kernel samples in assembly (cannot be optimized by the compiler) | 23.7% overall (system call loop: 64%) |
| Share AutoFDO can act on directly (C code outside the shadow) | 32.9% overall |
| **Sampling skid** on the TV SoC (Cortex-A53, measured with a single-branch test) | ~106 cycles (p99 113), i.e. 107–212 instructions; branch-target sampling is not feasible |
| Kernel share of CPU time on the TV SoC | 86.5% (idle UI), 91.1% (scheduler/IPC load) |

## 5. Results

All changes are kernel candidate vs K-BASE, in wall time (negative = faster), N = 10 blocks.

### 5.1 K-AFDO: profile from plain IP sampling

| Benchmark | Change | 95% CI | Verdict | Layout-only |
|---|---:|---|---|---:|
| **pipe (primary)** | −0.08% | −0.35% … +0.17% | equivalent | +1.45% |
| memory faults | **−1.98%** | −2.51% … −1.49% | faster | +0.27% |
| tmpfs | −1.43% | −2.08% … −0.72% | inconclusive | +0.50% |
| system calls | −1.56% | −1.87% … −1.28% | faster | −0.74% |
| fork/exec (held out) | +0.11% | −0.23% … +0.47% | equivalent | +0.50% |
| video decode | −0.27% | −0.69% … +0.08% | equivalent | +0.09% |

Mechanism counters (CPU3, kernel mode, paired change):

| Event | pipe | memory faults |
|---|---:|---:|
| cycles | −0.1% | −1.5% |
| instructions | −1.3% | −4.2% |
| L1 I-cache refills | **+15.6%** | −45.5% |
| L1 I-TLB refills | −34.8% | −40.2% |
| branch mispredictions | −2.5% | −40.6% |

The memory-fault gain has a clear mechanism: fewer instructions, I-cache misses and mispredictions. On pipe, where the IRQ shadow is heaviest, the profile misses the real hot paths and I-cache misses rise, so the net effect is zero.

### 5.2 K-AFDO-GCOV: profile from exact execution counts (lab instrumentation)

A lab-only kernel with GCOV instrumentation was trained on the same workloads. Six directories were instrumented, covering 91.4% of the C-code sample weight. The exact counts were converted to a sample profile with our converter.

| Benchmark | **Change** | 95% CI | Verdict | Plain sampling (5.1) | Layout-only |
|---|---:|---|---|---:|---:|
| **pipe (primary)** | **−7.03%** | −7.22% … −6.85% | **faster** | −0.08% | +1.45% |
| memory faults | −1.29% | −1.74% … −0.80% | inconclusive | −1.98% | +0.27% |
| tmpfs | −1.69% | −2.50% … −0.90% | inconclusive | −1.43% | +0.50% |
| system calls | −1.62% | −1.81% … −1.42% | faster | −1.56% | −0.74% |
| **fork/exec (held out)** | **−3.17%** | −3.56% … −2.77% | **faster** | +0.11% | +0.50% |
| video decode | −0.04% | −0.29% … +0.19% | equivalent | −0.27% | +0.09% |

Mechanism counters (CPU3, kernel mode, paired change):

| Event | pipe | memory faults |
|---|---:|---:|
| cycles | **−5.3%** | −1.5% |
| instructions | **−5.8%** | −5.7% |
| L1 I-cache refills | −23.6% | −74.4% |
| L1 I-TLB refills | −28.3% | −34.2% |
| branch mispredictions | −27.7% | +32.4% |

The pipe gain is **almost 5 times the layout-only effect** and comes with fewer instructions, I-cache misses, TLB misses and mispredictions. It also carries over to the fork/exec workload, which was not part of training.

### 5.3 K-AFDO-R1: sampling with shadow correction

Using kernel call stacks recorded during training, delayed samples are moved from the interrupt re-enable point back to the calling code:

| Item | Data |
|---|---|
| Shadow samples re-attributed | 327,116 of 489,185 (66.9%) |
| Per workload | pipe 59.0%, memory faults 82.3%, tmpfs 81.0%, system calls 5.8% (mostly assembly), video decode 71.8% |
| Largest weight gains on pipe | `__schedule` +41,798, `kmap_high_get` +39,987, `prepare_to_wait_event` +10,916 |
| Function rank agreement with GCOV counts (Spearman ρ) | pipe 0.4835 → 0.4832 (top-30 overlap 13/30 → 13/30); all workloads 0.6734 → 0.6754 |

Board measurement (N = 10):

| Benchmark | Change | 95% CI | Verdict |
|---|---:|---|---|
| **pipe (primary)** | −1.11% | −1.33% … −0.86% | inconclusive |
| memory faults | −0.74% | −1.17% … −0.25% | inconclusive |
| tmpfs | −0.57% | −1.07% … −0.01% | inconclusive |
| system calls | **−1.91%** | −2.08% … −1.71% | faster |
| fork/exec (held out) | +1.35% | +1.02% … +1.65% | slower |
| video decode | +0.23% | −0.05% … +0.58% | equivalent |

R1 moves weight to the right callers, but the rank agreement with real execution frequency does not improve, and pipe I-cache refills still rise (+15.0%). Re-attribution alone does not fix the profile. The remaining error is that an IP sample measures *time spent* on an instruction, while the compiler needs *how often* each branch and block runs.

### 5.4 K-AFDO-HYB: hybrid of GCOV counts and corrected samples

The hybrid uses GCOV counts for the 2,151 instrumented functions with a verified mapping and R1 samples for the remaining 846 functions. To merge them, the GCOV counts were scaled **down** to the sample scale (factor 632,013 / 62,571,612,853 ≈ 1 / 99,000) and rounded to integers.

| Benchmark | Change | 95% CI | Verdict |
|---|---:|---|---|
| **pipe (primary)** | +0.18% | +0.01% … +0.35% | equivalent |
| memory faults | +0.05% | −0.48% … +0.64% | equivalent |
| tmpfs | −0.95% | −1.94% … −0.15% | inconclusive |
| system calls | +0.86% | +0.72% … +1.02% | inconclusive |
| fork/exec (held out) | +1.15% | +0.71% … +1.61% | inconclusive |
| video decode | +0.07% | −0.15% … +0.26% | equivalent |

**Cause found in the profile construction.** At this scale, every line executed fewer than about 50,000 times rounds to zero. **1,384 of the 2,151 GCOV functions (64%) were left with a single one-sample line,** so the branch and block information inside them was lost. The hybrid therefore kept the function list of GCOV but not its branch weights. This explains why it lost the GCOV gain. It is a defect of the merge, not evidence against the hybrid idea. The corrected hybrid scales the samples **up** to the count scale, so no GCOV information is lost.

### 5.5 Comparison of all four profiles (same K-BASE, N = 10 each)

| Benchmark | K-AFDO (sampling) | **K-AFDO-GCOV** | K-AFDO-R1 | K-AFDO-HYB | Layout-only |
|---|---:|---:|---:|---:|---:|
| **pipe (primary)** | −0.08% | **−7.03%** | −1.11% | +0.18% | +1.45% |
| memory faults | **−1.98%** | −1.29% | −0.74% | +0.05% | +0.27% |
| tmpfs | −1.43% | −1.69% | −0.57% | −0.95% | +0.50% |
| system calls | **−1.56%** | **−1.62%** | **−1.91%** | +0.86% | −0.74% |
| fork/exec (held out) | +0.11% | **−3.17%** | +1.35% | +1.15% | +0.50% |
| video decode | −0.27% | −0.04% | +0.23% | +0.07% | +0.09% |

Bold marks a "faster" verdict. The fork/exec A/A bias is +0.46% (CI +0.16% … +0.81%).

Mechanism counters on pipe (CPU3, kernel mode, paired change):

| Variant | Cycles | Instructions | L1 I-cache refills | L1 I-TLB refills | Branch mispredictions |
|---|---:|---:|---:|---:|---:|
| K-AFDO | −0.1% | −1.3% | +15.6% | −34.8% | −2.5% |
| **K-AFDO-GCOV** | **−5.3%** | **−5.8%** | **−23.6%** | −28.3% | **−27.7%** |
| K-AFDO-R1 | +0.8% | −0.9% | +15.0% | −25.2% | −11.4% |
| K-AFDO-HYB | +0.3% | −5.3% | +6.5% | −27.2% | −19.0% |

The I-cache column separates the results. Only the GCOV profile lays out the hot pipe path densely enough to reduce I-cache misses. Every profile that carries sampling-shaped weights in its hot path increases them.

### 5.6 Static size and memory

| Variant | .text change (bytes) | Headroom to next 2 MiB step | 2 MiB step | zImage change (bytes) |
|---|---:|---:|---:|---:|
| K-BASE | 20,049,052 (absolute) | 922,468 | 20 | 14,965,104 (absolute) |
| K-AFDO | +109,668 | 812,800 | 20 | +66,400 |
| K-AFDO-GCOV | +94,392 | 828,076 | 20 | +8,328 |
| K-AFDO-R1 | +94,064 | 828,404 | 20 | +59,824 |
| K-AFDO-HYB | +70,828 | 851,640 | 20 | +73,128 |

With LPAE and strict kernel memory protection, kernel text occupies memory in 2 MiB steps. All variants stay in the same step, so the kernel memory footprint is unchanged (MemTotal identical or +4 KiB).

## 6. Problems Found and Solved

| Problem | Solution |
|---|---|
| LLD `--shuffle-sections` reorders sections that do not match the pattern, which breaks the kernel's sorted export-symbol table (module loading fails) | Layout control built with a symbol ordering file instead; worth reporting upstream |
| Module BTF type information is tied to the exact `vmlinux`, so shared modules are rejected by an optimized kernel | BTF stripped from the shared module set; all variants load identical modules |
| GCOV turns on `CONFIG_CONSTRUCTORS`, which changes the module ABI | The lab GCOV kernel uses its own release name and module set |
| Firmware writes random seeds and the reset reason into the device tree on every boot | Device tree compared after removing these per-boot values |
| Snapshot repositories are removed after a few weeks | All dependencies are frozen locally at first use |

## 7. Status

| Item | Status |
|---|---|
| ARM32 kernel AutoFDO build support, profile tooling, safe switching, measurement method | Done |
| K-AFDO (plain sampling) measured | Done |
| GCOV ground-truth kernel, count converter, K-AFDO-GCOV measured | Done |
| K-AFDO-R1 (sampling correction) and K-AFDO-HYB (GCOV counts + corrected samples) measured | Done: R1 inconclusive on pipe, HYB equivalent; hybrid merge defect identified |
| Corrected hybrid and frequency-accuracy diagnosis | Next |
| TV SoC kernel | Waiting for the TV kernel symbols and build configuration |

## 8. Research Directions for Profile-Guided Optimization of the 32-bit ARM Kernel

The work so far establishes the base: the kernel builds with a profile on ARM32, the profile can be collected on the board, and the measurement method separates real gains from layout noise. On this base, profile-guided optimization of the kernel is not one method but a family. The tables below list the directions that apply to 32-bit ARM, the evidence for each from our own data, and their status.

Status legend: **Verified** = measured on the board with a positive result; **Measured** = measured, gain not yet sufficient; **Planned** = method defined, evidence available, not started; **Long-term** = depends on hardware information or larger enabling work.

### 8.1 Obtaining an accurate profile

| Direction | Method | Evidence / applicability on ARM32 | Status |
|---|---|---|---|
| Plain PMU sampling (K-AFDO) | IP samples from `perf` converted by `llvm-profgen` | Works on any ARM32 board with a PMU; gains on memory faults (−1.98%) and system calls (−1.56%), limited by the IRQ shadow | **Verified** |
| Exact counts (K-AFDO-GCOV) | Lab kernel with GCOV, counts converted to a sample profile | Largest gain so far (pipe −7.03%, fork/exec −3.17%); needs no special hardware | **Verified** |
| Shadow correction in `llvm-profgen` (R1) | Move delayed samples back to the interrupted code using kernel call stacks | Re-attributes 66.9% of shadow samples; system calls −1.91%, pipe −1.11% (inconclusive). Necessary but not sufficient | **Measured** |
| Hybrid profile (HYB) | GCOV counts for instrumented code, corrected samples for the rest | First version equivalent to baseline because the merge rounded away GCOV branch weights (5.4); corrected merge keeps full count precision | **Measured**; corrected version next |
| Frequency estimation from IP samples | Convert time-weighted samples into execution-frequency estimates per block (normalize by instruction count and latency, calibrated against GCOV) | 5.3 and 5.5: the remaining gap is time vs frequency, not attribution | Planned |
| Lab-count profile as a product route | Collect exact counts once per kernel release on a lab device with product workloads; reuse for all product builds | Directly uses the verified −7% result; no change to product devices | Planned |
| Edge-level instrumentation | Clang instrumented PGO in the kernel (branch-edge counts instead of line counts) | More precise than GCOV lines; upstream patches were posted for x86-64 but not merged, ARM32 port needed | Planned |
| Hardware trace or alternate sampling | CoreSight ETM trace, or PC sampling through the debug registers from another core | Removes the shadow and skid at the source; depends on what the TV SoC exposes | Long-term |

### 8.2 Using the profile: speed and memory

| Direction | Method | Evidence from our data | Status |
|---|---|---|---|
| Profile-guided inlining and code placement (AutoFDO) | Current K-AFDO build: hot paths inlined and laid out by the compiler | Sections 5.1 and 5.2 | **Verified** |
| Profile-guided function ordering | Order kernel functions by call frequency at link time (symbol ordering file, already used for the layout control) | Layout alone moves pipe by 1.5%; the GCOV gain comes with −24% I-cache and −28% I-TLB refills | Planned |
| Hot/cold splitting inside functions | Move cold blocks of hot functions out of the hot region (IR-level splitting; the machine-level splitter is not available for ARM32) | Same I-cache and I-TLB evidence; keeps hot code dense | Planned |
| Coverage-guided kernel slimming | Use GCOV coverage under product workloads to find code that never runs; drive configuration trimming, built-in → module changes and dead-code removal | Coverage tooling already in place (6 directories, 91.4% of C-code weight); kernel text is counted in 2 MiB steps, so savings are visible only in whole steps | Planned |
| Profile-guided instruction set choice | Keep hot functions in A32 for speed, compile cold functions as Thumb-2 (typically 25–30% smaller) | Specific to 32-bit ARM; uses the same profile; feasibility of mixing A32 and Thumb-2 in one kernel to be checked first | Planned |
| Cold-code size optimization | Compile files with no profile weight at `-Os` / `-Oz` | Uses the same coverage data; low effort | Planned |

### 8.3 Supporting studies

| Direction | Method | Evidence | Status |
|---|---|---|---|
| High-memory configuration | Compare memory-split and high-memory options against the baseline | `kmap_high_get` is among the hottest pipe functions in both plain and corrected profiles | Planned |
| Cross-file optimization (ThinLTO) with the profile | Enable Clang ThinLTO for the ARM32 kernel, then add the profile | Upstream supports it on arm64 and x86 only; ARM32 enablement is the main work | Long-term |
| Scope and robustness | Boot-time training (initcalls, driver probing); real TV scenarios on the TV SoC; how long a profile stays useful across kernel updates | Boot time is a product metric; profile refresh cost decides the production process | Planned |

### 8.4 Proposed order

1. Lab-count product route and the corrected hybrid; in parallel, frequency estimation from samples in `llvm-profgen`.
2. Profile-guided function ordering and hot/cold splitting: the strongest speed evidence after accuracy.
3. Coverage-guided slimming and profile-guided instruction set choice: the main memory directions.
4. High-memory configuration experiment: low cost, can run in parallel.
5. Hardware trace, edge-level instrumentation and ThinLTO: after the TV SoC information is available.

All directions are measured with the same method as Section 5: paired blocks against K-BASE, the layout control as a reference, and size reported in 2 MiB steps.

## 9. Next Steps

1. Build the corrected hybrid (samples scaled up to the count scale, no rounding loss) and measure it on the board.
2. Diagnose the sampling gap offline: compare block and branch weights inside the hottest functions between GCOV and the sampled profiles, then prototype frequency estimation in `llvm-profgen` and check it against GCOV before any board time.
3. Evaluate the lab-count profile as the product route: counts collected once on a lab device with representative workloads, then used for product builds; extend instrumentation to more kernel directories.
4. Repeat the layout control with more random seeds, to put a proper noise distribution next to small effects.
5. Start the memory directions in Section 8.2 with a Thumb-2 kernel baseline and cold-code `-Os`, sized in 2 MiB steps.
6. Apply the chain to the TV SoC kernel when its symbols and configuration are available.
