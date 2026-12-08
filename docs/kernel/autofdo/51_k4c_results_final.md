# K4c 留一续跑结果

终态 **RECOVERY_REQUIRED**，有效区块 **6/10**。A 为 K-BASE，B 为全量 GCOV，C 为 GCOV-LOO。区块 1、2 沿用原 SHA，原不完整区块不计入。

停止原因：RecoveryRequired('shared SDB listener is unavailable')

交还状态：RecoveryRequired('interrupted board state or archives could not be reconciled')

续跑第 3 区块开始于 2026-12-07T19:55:32.359-08:00，距接受第 2 区块 84.85 小时。

有效区块数不足，三项 pipe 对比、次要终点区间及收益保留比例均未判定。

admission：PLAT 395733b9c917cb98309b39cc3ec379c03ac36b3f，boot-id deb2950b-1c4f-4039-92a2-693f3041accd，UID 5001，governor ['schedutil']，perf_event_paranoid=2，tryboot=0，原文件 413 项、FAT 418 项、只读 p6 模块清单 73 + 72 项通过。

作废尝试
- formal/block-07/attempt-01 — host_build_overlap

formal/block-07/attempt-01 的主机重叠进程来自 /home/linhao/Toolchain/development/glibc_optimization。

[重叠进程、观察时段与命令行](evidence/51-k4c/overlap-sources.json)

主机重启后的核对时间 2026-12-07T23:38:16.459-08:00，板端 TCP 探测返回 0（0 表示可达），共享 SDB 的 26099 监听缺失。 此次接管时已接受 6 个区块。

本轮归档 57 份，SHA 验证 57 份，已确认删除板端归档副本 57 份。

[登记](42_k4c_registration.md) · [归档索引](evidence/51-k4c/receipt-index.json) · [终态](evidence/51-k4c/terminal.json)
