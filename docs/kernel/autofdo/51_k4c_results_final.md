# K4c 留一训练最终分析

有效区块 **6/10**，终态 **RECOVERY_REQUIRED**。A 为 K-BASE，B 为全量 GCOV，C 为 GCOV-LOO。

前六个区块沿用已验收收据。第七区块从第一臂按 42 号锁定顺序重新开始。12 月 8 日上午第 4、5 次尝试均因主机构建重叠作废。本轮从第 6 次尝试开始，保留历史收据。主机验收时限 600 秒，nice 0、普通 I/O。首次计时前主机技术失败触发整块重试，连续第二次触发停止。仅复用已有共享 SDB 服务。 [42 号登记](42_k4c_registration.md)

停止原因 Stop('directed SDB connection to RPi4 unavailable')。交还结果 UnboundLocalError("cannot access local variable 'ref' where it is not associated with a value")。

三项 pipe 对比、次要终点与收益保留比例尚无完整登记样本。

本轮检测到 UID 0 偏离 0 次，五分钟复核后准予重试 0 次，整区块技术作废 0 次。前次开工窗口另有一次偏离。

本次产生 0 份板端归档，其中 SHA 已核对 0 份，确认已清理板端副本 0 份。

[本次终态](evidence/51-k4c-evening/terminal.json) · [本次收据索引](evidence/51-k4c-evening/archives.json) · [上次交还收据](evidence/51-k4c-night/terminal.json)
