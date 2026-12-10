# K5c 正式登记：在 6.12.87 重训选择性 GCOV

## 问题、比较与顺序

在相同 K′ 源码、内建驱动配置和测量时期，用新旧 profile 的直接比较检验重新训练能否找回 pipe 收益。A 为 K′-BASE，B 为 K′-AFDO-OLD，使用 52 号已验收的两份镜像。C 为 K′-AFDO-NEW；与 B 仅替换 profile，两轮构建核对后封存身份。训练镜像独立，不计入三臂。各臂摘要及既有文件 SHA 见配套 JSON。

10 个区块，每块每臂独立启动一次。种子 20261210，五对正反序列打散，任意两臂各先行五次。顺序从第 1 块至第 10 块为 ABC、CAB、ACB、ACB、CBA、BCA、ABC、BAC、BCA、CBA。pipe 为唯一主终点，主要对比为 C/A 和 C/B；B/A 只作描述并与 K5b 对照。tmpfs、syscall、mmfault、ToS 为次要终点。沿用 53 号每次启动的安静、温度和频率门禁、一次预热与三轮计时取几何平均；整区块匹配 log 比，20,000 次 bootstrap、t 区间、expm1、1% 实用界与四种判定，保留遥测标记和失衡判据。两项主要对比分别报告区间，不作联合显著性宣称。按计时期间任一臂是否出现外部主机构建分层重算 pipe，样本不足时列明。

若 C/B 判为更快，且 C/A 的点估计与 K4c 的 −7.107% 相差不超过 1 个百分点，支持 profile 过期是主要解释。若 C/B 判为等价且 C/A 与历史效果仍有差距，支持主要差距来自配置或平台时期变化；本设计不能进一步分离这两项。其余情况报告为部分恢复或证据不足。以 C/A 耗时下降幅度除以 7.107% 给出描述性保留比例。1 个百分点为本次预登记的历史量级参照。

## 训练、转换与构建

1. 以 K5a 已修复的 6.12.87 源码树和普通版内建配置为底本；保留 GCC 专用警告的条件补丁。训练镜像沿用 K2b 的 XZ 压缩，启用 GCOV_KERNEL、DEBUG_FS，关闭 GCOV_PROFILE_ALL；在 kernel/sched、kernel/locking、fs、mm、lib、kernel 六个 Makefile 的同一对象范围启用 GCOV_PROFILE。核对已链接编译单元与 K2b 的 327 个节点，列出对象增减。超出 15,880,192 B 或范围不符即停止部署。十项功能均内建，p6 保持只读。[选择补丁](evidence/30-k2b/0001-selective-kernel-gcov.patch) · [原节点清单](evidence/31-k2b/host-recovered/expected-gcda.txt) · [K5a 构建](52_k5a_build.md)
2. 三个独立训练启动，每次按次序在 CPU3 运行 pipe 60 s（sched pipe -l 250000）、mmfault 60 s（32 MiB，118 次）、tmpfs 60 s（48 MiB 文件写读）、syscall basic 30 s（-l 20000000）、ToS 720p 120 s（K2b 的 GStreamer 单线程 avdec_h264、I420、fakesink）。性能 governor 开窗 ≤60°C；安静门禁连续 30 s <2.91%。每段先清零，结束后逐节点读出，拉回并核对全部成员及 tar SHA。背景活动和非原子导出属于原方法限制。训练不计时评判，也不做 perf 采样。[训练脚本](evidence/31-k2b/reproduction/train-board.sh) · [31 号实测及导出](31_k2b_kgcov_training.md)
3. 使用冻结的 LLVM 22.1.8、原版本转换器、训练内核配对 GCNO/GCDA 与 K′-BASE 的 DWARF/ELF 链接名和声明行。函数头用入口计数，行偏移用同行块最大值，排除外源位置，无内联上下文和 FS discriminator。15 段等权求和，以 llvm-profdata merge --sample --extbinary 生成封存 profile，读回核对。沿用 99% / 99.999% 热冷分位、head+1 入口分类；保留新分布实际阈值。报告正权重函数数、行权重合计、按同一指标排名的 Top 50 交集及 SHA。[转换器](evidence/31-k2b/reproduction/gcov_to_sample.py) · [合并命令](evidence/31-k2b/profiles/commands.log)
4. NEW 沿用 OLD 的构建锁、KBUILD 身份及 GZIP。两轮 vmlinux、zImage、配置、Module.symvers 逐字节比较；报告告警、正值 AppliedSamples 函数数、pipe Top 50 放置、镜像大小。重型操作先取 host-gbs.lock 独占锁，nice 19、idle I/O、MemoryMax=6 GiB，与计时分开。

