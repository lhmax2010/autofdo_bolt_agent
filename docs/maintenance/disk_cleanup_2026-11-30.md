# WORKDIR 磁盘清理（2026-11-30）

开工时间 2026-11-29T21:25:16-08:00。直接清理 312 项，原位置可回收分配块估算 17,916,022,784 B（16.69 GiB）。扣除归档包和清单后，净释放估算 **17,669,545,984 B（16.46 GiB）**。管理员脚本候选 0 项，估算 **0 B（0.00 GiB）**。

## 空间与盘点

| 时点 | /home 可用空间 |
| --- | ---: |
| 开工 | 100,361,805,824 B（93.47 GiB） |
| 删除前 | 112,334,483,456 B（104.62 GiB） |
| 删除后 | 130,968,342,528 B（121.97 GiB） |

删除期间分区可用空间净变化 18,633,859,072 B（17.35 GiB），含同一分区的其他变化。清理后 WORKDIR 可读分配总量 **284,661,907,456 B（265.11 GiB）**，之前为 302,876,454,912 B（282.08 GiB）。
盘点与复测的 du 权限诊断分别为 141 条和 141 条，空间总量为可读下界。

≥200 MiB 目录共 1321 个，其中 616 个未列在 11 月 23 日清单。清单记录分配字节、UID、mtime、任务及逐路径新增标记。祖先与后代的大小重叠。 [目录清单](evidence/2026-11-30/inventory-200m.tsv) · [清理后 WORKDIR](evidence/2026-11-30/du-after.tsv) · [开工 df](evidence/2026-11-30/df-before.txt) · [删除前 df](evidence/2026-11-30/df-predelete.txt) · [删除后 df](evidence/2026-11-30/df-after.txt)

| 较大的新增任务目录 | 可读分配字节 | UID | mtime |
| --- | ---: | ---: | --- |
| `temp/kernel-afdo-k0/k2c` | 36,471,390,208 | 1000 | 2026-11-27T18:30:31.484881-08:00 |
| `temp/m2b-runtime-source-20261125` | 21,491,208,192 | 1000 | 2026-11-26T02:21:21.833327-08:00 |
| `temp/kernel-afdo-k0/k1f-2` | 21,479,284,736 | 1000 | 2026-11-24T01:39:32.425875-08:00 |
| `temp/kernel-afdo-k0/k2b-continue` | 17,815,994,368 | 1000 | 2026-11-26T05:47:59.867819-08:00 |
| `temp/m2b-runtime-source-20261125/run-3` | 17,361,616,896 | 1000 | 2026-11-27T08:02:06.066720-08:00 |
| `temp/m2a-rpi5-prep-20261119` | 17,150,754,816 | 1000 | 2026-11-19T23:58:32.088093-08:00 |
| `temp/m2a-rpi5-prep-20261119/continuation` | 17,150,570,496 | 1000 | 2026-11-20T03:13:28.334557-08:00 |
| `temp/m2b-runtime-source-20261125/run` | 3,932,155,904 | 1000 | 2026-11-25T22:24:38.837144-08:00 |
| `temp/kernel-afdo-k0/k1f-1e` | 2,781,786,112 | 1000 | 2026-11-23T23:30:47.300569-08:00 |
| `temp/m5-coldstart` | 2,220,052,480 | 1000 | 2026-11-24T20:09:40.207518-08:00 |
| `temp/kernel-afdo-k0/k2b` | 1,752,494,080 | 1000 | 2026-11-25T21:55:23.031075-08:00 |
| `temp/m5-acceptance-docs` | 1,485,160,448 | 1000 | 2026-11-25T05:03:59.329790-08:00 |
| `temp/m5-acceptance-docs/main-wt` | 1,483,857,920 | 1000 | 2026-11-25T04:40:56.356735-08:00 |
| `temp/m5-coldstart/main-wt` | 1,483,849,728 | 1000 | 2026-11-24T20:06:26.341510-08:00 |
| `temp/workflow-release-prep-wt` | 1,471,471,616 | 1000 | 2026-11-24T05:32:15.321429-08:00 |
| `temp/m5-shared-lock-wt` | 1,471,442,944 | 1000 | 2026-11-24T05:11:17.090379-08:00 |

## 运行状态与保留边界

