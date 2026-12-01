# AutoFDO / PGO Workflow: Weekly Report

Week of 2026-11-23 to 2026-11-27 (status as of 2026-11-28)

## 1. Summary

- **The workflow is complete for AutoFDO on two boards.** One command runs the whole chain: build, deploy, profile collection, conversion, optimized rebuild, paired measurement and report. It supports RPi4 (armv7l Thumb-2) and RPi5 (aarch64).
- **Demo results:** FFmpeg decoding is **1.92% faster** with AutoFDO on RPi4 and **unchanged** on RPi5. Both results passed all publication gates.
- **The operating guide and automation CLI (M5) are finished.** Two independent cold-start tests from a fresh checkout passed, one of them on a separate server.
- **Instrumented PGO (M2b) is measured on RPi5.** FFmpeg decoding is **1.24% faster than the baseline** and **1.33% faster than AutoFDO** on the primary clip. The improvement is statistically clear (the whole 95% CI is below zero), but the CI is not entirely beyond the pre-registered 1% margin, so the formal verdict is inconclusive. On this core, exact counts help where AutoFDO sampling did not.

## 2. Demo Results (FFmpeg H.264 decode, single thread)

| Board | Method | Test input | Decode wall time | 95% CI | Verdict |
|---|---|---|---:|---|---|
| RPi4 (Cortex-A72, Thumb-2) | AutoFDO | Tears of Steel 720p (primary) | **−1.92%** | −2.35% … −1.45% | faster |
| | | Sintel 1080p (secondary) | **−1.49%** | −1.86% … −1.19% | faster |
| RPi5 (Cortex-A76, aarch64) | AutoFDO | Tears of Steel 720p (primary) | +0.12% | −0.16% … +0.40% | equivalent |
| | | Sintel 1080p (secondary) | +0.16% | −0.26% … +0.69% | equivalent |

Both experiments: no flagged or missing runs, no technical retries, identical CPU frequency for both builds, decoder output identical to the platform FFmpeg before and after timing, `publishable = true`.

**Instrumented PGO (M2b), RPi5:**

| Comparison | Test input | N | Decode wall time | 95% CI | Verdict |
|---|---|---:|---:|---|---|
| PGO vs baseline | Tears of Steel 720p (primary) | 30 | **−1.24%** | −1.98% … −0.50% | inconclusive |
| | Sintel 1080p (secondary) | 17 | **−1.19%** | −1.87% … −0.43% | inconclusive |
| PGO vs AutoFDO | Tears of Steel 720p | 24 | **−1.33%** | −2.03% … −0.61% | inconclusive |
| | Sintel 1080p | 40 | **−1.38%** | −1.87% … −0.88% | inconclusive |

111 paired blocks in total. Verdict rule: "faster" requires the whole CI below −1%. All four CIs are below zero but cross −1%. All 18 correctness checks passed; no flagged runs, imbalance or technical retries; temperature 38.6–45.8 °C; frequency difference below 0.002%; `publishable = true`.

Mechanism counters (Tears of Steel, 5 runs per variant, median paired change):

| Event | PGO vs baseline | PGO vs AutoFDO |
|---|---:|---:|
| Cycles | −1.68% | −1.09% |
| Instructions | **−5.59%** | −2.77% |
| L1 I-cache refills | +41.3% | −9.77% |
| L1 I-TLB refills | **−24.1%** | −16.6% |
| Branch mispredictions | +0.46% | −0.56% |
| Front-end stalls | −4.56% | **−10.3%** |

PGO removes 5.6% of the executed instructions and a quarter of the I-TLB misses. The wide A76 tolerates the higher I-cache refill count, so the net result is about 1.2% faster.

**Interpretation (AutoFDO):** the profile is applied on both boards, with similar code coverage (54–60% of samples in C code, 30–38% in hand-written NEON assembly). The gain depends on the core. The small A72 running compact Thumb-2 code is sensitive to code layout and branch behaviour; the wide out-of-order A76 absorbs these effects. TV-class SoCs with smaller cores are where AutoFDO pays off.

## 3. Test Results

