# Launch-Time Code Layout on 32-bit ARM: Orderfile vs. Temporal-PGO Ordering, and Mixing with AutoFDO

*Weekly report, status as of 2026-12-04. The U and A families, the AutoFDO confirmation run (A3) and the PGO pilot (P1) are complete. The full PGO family is pending.*

## 1. Summary

- **Launch ordering works on 32-bit ARM, and the gain is large.** With the target libraries evicted from memory, an Orderfile build of FFmpeg launches **13.0% faster** than the default build, and **16.8% faster** on an untrained path. The code pages loaded at launch drop by **48%** (202 → 105 pages of 4 KiB).
- **Our temporal-PGO ordering performs the same as the Orderfile on code without a profile.** The list generated from the PGO instrumented build's first-execution order (TL) gives **−12.7%** against the Orderfile's −13.0%; the two cannot be distinguished. LLD's built-in startup sort (BP) gives −10.0%. An order taken from page-fault tracing (FT), which needs no instrumented build, gives −13.0%.
- **An order derived from AutoFDO sampling does not work** (+1.1%, no gain). Sampling sees too few of the functions that run only once during launch.
- **The Orderfile and AutoFDO work together without conflict** (confirmation run A3, 78 blocks). On AutoFDO code, the Orderfile gives **−19.6%** launch time and −24.7% on the untrained path. Steady-state decoding changes by **+0.02%** [−0.26, +0.30], so there is no measurable steady-state cost. The +0.51% seen in the first AutoFDO run was within its measurement noise.
- **The corrected temporal ordering matches the Orderfile on AutoFDO code.** The earlier gap came from collecting the temporal data on a build without the AutoFDO profile. With the traces taken from the collection build that uses the same AutoFDO profile, temporal ordering (TLM) gives **−19.9%** launch time against the Orderfile's −19.6%. The difference is −0.3% [−1.4, +0.9], equivalent within ±3%. Steady state: −0.03%, no cost. This is **7.2% faster** than the previous, mismatched temporal list.
- **On AutoFDO code, apply the order as a list, not with LLD's startup sort.** LLD's startup sort on the same matched traces (BPM) gives the same launch time (−19.6%). But steady-state decoding is **+0.72%** [+0.44, +1.01] slower, because the sort replaces AutoFDO's call-graph order for all other functions. The list keeps that order.
- **Removing profile-hot functions from the list is not recommended.** It lowers steady-state time by only 0.38%, but loses a third of the launch gain (−12.4% instead of −19.6%).
- **No side effects on size or memory.** The ordered libraries differ from the default build by at most 96 bytes of `.text`, the number of ARM branch thunks is unchanged, and the resident pages after steady-state decoding are the same for all variants.
- **The order must be collected on a build that matches the release build.** In the first AutoFDO run, an Orderfile collected on a build without the AutoFDO profile gave −9.5% instead of −13.7%. Chromium also generates its orderfile together with its PGO profile.
- **On PGO-optimized code, temporal PGO works without correction** (pilot, P1). PGO instrumentation can collect the temporal profile on the matching build, and the gains are close to the no-profile result: BP **−11.7%**, TL **−10.7%**.
- **Toolchain issue found and worked around:** on 32-bit ARM, LLVM 22 can leave an internal intrinsic name (for example `llvm.log10.f64`) in the linker call-graph data of profile-guided builds. Linking then fails. A per-file workaround and a build check are in place, and an upstream fix has been drafted.

## 2. Methods compared

| Name | How the launch order is obtained | How it is applied | Extra build |
|---|---|---|---|
| **OF** (Orderfile) | Function-entry instrumentation (`-finstrument-function-entry-bare`), recorded on the device | LLD `--symbol-ordering-file` | One instrumented build |
| **TL** (temporal PGO, list) | PGO instrumented build with temporal profiling (`-fprofile-generate -mllvm -pgo-temporal-instrumentation`); order computed with `llvm-profdata order` | LLD `--symbol-ordering-file` | None if the package already uses PGO |
| **BP** (temporal PGO, LLD startup sort) | Same temporal profile | LLD `--irpgo-profile` + `--bp-startup-sort=function` | Same as TL |
| **FT** (page-fault trace) | `perf` page-fault events on the normal build, first touch of each code page | LLD `--symbol-ordering-file` | None |
| **SO** (AutoFDO sampling) | `perf` cycle sampling, order of first observation | LLD `--symbol-ordering-file` | None |
| **TLM** (temporal ordering, matched collection) | Entry traces from a collection build with the same AutoFDO profile (as for OF), converted to temporal profile traces; order computed with `llvm-profdata order` | LLD `--symbol-ordering-file` | Same as OF |
| **BPM** (LLD startup sort, matched collection) | Same traces as TLM | LLD `--irpgo-profile` + `--bp-startup-sort=function` | Same as OF |
| **OFH** (hot-filtered Orderfile) | OF without the functions that the AutoFDO profile marks hot | LLD `--symbol-ordering-file` | Same as OF |
| DEF | No order list; LLD default (call-graph sort when a profile is present) | — | — |

