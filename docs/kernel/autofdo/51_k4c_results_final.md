# K4c 留一训练最终分析

有效区块 **6/10**，终态 **STOP**。A 为 K-BASE，B 为全量 GCOV，C 为 GCOV-LOO。

前六个区块沿用已验收收据。第七区块从第一臂按 42 号锁定顺序重新开始。此前三次尝试和本轮技术重试均独立保存。主机验收时限 600 秒，nice 0、普通 I/O。首次计时前主机技术失败触发整块重试，连续第二次触发停止。仅复用已有共享 SDB 服务。 [42 号登记](42_k4c_registration.md)

停止原因 Stop("PLAT temperature probe status 0, '' / ''")。交还结果 None。

恢复后的 PLAT通过核对，build-id `395733b9c917cb98309b39cc3ec379c03ac36b3f`，boot-id `15c5365b-43dc-4c72-8e0b-a1fec3297756`，UID 5001，perf_event_paranoid=2，governor=schedutil，tryboot=0。cmdline、413 个原有启动文件、完整 FAT 清单（418 项）及只读 p6 两套模块清单（73 和 72 项）一致。

交还时的 PLAT通过核对，build-id `395733b9c917cb98309b39cc3ec379c03ac36b3f`，boot-id `82250ce7-80e7-4e97-9e14-b193c690c643`，UID 5001，perf_event_paranoid=2，governor=schedutil，tryboot=0。cmdline、413 个原有启动文件、完整 FAT 清单（418 项）及只读 p6 两套模块清单（73 和 72 项）一致。

板锁释放于 2026-12-08T09:22:35.720-08:00。

三项 pipe 对比、次要终点与收益保留比例尚无完整登记样本。

本次产生 1 份板端归档，其中 SHA 已核对 1 份，确认已清理板端副本 1 份。

[本次终态](evidence/51-k4c-dec08/terminal.json) · [本次收据索引](evidence/51-k4c-dec08/archives.json) · [上次中断收据](evidence/51-k4c/terminal.json)
