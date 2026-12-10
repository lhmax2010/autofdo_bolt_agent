# 实验室计数驱动的 ARM32 内核 AutoFDO 产品路线（草稿）

**建议在实验室单独启动选择性 GCOV 内核，量产候选使用未插桩的 Clang 消费内核。** 在已测 RPi4 上，训练包含 pipe 时，K-AFDO-GCOV 的 pipe 耗时降低 7.027%（95% bootstrap 区间降低 6.854%–7.223%）。原 IP profile 的同指标为 −0.077%（−0.350% 至 +0.170%，等价）。这些分别是相对各自配对 K-BASE 的结果；当前证据支持这台板和这组负载。[K2c 四种 profile 汇总](35_k2c_profile_comparison.md)

## 为什么在实验室计数

该 A32 配置以普通 IRQ 处理 PMU 溢出。屏蔽 IRQ 期间，计数器可以继续计数，处理程序取得的 PC 却可能落到解除屏蔽之后。在 pipe 的指令级诊断中，原 IP 分支类样本有 98.8% 集中在两个 IRQ 恢复辅助函数；对 GCOV 有明确方向的 64 个双后继分支，采样在 47 个上给出平局。旧记录无法重建单个溢出瞬间的 CPSR，也不能精确还原每段关中断代码的热度。HYB-v2 保留 GCOV 原始行计数后，pipe 变化为 −3.194%；加入采样改变了其它函数和最终布局。[IRQ 窗口的判定与限制](04_k1a_baseline.md) · [逐行和分支诊断](36_k3a_hybrid_v2_and_pipe_gap.md) · [HYB-v2 板上对照](37_k3b_hybrid_v2_measurement.md) · [链接布局分析](38_k3c_hybrid_gap_and_gcov_all.md)

## 插桩范围与镜像预算

训练配置启用 GCOV_KERNEL 和 DEBUG_FS，关闭 GCOV_PROFILE_ALL。按编译单元所在目录选择 kernel/sched、kernel/locking、fs、mm、lib、kernel；这六项覆盖原训练中 633,262 / 692,526 的 C 行权重（91.44%）。以 31 号的 **327 个已链接 GCDA 节点**作为逐对象清单和每次训练的完整性门禁。保留 noinstr、独立解压器、vDSO 与汇编入口的排除。定向扩展的两个对象 kernel/rcu/tree.o 和 arch/arm/mm/mmu.o 仍是草稿。[目录权重与选择口径](evidence/30-k2b/selection.json) · [插桩补丁](evidence/30-k2b/0001-selective-kernel-gcov.patch) · [逐对象节点清单](evidence/31-k2b/host-recovered/expected-gcda.txt) · [定向扩展探查](39_k4a_prep.md)

启动槽单镜像额度 15,880,192 B。选择性插桩的 XZ 镜像实测 11,408,536 B；全量插桩在 ARM32 有 Kconfig 支持，按选择性数据外推，全量 XZ 约 23.1–23.7 MB，超出该槽。后者为静态估计，全量内核没有完成构建与启动验证。训练内核用独立 release 与模块；GCOV 自动启用 CONSTRUCTORS，曾改变 module_layout CRC。[独立模块与镜像实测](31_k2b_kgcov_training.md) · [全量估计、适用范围和限制](38_k3c_hybrid_gap_and_gcov_all.md)

## 训练、转换与复现

每个独立启动按次序运行 pipe 60 秒、mmfault 32 MiB 60 秒、tmpfs 60 秒、syscall basic 30 秒、ToS 720p 解码 120 秒，共三次启动。每段先清零，再导出全部 327 个节点；记录归档及成员 SHA。逐段快照会纳入后台活动与导出期间产生的计数。用配套 GCNO、GCDA 和 LLVM 22.1.8 的 llvm-cov gcov 解码；以 ELF 唯一链接名、DWARF 声明文件和起始行对齐，函数入口用执行次数，同一行多个块取最大计数，排除外源位置。该转换没有内联上下文和 FS discriminator。15 段等权求和，保留 2,151 个有正行权重的根。封存输入 SHA-256 为 `23693afab064fa7ebac233346446db7a647627c3c24f3bfb7b84dc3a90c02fa9`。[训练与实际转换命令](31_k2b_kgcov_training.md) · [质量收据](evidence/31-k2b/profiles/gcov-quality.json)