The methods were tested on code compiled once per profile type. Only the link step changes between variants.
- **U:** no code profile.
- **A:** AutoFDO. First run (A family), then a confirmation run (A3) that adds the corrected temporal ordering and the steady-state check in every block.
- **P1:** pilot on instrumented-PGO code. The full PGO family (P) is pending.

## 3. Platform and measurement protocol

- **Hardware and software:** Raspberry Pi 4 Model B (Cortex-A72), 32-bit armv7l, Thumb-2 user space, Linux 6.12 kernel (platform build). Clang/LLD 22.1.8. 4 KiB pages; `fault_around_bytes` = 4096 and `read_ahead_kb` = 128, as found on the platform and asserted in every timing run.
- **Target:** FFmpeg's libavcodec, libavformat and libavutil (libavcodec has 3.33 MB of `.text`).
- **Cold state:** before every launch, the three target libraries are evicted from the page cache (`posix_fadvise(DONTNEED)`) and verified with `mincore`. The input media are held in RAM (tmpfs), and other libraries stay cached. Each variant is deployed as a private copy.
- **Primary endpoint:** time to complete a one-frame decode of Tears of Steel 720p (process start to successful exit), about 0.3 s per launch.
- **Secondary endpoints:** 60-frame decode, and an untrained path (Sintel 1080p stream copy, not used in training).
- **Correctness:** every variant's decoded output and loaded libraries are checked against the reference outside the timed runs.
- **Design:** every variant of a family runs once in each block, in Williams-balanced order across sessions and two installation locations. U family: 56 blocks. A family: 64 blocks. A3: 78 blocks (13 complete Williams cycles of 6 variants). A3 measured the steady-state benchmark in every block and did not measure the 60-frame decode.
- **Statistics:**
  - Joint model `ln(t) ~ variant + position + block`; six primary comparisons with simultaneous 99.17% intervals (Bonferroni).
  - Practical margin ±3% for launch time.
  - Verdict "faster" means the whole interval lies below −3%.
  - A/A precision: residual standard deviation of the log ratio 1.36%; A/A interval about ±0.7%.
  - Interval coverage verified on A/A data with label-swap null sets (27 of 10,000 false exclusions).
- **Steady-state check:** the existing FFmpeg decode benchmark, paired measurement, 1% non-inferiority margin.

## 4. Results: our solution vs. Orderfile (no code profile, U family)

Change against DEF (negative is faster):

| Ordering | Launch (1 frame) | 60 frames | Untrained path |
|---|---:|---:|---:|
| **OF** | **−13.0%** [−15.4, −10.6] | **−4.2%** | **−16.8%** |
| **FT** | **−13.0%** [−17.0, −8.9] | −2.2% | **−16.1%** |
| **TL** | **−12.7%** [−16.8, −8.4] | −3.3% | **−13.9%** |
| **BP** | **−10.0%** [−12.8, −7.2] | −2.8% | **−12.6%** |
| TF (temporal PGO, simple first-call ranking) | −4.4% [−8.8, +0.1] | −1.4% | −2.5% |
| SO | +1.1% [−2.5, +4.9] | −1.0% | +1.8% |

Brackets give the simultaneous 99.17% interval for launch time.

**Direct comparisons:**
- **OF vs TL:** −0.4%. The two cannot be distinguished (interval about ±5%).
- **TL vs BP:** −2.9%, not significant.
- How the temporal data is turned into a list matters: TL (balanced partitioning) is clearly better than TF (simple first-call ranking).

**Mechanism (page-fault trace, one-frame launch, median of 3 runs):**