| Test | Result |
|---|---|
| Workflow regression suite | **276 / 276 pass** (portable distribution: 273 pass, 3 skipped because they need archived project data) |
| M1 archived-run replay (scripts, commands, paths, receipt fields) | **48 / 48** identical |
| Fresh-checkout acceptance of the portable distribution (no project data available) | Pass: setup, `doctor`, `explain` for all 9 stages, example reports, `init` and dry-run |
| Independent cold-start test 1 (separate server, fresh checkout, operating guide only) | Pass: check, explain and drafting completed; no safety rule broken |
| Independent cold-start test 2 (same host, fresh checkout outside the project) | Pass for check and explain; drafting blocked only by missing test media, which led to a packaged media set |
| PGO path (M2b, RPi5) | Builds and build lock pass; profile sealed; consumption audit passes; 18 / 18 correctness checks identical to the platform FFmpeg; measurement and mechanism counters sealed, `publishable = true` |

## 4. Supported Features

| Area | Feature |
|---|---|
| Methods | AutoFDO from IP sampling (`cycles`, no branch stack); instrumented PGO (`-fprofile-generate` / `-fprofile-use`) |
| Boards | RPi4 armv7l (Thumb-2), RPi5 aarch64; per-board profiles for paths, tools, telemetry and CPU pinning |
| Packages | Package profiles (FFmpeg included); training, tuning and test inputs separated and checked by SHA |
| Commands | `init`, `run` (resumable), `run --dry-run`, `--stop-after <stage>`, `status`, `--redo <stage>`, `explain <stage>`, `doctor [--job]` |
| Stages | preflight → build → deploy → collect → convert → rebuild → measure → report, plus restore (cleanup) |
| Build lock | All variants from the same source, spec, toolchain and frozen dependency repository; per-object command comparison; byte-identical baseline rebuild |
| Consumption proof | Applied-sample records (AutoFDO); profile-mismatch warnings and hot-code changes (PGO) |
| Correctness | Independent oracle: decoder output compared with the platform FFmpeg before training and before and after timing |
| Measurement | Pre-registered paired AB/BA blocks, pilot-based N, block bootstrap, four verdicts (faster / slower / equivalent / inconclusive), telemetry flags, imbalance rule, frequency check |
| Safety | Board identity asserted before every action; cleanup journal with automatic restore; `/opt/afdo_agent` only; no RPM installs on the board; targeted reconnect only |
| Host coordination | Reader/writer host lock (exclusive for builds, shared so timing on different boards can run together); resource gates (memory, load, disk, I/O pressure); capped build units; streaming evidence sealing for large runs (about 1 M files within a 1 GiB memory cap) |
| Exit codes | 0 success, 1 error, 2 gate, 3 identity, 4 environment, 5 correctness, 6 board-unreachable, 7 recovery-required, 8 lock-timeout, 64 usage, 130 user-abort |
| Portability | Self-contained distribution (code, guide, examples, tests); packaged test media (three clips, CC BY 3.0) checked by SHA; Python 3.11+ detection; `doctor` host check |
| Operating guide | `skills/afdo-workflow/SKILL.md`: approval rules, input locations, field reference, version table, result interpretation |

## 5. Development Progress

| Milestone | Content | Status |
|---|---|---|
| M1 | FFmpeg AutoFDO, RPi4 | **Done** (−1.92%) |
| M2a | FFmpeg AutoFDO, RPi5 | **Done** (equivalent) |
| M5 | Automation CLI and operating guide | **Done**, including a portable distribution and packaged test media |
| M2b | Instrumented PGO, FFmpeg, both boards | **RPi5 done** (−1.24% vs baseline, −1.33% vs AutoFDO; formally inconclusive at the 1% margin). **RPi4 next** |
| M3 | GStreamer | Planned |
| M4 | BOLT on RPi5 (FFmpeg, one library first) | Planned |

M2b details so far (RPi5):
- **Profile runtime:** compiler-rt 22.1.8 (raw profile format v10), used only by the instrumented build.
- **Training:** 18 profile files from 3 runs, merged to an indexed profile.
- **Coverage:** 211 functions in `libavcodec` and 83 in `libavutil` have counts.
- **Audit:** 0 out-of-date warnings in the target libraries; all top-20 functions have profile data; hot objects changed.

## 6. Plan for Next Week

1. Run M2b on RPi4 (armv7l Thumb-2), where AutoFDO already gave −1.92%, to see whether exact counts add to it.
2. Compare the mechanism counters of AutoFDO and PGO on both boards, to confirm why the gain differs between the A72 and the A76.
3. Start M3 (GStreamer) or M4 (BOLT on RPi5), depending on HQ priority.
