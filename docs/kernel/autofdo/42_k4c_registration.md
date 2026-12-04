# K4c GCOV 留一稳健性比较登记

**正式登记。** PM 已批准板上窗口，按文末补充的交接条件执行。完整登记推送并读回后才计时。

## 问题、三臂与终点

主问题是 K-AFDO-GCOV-LOO 在留出的 pipe 上相对 K-BASE 是否仍达到 1% 的实用效应。延续 K3b 的判定方式，只有 95% bootstrap 区间完整低于 −1% 才判为更快。全量 GCOV 对 K-BASE 为正对照，LOO 对全量 GCOV 用于估计留一损失。三项对比都预先列出，后两项提供解释。

| 臂 | 镜像 | 普通版 build-id | zImage SHA-256 |
| --- | --- | --- | --- |
| A | K-BASE | `96766cfcbff8c33d83ca38152ad02f6a02dd44d4` | `e1751c8305ba06578ac2f2198a86f4456647660f488bcda67ccbadc4a3acefc8` |
| B | K-AFDO-GCOV | `f620ed046dcec1b10f2733ce10db9f715379433c` | `f0cbc05b553bb16df1d78e03716c3514a97c53c6bd154852280526923df6f464` |
| C | K-AFDO-GCOV-LOO | `83febdf98a0379f757dc8db17f4581127adc9913` | `af5895b6ea312b30bdb793cdb20ba4ce9548da19dd234004f7ec472599802e39` |


K-BASE 与全量 GCOV 继续使用既有封存文件。C 臂为 K4b 首轮验收普通版，两轮复现 SHA 一致，保留路径为 `temp/kernel-afdo-k0/k4b/runs/first/home/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/build/arm-rpi4/arch/arm/boot/zImage`（相对 WORKDIR）。 [构建验收](40_k4b_loo_build.md)

pipe 为唯一主终点。tmpfs、syscall basic、mmfault 64 MiB 和 ToS 720p 为次要终点，均参与过 LOO 训练。每次启动沿用 K3b 同一负载参数、管线、先后次序与绑核。每项一轮预热、三轮计时，启动值取计时三轮几何平均。使用同一已封存 K-BASE 模块集，启动后逐个核对模块及 ABI。 [K3b 协议与收据](37_k3b_hybrid_v2_measurement.md) · [GCOV 全量镜像](32_k2c_gcov.md)

每个区块由三个独立 tryboot 启动组成，并在每次实验启动之间按 K3b 走普通 PLAT 回程。三臂顺序用 6 种排列，10 个区块中每种至少出现一次，每臂的各位置出现 2 到 4 次，任两臂各有 5 次先启动。按种子 20261204 固定全部区块顺序。 [顺序生成与方差收据](evidence/41-k4c/budget-and-order.json)

比较使用同区块的配对 log 耗时比、20,000 次整区块 bootstrap、expm1、t 95% 区间和 ε=1% 的四种判定。bootstrap 同时抽取区块内三臂，保留共享基线。保留遥测异常轮，报告纯净敏感性，沿用 K3b 的缺失、20% 上限与标记失衡判定。次要终点和解释对比给出未经多重校正的区间。

## N 和板上时间预算

按 K3b 十个已验收配对中每项 log(候选/基线) 的样本标准差 s 推算。raw N = ceil((1.96 × 1.2533 × s / 0.005)^2)，沿用 10–40 的区间。主终点单独决定 N。K3b 的 HYB-v2 方差用于规划，三臂正式试验的方差待测。

| 终点 | log 比标准差 | raw N | 裁剪 N |
| --- | ---: | ---: | ---: |
| pipe | 0.004546 | 5 | 10 |
| tmpfs | 0.011590 | 33 | 33 |
| syscall | 0.002186 | 2 | 10 |
| mmfault | 0.010599 | 28 | 28 |
| tos | 0.005495 | 8 | 10 |

锁定 **10 个三臂区块，共 30 次实验启动**。K3b 含六项负载和 PLAT 往返，每双臂有效区块墙钟中位 23.33 分钟。按启动数外推，正式三臂约 **5.83 小时**（历史最快至最慢推算 5.64–6.01 小时）。本轮五项负载少于历史六项，采用完整历史耗时作预算。预留 45–70 分钟给身份核对、首次部署、在候选间换镜像、首启和终态复核，板上窗口建议 **6.5–7 小时**。温度或主机锁等待、重试单列，可能延长。 [耗时样本](evidence/41-k4c/budget-and-order.json)