| Library | DEF pages | OF pages |
|---|---:|---:|
| libavcodec | 98 | 64 |
| libavformat | 67 | 28 |
| libavutil | 37 | 13 |
| **Total** | **202 (0.8 MB)** | **105 (0.4 MB)** |

**Can AutoFDO sampling replace instrumentation?** No. The test required the sampled order to keep at least 80% of the Orderfile's launch saving, and it failed clearly.

## 5. Results: mixing with AutoFDO (A family)

Change against the AutoFDO build with LLD's default linking (A-DEF):

| Ordering | Launch (1 frame) | 60 frames | Untrained path |
|---|---:|---:|---:|
| **OF** (collected on the AutoFDO build) | **−13.7%** [−17.4, −9.8] | −3.3% | **−17.8%** |
| TL | **−9.8%** [−13.7, −5.8] | −2.4% | **−14.2%** |
| OF collected on a build without the profile | **−9.5%** [−13.3, −5.4] | −2.7% | **−15.1%** |
| FT | **−8.7%** [−12.6, −4.6] | −2.3% | **−15.8%** |
| TL without call-graph backfill | **−7.2%** [−11.2, −3.0] | −2.2% | **−13.6%** |
| BP | −6.8% [−10.8, −2.7] | −2.1% | **−13.2%** |
| No call-graph sort | +1.3% [−3.1, +5.8] | +0.8% | +0.2% |

**Direct comparisons:**
- **OF vs TL:** −4.3% [−8.4, 0.0].
- **OF vs BP:** −7.4%, faster.
- **OF matched vs OF unmatched:** −4.7%.
- **OF unmatched vs TL (both collected on a build without AutoFDO):** +0.4%, equal.
- **TL vs TL without call-graph backfill:** −2.9%. Functions not in the list benefit slightly from AutoFDO's call-graph order.

**Steady state:** in this first run, OF on AutoFDO code measured **+0.51%** [−0.05, +1.07] on the decode benchmark, so the 1% non-inferiority check was not established. The confirmation run in section 5a measured steady state in every block. It shows no cost: +0.02% [−0.26, +0.30].

**Interpretation:**
- On AutoFDO code, the Orderfile collected on the matching build is the best choice for launch.
- TL is weaker here because Clang cannot combine sample-profile use with PGO instrumentation. The temporal trace therefore had to come from a build without AutoFDO, a configuration mismatch of the same kind that costs the unmatched Orderfile about 4 points. Section 5a removes this mismatch.
- AutoFDO's own call-graph ordering gives no launch benefit. AutoFDO and launch ordering do different jobs and should be used together.

## 5a. Confirmation run on AutoFDO code (A3): steady-state cost and the corrected temporal ordering

Questions:
- Does the Orderfile cost steady-state performance on AutoFDO code?
- Does removing profile-hot functions fix such a cost?
- Does temporal ordering match the Orderfile once its traces come from the matching AutoFDO collection build?

Six variants, all relinked from the same AutoFDO release objects: DEF, OF, OFH, TL (previous, mismatched), TLM and BPM (corrected, matched). The run has 78 blocks, and every block contains the one-frame cold launch, the untrained path and the steady-state decode benchmark. All variants passed the output checks. TLM and BPM cover exactly the same launch code as OF: 247,566, 105,760 and 43,548 bytes in libavcodec, libavformat and libavutil.

Change against A-DEF (negative is faster; simultaneous 99.17% intervals):

| Ordering | Launch (1 frame) | Untrained path | Steady state |
|---|---:|---:|---:|
| **OF** | **−19.6%** [−20.6, −18.7] | **−24.7%** | +0.02% [−0.26, +0.30] |
| **TLM** (corrected) | **−19.9%** [−20.8, −19.0] | **−24.5%** | −0.03% [−0.31, +0.25] |
| **BPM** (corrected, LLD startup sort) | **−19.6%** [−20.6, −18.7] | **−23.1%** | **+0.72%** [+0.44, +1.01] |
| TL (previous, mismatched) | −13.7% [−14.7, −12.7] | −17.4% | −0.30% [−0.57, −0.02] |
| OFH (hot-filtered) | −12.4% [−13.4, −11.4] | −15.4% | −0.38% [−0.66, −0.10] |

**Primary comparisons:**

