# 39 · 主机工作区快速整理

2026-12-08T00:03:43-08:00，/home 实测可用 **100.95 GiB**。本次记录开始时为 **41.25 GiB**。在删除日志仍为零时，可用量已经达到过 **105.34 GiB**。当前本次实际释放 **0 GiB**。

## 删除门槛和自动收尾

主机于 12 月 7 日 22:59 PST 重启。重启前已核查 293 个候选项。恢复后主清单及 EFL 补清单均已推送并从 main 读回。清理控制器处于 I/O 让行状态，执行前会再次检查路径、两小时内变动及普通用户可见的打开文件。每批最多 2 GiB 或 5,000 项。I/O full avg60 降到 20% 或以下时继续。

39a 为本报告的终态附页，由控制器在删除、实测前 40 名及保留项复核完成后自动推送并逐文件读回。附页记录每个已移除路径、类别、大小、跳过原因、保留文件迁移、最终 df 和 WORKDIR 总量。当前附页待生成。

[终态附页](39a_host_fast_cleanup_completion.md) · [主清单](evidence/host-fast-cleanup-20261207/removal-plan.json) · [EFL 补清单](evidence/host-fast-cleanup-20261207/supplement-plan.json)

| 候选类别 | 已核准项数 | 可释放独占块估算 GiB |
|---|---:|---:|
| P 族参照和发布重建树 | 2 | 0.62 |
| EFL 失败的试建副本或已打包 BUILDROOT | 4 | 0.00 |
| EFL 已打包 BUILDROOT | 1 | 0.00 |
| A2/A3 临时重链接 ELF 与 Map | 150 | 0.65 |
| P1 临时重链接 ELF 与 Map | 12 | 0.07 |
| GBS 临时目录 | 3 | 0.00 |
| GBS/rpmbuild 构建中间目录 | 55 | 1.85 |
| 已完成阶段 GBS 展开源码副本 | 34 | 0.25 |
| M2b 已合并的 profraw | 6 | 0.01 |
| 阶段缓存 | 8 | 0.00 |
| EFL 早期试建的工具链副本 | 1 | 0.64 |
| EFL 失败 sysroot 的可移除子目录 | 15 | 0.00 |
| 缓存或临时目录 | 2 | 0.00 |
| A3 临时重链接 ELF 与 Map | 2 | 0.02 |

清单合计 295 项，移除前独占块估算为 4.11 GiB。P 族收据等保留副本会占用其中少量空间。以上是待执行量。

## 盘点与 PM 待定项

首次十分钟内保存的排名记录了大小、目录 mtime、阶段及测量来源。高 I/O 下当轮全量 du 未在十分钟内完成，部分排序沿用历史数据。11 月 30 日整理后的完整 du 为 265.11 GiB，可用作量级参考。本次扫描需排除普通用户无权读取的文件；两次抽样不足以将近日约 80 GiB 的变化归到工作区内或外。

[最初 40 项及逐项来源](evidence/host-fast-cleanup-20261207/inventory-opening.json) · [10 个待 PM 决定的目录、大小及每条绝对路径命令](evidence/host-fast-cleanup-20261207/reboot-checkpoint.md) · [主清单排除原因](evidence/host-fast-cleanup-20261207/excluded-candidates.json) · [补清单排除原因](evidence/host-fast-cleanup-20261207/supplement-exclusions.json)

最大待定项为旧 `temp/llvm-profgen-enh/build`，实测 13.85 GiB。其父 Git 工作树和生成的 CMake 工具目录均已保留。内核各阶段、A-DEF 封存输入和原 LLD、A3 时序数据、C 系列采集数据、EFL 正式 sysroot 和 E2/E3 输入、Generation 共享资产均保留。

## EFL E3

容量超过 60 GiB 后已恢复主机 BPM-ALL 准备。当前单元为 `efl-e3-host-relink-20261207.service`，等待共享构建锁及主机资源。37 号正式登记需待 A/A；本次整理未访问 RPi4。
