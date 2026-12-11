# AutoFDO / PGO Workflow: Weekly Report

*Week of 2026-12-07 to 2026-12-11. Status as of 2026-12-10.*

## 1. Summary

- **Instrumented PGO on 32-bit ARM (M2b, RPi4): PGO is clearly faster than both the baseline and AutoFDO.** On the steady-state decode benchmark (ToS 720p), PGO is **5.68%** faster than the baseline and **3.76%** faster than AutoFDO; AutoFDO is **2.00%** faster than the baseline. All three differences exceed the 1% practical bound. On RPi5, PGO had been only 1.24% faster than the baseline.
- **Why the gain is larger on RPi4:** with PGO, L1 instruction-cache refills drop by **41%** and the code size (`.text`) by 4.3%. This points to instruction fetch as a main factor on this board, which PGO's code layout relieves.
- **Launch-time layout (M6) on EFL, several launch scenarios:** launch ordering makes the first frame about 8% faster on trained scenarios and 6% on untrained ones. Training on six scenarios beats one scenario by 2.4%. Temporal-PGO ordering, the Orderfile and LLD's balanced-partitioning sort are equivalent within ±3%. Details: *Launch-Time Code Layout on 32-bit ARM: Multi-Scenario Results on EFL*.
- **Second LLVM issue on 32-bit ARM found and fixed:** LLD's balanced-partitioning sort ignored local Thumb functions because of ARM mapping symbols. Both LLVM fixes (this one and last week's call-graph intrinsic issue) are prepared as patches with tests for upstream submission.
- **Kernel AutoFDO:** robustness tests completed (separate report).

## 2. Results

### 2.1 Instrumented PGO on RPi4 (M2b), steady-state decode

Board: Raspberry Pi 4, 32-bit ARM Thumb-2. 36 Williams-balanced blocks (6 complete cycles), simultaneous 98.33% intervals, practical bound ±1%.

| Input | Comparison | Change | Interval | Verdict |
|---|---|---:|---|---|
| **ToS 720p (primary)** | PGO vs baseline | **−5.68%** | [−5.97, −5.38] | faster |
| | AutoFDO vs baseline | **−2.00%** | [−2.30, −1.69] | faster |
| | PGO vs AutoFDO | **−3.76%** | [−4.05, −3.46] | faster |
| Sintel 1080p | PGO vs baseline | −1.91% | [−2.09, −1.72] | faster |
| | AutoFDO vs baseline | −1.34% | [−1.53, −1.16] | faster |
| | PGO vs AutoFDO | −0.57% | [−0.76, −0.39] | equivalent |

**Mechanism (user-space PMU counters, ToS, PGO vs baseline):**

| Counter | PGO / baseline | AutoFDO / baseline |
|---|---:|---:|
| Cycles | −5.8% | −2.5% |
| Instructions | −4.8% | −2.5% |
| L1 instruction-cache refills | **−40.7%** | −30.9% |
| Branch mispredictions | −2.8% | −0.4% |

- Code size (`.text` of the six FFmpeg libraries): baseline 4,925,998 bytes, AutoFDO +0.9%, PGO −4.3%.
- Resident pages after the run: PGO −3.5% vs baseline.
- The result is consistent across all session and installation-location strata. Output is correct for all variants.

### 2.2 Launch-time layout on EFL (M6)

| Comparison | Result |
|---|---|
| Orderings vs default link | Trained scenarios about −8%, untrained about −6% |
| Six scenarios vs one (Orderfile merge) | −2.4% [−3.4, −1.3] |
| Temporal-PGO ordering vs Orderfile (six scenarios) | equivalent (trained −0.03%, untrained −1.27% and −0.3% in two runs) |
| LLD balanced partitioning vs Orderfile (after fix) | equivalent (trained −0.45%, untrained −0.54%) |
| Steady state | instructions unchanged; cycles within measurement noise |

## 3. New and Changed Features

| Area | Change |
|---|---|
| EFL support | LLVM build of EFL 1.25.1 without root rights, entry-instrumented collection build, first-frame timer, private installation with module path control |
| Entry recorder | Data written continuously, so traces survive applications ended by signals |
| Multi-scenario ordering | Converter from per-scenario entry traces to temporal profile traces, with unit tests; Chromium-style merge |
| Steady-state counters | User-space PMU counting (cycles, instructions, cache refills, mispredictions) without root rights |
| Linker | LLD with the mapping-symbol fix, used only where balanced partitioning is needed |
| Board sharing | Device identity check on every connection; single reconnect on a transport drop; host builds during timing recorded instead of invalidating, with stratified analysis |
| Board storage | Run receipts packed per run, so the board's file-entry (inode) budget is no longer exhausted |

## 4. Development Progress

| Milestone | Content | Status |
|---|---|---|
| M1 | FFmpeg AutoFDO, RPi4 | **Done** (−1.92%) |
| M2a | FFmpeg AutoFDO, RPi5 | **Done** (equivalent) |
| M2b | Instrumented PGO, FFmpeg | **Done:** RPi5 −1.24%; **RPi4 −5.68% vs baseline, −3.76% vs AutoFDO** |
| M5 | Automation CLI and operating guide | **Done** |
| M6 | Launch-time code layout, RPi4 32-bit | **Research done** (FFmpeg with and without AutoFDO, EFL multi-scenario); final PoC report next. The PGO-code family was not run |
| M3 | GStreamer | Planned |
| M4 | BOLT on RPi5 | Planned |

## 5. Plan for Next Week

1. **Final PoC report on launch-time layout**, with the recommended procedure and the toolchain fixes.
2. **Rebase and submit the two LLVM fixes** (call-graph intrinsic names; LLD balanced partitioning with mapping symbols).
3. **M2b follow-up:** explain the size of the RPi4 PGO gain compared with RPi5 (instruction-cache behaviour per function), and decide whether PGO should become the default for 32-bit products.
4. **Joint test with the Orderfile generation workflow** on the same AutoFDO release objects.
5. **M3 (GStreamer):** prepare the workflow run.