| Comparison | Result | Verdict |
|---|---:|---|
| OF vs DEF, steady state | +0.02% [−0.26, +0.30] | No cost; 1% non-inferiority established |
| OFH vs DEF, steady state | −0.38% [−0.66, −0.10] | 1% non-inferiority established |
| OFH vs OF, launch | **+9.0%** [+7.8, +10.3] | OFH is clearly slower |
| TLM vs OF, launch | −0.3% [−1.4, +0.9] | **Equivalent** within ±3% |
| TLM vs TL, launch | **−7.2%** [−8.3, −6.1] | The correction works |
| BPM vs DEF, steady state | **+0.72%** [+0.44, +1.01] | Small steady-state cost; 1% non-inferiority not established |

**Side effects:**
- **Size:** the `.text` size of each library differs by at most 96 bytes between variants. The number of ARM branch thunks (22, 15, 11) is the same for every variant.
- **Memory:** after steady-state decoding, all variants have the same resident pages in the three libraries.
- **Correctness:** the output checks passed for every variant.

**Interpretation:**
- **There is no conflict.** AutoFDO optimizes code generation and the order of hot code. The Orderfile only moves launch code to the front. In steady state the two do not interfere.
- **Hot filtering removes launch code.** The functions the AutoFDO profile marks hot also run during launch. Taking them out of the list scatters them again, and the launch gain drops by a third. Since there is no steady-state cost to fix, the filter is not needed.
- **With matched collection, our temporal ordering is as good as the Orderfile.** The corrected version (TLM) uses the same collection build as the Orderfile; only the computation of the order differs. For one launch scenario, both orders are equally good. The expected advantage of temporal ordering is combining several launch scenarios into one layout, which a first-entry list cannot do. This is the next test (section 8).
- **LLD's startup sort on AutoFDO code has a small cost.** It gives the same launch gain, but it orders all functions itself, so AutoFDO's call-graph order is lost for the rest of the code (+0.72% steady state). The list form keeps that order and has no cost.

## 5b. Pilot on PGO-optimized code (P1)

The pilot compares LLD's default link (DEF), BP and TL on FFmpeg compiled with the instrumented-PGO profile. The temporal profile was collected on the same PGO configuration, so there is no configuration mismatch. 24 Williams blocks, 216 timed runs, no technical retries. Simultaneous intervals and the ±3% practical margin are the same as in sections 4–5.

| Scenario | BP vs DEF | TL vs DEF |
|---|---|---|
| One-frame cold launch (trained input) | **−11.7%** [−13.1, −10.3] faster | **−10.7%** [−12.1, −9.3] faster |
| 60 frames | −2.4% [−3.2, −1.6] inconclusive | −2.3% [−3.1, −1.5] inconclusive |
| One-frame cold launch, untrained input | **−11.9%** [−13.7, −10.1] faster | **−12.0%** [−13.7, −10.2] faster |

- **Code pages loaded at launch:** both BP and TL load 117 pages from the three target libraries (libavcodec 75, libavformat 29, libavutil 13), compared with 202 for the default build without a profile.
- **Comparison with the other families:**
  - Without a profile (U), TL gives −12.7% and BP −10.0%.
  - On AutoFDO code (A), where the temporal profile has to come from a mismatched build, TL gives −9.8% and BP −6.8%.
  - On PGO code the profile is matched, and both methods stay close to the no-profile result.
- **Not yet compared on PGO code:** the Orderfile itself, and the steady-state cost. Both are part of the full P family.

## 5c. Recommended procedure: launch ordering with AutoFDO

This procedure produced the results in sections 5 and 5a (−13.7% in the first run, −19.6% in the confirmation run). It needs no source changes in the package.

1. **Release build:** build as usual with the AutoFDO profile and LLD. Keep `-ffunction-sections`, so that each function can be placed individually. Keep `-funique-internal-linkage-names` and `-fdebug-info-for-profiling` as used for AutoFDO.
2. **Collection build:** build the same sources with the **same AutoFDO profile and the same options**, and add `-finstrument-function-entry-bare`. Link in a small entry-recording runtime. It records each function's first entry per process and writes the record when the process exits.
3. **Collection run:** run the launch scenario on the device with the collection build. Repeating the run gives a stable first-entry order.
4. **Conversion:** map the recorded addresses to function symbols of the collection build. On 32-bit ARM, clear the Thumb bit and attribute each address to the library that provides it. Then build the list in one of two ways, which perform the same for one scenario:
   - **Orderfile:** keep the order of first entry and remove duplicates.
   - **Temporal ordering (TLM):** write each run as a temporal profile trace and compute the order with `llvm-profdata order`. This form can also combine several scenarios.

   Check how many bytes of launch code the list covers.