开工与计划复核时未发现 K3a/K3b 或 M2b RPi4 已启动，也没有主机或板锁占用。删除前复核打开文件、cwd、24 小时内写入、inode、挂载和 Git 跟踪状态。清理未获取主机独占锁。未接板、执行 sudo 或重启 SDB。主工作区与 WORKDIR 外路径保留。 [开工核对](evidence/2026-11-30/preflight.json) · [计划前核对](evidence/2026-11-30/project-and-lock.json)

保留最终内核、调试信息、模块树、RPM、链接重放包、冻结仓库、M1 attempt-11、指定 profile、训练数据、LLVM 源码与安装产物。 [五份指定 profile 的清理后 SHA 复核](evidence/2026-11-30/protected-profiles-after.txt)。在 11 月 23 日的 Git 对象索引上复核增量对象和压缩证据，并检查 M2a/M2b 的本地收据路径。 [扫描统计](evidence/2026-11-30/evidence-scan.json)

## 直接删除

| 路径 | 估计释放字节 | 任务 | 依据 |
| --- | ---: | --- | --- |
| `temp/kernel-afdo-k0/k2b-continue/kgcov/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/drivers` | 1,123,270,656 | K2b K-GCOV | docs/kernel/autofdo/31_k2b_kgcov_training.md |
| `temp/kernel-afdo-k0/k2c/gcov/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/drivers` | 1,123,270,656 | K2c GCOV | docs/kernel/autofdo/32_k2c_gcov.md |
| `temp/kernel-afdo-k0/k2c/hyb/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/drivers` | 1,123,270,656 | K2c HYB | docs/kernel/autofdo/34_k2c_hyb.md |
| `temp/kernel-afdo-k0/k2c/r1/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/drivers` | 1,123,270,656 | K2c R1 | docs/kernel/autofdo/33_k2c_r1.md |
| `temp/kernel-afdo-k0/k2b-continue/kgcov-remote-attempt/gbs-root/local/cache` | 284,938,240 | kernel-afdo-k0/k2b-continue | 逐文件冻结 RPM SHA 对照 |
| `temp/board13-probe-wt` | 1,442,791,424 | board13-probe-wt | 远端 main 祖先 39c58b0ac88d2c347da05889a07b437a53d74529 |
| `temp/disk-cleanup-20261123/report-wt` | 1,445,556,224 | disk-cleanup-20261123 | 远端 main 祖先 8ff3613dffbaee469aaca3dabb3a421f713e82fa |
| `temp/etm-probe-wt` | 1,434,427,392 | etm-probe-wt | 远端 main 祖先 f8dedbfd8b9bc18f769b257a2197c76b5f2cdbbb |
| `temp/k1-design-archive-wt` | 40,960 | k1-design-archive-wt | 远端 main 祖先 a8dbbbd0a9fcbfd37ea7314c7afbed1b8cd20230 |
| `temp/m2b-s5-board-20261126/report-wt` | 299,008 | report-wt | 远端 main 祖先 295cffd5c98a558f549efe84d6aae107bcf4a292 |
| `temp/m2b-stage-c-20261127/report-wt` | 425,984 | report-wt | 远端 main 祖先 09e486d50878054f3428c0ebe344a69d5e5301cd |
| `temp/m5-acceptance-docs/main-wt` | 1,474,789,376 | m5-acceptance-docs | 远端 main 祖先 d49bb45f6efee1be54bb9078f461fa7fcb97bd44 |
| `temp/workflow-release-prep-wt` | 1,462,423,552 | workflow-release-prep-wt | 远端 main 祖先 25a0a9ac57db3539b855196857b1eba4434f82ca |
| `temp/kernel-afdo-k0/k1f-2/kbase-s2/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/drivers` | 1,123,270,656 | K1f K-BASE-S2 kbase-s2 | docs/kernel/autofdo/25_k1f_2_kbase_s2_build_and_aa.md |
| `temp/kernel-afdo-k0/k1f-2/kbase-s2-attempt-01/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/drivers` | 1,123,270,656 | K1f K-BASE-S2 kbase-s2-attempt-01 | docs/kernel/autofdo/25_k1f_2_kbase_s2_build_and_aa.md |

另有 297 个已验证归档的 S6 子树，逐路径登记在执行明细。

[全部执行结果](evidence/2026-11-30/direct-results.jsonl)

## 打包与恢复

