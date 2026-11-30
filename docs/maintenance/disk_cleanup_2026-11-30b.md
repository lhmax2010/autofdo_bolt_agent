# 2026-11-30 WORKDIR 磁盘清理第二轮

本轮从 2026-11-30 05:30:01 PST 开始。直接删除 0 棵 BUILD，释放 **0 B**。提取 507 项文件，新增文件分配块 **772,096,000 B（0.72 GiB）**。五棵内核 BUILD 都含上一轮清理更新过的目录。LLVM 发布 BUILD 仍有已提交的文件级和工作目录引用。

| 采样点 | `/home` 可用字节 | 取证 |
| --- | ---: | --- |
| 开工 | 123,344,850,944 | [df](evidence/2026-11-30b/df-before.txt) |
| 结束 | 122,524,340,224 | [df](evidence/2026-11-30b/df-after.txt) |

`df` 为共享文件系统读数，包含其他会话同时产生的变化。清理字节以每棵树的记录为准。

## 范围核对

按 [11 月 30 日第一轮](disk_cleanup_2026-11-30.md) 的跳过清单核销五个内核阶段及 LLVM 发布构建。本轮属已验收 BUILD 的对象包括 K-GCOV、K-BASE-S2、K2c GCOV/R1/HYB。清单内的 K-BASE 首轮与 K-BASE-S2 attempt-01 缺少该路径对应的合格验收，保留。其余因 profile 或配置而跳过的 BUILD 属 FFmpeg 构建，本轮内核提取范围未涵盖。 [开工进程和锁](evidence/2026-11-30b/activity.json)

开工未发现 GBS 或 rpmbuild 进程，也未发现其他持有者占用已检查的共享构建锁与 K2c 锁。`board-rpi4.lock` 路径不存在。读取文件前重复检查目标的 Git 跟踪、进程及打开文件，并检查内核树下的挂载。提取只向阶段的 artifacts 或 `temp/preserved/` 写入。K3、M2b RPi4、板子和各实验封存收据均保持原状。

## 内核提取及跳过

每阶段覆盖 `arm-rpi4` 和 `arm-rpi4-rt`。清单列出两个配置中实际存在的 `vmlinux`、System.map、.config、Module.symvers、modules.order、modules.builtin、启动 Image、zImage、DTB 和可用链接证据。十份 `vmlinux` 均有 `.debug_info`。已有副本经 SHA-256 确认后复用。已登记标识来自各阶段的证据，未登记的文件用构建原件的 SHA-256 核对提取结果。K-GCOV 的 `arm-rpi4-rt` 记录实测 SHA 与 build-id，该配置没有与主配置同等的历史发布标识。

| 阶段 | 已核对文件 | 其中证据额外引用 | 复用 | 新增分配字节 | 原树最新写入（PST） | 逐文件清单 |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| K-GCOV | 92 | 0 | 9 | 419,102,720 | 11-30 01:05:20.618 | [检查](evidence/2026-11-30b/k2b-continue-kgcov-inspection.json) · [提取](evidence/2026-11-30b/k2b-continue-kgcov-extraction.json) |
| K-BASE-S2 | 92 | 0 | 10 | 86,118,400 | 11-30 01:12:00.965 | [检查](evidence/2026-11-30b/k1f-2-kbase-s2-inspection.json) · [提取](evidence/2026-11-30b/k1f-2-kbase-s2-extraction.json) |
| K2c GCOV | 104 | 12 | 10 | 87,068,672 | 11-30 01:06:23.458 | [检查](evidence/2026-11-30b/k2c-gcov-inspection.json) · [提取](evidence/2026-11-30b/k2c-gcov-extraction.json) |
| K2c R1 | 110 | 18 | 10 | 87,465,984 | 11-30 01:07:40.684 | [检查](evidence/2026-11-30b/k2c-r1-inspection.json) · [提取](evidence/2026-11-30b/k2c-r1-extraction.json) |
| K2c HYB | 106 | 14 | 10 | 86,958,080 | 11-30 01:07:18.215 | [检查](evidence/2026-11-30b/k2c-hyb-inspection.json) · [提取](evidence/2026-11-30b/k2c-hyb-extraction.json) |

