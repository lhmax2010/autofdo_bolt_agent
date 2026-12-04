# K4c 空间故障恢复与 RPi4 交还

**PLAT 终态复核通过，RPi4 独占锁已于 05:32:02.178 PST 释放。** 本轮只做恢复。

## 故障定位

普通重启后，在同一个 PLAT boot-id 下从主机保存了全部挂载点的 `df -ah`、`df -ai` 和精确的 KiB 数。启动 FAT 临时只读挂载，p6 保持只读。只有 ext4 的 `/dev/mmcblk0p3`（`/opt`）耗尽 inode，90,112 个全部分配，但两次只读采集时分别有 246,064 和 246,052 KiB 空闲。创建模块标识和回程取证目录均需要新 inode，因此两次都返回 ENOSPC。[清理前挂载点与 FAT](evidence/46-k4c/df-before.txt) · [原始错误](evidence/45-k4c-stop-details/storage-stop.json)

| 文件系统 | 开始时可用块空间 | 可用 inode |
| --- | ---: | ---: |
| rootfs，p2 | 1.9 GiB | 176,172 |
| /opt，p3 | 240.29 MiB | 0 |
| /tmp，tmpfs | 1.9 GiB | 177,950 |
| /dev/shm，tmpfs | 1.9 GiB | 177,968 |
| /opt/usr，p5，单独挂载 | 111 GiB | 13,278,044 |
| /usr/lib/modules，p6 | 7.4 MiB | 7,812 |
| boot_a，p1，FAT | 1,445,888 B | FAT 不提供此计数 |

在 p3 上对系统只取 `/opt` 的单文件系统总量 1,059,696 KiB。项目私有树 `/opt/afdo_agent` 为 992,388 KiB、89,244 个不同 inode，占 p3 inode 总数 99.04%。其中 `k1f-1/boots` 占 458,832 KiB，含 73,749 个普通文件和 10,727 个目录。目录排行按分配的 KiB 排序，父子项包含关系不能相加，文件排行按逻辑字节排序。[目录前 30 与处置](evidence/46-k4c/top30.tsv) · [文件前 30](evidence/46-k4c/largest-files.tsv) · [inode 归属与原始数据索引](evidence/46-k4c/inode-attribution.json)

| boots 下的任务 | 下属 inode 数 | 本轮处置 |
| --- | ---: | --- |
| K1f-2 续跑、K1f-3 | 18,593、12,891 | 历史测量，保留 |
| K2c GCOV、R1、HYB | 14,423、10,913、10,913 | 仅清理清单内的 GCOV 普通文件 |
| K3b HYB-v2 | 12,413 | 历史测量，保留 |
| K4c | 3,756 | 故障原件和回程收据保留 |
| 早期 K1f-1b、1d、1e、K1f-2 与 boots 目录本身 | 574 | 保留 |

以前的实验将每轮 `argv`、温度、时间戳、退出状态、遥测和启动快照分文件保存。K4c 一次完成的实验启动目录就有 388 项，另有 PLAT 回程目录。历史内核验收覆盖 FAT、p6 和平台状态，收据拉回主机后仍保留板端副本。K3b 的 BUILD 自动收尾清理主机构建树。M6 A3 的终态显示本任务清理待办为空，M2b 的收据还记录了 p3 的可用块数。它们的范围均未包含历史 K 系列逐启动文件和 p3 的 inode 余量。K4c 重试继续消耗剩余 inode，直到第 5 次尝试无法创建新文件。[K2c 终态](evidence/32-k2c-gcov/board/terminal.json) · [K3b 收尾](37_k3b_hybrid_v2_measurement.md) · [M6 清理](../../workflow/m6/evidence/a3-20261204/cutoff-final/board-timing-attempt-2-final-state.json) · [M2b 清理](../../workflow/m2b/evidence/rpi4-s3-tmpfs-s4-20261203/s3-board-final.json)

## 清理清单与保留范围

仅选择已结束的 K2c GCOV，其终态为 10 个正式区块和 3 个机制区块。通过成功的 SDB pull 收据把每个板上路径对应到主机归档，再比对板上内容、主机副本和 32 号已提交的逐文件字节数及 SHA-256。清单先推送到 main 并读回，执行时再检查板锁、boot-id、物理目录路径、设备号、文件集合和全部 SHA。逐项删除普通文件并检验消失，保留目录本身。[逐文件清单（gzip TSV）](evidence/46-k4c/delete-files.tsv.gz) · [每组数量及清单校验值](evidence/46-k4c/groups.json) · [32 号归档索引](evidence/32-k2c-gcov/index.json)

保留未入清单的回程快照、候选 staging、历史镜像、共享输入及库、脚本、工具、M1 用户态变体和归属或归档未逐项确认的文件。K4c 在 FAT 的候选、原有 413 个启动文件、zImage-kbase，以及 p6 全部模块目录亦予以保留。

## 下次重跑的入场检查（待 PM 安排）

