# K4c 留一训练最终分析

有效区块 **6/10**，终态 **STOP**。A 为 K-BASE，B 为全量 GCOV，C 为 GCOV-LOO。

前六个区块沿用已验收收据。第七区块锁定顺序为 C、A、B。本次在开工门禁退出，未发出候选 tryboot，未新增第七区块的计时尝试。主机验收时限 600 秒，nice 0、普通 I/O。首次计时前主机技术失败触发整块重试，连续第二次触发停止。仅复用已有共享 SDB 服务。 [42 号登记](42_k4c_registration.md)

停止原因 Stop("PLAT temperature probe status 0, '' / ''")。PLAT 终态复核通过。

恢复后的 PLAT通过核对，build-id `395733b9c917cb98309b39cc3ec379c03ac36b3f`，boot-id `15c5365b-43dc-4c72-8e0b-a1fec3297756`，UID 5001，perf_event_paranoid=2，governor=schedutil，tryboot=0。cmdline、413 个原有启动文件、完整 FAT 清单（418 项）及只读 p6 两套模块清单（73 和 72 项）一致。

交还时的 PLAT通过核对，build-id `395733b9c917cb98309b39cc3ec379c03ac36b3f`，boot-id `82250ce7-80e7-4e97-9e14-b193c690c643`，UID 5001，perf_event_paranoid=2，governor=schedutil，tryboot=0。cmdline、413 个原有启动文件、完整 FAT 清单（418 项）及只读 p6 两套模块清单（73 和 72 项）一致。

板锁释放于 2026-12-08T09:22:35.720-08:00。

三项 pipe 对比、次要终点与收益保留比例尚无完整登记样本。

本次产生 1 份板端归档，其中 SHA 已核对 1 份，确认已清理板端副本 1 份。

[本次终态](evidence/51-k4c-dec08/terminal.json) · [本次收据索引](evidence/51-k4c-dec08/archives.json) · [上次中断收据](evidence/51-k4c/terminal.json)

## 开工窗口与终态的核对

PM 于 09:16 PST 通知恢复。先在板锁外核对 PLAT，09:18:10.174 PST 取得独占锁，锁内再次核对。入场的 UID 为 5001。开工窗口取得 19 个读数，跨度 180.01 秒；温度为 54.043–55.504 °C。09:21:24 的温度命令退出码为 0，输出为空；它在读取温度前先检查 UID 等条件。紧接着对同一板序列号和 PLAT 映像再次读取，实测 UID 为 **0**。谁切换了 UID，现有收据无法确定。此时尚未进入候选启动或主机 600 秒验收程序。控制器按平台状态门禁停止，对六个已接受区块的统计不作最终判定。[开工采样](evidence/51-k4c-dec08-window/samples.jsonl) · [独立 UID 读数](evidence/51-k4c-dec08-window/observed-identity.txt)

恢复流程首先确认 root off 后 UID 为 5001。普通重启后 63.875 秒取得首条会话，最终核对通过并于 09:22:35.720 PST 释放板锁。归档已回拉并核对 SHA、删除本轮板端副本。/opt 入场与交还可用 inode 分别为 70,464、70,464，可用字节分别为 661,561,344、656,044,032。[归档清理索引](evidence/51-k4c-dec08/archives.json) · [交还复核](evidence/51-k4c-dec08/handoff-platform/passed.json)
