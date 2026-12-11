# Launch-Time Code Layout on 32-bit ARM: Multi-Scenario Results on EFL

*Weekly report, week of 2026-12-07 to 2026-12-11. Status as of 2026-12-10. Last week's report covered FFmpeg (one launch scenario, with and without AutoFDO). This week covers EFL, a library set loaded by most native applications, with several launch scenarios.*

## 1. Summary

- **Launch ordering works on EFL.** Ordering the EFL libraries makes the first frame of the trained scenarios about **8% faster** and of untrained scenarios about **6% faster** than the default link (first frame about 1.2–1.6 s on the board).
- **Training on several scenarios helps.** An order trained on six scenarios is **2.4%** faster than an order trained on one scenario (interval −3.4% to −1.3%), on the trained scenarios.
- **Our temporal ordering and the Orderfile perform the same on several scenarios.** Three ways of merging the six scenarios were compared: the Orderfile with Chromium-style merging, temporal-PGO ordering (`llvm-profdata order`), and LLD's balanced-partitioning startup sort. All three are **equivalent within the registered ±3% bound**, on trained and on untrained scenarios.
- **On untrained scenarios, temporal ordering was slightly faster in one run.** In the first run it was 1.27% faster than the Orderfile (interval −2.47% to −0.04%). In the second run the difference was 0.3% and not significant. The advantage, if any, is small.
- **Toolchain issue found and fixed in LLD:** on 32-bit ARM, LLD's balanced-partitioning sort could not see local Thumb functions, because it used the ARM mapping symbol (`$t`) as the function's name. On EFL this left 19% of the launch code unordered. A fix with tests brings coverage to 100% and changes nothing else.
- **Steady state:** the executed instruction count is unchanged with every ordering. The cycle count varies by a few percent between runs, without a consistent direction; no steady-state effect was observed.

## 2. Setup

- **Board and toolchain:** Raspberry Pi 4 (Cortex-A72), 32-bit ARM Thumb-2, LLVM/Clang/LLD 22.1.8.
- **EFL:** version 1.25.1, built with LLVM from the platform source package without source changes: 35 shared libraries and 41 loadable modules. The test copy is installed in a private directory; all EFL libraries and modules load from it, except one Wayland buffer module, which is the same for all variants.
- **Collection build:** entry-instrumented EFL (`-finstrument-function-entry-bare`) with a small recorder that keeps its data if the application is ended by a signal. The instrumented build reaches its first frame normally.
- **Scenarios:** `elementary_test` items.
  - Training: Button, Entry, List, Image, Table, Progressbar.
  - Held out (never used for training): Calendar, Slider, Flip, Panes (the last two from the second run on).
- **Metric:** cold first-frame time, from process start to the first completed render of the test window. Primary endpoint: equal-weight geometric mean over the scenarios.
- **Statistics:** Williams-balanced blocks, joint model, simultaneous intervals with Bonferroni correction, practical bound ±3%.

**Variants (all relinked from the same EFL objects):**

| Variant | Order source | Applied with |
|---|---|---|
| DEF | none | default link |
| OF-1 | first-entry order from one scenario (Button) | `--symbol-ordering-file` |
| OF-ALL | first-entry orders of six scenarios, merged as in Chromium | `--symbol-ordering-file` |
| TLM-ALL | six scenarios as temporal profile traces, ordered by `llvm-profdata order` | `--symbol-ordering-file` |
| BPM-ALL | the same traces, LLD balanced-partitioning startup sort | `--irpgo-profile --bp-startup-sort=function` |

## 3. Results

Three runs on the board: run 1 (section 3.1), run 2 (section 3.2) and run 3 (section 3.3), each with its own registration.

### 3.1 One scenario vs. several (16 blocks)

| Comparison (six trained scenarios) | Change | Interval | Verdict |
|---|---:|---|---|
| OF-ALL vs OF-1 | −2.36% | [−3.39, −1.32] | faster, below the 3% bound |
| TLM-ALL vs OF-1 | −2.39% | [−3.41, −1.35] | faster, below the 3% bound |
| TLM-ALL vs OF-ALL | −0.03% | [−1.08, +1.04] | **equivalent** |

### 3.2 Untrained scenarios and steady state (24 blocks)

| Comparison | Change | Interval | Verdict |
|---|---:|---|---|
| Untrained scenarios, TLM-ALL vs OF-ALL | **−1.27%** | [−2.47, −0.04] | equivalent within ±3% |
| Steady state, OF-ALL vs DEF (cycles) | −0.95% | [−3.94, +2.13] | not established at +1% |
| Steady state, TLM-ALL vs DEF (cycles) | +1.24% | [−1.82, +4.38] | not established at +1% |

