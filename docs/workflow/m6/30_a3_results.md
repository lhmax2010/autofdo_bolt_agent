# M6 A3 · 正式结果

共验收 **82 个区块**，其中 **13 个完整 Williams 周期、78 个区块**进入分析。第 79–82 区块属于未完成的第 14 周期。第 83 区块中断，第 84 区块未开始。技术续跑一次。

PM 于 01:44 PST 按已完成周期数决定在第 84 区块后停止，28a 于 01:45 PST 推送并读回。01:58:49 PST，目标设备失联，控制器在第 83 区块以 75 退出。第二次异常退出先触发了原有停止条件。第一次异常来自归档成员 SHA 校验器，第 1 区块原件复核通过后从第 2 区块续跑。[28a 截止裁定](28a_a3_cycle_cutoff.md) · [31 号续跑登记](31_a3_archive_verifier_resume.md)

A3 已释放主机板锁。终态复核通过，UID 5001、schedutil、fault-around 4096 B、预读 128 KiB，清理待办和错误均为零。 [交接与恢复回执](evidence/a3-20261204/cutoff-final/handoff.json)

## 启动与稳态

六臂计时后 oracle 通过，使用登记的联合模型和 Bonferroni /6 区间。 正数代表候选臂耗时增加。

| 对比 | 终点 | 相对时间 | 99.1667% 同时区间 | 判定 |
| --- | --- | ---: | ---: | --- |
| C1 A-OF / A-DEF | 稳态 | +0.018% | -0.260% 至 +0.298% | 1% 非劣成立 |
| C2 A-OFH / A-DEF | 稳态 | -0.383% | -0.661% 至 -0.105% | 1% 非劣成立 |
| C3 A-OFH / A-OF | ToS 单帧冷启动 | +9.034% | +7.783% 至 +10.300% | 不确定 |
| C4 A-TLM / A-OF | ToS 单帧冷启动 | -0.298% | -1.442% 至 +0.860% | ±3% 等价 |
| C5 A-TLM / A-TL | ToS 单帧冷启动 | -7.192% | -8.257% 至 -6.115% | 更快 |
| C6 A-BPM / A-DEF | 稳态 | +0.724% | +0.443% 至 +1.005% | 不确定 |

第一周期六个区块耗时 241.4、243.3、243.7、244.9、243.0、241.5 秒。按当时的 03:00 截止估计共 100 个区块。其余两两对比与稳态后三库 mincore 见机器可读分析。PMU 包装器未在登记前通过验证，本轮未采集 PMU。[完整分析](evidence/a3-20261204/cutoff-final/analysis.json)

## 修正臂与布局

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

主机 `/home` 可用 208.58 GiB。本轮未执行主机磁盘清理。[EFL E0](29_efl_e0_feasibility.md)

<details>
<summary>2026-12-03 首次退出时的历史报告</summary>

# M6 A3 · AutoFDO 冲突与修正臂结果

2026-12-03 20:12:25 PST。实际臂集为 A-DEF、A-OF、A-OFH、A-TL、A-TLM、A-BPM。28 号登记提交为 `40b8613353f6dc19f1a34d2dc99ad499e2ad0e79`，在第一轮计时前读回。

停止阶段为 `timing-gate`。停止原因及终态已归档。

完整 Williams 周期 **0** 个。共核验 **0** 区块，分析使用截止前全部完整周期的 **0** 区块，排除 **0** 区块。技术续跑 **0** 次。

每周期 6 区块。截止后不开新区块。仅完整周期进入分析。



## 启动与稳态

| 对比 | 相对时间 | 99.1667% 同时区间 | 判定 |
| --- | ---: | ---: | --- |
| C1 | — | — | 未执行 |
| C2 | — | — | 未执行 |
| C3 | — | — | 未执行 |
| C4 | — | — | 未执行 |
| C5 | — | — | 未执行 |
| C6 | — | — | 未执行 |

板上保持 schedutil、fault-around 4096 B 和预读 128 KiB。频率为观察数据，PMU 未纳入 A3。 最终 oracle 或清理回执未通过时，仅输出完整周期描述值。 [完整模型、区块哈希与描述性结果](evidence/a3-20261204/results/final-analysis.json) · [控制器终态](evidence/a3-20261204/results/controller-summary.json)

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

P 与 Generation 联合族仍暂停，A2 由 A3 取代。主机 `/home` 可用 **288.66 GiB**。二进制原件、profdata、Map 和区块归档留在 WORKDIR。[磁盘](evidence/a3-20261204/results/df.txt) · [EFL E0](29_efl_e0_feasibility.md)

</details>
