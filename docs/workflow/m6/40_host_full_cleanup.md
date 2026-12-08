# 40 · 主机工作区全面整理

2026-12-08T00:54:46-08:00 至 2026-12-08T01:52:24-08:00。清理使用普通用户权限，限于 `/home/linhao/Toolchain/development/llvm_autofdo_bolt_agent`。每一批先取 `temp/host-gbs.lock` 独占锁，采用 nice 19 和 ionice idle，批次结束即释放。执行按作业引用及最近写入复核，整棵 GBS 构建根采用七天窗口，其余采用两小时窗口。本轮没有访问 RPi4。

| 项目 | 数值 |
|---|---:|
| /home 开始可用 | 101.05 GiB |
| /home 结束可用 | 134.36 GiB |
| /home 净变化 | 33.31 GiB |
| WORKDIR 期初估算 | 293.18 GiB |
| WORKDIR 结束实测（可读取部分） | 257.25 GiB |
| 本轮移除的独占块估算 | 37.17 GiB |

期初 du 优先盘点待立即删除的目录，再遍历互不重叠的剩余分支，累计为 294.27 GiB。为还原起点，扣除在盘点期间已经写入的迁移工具和本轮记录，共 1.09 GiB。期末另跑全量 du。两轮 du 分别有 199 与 199 条诊断，含普通用户无法读取的目录。共享主机仍有其他作业写盘。移除量按已分配块及硬链接数估算，其中迁移或保留副本另占空间。

[df 字节与盘点口径](evidence/host-full-cleanup-20261208/capacity.json) · [du 诊断与受限路径](evidence/host-full-cleanup-20261208/du-diagnostics.json) · [开始前两层](evidence/host-full-cleanup-20261208/before-depth2.tsv) · [结束前两层](evidence/host-full-cleanup-20261208/after-depth2.tsv)。完整目录盘点在本机 `/home/linhao/Toolchain/development/llvm_autofdo_bolt_agent/temp/full-cleanup-20261208/partition-du.tsv`、`/home/linhao/Toolchain/development/llvm_autofdo_bolt_agent/temp/full-cleanup-20261208/frontier.json` 和 `/home/linhao/Toolchain/development/llvm_autofdo_bolt_agent/temp/full-cleanup-20261208/after-du.tsv`，时间列是该目录及其后代的最新 mtime（Unix 秒）。

## 删除结果

本轮按 PM 新规则接管了 39 号队列，40 号报告包含其终态对账。两份清单的 295 项中，接管前的成功回执覆盖 167 项，本轮成功移除 128 项。前次回执的字节未计入本轮。PM 指定的旧工具构建目录及另六项目录均有本轮独立回执。

| 类别 | 本轮删除项 | 独占块 GiB |
|---|---:|---:|
| A3 临时重链接 ELF 与 Map | 2 | 0.02 |
| EFL 失败 sysroot 的可移除子目录 | 15 | 0.00 |
| EFL 早期试建的工具链副本 | 1 | 0.64 |
| GBS 临时目录 | 11 | 0.00 |
| GBS 展开源码 | 150 | 0.51 |
| GBS/rpmbuild 构建中间目录 | 55 | 1.85 |
| M2b 已合并的 profraw | 6 | 0.01 |
| P1 临时重链接 ELF 与 Map | 2 | 0.01 |
| PM 指定的旧验证与转换目录 | 6 | 8.90 |
| rpmbuild 构建中间目录 | 505 | 3.67 |
| 临时重链接输出 | 78 | 0.45 |
| 已回拉并展开的重复传输归档 | 1201 | 2.99 |
| 已完成的 GBS 构建根 | 252 | 0.80 |
| 已完成阶段 GBS 展开源码副本 | 34 | 0.25 |
| 已完成阶段的编译中间文件 | 103 | 0.41 |
| 已迁移工具的 LLVM 构建树 | 1 | 13.85 |
| 缓存和临时文件 | 433 | 0.00 |
| 缓存或临时目录 | 2 | 0.00 |
| 重复 RPM 解包或展开目录 | 50 | 2.81 |
| 阶段缓存 | 8 | 0.00 |

