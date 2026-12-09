# K4c 留一训练最终分析

有效区块 **9/10**，终态 **STOP**。A 为 K-BASE，B 为全量 GCOV，C 为 GCOV-LOO。

本轮保留七个有效区块，第八区块从第一臂 C（留一）重新开始，使用第三个尝试目录。详细断开、恢复和早期作废记录见下方历史。


停止原因 Stop('two consecutive host-build overlap attempts')。交还结果 None。

恢复后的 PLAT通过核对，build-id `395733b9c917cb98309b39cc3ec379c03ac36b3f`，boot-id `7d258937-655e-467f-879c-e9cba487d4c0`，UID 5001，perf_event_paranoid=2，governor=schedutil，tryboot=0。cmdline、413 个原有启动文件、完整 FAT 清单（418 项）及只读 p6 两套模块清单（73 和 72 项）一致。

交还时的 PLAT通过核对，build-id `395733b9c917cb98309b39cc3ec379c03ac36b3f`，boot-id `6e548284-8cc0-474d-9054-46e7dcb2f01d`，UID 5001，perf_event_paranoid=2，governor=schedutil，tryboot=0。cmdline、413 个原有启动文件、完整 FAT 清单（418 项）及只读 p6 两套模块清单（73 和 72 项）一致。

板锁释放于 2026-12-09T04:26:43.538-08:00。

三项 pipe 对比、次要终点与收益保留比例尚无完整登记样本。

本轮检测到 UID 0 偏离 0 次，五分钟复核后准予重试 0 次，整区块技术作废 3 次。前次开工窗口另有一次偏离。

本次产生 54 份板端归档，其中 SHA 已核对 54 份，确认已清理板端副本 54 份。

[本次终态](evidence/51-k4c-dec09-reconnected/terminal.json) · [本次收据索引](evidence/51-k4c-dec09-reconnected/archives.json) · [上次交还收据](evidence/51-k4c-night/terminal.json)

## 主机构建重叠

- formal/block-08/attempt-03，采样时段 2026-12-09T08:50:55.382856+00:00 至 2026-12-09T08:51:05.401373+00:00（UTC）。进程工作目录 /work，命令摘录 rpmbuild。
- formal/block-10/attempt-01，采样时段 2026-12-09T10:55:49.823413+00:00 至 2026-12-09T11:05:32.997624+00:00（UTC）。进程工作目录 /home/linhao/lss/LLD_Optimization、/home/linhao/lss/LLD_Optimization/experiments/dali3_multiopt_2026_12_09、unavailable，命令摘录 /usr/bin/gbs build、/usr/bin/gbs build --threads=1、/usr/bin/perl /usr/bin/depanneur --arch=armv7l --threads=1 --spec=dali-adaptor.spec。
- formal/block-10/attempt-02，采样时段 2026-12-09T12:02:07.422336+00:00 至 2026-12-09T12:05:21.704306+00:00（UTC）。进程工作目录 unavailable，命令摘录 /usr/bin/perl /usr/bin/depanneur --arch=armv7l --threads=1 --spec=dali-adaptor.spec、rpmbuild。

[进程、时间和主机原始 argv 收据 SHA](evidence/51-k4c-dec09-reconnected/host-overlap.json)

## 前次记录与复核历史

# K4c 留一训练最终分析

有效区块 **7/10**，终态 **RECOVERY_REQUIRED**。A 为 K-BASE，B 为全量 GCOV，C 为 GCOV-LOO。

前六个区块沿用已验收收据。第七区块从第一臂按 42 号锁定顺序重新开始。12 月 8 日上午第 4、5 次尝试均因主机构建重叠作废。本轮从第 6 次尝试开始，保留历史收据。主机验收时限 600 秒，nice 0、普通 I/O。首次计时前主机技术失败触发整块重试，连续第二次触发停止。仅复用已有共享 SDB 服务。 [42 号登记](42_k4c_registration.md)

停止原因 RecoveryRequired('invalid identity: []')。交还结果 RecoveryRequired("RPi4 identity unavailable during recovery: ''")。

恢复后的 PLAT通过核对，build-id `395733b9c917cb98309b39cc3ec379c03ac36b3f`，boot-id `c4756c31-1006-41a4-a18e-4d3c172aac9b`，UID 5001，perf_event_paranoid=2，governor=schedutil，tryboot=0。cmdline、413 个原有启动文件、完整 FAT 清单（418 项）及只读 p6 两套模块清单（73 和 72 项）一致。