包 `temp/disk-cleanup-20261130/m2b-rpi5-s6-maps.tar.zst`，SHA-256 `e08555a3a6e1a5c7772daa73ee63f42f5f5be4a98dcd5e84b2f29ebb93d0e832`，大小 24,536,998 B（0.02 GiB）。
归档内 952,643 个文件逐一与原 S6 收据中的 SHA-256 比对。已删除原位置的文件共 952,643 个。保留原收据及成员清单。 [包 SHA、成员清单 SHA 与路径索引](evidence/2026-11-30/archive.json)

逐文件读取受磁盘 I/O 影响，已停止该打包进程，改为从保留的轮次回传 tar 顺序重打包。原目录仅在新包逐成员校验通过后移除。

其中 952,051 个成员来自已保留回传 tar，592 个从原文件读取。删除前确认目录成员完整，且没有封存后或最近 24 小时的文件改动。

离线重验完整 S6 收据前，从 WORKDIR 核对包 SHA，再恢复至原目录。已有文件由 tar 保留，恢复后的成员按原收据复核。

```bash
sha256sum -- temp/disk-cleanup-20261130/m2b-rpi5-s6-maps.tar.zst
tar --extract --zstd --skip-old-files --file="$PWD/temp/disk-cleanup-20261130/m2b-rpi5-s6-maps.tar.zst" --directory=temp/m2b-runtime-source-20261125/run-3/stages/measure/001
```

## 跳过项

详细路径与理由见清单。包含文件级引用、仍有进程使用、近期写入、权限不足或 Git 状态不符的候选均保留。 [候选跳过清单](evidence/2026-11-30/skipped.json)

M2a 与 M2b RPi5 的部分编译树含校验引用的目标文件、优化记录、配置或 profraw，逐路径理由已登记。

