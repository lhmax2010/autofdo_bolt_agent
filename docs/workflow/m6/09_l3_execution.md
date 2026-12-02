# M6 L3 · A 与 P1 执行记录

按已推送并读回的 L3 参数包开始。M2b RPi4 在 S1 停止，无通过 §6.2 的封存 profdata。P 族不入场，C5 与 C6 为未运行。 [参数封存](08_l2_sensitivity_l3_seal.md) · [M2b 停点](../m2b/09_rpi4_io_stop.md) · [门禁记录](evidence/l3-20261202/startup-gate.json)

## 主机执行

本次 FFmpeg job 的内存启动门槛为 10 GiB，cgroup 硬上限 6 GiB。I/O 启动门槛保持低于 20%，运行中保护生效。P1_PGOGEN 两次等待后于 05:48 PST 正式复查通过（I/O full avg60 为 9.24%）。本轮未应用临时 I/O 豁免。

| 变体 | 退出码 | 实际启动 PST | 总秒数 | cgroup 峰值 GiB | BUILD 自动回收字节 |
| --- | ---: | --- | ---: | ---: | ---: |
| A_DEF | 0 | 05:22:24 | 171.0 | 1.888 | 308961280 |
| C_A | 0 | 05:25:18 | 175.5 | 1.801 | 309661696 |
| P1_PGOGEN | 0 | 05:48:20 | 1394.3 | 1.943 | 342913024 |

[逐构建摘要](evidence/l3-20261202/host-build-summary.json) · [原件索引](evidence/l3-20261202/raw-index.json)

## 板上状态与结果

实机采集已核对拉回清单，共 110 个文件。
采集收尾 UID 5001，RPM 1233，清理待办 2，现场错误 2。

采集脚本把 HOME 指向本轮输出目录，perf 在其中创建隐藏的 .debug build-id 缓存。首轮拉回清单的 shell 通配只匹配可见文件，删除可见文件后的 rmdir 因此失败。故障时未强删目录。
停止后仅做清理恢复。隐藏缓存的 89 个清单项已全部拉回并复核，普通文件核对 SHA，链接核对目标且不跟随。已核对两个归档后删除板上本轮目录。最终 UID 5001，调速器 schedutil，RPM 1233，平台原值 4096/128，清理待办 0，板锁与主机锁均已释放。 [原始失败](evidence/l3-20261202/board-collection.log) · [缓存已验证拉回](evidence/l3-20261202/post-stop-cache-verified-pull.json) · [最终清理](evidence/l3-20261202/post-stop-reconciliation.json)

## 停点

停在 board-collection，退出码 1。

> afdo_wf.common.GateError: L3 collection cleanup unverified
实机收集包含 10 份入口记录、70 份时序采集原始 profile 与 10 次 A-DEF F 的三类原件。P1 profdata 尚未合并封存，P1-DEF 未构建，正式 L3 计时与 C4 稳态均未开始。

BCa 覆盖检查未通过（59/1,000），仅作附注。L3 的页数模型与研究字节门禁停用。