## 板上授权与交还

沿用 53 号及其补充。部署至交还期间持 board-rpi4.lock，复用已有 sdb server，只对 .26:26101 定向连接，每次核验序列号 100000004694d889。只在登记的部署、tryboot、验收、计时、debugfs GCOV reset/读取与恢复步骤提权，用毕 root off 并核实 UID 5001。保留原始启动文件和 zImage-kbase，临时候选槽按 SHA 原子切换。每次开机前确认 /opt 至少 200 MiB、5,000 个 inode。训练及测量结束后普通重启，逐项核对 PLAT 身份、governor、perf_event_paranoid、cmdline、FAT 和 p6 清单；板端临时收据在回拉及 SHA 核对后处理。PLAT 同序列号内存和 swap、当前镜像 glibc 冻结包作为基准。K′ 接受十项内建设备功能，保留 Wi-Fi PHY 和蓝牙补丁两项已知差异。启动连接上限 300 秒，主机验收 600 秒，外部 sdb 客户端接触本板使计时区块作废。回到 PLAT 按原规则整块重试，达到停止条件就写报告。最终复核通过后释放板锁。[53 号登记及修订](53_k5b_registration.md) · [最近一次交还](54_k5b_results.md)

[锁定顺序、镜像、统计代码和 K2b 输入 SHA](evidence/56-k5c/plan.json)

## 12 月 10 日连续持锁恢复

01:13:15 PST，控制器查找 board-lock.json，实际已将独占持锁收据写入 training-control/lease.json，因而误入取锁前的检查。PM 批准于 2026-12-10T02:08:00.904-08:00 开始恢复。沿用原独占持锁进程 PID 613551，工作进程按设备号、inode、实际锁类型、持有者 PID、命令行和所属服务校验；原控制器贯穿复核、训练、主机构建及正式比较。先在提权前核对序列号、boot-id、PLAT 身份和 UID，再只读核对完整 FAT 与 p6 清单，退出 root 复核 UID 5001。全部匹配才进入部署。其余门禁、镜像和锁定统计顺序沿用原登记。

完整 PLAT 复核通过，2026-12-10T02:08:15.407-08:00 解除 RECOVERY_REQUIRED。boot-id 51ed7226-1016-47a4-aa43-ce45c7dc70a2，UID 5001，完整 FAT 418 项，p6 两份清单分别为 73 和 72 项。持锁恢复路径提交 `27bc7f658939b69764474a8ea3da05624e1e8120`。

## 12 月 10 日训练会话 2、3 的安静门禁

保留第 1 个训练会话已核对的五份导出及原训练镜像。独占板锁下重新完成 PLAT 全项复核，再按原负载与顺序运行第 2、3 个独立训练启动。每约 5 秒采全板忙时，连续 6 次严格低于 2.91% 即可开始训练。最长等待 30 分钟。到时仍未连续达标，则按单调时钟取最后 600 秒的全部采样，中位数 ≤2.91% 即放行，中位数 >2.91% 则停止。收据保存原始采样、最后 600 秒的中位数、最大值、严格低于阈值的次数和实际放行方式。正式比较的 10 个区块及三臂首启沿用原安静门禁。

## 12 月 10 日 NEW 构建轮次裁定

PM 批准 K′-AFDO-NEW 以一轮构建及消费审计作为入场要求。K5a 在相同源码、配置、补丁及工具链下已对两臂各构建两轮并验证逐字节一致，本次 NEW 仅更换 profile。若裁定到达时第二轮已经启动，允许其完成并记录实测复现结果。

本轮按已启动的情形执行。2026-12-10T05:46:47-08:00 的构建心跳记录了正在运行的 afdo-repeat，进程 PID 1730203。第一轮 zImage 为 15,214,072 B，build-id 为 `4fb3180da5d48902bf287d183af2b4ee30835a6c`。第二轮结束后核对过期或不匹配警告、正值 AppliedSamples 函数数、pipe 前 50 函数放置及镜像大小，通过才封存 C 臂并开始三臂首启。正式测量的区块顺序、门禁、终点和统计口径沿用原登记。[构建心跳与第一轮产物](evidence/56-k5c-new-build-decision/receipt.json)

## C 臂封存

构建复现通过。build-id 4fb3180da5d48902bf287d183af2b4ee30835a6c，镜像 SHA-256 94b241a951437cddac9ff4e4461888d09c421193d697454f3f6750f0c6dee9d6，profile SHA-256 190620d1b5a6a3c3392c26bf3ff80a2ee0f92d243aed911947c0d2c6f6cc4157。
