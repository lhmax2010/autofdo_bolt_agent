# K4c 三臂留一比较重跑

终态 **STOP**。10 个登记区块中验收 2 个，已记录作废 1 次。最后核对时间 2026-12-04T07:43:30.642-08:00。

## 板上空间与封存

M6 EFL 已交还。入场按 46 号终态复核板上身份和 418 项 FAT 清单，以及 p6 的 73 项 PLAT 和 72 项共享模块 SHA。首个准备控制器在读 37 号索引时误用了 32 号的字段结构，在删除前停止并完成 PLAT 复核交锁。修正两种索引格式后重新依序取锁。此前 45 号的故障原件、候选和作废尝试独立保留。

按预先发布的清单实际删除 59,393 个普通文件。历史分区索引与本次板端数据一致或已补归档的逐文件数量见下表。所有纳入清单的文件均有主机归档成员、长度及 SHA，板端删除前再次逐组核对完整路径与内容。目录本身保留。

| 来源 | 文件 |
| --- | ---: |
| existing-SHA | 50,151 |
| supplement-no-exact-prior-receipt | 9,242 |

回拉未核验组数 0。逐项处置、主机归档地址和 SHA 收据见[清理清单](evidence/47-k4c/cleanup-files.tsv.gz)与[归档索引](evidence/47-k4c/archives.json)。

| p3 读数 | 可用空间 | 可用 inode |
| --- | ---: | ---: |
| 入场 | 299.81 MiB | 11,073 |
| 清理后 | 625.91 MiB | 70,466 |
| 交还复核 | 635.00 MiB | 70,465 |

## 正式区块

保持 42 号三臂、10 个区块、种子 20261204，pipe 为唯一主终点。计时前的登记补充规定每次启动入口至少有 200 MiB、5,000 个空闲 inode。收据在 tmpfs 生成，板端 tar 的 SHA 在主机核验，随后清除板端副本。回到 PLAT 后的复核直接读取文件系统与内核接口。[最终登记](42_k4c_registration.md) · [本轮收据归档](evidence/47-k4c/receipt-archives.json)

作废原因及次数为 {'operator_pause_before_first_workload': 1}。计时主机构建重叠的 cwd 和命令行见[进程收据](evidence/47-k4c/overlap-sources.json)。

停止原因为 `KeyboardInterrupt()`。

有效区块未达到登记的十个。pipe 三项对比和次要终点均未作正式区间估计或判定。

## PLAT 交还

运行 build-id `395733b9c917cb98309b39cc3ec379c03ac36b3f`，boot-id `deb2950b-1c4f-4039-92a2-693f3041accd`。UID 5001，root off，perf_event_paranoid=2，governor 为 ['schedutil']，U-Boot tryboot=0。原始 cmdline、413 个原有启动文件、共享模块 SHA 通过。tryboot.txt 指向 zImage-kbase。

板锁已于 2026-12-04T07:43:30.631-08:00 释放。

[控制器终态](evidence/47-k4c/terminal.json)

### 第 3 区块暂停与续跑

12 月 4 日约 07:05 PST，控制器暂停，以确认 42 号既有板端权限的适用范围。07:10:41 收到澄清后恢复，暂停约 5 分 41 秒。首次 B 臂发令后 76.3 秒内，独立只读命令已确认新 boot-id、UID 5001 和 p6 只读。暂停跨过原控制器的 300 秒期限，原控制器恢复 PLAT 并核验后交锁。该次尝试未开始基准负载。续跑核对已接受的前两个区块 SHA，从第 3 区块按登记重试。额外清理仅限 UID 5001 可写的 p3 私有目录，p6 保留原样。[暂停收据](evidence/47-k4c/operator-hold.json) · [续跑收据](evidence/47-k4c/operator-resume.json) · [K-GCOV 模块树大小与数量](46_k4c_recovery.md)