三项 pipe 对比、次要终点与收益保留比例尚无完整登记样本。

本轮检测到 UID 0 偏离 0 次，五分钟复核后准予重试 0 次，整区块技术作废 1 次。前次开工窗口另有一次偏离。

本次产生 24 份板端归档，其中 SHA 已核对 24 份，确认已清理板端副本 24 份。

[本次终态](evidence/51-k4c-restored/terminal.json) · [本次收据索引](evidence/51-k4c-restored/archives.json) · [上次交还收据](evidence/51-k4c-night/terminal.json)

## 主机构建重叠

- formal/block-08/attempt-01，采样时段 2026-12-09T05:31:38.945590+00:00 至 2026-12-09T05:32:40.021413+00:00（UTC）。进程工作目录 /home/linhao/lss/gerrit-check/review-363417/dec08-src，命令摘录 /usr/bin/gbs build、/usr/bin/perl /usr/bin/depanneur --arch=aarch64 --threads=6 --spec=team-application.spec、/usr/bin/perl /usr/bin/depanneur --arch=armv7l --threads=6 --spec=team-application.spec。

[进程、时间和主机原始 argv 收据 SHA](evidence/51-k4c-restored/host-overlap.json)

## 12 月 8 日 23:47 PST　定向连接恢复，PLAT 复核停在 boot-id

22:49:22 PST，第 8 区块第二次尝试在 C 臂切换前读取身份失败。预检与随后交还检查都返回以下两行：

```text
error: target not found
error: serial number '192.168.108.26:26101' wrong
```

PM 通报 RPi4 已重新连接，断开原因未提供。23:47:40 PST，定向 connect 返回 `is already connected`，读到登记序列号 `100000004694d889`。这是本次首次证实连接可用的时间，实际恢复时刻未知。

23:47:49 PST，PLAT 的 kernel notes SHA 与登记 build-id `395733b9c917cb98309b39cc3ec379c03ac36b3f` 的归档一致；uname -r 为 `6.12.80-arm-rpi4-v7l`，UID 5001，tryboot=0，governor 为 schedutil，perf_event_paranoid=2，cmdline SHA 与登记值一致。boot-id 为 `7d258937-655e-467f-879c-e9cba487d4c0`，与断开前 21:32:40 的最后一次 PLAT 收据相同，未满足 PM 本次要求的新 boot-id。按不一致即停止的规定，保留 `RECOVERY_REQUIRED` 和原板锁。此次核对停于提权前，启动文件与 p6 清单未复查。K4c 保留 7/10 个有效区块，第 8 区块未重新计时；K5b 仍待入场。

[本次门禁收据](evidence/51-dec08-2347-recovery/gate.json) · [定向连接](evidence/51-dec08-2347-recovery/connect.stdout) · [当前身份](evidence/51-dec08-2347-recovery/identity.stdout) · [断开前 PLAT](evidence/51-dec08-2347-recovery/previous-platform.json) · [切换前错误](evidence/51-dec08-2347-recovery/pre-switch.stderr) · [交还错误](evidence/51-dec08-2347-recovery/handoff.stderr)

## 12 月 9 日　PM 对 22:49 断开的裁定

12 月 8 日 21:32:40 与 23:47:49 的 boot-id 同为 `7d258937-655e-467f-879c-e9cba487d4c0`，板子在断开期间未重启。PM 判定为 SDB 连接层断开，具体来源不明。23:47:40 已核对登记序列号。按修订后的 42 号登记继续完整清单核对。

## 12 月 9 日　解除恢复状态

2026-12-09T00:06:03.943-08:00，登记板在原板锁下通过复核。boot-id 为 `7d258937-655e-467f-879c-e9cba487d4c0`，PLAT build-id 为 `395733b9c917cb98309b39cc3ec379c03ac36b3f`，root off 后 UID 为 5001。完整 FAT 清单 418 项与第 8 区块上一次 A 臂切换读回一致，含原有 413 个文件；p6 只读，两套模块清单逐文件一致（PLAT 73 项、K-BASE 72 项）。保留已接受的 7 个区块。[核对收据](evidence/51-dec09-clear/passed.json)