引用核对使用第一轮 Git 对象索引 `temp/disk-cleanup-20261130/evidence-paths.json`（SHA-256 `706d493c7ba0497a6079f9f568a2062f7f6e541b0dc8fa1f877f281da2911538`）。从索引的代码/证据截止提交 `d0049d39` 到本轮基线 `61349603`，新增或修改的 25 个 Git 路径均位于维护报告内。K2c 的 44 个额外引用均另存并校验，原证据保持不变。K-GCOV 复用已发布的平铺 artifacts，在阶段目录为额外提取建立档案。

五棵树的源码子目录均因第一轮移除 `drivers/` 副本而在 24 小时内更新。此次只读取目录内已超过 24 小时未修改的文件。以下时点之后才满足这一时间条件（实际删除前仍需复检整树、保留的模块/GCOV 和链接依赖、占用、挂载及引用）。所有整树的最早共同复检时间是 **2026-12-01 01:12:01 PST**。五棵树当前分配块合计 29,076,799,488 B。该值含需保留部分，实际可释放量待复检。 [各树大小](evidence/2026-11-30b/retained-build-bytes.tsv)

K-BASE 两份带调试信息的 `vmlinux`、GCOV 映射及其 329 个条目、五份指定 profile 均在前后复算范围内，共 337 项，SHA-256 一致。 [清理前](evidence/2026-11-30b/protected-before.json) · [清理后](evidence/2026-11-30b/protected-after.json)

## LLVM 发布构建

`temp/GBS-ROOT-LLVM-RELEASE-20261114c` 属 LLVM 22.1.8 正常 x86_64 发布构建。BUILD 外的 `local/repos` 保留全部 22 个二进制 RPM 与 1 个 SRPM。逐包大小和 SHA-256 与 [发布清单](../profgen/delivery/evidence/03/rpm-manifest.json) 一致。 [逐包核对](evidence/2026-11-30b/llvm-inspection.json)

已提交的 361624 spec 展开证据仍引用该 BUILD 的工作目录及三个程序。精确保全了 `clang-22`、`llvm-dis`、`llvm-nm` 的原字节，复制到 `temp/preserved/GBS-ROOT-LLVM-RELEASE-20261114c/historical-build/bin/`。三者使用保留的发布运行库及 GBS 加载器执行 `--version` 均退出 0。Git 中受维护的 workflow、工具和技能无该路径的调用。仍有历史复现输入引用原位置，BUILD 保留，历史记录未改写。保留的树使用 5,677,842,432 B。 [复制 SHA 与版本检查](evidence/2026-11-30b/llvm-extraction.json) · [维护调用方检索](evidence/2026-11-30b/llvm-maintained-callers.txt)

## 后续阶段规则

Workflow 在相应构建或重建验收后保存独立的 `build-retention.json`，绑定阶段收据的 SHA，逐项记录保留文件、核对值及回收块字节。PGOGEN 回收前封存对象 SHA 与函数名索引，保持 PGO 转换及 redo 的函数归属核对。缺少该索引的旧运行保留原路径。内核使用新的受验收阶段入口，阶段生产程序先输出两种配置及已留存产物的收据，收尾才检查并提取。核对异常产生保留告警，阶段验收收据保持有效。旧树手工维护仍执行 24 小时静置检查。 [工作流与内核入口](../../workflow/README.md#build-storage-after-acceptance) · [技能说明](../../skills/afdo-workflow/SKILL.md#build-retention)

主线 288 项测试全部通过，M1 回放 48 项一致。M2b 读取现有 PGOGEN 对象生成 562 项索引，不使用原 BUILD 路径完成 20 个热函数的归属回放，与已封存结果逐项一致。release 同步版 285 项通过，3 项因冷启动分支不带历史原件而跳过。同步变更的内容检查通过。内核收尾用合成双配置验证。没有用真实内核构建执行新收尾入口。 [回归结果](evidence/2026-11-30b/tests.txt) · [M1 回放](evidence/2026-11-30b/m1-replay-summary.json) · [M2b 回放](evidence/2026-11-30b/m2b-index-replay.json) · [release 内容检查](evidence/2026-11-30b/release-content-check.txt)