1. PM 协调同机所有重型任务持 host-gbs.lock 独占锁，或在整个 K4c 窗口暂停。计时按区块持共享锁，入场检查锁等待者和实际构建进程。
2. 每次启动前对**实际收据目录所在文件系统**读取可用字节和 inode。建议至少 256 MiB（本轮单臂目录约 2.1 MiB，30 次约 63 MiB，另留回程、暂存及系统余量）和 10,000 个空闲 inode，并逐次拉回、核 SHA、按另行登记的清单清退已归档副本。若整轮都留在板上，按每个实验启动约 388 项、回程约 47 项估算，30 次约需 13,050 个 inode，另加 10,000 个余量，整轮入场至少 23,050 个。任一项不足即暂停报告。启动 FAT 单独保留既有 512 KiB 门禁。
3. 恢复时从 SDB 标准输出直接写主机上的身份、df、挂载、文件 SHA、错误、心跳和终态收据。须能在板上零可用 inode 时运行。
4. 按 42 号登记，10 个三臂区块的正式计时估计 5.83 小时，含切换、首启和交还建议预留 6.5–7 小时，主机等待、降温与技术重试另计。本轮计时区块数为零。[预算与顺序](42_k4c_registration.md)

本轮清单有 33 组、11,072 个普通文件，共 20,427,575 个逻辑字节。TSV 的主机路径对应 32 号历史索引。为减少对共享主机上大量散文件的随机读取，另从板端只读流式回拉了一个压缩还原副本，在主机解码归档，逐成员读取并与历史 SHA 对齐。给定板端路径，去掉 `/opt/afdo_agent/k1f-1/boots/` 即为还原副本中的成员名。清理后释放量以实测 df 为准。[压缩还原副本位置与 SHA](evidence/46-k4c/host-restore-copy.json)

## 清理结果与 PLAT 交还

清单提交 `2cd3ed5a1b73` 于 05:31:10.772 PST 读回。33 组全部通过删除前核查，随后逐组复核相同清单及内容，删除后板端逐组确认清单文件数为 0。共删除 11,072 个普通文件，逻辑长度合计 20,427,575 B。保留所有目录。 [逐组执行收据](evidence/46-k4c/operations.jsonl) · [发布回执](evidence/46-k4c/published-plan.json)

| /opt 指标 | 清理前 | 清理后 | 净增可用量 |
| --- | ---: | ---: | ---: |
| 可用 inode | 0 | 11,072 | +11,072 |
| 可用块（KiB） | 246,064 | 307,096 | +61,032 |

两列取相同命令的全挂载点收据。板端小文件按 ext4 分配块占用空间，可用块数也包含同期间系统写入，实测净释放 59.60 MiB。下一次若采用整轮留存，仍须先满足 23,050 个空闲 inode 的整轮预算。 [清理后 df](evidence/46-k4c/df-after.txt) · [差值](evidence/46-k4c/space-delta.json)

| 41/42 终态检查 | 读回 |
| --- | --- |
| PLAT 身份 | Raspberry Pi 4 Model B Rev 1.5，armv7l，`6.12.80-arm-rpi4-v7l`，原始 GNU note 解出 `395733b9c917cb98309b39cc3ec379c03ac36b3f` |
| 普通重启 | boot-id `ee3d780e-816a-412f-a90d-458cabcd212b`，与 45 号普通重启的首次会话一致 |
| 平台状态 | U-Boot 路径，tryboot=0，root off，UID 5001，perf_event_paranoid=2，全部 cpufreq policy 为 schedutil |
| /proc/cmdline | SHA-256 `1a132093c6e7220e981bd54c1a6a7bf780a19927c9787d3c9dcb7149eff106b4`，与入场一致 |
| boot_a | 全部 418 项匹配最后一次已接受清单，其中原有 413 项与入场逐项一致。tryboot.txt 指向 zImage-kbase，候选 zImage-kafdo-loo 保留，可用 1,445,888 B，结束已卸载 |
| p6 | 保持只读，PLAT 73 项、共享 K-BASE 72 项的逐文件 SHA 全部匹配 |

终态收据于 05:32:01.896 PST 先写主机。随后结束原持锁控制器，05:32:02.178 PST 确认 PID 3541418 的真实 flock 消失。恢复期间沿用同一次 PLAT 启动与同一把板锁。 [身份与终态](evidence/46-k4c/verified-terminal.json) · [FAT 与 p6 复核](evidence/46-k4c/plat-passed.json) · [交还收据](evidence/46-k4c/release.json)

### PM 补充：p6 上的 K-GCOV 模块树

保留 `/lib/modules/6.12.80-arm-rpi4-v7l-kgcov/` 供后续 GCOV 训练。31 号归档中的板端 `du` 读数为 **4,165,632 B**。主机归档含 **72 个普通文件**（其中 58 个为内核模块，普通文件内容共 3,326,634 B）、1 个符号链接和 48 个目录（含顶层）。本次在主机上逐项核对了 tar 中 72 个普通文件的 SHA-256，与 31 号板端读回清单全部相符。此次 inode 清理仅涉及 p3，p6 保持只读。 [31 号容量实测](31_k2b_kgcov_training.md) · [板端逐文件 SHA](evidence/31-k2b/host-recovered/kgcov-ro.sha256)
