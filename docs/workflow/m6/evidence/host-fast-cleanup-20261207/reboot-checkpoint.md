# 主机重启后的整理检查点

2026-12-07T23:53:59-08:00，/home 可用 102.11 GiB。22:20 的读数为 41.25 GiB。本次首条删除回执产生前曾达到 105.34 GiB。

主机在 22:59 PST 重启。重启前已核查 293 项。当时控制器正在准备清单，没有删除回执。重启后主清单和 EFL 补清单均已推送并核验远端 main，分别为 `5c32eaec` 和 `9807a029`。

此刻已写入 0 条主清单执行回执，主机 I/O full avg60=47.21，删除门槛为 20%。E3 主机控制器 `efl-e3-host-relink-20261207.service` 已恢复，等候共享构建锁与资源。未访问开发板。

下列未归类资产已逐目录盘点并保留。命令供 PM 单独裁定，执行时需复核新写入和占用。

| GiB | 目录 mtime | 用途与建议 | PM 命令 |
|---:|---|---|---|
| 1.67 | 2026-11-16T11:04:34-08:00 | 原始媒体与下载包。保留，须确认其他工作负载对原片的依赖 | `rm -rf -- /home/linhao/Toolchain/development/llvm_autofdo_bolt_agent/temp/media_src` |
| 2.14 | 2026-11-16T23:32:49-08:00 | 此前从 GBS 缓存提取的跨架构依赖闭包。保留，须确认其余快照能提供相同依赖 | `rm -rf -- /home/linhao/Toolchain/development/llvm_autofdo_bolt_agent/temp/gbs-deps-archive/disk-cleanup-20261117-round2` |
| 2.25 | 2026-11-10T23:24:54-08:00 | 符号身份裁定的 SQLite、DWARF 导出和 JSONL。保留，待 PM 指定归档 | `rm -rf -- /home/linhao/Toolchain/development/llvm_autofdo_bolt_agent/temp/prep-ruling3-4` |
| 1.08 | 2026-11-01T19:01:36-08:00 | 旧版 llvm-profgen 与配套 libLLVM。保留，待确认重现旧结果所用的工具版本 | `rm -rf -- /home/linhao/Toolchain/development/llvm_autofdo_bolt_agent/temp/profgen-baseline-tool` |
| 1.08 | 2026-11-06T04:36:14-08:00 | Patch9 前的工具链副本。保留，待确认基线工具归档 | `rm -rf -- /home/linhao/Toolchain/development/llvm_autofdo_bolt_agent/temp/profgen-patch9/prebuild-tool` |
| 1.92 | 2026-11-11T06:36:04-08:00 | 上一轮注册的映射、输出和 FFmpeg 数据。保留，待确认注册物的归档范围 | `rm -rf -- /home/linhao/Toolchain/development/llvm_autofdo_bolt_agent/temp/registration-batch1` |
| 1.11 | 2026-11-05T19:12:05-08:00 | 旧 profgen 验证输入、输出与修订副本。保留，待确认旧报告的依赖 | `rm -rf -- /home/linhao/Toolchain/development/llvm_autofdo_bolt_agent/temp/profgen-patch8-amend` |
| 1.34 | 2026-11-17T00:40:49-08:00 | 旧 LLVM 验证根、执行器和验证记录。保留，待确认复现方式 | `rm -rf -- /home/linhao/Toolchain/development/llvm_autofdo_bolt_agent/temp/verify-361624-fix-v3-20261116` |
| 1.20 | 2026-11-17T00:38:31-08:00 | 历史 LLVM 验证根、配置与重试输出。保留，待确认复现方式 | `rm -rf -- /home/linhao/Toolchain/development/llvm_autofdo_bolt_agent/temp/verify-361624-fix-20261116` |
| 13.85 | 2026-11-06T06:00:49-08:00 | 旧 llvm-profgen 增强版的 CMake 构建输出，父工作树已排除，build/ 无 Git 跟踪文件，两个 .test.tmp.afdo 为 lit 测试显式生成的临时输出。可考虑删除，须先确认早期 profgen 工具的复现依赖 | `rm -rf -- /home/linhao/Toolchain/development/llvm_autofdo_bolt_agent/temp/llvm-profgen-enh/build` |

[十分钟盘点及估算来源](inventory-opening.json) · [已核验主清单](removal-plan.json) · [EFL 补清单](supplement-plan.json)
