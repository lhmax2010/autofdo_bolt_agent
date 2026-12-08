# K4c 留一训练最终分析

有效区块 **6/10**。本次终态 **STOP**。A 为 K-BASE，B 为全量 GCOV，C 为 GCOV-LOO。

第 1–6 区块逐字节匹配此前 GitHub 读回的 SHA。第 7 区块首次尝试与 glibc_optimization 的构建重叠，第二次只等待主机构建锁。两次尝试均未计入。续跑继承连续一次重叠的计数。区块顺序与统计规则见 [42 号登记](42_k4c_registration.md)。

恢复控制器在 2026-12-07T23:48:56.915-08:00 核对共享 SDB。server PID 11788，进程启动时间 Mon Dec  7 23:47:00 2026（PST），本次执行 start-server 次数 0。定向连接 RPi4 后的设备列表如下。

```text
List of devices attached
192.168.108.26:26101	device    	rpi4
```

停止原因 Stop('boot acceptance failed: /home/linhao/Toolchain/development/llvm_autofdo_bolt_agent/temp/kernel-afdo-k0/k4c-resume51-pm/formal/block-07/attempt-03/C')。交还结果 None。

恢复后的 PLAT通过核对，build-id `395733b9c917cb98309b39cc3ec379c03ac36b3f`，boot-id `aec11915-18fe-4a47-9ba4-fa3d021adb36`，UID 5001，perf_event_paranoid=2，governor=schedutil，tryboot=0。cmdline、413 个原有启动文件、完整 FAT 清单（418 项）及只读 p6 两套模块清单（73 和 72 项）一致。

交还时的 PLAT通过核对，build-id `395733b9c917cb98309b39cc3ec379c03ac36b3f`，boot-id `16ac1f60-d40a-484e-be7d-4c17ecd97c73`，UID 5001，perf_event_paranoid=2，governor=schedutil，tryboot=0。cmdline、413 个原有启动文件、完整 FAT 清单（418 项）及只读 p6 两套模块清单（73 和 72 项）一致。

板锁释放于 2026-12-08T00:02:21.584-08:00。

三项 pipe 对比、次要终点与收益保留比例尚无完整登记样本。

本次产生 9 份板端归档，其中 SHA 已核对 9 份，确认已清理板端副本 9 份。

[本次终态](evidence/51-k4c-pm/terminal.json) · [本次收据索引](evidence/51-k4c-pm/archives.json) · [上次中断收据](evidence/51-k4c/terminal.json)

## 第 7 区块 LOO 首臂的主机验收

该臂在 58.14 秒取得新会话并完成板端快照回拉。主机验收程序限时 120 秒，返回码 124，当时未产生 direct-summary，计时没有开始。该次共享锁覆盖 199.0 秒，21 次主机构建检查的 build_seen 为 False。它与此前 glibc 构建重叠作废的尝试分别记录。

按同一程序离线重读原始快照。模块身份匹配 10/10，现场快照的 build-id 为 83febdf98a0379f757dc8db17f4581127adc9913，problems 为 []。 规范化 FDT 相等为 True。 离线复读不补计已结束的区块。主机读盘观测与超时收据已归档。[在线验收](evidence/51-k4c-pm-diagnostics/live-evaluate.json) · [诊断索引](evidence/51-k4c-pm-diagnostics/index.json)。