The executed instruction count differs from DEF by less than 0.003% for both orderings. The cycle intervals are wide (about ±3%) because the steady-state cycle measurement is noisy on this board.

### 3.3 LLD balanced partitioning, after the fix (24 blocks)

| Comparison | Change | Interval | Verdict |
|---|---:|---|---|
| Trained scenarios, BPM-ALL vs OF-ALL | −0.45% | [−1.36, +0.47] | equivalent |
| Untrained scenarios, BPM-ALL vs OF-ALL | −0.54% | [−1.57, +0.51] | equivalent |
| Untrained scenarios, BPM-ALL vs TLM-ALL | −0.25% | [−1.29, +0.80] | equivalent |

### 3.4 All orderings against the default link

| Change vs DEF | OF-ALL | TLM-ALL | BPM-ALL |
|---|---:|---:|---:|
| Trained scenarios (run 2 / run 3) | −7.6% / −7.8% | −8.0% / −7.9% | — / −8.2% |
| Untrained scenarios (run 2 / run 3) | −5.5% / −5.6% | −6.7% / −5.9% | — / −6.1% |
| Calendar (run 3) | −5.3% | −5.9% | −6.7% |
| Slider (run 3) | −4.7% | −3.9% | −3.8% |
| Flip (run 3) | −5.8% | −6.2% | −6.2% |
| Panes (run 3) | −6.8% | −7.5% | −7.8% |

Descriptive values. Size: the total `.text` of the 76 EFL objects changes by less than 100 bytes between variants. Resident pages after the steady-state run: DEF 1,144, OF-ALL 1,129, TLM-ALL 1,122, BPM-ALL 1,132.

## 4. Toolchain Issue: LLD Balanced Partitioning on 32-bit ARM

- **Symptom:** with `--bp-startup-sort=function`, 1,070 local Thumb functions from the training traces (196,306 bytes) were not placed in the launch region; coverage was 80.9% of the Orderfile's.
- **Cause:** for each input section, LLD registers the first symbol as the section's name for the profile lookup. In Thumb code, the first symbol of a local function's section is often the mapping symbol `$t`, so the profile name never matches.
- **Fix:** when the first symbol is an ARM or AArch64 mapping symbol, use the first function or object symbol of the section instead. Sections with only mapping symbols keep the old behaviour.
- **Verification:**
  - A minimal test fails before the fix (launch region empty) and passes after it. All existing balanced-partitioning tests still pass (4 of 4).
  - All other link variants, 3 × 76 EFL objects and 18 FFmpeg objects, are byte-identical with and without the fix.
  - With the fix, coverage is 100% (1,030,120 bytes).
- **Scope:** only links that use LLD's balanced-partitioning sort on 32-bit ARM or AArch64 are affected. An order list applied with `--symbol-ordering-file` is not affected.
- **Upstream:** the fix and the earlier call-graph intrinsic fix are prepared as patches with tests. They still need to be rebased onto current LLVM before submission.

## 5. Interpretation

- **The merge of several scenarios matters more than the ordering algorithm.** Going from one scenario to six gains 2.4 points; the three merge methods differ by less than the measurement precision.
- **Our solution matches the Orderfile, not more.** On FFmpeg (last week) and on EFL (this week), temporal-PGO ordering gives the same result as the Orderfile when both use the same collection. Its practical advantages are that it is part of LLVM (no external merging script) and that it uses the same profile format as PGO.
- **Untrained scenarios gain less (about 6% vs 8%)**, as expected: they share some launch code with the trained ones, but not all.

## 6. Recommendation

1. Collect entry traces from **several launch scenarios** of the applications that matter, on a build that matches the release build (for AutoFDO code, a collection build with the same AutoFDO profile).
2. Merge them with `llvm-profdata order` or with Chromium-style merging; both give the same result.
3. Apply the result as a list with `--symbol-ordering-file`. If LLD's balanced-partitioning sort is used on 32-bit ARM, use a linker that includes the mapping-symbol fix.

## 7. Limitations

- The steady-state cycle count on EFL could not be measured precisely enough to confirm a bound of 1%. The executed instructions are unchanged.
- The advantage of temporal ordering on untrained scenarios seen in one run was not confirmed in the next.
- EFL was measured without a code profile. EFL with AutoFDO was not tested.

## 8. Next Steps

1. **Final PoC report:** all FFmpeg and EFL results, the recommended procedure, and the two toolchain fixes.
2. **Submit the two LLVM fixes upstream** after rebasing them onto current LLVM.
3. **Joint test with the Orderfile generation workflow** on the same AutoFDO release objects, once its deployment check is updated.