按项记录包含绝对路径、目录占用、独占块、成功状态或跳过原因。[回执 1](evidence/host-full-cleanup-20261208/actions-01.jsonl) · [最终跳过项](evidence/host-full-cleanup-20261208/skipped.json)

## llvm-profgen 迁移

工具为 `/home/linhao/Toolchain/development/llvm_autofdo_bolt_agent/temp/tools/llvm-profgen-enh-2e8895afce66/bin/llvm-profgen`，SHA-256 为 `2e8895afce661b5fdc8cacab2b3323496fca51af7bd7b51c3753aa8328b7d0d5`。用 GBS 加载器 `--list` 确认 build 内依赖为 `libLLVM.so.22.1`，保留了其 `libLLVM.so` 链接。旧目录清理前以同一加载器比较了 `--version` 和现有样例 `afdo-with-vtable.test`。两份版本输出一致（LLVM 22.1.8），两份文本 profile 均为 1,158 字节，SHA-256 均为 `06aafe4d77d79b294d2f135d9664e38ae3233e37a627fdd126b47a64169e5585`。旧构建目录移除后再次逐字节比较，通过。源码工作树保留。STATUS 记录的提交为 `389e1044154e42f9e1d2ad9b582c7e765ee3f87c`。

[加载依赖、命令和验证回执](evidence/host-full-cleanup-20261208/tool-relocation.json)

## 保留的大目录

超过 1 GiB 的保留目录、用途和原因见完整清单。内核会话和 K5a 使用的 `temp/kernel-afdo-k0/k2c/gcov/gbs-root` 保留，M6 三库原始发布输入、EFL 两种 ET_REL 和 sysroot、各阶段封存 profile 和收据也保留。PM 指定的基线工具、依赖归档和媒体目录继续保留。[逐目录保留清单](evidence/host-full-cleanup-20261208/large-retained.json)

| 目录（相对 WORKDIR） | GiB | 原因 |
|---|---:|---|
| `temp/kernel-afdo-k0` | 75.57 | 内核会话及平台输入 |
| `temp/kernel-afdo-k1` | 38.19 | 内核会话及平台输入 |
| `temp/m1-ffmpeg-rpi4-thumb-01` | 18.06 | 内含收据、保留资产、Git 或证据 |
| `temp/m6-launch-layout-20261201` | 17.98 | 混合目录含需保留的嵌套资产 |
| `temp/m6-launch-layout-20261201/continuation` | 17.96 | 内含 profile、锁、收据或链接输入 |
| `temp/m6-launch-layout-20261201/continuation/v02` | 17.76 | 内含 profile、锁、收据或链接输入 |
| `temp/m2b-runtime-source-20261125` | 13.59 | 内含收据、保留资产、Git 或证据 |
| `src` | 12.49 | 源码仓库 |
| `temp/m2a-rpi5-prep-20261119` | 11.78 | 内含收据、保留资产、Git 或证据 |
| `temp/m2a-rpi5-prep-20261119/continuation` | 11.78 | 内含收据、保留资产、Git 或证据 |
| `temp/m2a-rpi5-prep-20261119/continuation/formal-attempt-01` | 11.62 | 内含收据、保留资产、Git 或证据 |
| `temp/m2b-runtime-source-20261125/run-3` | 10.51 | 内含收据、保留资产、Git 或证据 |
| `temp/m2a-rpi5-prep-20261119/continuation/formal-attempt-01/roots` | 8.49 | 有无法读取的子目录，无法核实全部写入时间 |
| `temp/m2b-runtime-source-20261125/run-3/roots` | 7.12 | 有无法读取的子目录，无法核实全部写入时间 |
| `temp/m2b-rpi4-execution` | 6.49 | 混合目录含需保留的嵌套资产 |

## 仍待 PM 决定的目录

可读取范围内没有额外的、可独立列出的超过 1 GiB 待定目录。

[机器可读的待定清单](evidence/host-full-cleanup-20261208/pm-review.json)
