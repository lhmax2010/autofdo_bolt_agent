# M6 L3 · P1 续跑报告

P1 保留前 9 个核验区块，从第 10 区块开始续跑。共完成 24/24 区块、216 轮，逐文件核对 2,232 个拉回文件，计时前后 oracle、平台和清理终态均通过。技术重试 0。 [区块与归档 SHA](evidence/p1-complete-20261203/verified-complete-blocks.json) · [计时后 oracle](evidence/p1-complete-20261203/post-P1-oracle-results.json) · [板上终态](evidence/p1-complete-20261203/final-state.json) · [控制器终态](evidence/p1-complete-20261203/terminal.json)

## 区块间断点

以下间隔超过一分钟，完整边界时间见区块收据。S3 在原第 9 区块与续跑第 10 区块之间使用板锁。

| 区块边界 | 释放 | 再取得 |
| --- | --- | --- |
| 4 → 5 | 2026-12-02 22:50:24 PST | 2026-12-03 00:20:35 PST |
| 8 → 9 | 2026-12-03 00:23:21 PST | 2026-12-03 02:23:24 PST |
| 9 → 10 | 2026-12-03 02:24:12 PST | 2026-12-03 05:05:53 PST |

## 描述性联合模型

区间为双侧 99.1667%，实用界为 ±3%。估计为相对 DEF 的时间变化，负值表示用时减少。 [联合模型结果](evidence/p1-complete-20261203/formal-analysis.json)

| 场景 | 对比 | 相对时间 | 调整 t 区间 | 判定 |
| --- | --- | ---: | ---: | --- |
| ToS 单帧 | P1-BP / P1-DEF | -11.700% | [-13.111%, -10.265%] | 更快 |
| ToS 单帧 | P1-TL / P1-DEF | -10.702% | [-12.130%, -9.252%] | 更快 |
| ToS 60 帧 | P1-BP / P1-DEF | -2.430% | [-3.236%, -1.618%] | 不确定 |
| ToS 60 帧 | P1-TL / P1-DEF | -2.320% | [-3.127%, -1.507%] | 不确定 |
| Sintel 保留输入 | P1-BP / P1-DEF | -11.944% | [-13.721%, -10.131%] | 更快 |
| Sintel 保留输入 | P1-TL / P1-DEF | -11.970% | [-13.747%, -10.157%] | 更快 |

## F 机制诊断

ToS 单帧中，BP 和 TL 各三次。每次目标库可执行页计数均为 libavcodec 75、libavformat 29、libavutil 13。既有 P1-DEF 的 10 次 F 使用 BBB 60 帧，按原任务保留。页计数只作机制观察。 [F 页记录](evidence/p1-complete-20261203/native-f-diagnostics.json)

P 的 48 小时窗口从 2026-12-03 05:20:32 PST 起算，截止 2026-12-05 05:20:32 PST。P1 的计时和 F 结果为描述性结果。P 的 C5 与 C6 仍受 S5 和 §6.2 入场门禁约束。 [截止收据](evidence/p1-complete-20261203/p-family-deadline.json)
