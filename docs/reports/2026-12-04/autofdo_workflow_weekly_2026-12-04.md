# AutoFDO / PGO Workflow: Weekly Report

*Week of 2026-11-30 to 2026-12-04. Status as of 2026-12-03.*

## 1. Summary

- **New research track, launch-time code layout (M6):** ordering library functions so that launch code is packed together, measured on 32-bit ARM (RPi4, Thumb-2) with FFmpeg. Full results are in the separate report *Launch-Time Code Layout on 32-bit ARM*.
  - **Without a code profile:** the Orderfile and our temporal-PGO ordering give the same result, −13.0% and −12.7% cold launch time. The code pages loaded at launch drop by 48%.
  - **Mixed with AutoFDO:** the methods combine without conflict. The Orderfile gives −13.7% on AutoFDO code. On equal terms (both collected on a build without the AutoFDO profile), our ordering and the Orderfile are the same (−9.8% vs −9.5%).
  - **AutoFDO sampling cannot produce a usable launch order** (+1.1%, no gain).
- **Toolchain issue found on 32-bit ARM:** with a profile, LLVM 22 can leave an internal intrinsic name in the linker call-graph data, which breaks linking. A workaround and a build check were added, and an upstream fix was drafted.
- **Instrumented PGO on RPi4 (M2b):** training is complete and the profile is sealed. Training first stopped because the board's `/opt` partition ran out of file entries (inodes); it was rerun with the output in RAM (tmpfs) and online profile merging. The PGO-optimized build passes the build lock with zero stale-profile warnings, and its output is correct on all three inputs. Performance measurement is next.

## 2. Results

### 2.1 Launch-time code layout (M6), RPi4, FFmpeg

**Measurement:**
- Primary metric: cold launch, meaning a one-frame decode with the target libraries evicted from memory (about 0.3 s per launch).
- Design: Williams-balanced blocks (56 for U, 64 for A), joint model, simultaneous 99.17% intervals.
- Change against the default link of the same code family:

| Ordering | No code profile | With AutoFDO |
|---|---:|---:|
| Orderfile (function-entry instrumentation) | **−13.0%** | **−13.7%** |
| Temporal PGO, list (ours) | **−12.7%** | **−9.8%** |
| Page-fault trace (no instrumented build) | **−13.0%** | **−8.7%** |
| Temporal PGO, LLD startup sort | **−10.0%** | −6.8% |
| AutoFDO sampling | +1.1% | — |

**Untrained path (stream copy of a different clip):**
- Orderfile: −16.8% (no code profile) and −17.8% (AutoFDO).
- All ordering methods except sampling: −12.6% to −17.8%.

**Pilot on PGO-optimized code (P1, 24 blocks):** with the temporal profile collected on the matching PGO build, the LLD startup sort gives **−11.7%** and the temporal-PGO list **−10.7%** (untrained path: −11.9% and −12.0%). Both stay close to the no-profile result. This supports the explanation that the weaker temporal-PGO result on AutoFDO code comes from collecting on a mismatched build.

**AutoFDO confirmation run (A3, 78 blocks, steady state measured in every block):**

| Ordering on AutoFDO code | Cold launch | Steady-state decode |
|---|---:|---:|
| Orderfile | **−19.6%** | +0.02% [−0.26, +0.30] |
| Temporal ordering, matched collection (corrected) | **−19.9%** | −0.03% |
| LLD startup sort, matched collection | **−19.6%** | **+0.72%** [+0.44, +1.01] |
| Temporal-PGO list, mismatched (previous) | −13.7% | −0.30% |
| Orderfile without profile-hot functions | −12.4% | −0.38% |

- **No conflict between the Orderfile and AutoFDO:** the steady-state cost is +0.02%, within ±0.3%. The +0.51% measured in the first run was noise.
- **The corrected temporal ordering equals the Orderfile:** −0.3% [−1.4, +0.9], and it is 7.2% faster than the mismatched version. It takes its traces from the collection build with the same AutoFDO profile.
- **Apply the order as a list.** LLD's startup sort gives the same launch gain, but costs +0.72% in steady state because it drops AutoFDO's call-graph order for the remaining code.
- **Hot filtering is not needed.** It loses a third of the launch gain.
- Absolute launch gains in A3 are larger than in the first AutoFDO run (−19.6% vs −13.7% for the Orderfile); comparisons within each run are consistent.