LLVM ProfileSummary 以 99% 和 99.999% 计算热、冷阈值，GCOV 全量训练的读回值为 267,764 和 54；入口分类按 head+1。阈值随分布变化，更新前须重算。留一版本剔除所有 pipe 段后有 2,063 个根。K4b 的两次独立构建在普通及 RT 变体的 vmlinux 和 zImage 上逐字节一致。重新训练时分别验证 profile SHA、按段输入和同输入构建复现。[Summary 口径](36_k3a_hybrid_v2_and_pipe_gap.md) · [留一输入](39_k4a_prep.md) · [两轮构建](40_k4b_loo_build.md)

## 构建集成与交付门禁

armv7l 使用 Clang/LLD 22.1.8、LLVM=1、相同 defconfig、冻结 RPM、LOCALVERSION 和 KBUILD 身份。训练用 -fdebug-info-for-profiling 及 FS discriminator 两项 LLVM 标志；消费用 0008 的 kernel_autofdo_profile，核对日志中的 profile SHA 和 -fprofile-sample-use 实际 argv。ARM32 关闭机器函数拆分及全局 -ffunction-sections，核对冷热边界、unwind、导出符号顺序、模块 CRC/vermagic、镜像尺寸和模块 BTF 兼容性。保留原始 vmlinux、build-id、链接 map、命令与优化备注。每个产品候选须重新验证消费、启动及配对性能。[ARM32 适配](07_k1c_kbase_build.md) · [消费与布局](19_k1e_training_build_evidence.md) · [导出表诊断](23_k1f_1d_export_order_and_kafdo_boot.md) · [共享模块复验](24_k1f_1e_shared_modules_and_symbol_order.md)

## 跨负载与补丁级别

K4c 完成 10 个三臂区块。全量训练的 pipe 耗时变化为 −7.107%（95% bootstrap 区间 −7.255% 至 −6.953%），去掉全部 pipe 训练后的变化为 −0.949%（−1.094% 至 −0.797%，实用界 1%，判定未定）。点估计保留 13.35%。在这次训练组合中，其他负载只迁移了很小一部分 pipe 收益。[K4c 三臂比较](51_k4c_results_final.md)

从 6.12.80 更新到 6.12.87，旧 profile 的 2,151 个根函数中有 2 个受到直接源码编辑，可比口径下仍有 2,142 个函数记录到正值 AppliedSamples。相同 K′ 内建配置下，旧 profile 相对 K′-BASE 的 pipe 耗时变化为 −3.850%（−4.210% 至 −3.527%，更快）。相对于旧内核全量收益，点估计保留 54.18%。旧内核使用模块，K′ 将对应功能内建，两次测量时间也不同；这个比例不能直接量化 profile 过期的影响。[K5a 构建与消费](52_k5a_build.md) · [K5b 配对与分层结果](54_k5b_results.md)

## 更新规则草案与 K5c 验证

产品训练应纳入需要获得收益的目标负载，并在同配置 BASE 上验证实用收益。当关键路径源码或内联结构改变、正值消费异常或收益减小时，建议将重训候选与旧 profile 在相同新内核上直接配对。正值消费函数数持平仍可能伴随性能收益变化。对 6.12.80 → 6.12.87 这次更新，若产品以 pipe 为主目标，建议在新内核上重训。相同配置、同一测量窗口下，重训相对旧 profile 的 pipe 耗时变化为 -1.643%（95% bootstrap 区间 -1.827% 至 -1.470%），超过 1% 实用界；其余四项终点的新旧 profile 比较均判为等价。旧 profile 仍有收益。是否对其他补丁级别重训，宜以目标负载的配对实测决定。更广的平台和补丁周期仍需独立验证。[K5c 登记](56_k5c_registration.md)

后续分别记录墙钟、机制计数、静态尺寸和驻留内存。已有随机布局对照仅覆盖一个种子，各项布局改变的独立贡献仍待区分。[布局对照](27_k1f_2_resume_aa_layout.md) · [K3c 布局证据](38_k3c_hybrid_gap_and_gcov_all.md)

[K5c 三臂配对结果](57_k5c_results.md)