## 板上切换与恢复验收

1. 推送并读回本登记后，核查 M6 A3 终态、板上清理和板锁释放。PLAT 预检通过才取 `WORKDIR/temp/board-rpi4.lock` 独占锁。记录 PLAT build-id `395733b9c917cb98309b39cc3ec379c03ac36b3f`、boot-id、UID 5001、`/proc/sys/kernel/perf_event_paranoid`、governor、tryboot=0、cmdline、原有启动文件与共享模块 SHA。首个区块前 PLAT 空闲 5 分钟温度中位须 ≤58 °C。
2. 保留 zImage-kbase。根据核对后的 FAT 容量，同一候选槽位轮换 B、C，每次只改本任务已有镜像和 tryboot 文件。按 .tmp、fsync、SHA、原子 rename、读回复核顺序执行。原有文件和 p6 不变，保持至少 512 KiB。候选槽轮换使用登记 SHA。
3. 每次切换后验证新 boot-id、对应 armv7l build-id、uname -r、tryboot、cmdline、规范化 FDT 和模块 10/10。测量时主机持共享构建锁，区块前有独占等待者则按 K3b 让出。恢复共享锁后重查门禁，区块内保持锁。安静门禁 30 秒低于 2.91%，起跑不高于 60 °C，窗口上限 80 °C，固定频率 1.5 GHz。出现技术失败按 K3b 记录，最多按原协议重试整区块。
4. 结束或停止后按既定普通 reboot 返回 PLAT。用新 boot-id 确认已重启，复核原 PLAT build-id、perf_event_paranoid、UID 5001、root off、governor、tryboot=0、cmdline 和原始文件 SHA。tryboot 配置指回 zImage-kbase。全部匹配才交还板锁。若恢复或核对失败，记 RECOVERY_REQUIRED，停止操作，由板锁持有者保留故障状态并报告 PM。恢复只用本设备 disconnect/connect，300 秒硬上限。

## PM 补充（2026-12-04 PST）

取消原定“不早于 03:00 PST”的开工门槛。M6 A3 控制器有终态收据、板上清理完成并释放板锁后，完成 PLAT 只读预检才可取锁。登记及本补充须已推送 GitHub main 并读回。若到 05:00 PST 仍在等 M6 释放锁，继续等待并记录时长。测量、PLAT 恢复与停止规则沿用本登记。

## 已锁定顺序

01 ACB, 02 BAC, 03 BCA, 04 ACB, 05 BCA, 06 BAC, 07 CAB, 08 CBA, 09 CAB, 10 ABC。

主终点按顺序报告 C/A、B/A、C/B。负值表示耗时下降。统计以同一次整区块重抽样索引计算三个配对差，正式判定沿用 K3b 的 ε=1%、完整性、标记比例与失衡门禁。 [最终计划与镜像锁](evidence/42-k4c/plan.json)

## PM 重跑补充（46 号恢复之后）

本次重新从区块 1 开始。45 号的尝试和故障原件继续封存，有效区块从零计。三臂身份、种子 20261204、十个区块的既定顺序、唯一主终点 pipe、五项负载、遥测与统计判定沿用上文。B、C 两臂已有首次启动验收；每次正式启动均重新核对身份、FDT、模块及服务。

- M6 的 EFL 只读检查优先。取得 RPi4 独占锁后，按 46 号终态核对 PLAT。历史逐启动普通文件按已推送并读回的逐文件 SHA 清单清理，保留 K4c 故障原件与候选，清理后 p3 至少有 60,000 个空闲 inode。
- 每次启动前直接将 p3 的 df 结果写到主机，至少需要 200 MiB 和 5,000 个空闲 inode。每次启动单独使用 tmpfs 存储收据。在板端封装归档、在主机按板端 SHA-256 验证及读取成员后，清除该次板端副本和临时挂载点。槽位变更的收据也使用 tmpfs。终态记录清理前后和交还时空间。
- 失败取证优先经本设备 SDB 标准输出直接写主机。回到 PLAT 后校验身份、启动文件与共享模块，恢复 tryboot.txt 指向 zImage-kbase，终态复核完成才交还板锁。
- 区块全程持 host-gbs.lock 共享锁，区块之间优先让给独占等待者。连续两次尝试因实际主机构建重叠作废，即停止计时、恢复并核对 PLAT，登记进程工作目录与命令行。其余技术失败及热、噪声门禁照原登记执行。
