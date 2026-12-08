# K4c 留一训练最终分析

有效区块 **6/10**，终态 **STOP**。A 为 K-BASE，B 为全量 GCOV，C 为 GCOV-LOO。

前六个区块沿用已验收收据。第七区块从第一臂按 42 号锁定顺序重新开始。此前三次尝试和本轮技术重试均独立保存。主机验收时限 600 秒，nice 0、普通 I/O。首次计时前主机技术失败触发整块重试，连续第二次触发停止。仅复用已有共享 SDB 服务。 [42 号登记](42_k4c_registration.md)

停止原因 Stop('two consecutive host-build overlap attempts')。交还结果 None。

恢复后的 PLAT通过核对，build-id `395733b9c917cb98309b39cc3ec379c03ac36b3f`，boot-id `82250ce7-80e7-4e97-9e14-b193c690c643`，UID 5001，perf_event_paranoid=2，governor=schedutil，tryboot=0。cmdline、413 个原有启动文件、完整 FAT 清单（418 项）及只读 p6 两套模块清单（73 和 72 项）一致。

交还时的 PLAT通过核对，build-id `395733b9c917cb98309b39cc3ec379c03ac36b3f`，boot-id `c4756c31-1006-41a4-a18e-4d3c172aac9b`，UID 5001，perf_event_paranoid=2，governor=schedutil，tryboot=0。cmdline、413 个原有启动文件、完整 FAT 清单（418 项）及只读 p6 两套模块清单（73 和 72 项）一致。

板锁释放于 2026-12-08T10:04:09.466-08:00。

三项 pipe 对比、次要终点与收益保留比例尚无完整登记样本。

本轮检测到 UID 0 偏离 0 次，五分钟复核后准予重试 0 次，整区块技术作废 2 次。前次开工窗口另有一次偏离。

本次产生 9 份板端归档，其中 SHA 已核对 9 份，确认已清理板端副本 9 份。

[本次终态](evidence/51-k4c-night/terminal.json) · [本次收据索引](evidence/51-k4c-night/archives.json) · [上次中断收据](evidence/51-k4c/terminal.json)

## 主机构建重叠

- formal/block-07/attempt-04，采样时段 2026-12-08T17:40:47.475035+00:00 至 2026-12-08T17:42:12.226581+00:00（UTC）。进程工作目录 /home/linhao/Toolchain/development/glibc_optimization/temp/task5/glibc-source，命令摘录 /usr/bin/gbs、/usr/bin/perl /usr/bin/depanneur --arch=armv7l --threads=1 --spec=glibc.spec。
- formal/block-07/attempt-05，采样时段 2026-12-08T17:52:42.671347+00:00 至 2026-12-08T18:00:23.558305+00:00（UTC）。进程工作目录 /home/linhao/Toolchain/development/glibc_optimization/temp/task3d/gbs-gcc/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild、/home/linhao/Toolchain/development/glibc_optimization/temp/task5/glibc-source，命令摘录 /usr/bin/gbs build、/usr/bin/perl /usr/bin/depanneur --arch=armv7l --threads=1、rpmbuild。

[进程、时间和主机原始 argv 收据 SHA](evidence/51-k4c-night/host-overlap.json)