| 路径 | 可读分配字节 | 原因 |
| --- | ---: | --- |
| `temp/kernel-afdo-k0/k2b-continue/kgcov/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD` | 6,996,750,336 | 含保留型文件 temp/kernel-afdo-k0/k2b-continue/kgcov/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/build/arm-rpi4-rt/Module.symvers |
| `temp/kernel-afdo-k0/k2b-continue/kgcov/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80` | 6,996,746,240 | 含保留型文件 temp/kernel-afdo-k0/k2b-continue/kgcov/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/build/arm-rpi4-rt/Module.symvers |
| `temp/kernel-afdo-k0/k2c/r1/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD` | 6,942,015,488 | 证据文件级引用 temp/kernel-afdo-k0/k2c/r1/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/arch/arm/lib/uaccess_with_memcpy.c |
| `temp/kernel-afdo-k0/k2c/r1/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80` | 6,942,011,392 | 证据文件级引用 temp/kernel-afdo-k0/k2c/r1/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/arch/arm/lib/uaccess_with_memcpy.c |
| `temp/kernel-afdo-k0/k2c/hyb/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD` | 6,941,782,016 | 证据文件级引用 temp/kernel-afdo-k0/k2c/hyb/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/arch/arm/lib/uaccess_with_memcpy.c |
| `temp/kernel-afdo-k0/k2c/hyb/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80` | 6,941,777,920 | 证据文件级引用 temp/kernel-afdo-k0/k2c/hyb/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/arch/arm/lib/uaccess_with_memcpy.c |
| `temp/kernel-afdo-k0/k2c/gcov/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD` | 6,937,710,592 | 证据文件级引用 temp/kernel-afdo-k0/k2c/gcov/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/include/linux/compiler-version.h |
| `temp/kernel-afdo-k0/k2c/gcov/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80` | 6,937,706,496 | 证据文件级引用 temp/kernel-afdo-k0/k2c/gcov/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/include/linux/compiler-version.h |
| `temp/kernel-afdo-k0/k1f-2/kbase-s2/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD` | 6,924,005,376 | 补查确认验收或失败停点。仅单列核验 drivers 副本；该路径整体保留。 |
| `temp/kernel-afdo-k0/k1f-2/kbase-s2/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80` | 6,924,001,280 | 补查确认验收或失败停点。仅单列核验 drivers 副本；该路径整体保留。 |
| `temp/GBS-ROOT-LLVM-RELEASE-20261114c/local/BUILD-ROOTS/scratch.x86_64.0/home/abuild/rpmbuild/BUILD` | 5,677,842,432 | 未查到本轮允许清理且验收结束的对应阶段 |
| `temp/GBS-ROOT-LLVM-RELEASE-20261114c/local/BUILD-ROOTS/scratch.x86_64.0/home/abuild/rpmbuild/BUILD/llvm-22.1.8` | 5,677,838,336 | 未查到本轮允许清理且验收结束的对应阶段 |
| `temp/kernel-afdo-k0/k2b-continue/kgcov/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/build` | 5,267,963,904 | 含保留型文件 temp/kernel-afdo-k0/k2b-continue/kgcov/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/build/arm-rpi4-rt/Module.symvers |
| `temp/kernel-afdo-k0/k2c/r1/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/build` | 5,186,756,608 | 含保留型文件 temp/kernel-afdo-k0/k2c/r1/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/build/arm-rpi4-rt/Module.symvers |
| `temp/kernel-afdo-k0/k2c/hyb/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/build` | 5,186,416,640 | 含保留型文件 temp/kernel-afdo-k0/k2c/hyb/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/build/arm-rpi4-rt/Module.symvers |
| `temp/kernel-afdo-k0/k2c/gcov/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/build` | 5,182,361,600 | 含保留型文件 temp/kernel-afdo-k0/k2c/gcov/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/build/arm-rpi4-rt/Module.symvers |
| `temp/kernel-afdo-k0/k1f-2/kbase-s2/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/build` | 5,168,836,608 | 补查确认验收或失败停点。仅单列核验 drivers 副本；该路径整体保留。 |
| `temp/kernel-afdo-k1/base-0fac5de6/gbs-root-04/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD` | 4,406,054,912 | 未查到本轮允许清理且验收结束的对应阶段 |
| `temp/kernel-afdo-k1/base-0fac5de6/gbs-root-04/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80` | 4,406,050,816 | 未查到本轮允许清理且验收结束的对应阶段 |
| `temp/kernel-afdo-k1/base-0fac5de6/gbs-root-04/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/build` | 3,784,065,024 | 未查到本轮允许清理且验收结束的对应阶段 |
| `temp/GBS-ROOT-LLVM-RELEASE-20261114c/local/BUILD-ROOTS/scratch.x86_64.0/home/abuild/rpmbuild/BUILD/llvm-22.1.8/build` | 3,703,582,720 | 未查到本轮允许清理且验收结束的对应阶段 |
| `temp/GBS-ROOT-LLVM-RELEASE-20261114c/local/BUILD-ROOTS/scratch.x86_64.0/home/abuild/rpmbuild/BUILD/llvm-22.1.8/build/bin` | 3,427,979,264 | 未查到本轮允许清理且验收结束的对应阶段 |
| `temp/kernel-afdo-k0/k2b-continue/kgcov/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/build/arm-rpi4` | 2,687,176,704 | 含保留型文件 temp/kernel-afdo-k0/k2b-continue/kgcov/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/build/arm-rpi4/Module.symvers |
| `temp/kernel-afdo-k0/k2c/r1/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/build/arm-rpi4` | 2,596,175,872 | 含保留型文件 temp/kernel-afdo-k0/k2c/r1/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/build/arm-rpi4/Module.symvers |
| `temp/kernel-afdo-k0/k2c/hyb/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/build/arm-rpi4` | 2,595,840,000 | 含保留型文件 temp/kernel-afdo-k0/k2c/hyb/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/build/arm-rpi4/Module.symvers |
| `temp/kernel-afdo-k0/k2c/gcov/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/build/arm-rpi4` | 2,593,808,384 | 含保留型文件 temp/kernel-afdo-k0/k2c/gcov/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/build/arm-rpi4/Module.symvers |
| `temp/kernel-afdo-k0/k2c/r1/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/build/arm-rpi4-rt` | 2,590,576,640 | 含保留型文件 temp/kernel-afdo-k0/k2c/r1/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/build/arm-rpi4-rt/Module.symvers |
| `temp/kernel-afdo-k0/k2c/hyb/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/build/arm-rpi4-rt` | 2,590,572,544 | 含保留型文件 temp/kernel-afdo-k0/k2c/hyb/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/build/arm-rpi4-rt/Module.symvers |
| `temp/kernel-afdo-k0/k2c/gcov/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/build/arm-rpi4-rt` | 2,588,549,120 | 含保留型文件 temp/kernel-afdo-k0/k2c/gcov/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/build/arm-rpi4-rt/Module.symvers |
| `temp/kernel-afdo-k0/k1f-2/kbase-s2/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/build/arm-rpi4` | 2,587,230,208 | 补查确认验收或失败停点。仅单列核验 drivers 副本；该路径整体保留。 |

## 管理员脚本

无满足全部判据且仅因权限需延后执行的候选。脚本预计释放 0 B。