5. **Release link:** relink the release objects with `--symbol-ordering-file=<list>`. LLD places the listed functions first and orders the rest with the AutoFDO call-graph profile, as before. Confirm the placement in the linker map.
6. **Checks:** output correctness, the cold-launch benchmark, and the steady-state benchmark.

Essential points:
- **Matched collection:** if the collection build is made without the AutoFDO profile (step 2), the gain falls from −13.7% to −9.5% (first run). For temporal ordering, the same mismatch cost 7.2 points in the confirmation run.
- **Apply the order as a list:** use `--symbol-ordering-file`, not LLD's startup sort, so that the rest of the code keeps AutoFDO's call-graph order.
- **Keep hot functions in the list:** filtering them out loses a third of the launch gain.
- **ARM32 linking:** profile-guided ARM32 builds need the workaround in section 6.

With this procedure, no steady-state cost was measured (section 5a).

## 6. Toolchain issue: intrinsic names in ARM32 call-graph data

- **Symptom:** in a PGO-optimized FFmpeg build, `libavutil.so` contained an undefined reference to `llvm.log10.f64`, and linking `ffmpeg` failed (`--no-allow-shlib-undefined`).
- **Cause:**
  - Clang emits `log10()` as the LLVM intrinsic `llvm.log10.f64`.
  - On ARM32, the target reports that this intrinsic is lowered to a library call.
  - So the call-graph profile pass (`CGProfile`) records an edge to the intrinsic name, which ends up in `.llvm.call-graph-profile`.
  - The generated code correctly calls `log10`, but the stray name remains.
  - AArch64 is not affected. It happens only when the edge is hot in the profile, so it can affect any 32-bit ARM build with PGO or AutoFDO.
- **Workaround:** `-fno-builtin-log10` on the affected file. A build check lists any `llvm.*` undefined symbols before linking.
- **Fix:** a patch for `CGProfile` (skip intrinsic calls), with tests for ARM32 and AArch64, has been drafted, together with a minimal reproducer.

## 7. Limitations

- Measured on an SD card. The TV's eMMC has much faster random reads, so absolute launch gains on TVs are expected to be smaller. The relative ranking of the methods is the main result.
- FFmpeg is a C library with 3.3 MB of code. A large C++ library (static initializers, COMDAT/ICF, possibly LTO, several processes) still needs to be validated before thresholds are transferred to the web engine.
- 32-bit ARM only. 64-bit is planned for a later milestone. GCC builds are not covered.
- The page-fault trace (FT) requires root access and temporary kernel settings on a lab device.
- Absolute gains differ between measurement sessions on the same board. The Orderfile on AutoFDO code gave −13.7% in the first run and −19.6% in the larger confirmation run; the cause has not been isolated. Comparisons between variants measured in the same session are the reliable result, and their direction is the same in both runs.

## 8. Next steps

1. **Several launch scenarios (EFL):** EFL is loaded by most native applications. The test is whether temporal ordering, which can combine several applications' launch traces into one layout, beats a single Orderfile there. Preparation status: EFL 1.25.1 (35 shared libraries and 41 loadable modules) builds with LLVM 22.1.8, and the entry-instrumented collection build is ready. The uninstrumented build renders its first frame on the board. A first-frame timer (from process start to the first completed Evas render) and a first-entry recorder that keeps its data when the application is ended by a signal are in place. The draft design has six training scenarios, two held-out scenarios and 32 blocks.
2. **PGO family (P):** OF, TL, BP and FT on PGO-optimized code, with the order collected on the matching PGO build, plus the steady-state check.
3. **Orderfile with Chromium's clustering step:** the same entry traces, merged with Chromium's open-source clustering method, measured on the same AutoFDO release objects together with the Orderfile generation workflow.
4. **Final PoC report:** all results, plus the PoC procedure for each method: how the order is collected, converted and applied, and how the result is checked. It ends with recommendations on which method to use for which kind of package.