### 2.2 Instrumented PGO on RPi4 (M2b)

| Step | Result |
|---|---|
| Dependencies | Frozen: 108 packages, plus the armv7l profile runtime (compiler-rt 22.1.8) for the instrumented build |
| Builds | Baseline, AutoFDO and PGO-instrumented builds pass the build lock |
| Correctness | Output identical to the platform FFmpeg on all three inputs |
| Training | First attempt stopped: the board's `/opt` partition ran out of inodes (one training run writes about 3,800 files) |
| Fix | Training output written to RAM (tmpfs), with online profile merging (`%m`). Check: online merging and offline merging of per-process files give identical counts for all 8,306 functions |
| Training result | Three training runs completed; profile sealed |
| PGO-optimized build | Passes the build lock; zero stale-profile warnings; profile use audited; output correct on all three inputs |

## 3. Test Results

| Test | Result |
|---|---|
| Workflow regression suite | **325 / 325 pass** |
| Archived-run replay | Identical |
| New tests this week | Hidden-directory archive verification; profile link check (`llvm.*` reference) with a minimal reproducer; per-step board storage; job-level resource admission |

## 4. New and Changed Features

| Area | Change |
|---|---|
| Launch-time layout | Function-entry recorder for ARM32/Thumb-2; conversion of entry, temporal-PGO and page-fault traces to LLD order lists; relinking frozen inputs with different orderings (byte-identical when the input is the same); cold-launch measurement mode with page-cache control and verification |
| Profile link check | Before linking a profile-guided build, object files are checked for undefined `llvm.*` names; the affected source file and a workaround are reported |
| Board storage | Each step deploys only the files it needs, input media in RAM, space checked per step with a margin |
| Host resources | Job-level memory admission for small builds under a hard memory cap; I/O-pressure protection with process attribution |
| Evidence | Recursive archive enumeration, including hidden directories, with per-file hash verification before board files are removed |
| Workspace maintenance | Removal from an exact, committed manifest; referenced files copied and recorded before removal |

## 5. Development Progress

| Milestone | Content | Status |
|---|---|---|
| M1 | FFmpeg AutoFDO, RPi4 | **Done** (−1.92%) |
| M2a | FFmpeg AutoFDO, RPi5 | **Done** (equivalent) |
| M5 | Automation CLI and operating guide | **Done** |
| M2b | Instrumented PGO, FFmpeg | **RPi5 done** (−1.24% vs baseline). **RPi4:** training done, profile sealed, PGO build verified; measurement next |
| M6 | Launch-time code layout, RPi4 32-bit | **U and A families, AutoFDO confirmation run (A3) and PGO pilot done.** No conflict with AutoFDO; corrected temporal ordering equals the Orderfile. Full PGO family pending |
| M3 | GStreamer | Planned |
| M4 | BOLT on RPi5 | Planned |

## 6. Plan for Next Week

1. **M2b RPi4:** run the PGO performance measurement with the sealed profile.
2. **M6, several launch scenarios (EFL):** test whether temporal ordering, which can merge several applications' launch traces, beats a single Orderfile on a library loaded by most native applications. EFL 1.25.1 already builds with LLVM 22.1.8, its collection build is ready, and the first-frame measurement works on the board. Next: check the collection build on the board and run the multi-scenario experiment (six training and two held-out scenarios).
3. **M6, PGO family:** Orderfile and temporal-PGO ordering on PGO-optimized code, with the order collected on the matching PGO build, plus the steady-state check.
4. **Temporal ordering, remaining improvements:** map functions inlined in the release build to their containing functions, and measure how much of the packed launch code actually executes. The second point shows whether splitting launch functions could go beyond function-level ordering.
5. **PoC report** on launch-time layout, with recommendations by package type.
