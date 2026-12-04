# M6 A3 · AutoFDO 冲突与修正臂结果

2026-12-04 01:59:34 PST。实际臂集为 A-DEF、A-OF、A-OFH、A-TL、A-TLM、A-BPM。28 号原登记提交为 `40b8613353f6dc19f1a34d2dc99ad499e2ad0e79`。31 号续跑登记 `07e1bbe69f900055c114862fb4b9a884c2d4426f` 在第 2 区块前推送并读回。第 1 区块原始归档的 219 个成员 SHA 全部复核通过，按原顺序入账。

停止阶段为 `timing-exit`。停止原因及终态已归档。

完整 Williams 周期 **13** 个。共核验 **82** 区块，分析使用截止前全部完整周期的 **78** 区块，排除 **4** 区块。技术续跑 **1** 次。

每周期 6 区块。截止后不开新区块。仅完整周期进入分析。

第一周期区块耗时为 241.4, 243.3, 243.7, 244.9, 243.0, 241.5 秒，当时预计 100 区块。

## 启动与稳态

| 对比 | 相对时间 | 99.1667% 同时区间 | 判定 |
| --- | ---: | ---: | --- |
| C1 A-OF / A-DEF | +0.018% | — | 描述性，未做推断 |
| C2 A-OFH / A-DEF | -0.383% | — | 描述性，未做推断 |
| C3 A-OFH / A-OF | +9.034% | — | 描述性，未做推断 |
| C4 A-TLM / A-OF | -0.298% | — | 描述性，未做推断 |
| C5 A-TLM / A-TL | -7.192% | — | 描述性，未做推断 |
| C6 A-BPM / A-DEF | +0.724% | — | 描述性，未做推断 |

板上保持 schedutil、fault-around 4096 B 和预读 128 KiB。频率为观察数据，PMU 未纳入 A3。 最终 oracle 或清理回执未通过时，仅输出完整周期描述值。 稳态后的三库 mincore 统计及其余两两对比在机器可读分析。 [完整模型、区块哈希与描述性结果](evidence/a3-20261204/resumed-results/final-analysis.json) · [控制器终态](evidence/a3-20261204/resumed-results/controller-summary.json)

## 修正臂准入

| 库 | A-OF / A-TLM / A-BPM 启动函数覆盖字节 | TLM/BPM Map |
| --- | --- | --- |
| libavcodec | 247,566 / 247,566 / 247,566 | 通过 / 通过 |
| libavformat | 105,760 / 105,760 / 105,760 | 通过 / 通过 |
| libavutil | 43,548 / 43,548 / 43,548 | 通过 / 通过 |

板上 oracle A-BPM PASS、A-DEF PASS、A-OF PASS、A-OFH PASS、A-TL PASS、A-TLM PASS。

各臂从同一 A-DEF ET_REL 闭包重链接并使用同一剥离命令。每库 PT_LOAD、thunk 和尺寸见原主机回执。两修正臂在未通过各自的门禁时不进入计时。 [主机布局](evidence/a3-20261204/host-gates.json) · [Map 前缀与 BP verbose 一致性](evidence/a3-20261204/startup-prefix-map-audit.json)

| 臂 | 库 | .text B | 运行文件 B | ARM thunk |
| --- | --- | ---: | ---: | ---: |
| A-DEF | libavcodec | 3,372,792 | 4,585,080 | 22 |
| A-DEF | libavformat | 534,476 | 929,384 | 15 |
| A-DEF | libavutil | 403,940 | 742,656 | 11 |
| A-OF | libavcodec | 3,372,760 | 4,585,176 | 22 |
| A-OF | libavformat | 534,428 | 929,256 | 15 |
| A-OF | libavutil | 403,924 | 742,704 | 11 |
| A-OFH | libavcodec | 3,372,792 | 4,585,144 | 22 |
| A-OFH | libavformat | 534,428 | 929,256 | 15 |
| A-OFH | libavutil | 403,940 | 742,736 | 11 |
| A-TL | libavcodec | 3,372,696 | 4,584,984 | 22 |
| A-TL | libavformat | 534,428 | 929,304 | 15 |
| A-TL | libavutil | 403,892 | 742,688 | 11 |
| A-TLM | libavcodec | 3,372,760 | 4,585,176 | 22 |
| A-TLM | libavformat | 534,444 | 929,288 | 15 |
| A-TLM | libavutil | 403,940 | 742,720 | 11 |
| A-BPM | libavcodec | 3,372,696 | 4,585,048 | 22 |
| A-BPM | libavformat | 534,444 | 929,304 | 15 |
| A-BPM | libavutil | 403,940 | 742,704 | 11 |

P 与 Generation 联合族仍暂停，A2 由 A3 取代。主机 `/home` 可用 **223.87 GiB**。二进制原件、profdata、Map 和区块归档留在 WORKDIR。[磁盘](evidence/a3-20261204/resumed-results/df.txt) · [EFL E0](29_efl_e0_feasibility.md) · [初次退出回执](30_a3_results.md) · [续跑登记](31_a3_archive_verifier_resume.md)
