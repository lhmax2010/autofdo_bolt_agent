# K3a HYB-v2 与 pipe 采样差距

**K3a 通过。** HYB-v2 保留 GCOV 行计数，并放大同一批 R1 外层函数。按 GCOV 入口计数排序的前 200 个函数在 HYB-v2 中全部通过热入口阈值。profile SHA-256 为 `749ea96ccb1f6593669d66a277cbb7f968ff22f97b4c84d555b57d28a097eb9b`。本阶段只使用主机归档数据。 [封存 profile](evidence/36-k3a/K-AFDO-HYB-v2.prof) · [证据索引](evidence/36-k3a/index.json)

## 分区、缩放和读回

按 K2b 的外层函数名分区。GCOV 侧为 2,151 个有正行计数的函数，另外 10 个已覆盖但 GCOV 为零的函数沿用 K2b 的排除处理。其余 846 个 R1 外层函数和各自的内联上下文全部保留。F = round(62,571,612,853 / 632,013) = **99,004**。只对 R1 的头部总数和入口数、行数值、内联调用点及调用目标计数逐项乘 F。行偏移、discriminator、函数名、上下文保持原值。HYB-v1 实际采用向下缩放后取最接近的整数，低于约 49,500 的行因此可能成为零。 [K2b 混合规则](31_k2b_kgcov_training.md)

以原封存二进制为输入，使用 LLVM 22.1.8 阅读和写出 extbinary 并读取全文。按外层函数名归组后，GCOV 全部记录与原 profile 的 diff 为 0，R1 全部记录与原值乘 F 的 diff 为 0。GCOV 最大字段 4,733,138,700，缩放后 R1 最大字段 1,859,493,128。汇总行计数 71,610,183,033，所有字段、乘积和汇总均在 uint64 范围内。HYB-v2 保留 FS discriminator 标记。 [门禁收据](evidence/36-k3a/hyb-v2-gate.json) · [GCOV diff](evidence/36-k3a/gcov-v2.diff) · [R1 diff](evidence/36-k3a/r1-times-factor-v2.diff)

从 LLVM extbinary 的 ProfileSummarySection 读出阈值，再用读回的根函数和内联体行计数独立重算全部百分位。热度使用 LLVM 默认 99% 和 99.999% 阈值，热入口比较用初始入口计数 `head + 1`。前 200 默认按 GCOV 入口计数排序，函数头总数和最大行计数排名另作敏感性对照。 [LLVM ProfileSummaryBuilder](https://github.com/llvm/llvm-project/blob/llvmorg-22.1.8/llvm/lib/ProfileData/ProfileSummaryBuilder.cpp#L24-L36) · [LLVM 热入口比较](https://github.com/llvm/llvm-project/blob/llvmorg-22.1.8/llvm/include/llvm/Analysis/ProfileSummaryInfo.h#L113-L140) · [LLVM 入口初始化](https://github.com/llvm/llvm-project/blob/llvmorg-22.1.8/llvm/include/llvm/Transforms/Utils/SampleProfileLoaderBaseImpl.h#L1052-L1062)

| Profile | 外层函数 | 汇总行计数 | 热阈值 | 冷阈值 | GCOV 入口 Top 200 非热 | GCOV 函数总数 Top 200 非热入口 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| K-AFDO-GCOV | 2,151 | 62,571,612,853 | 267,764 | 54 | 0 | 5 |
| HYB-v1 | 2,997 | 723,286 | 2 | 1 | 0 | 3 |
| HYB-v2 | 2,997 | 71,610,183,033 | 220,564 | 60 | **0** | 5 |

以 GCOV 最大行计数排序时，三个 profile 的非热入口数分别为 4、1、4。三种排序下每个 profile 的入选函数均至少包含一条达到对应热阈值的行。正式门禁 0/200，低于 10%。

## Pipe 诊断

合并 K2b 的 3 个 pipe GCOV 段，按入口计数选出已核对源码声明的前 50 个 C 函数。用 K-BASE 原始 ELF `96766cfcbff8c33d83ca38152ad02f6a02dd44d4` 的 STT_FUNC 和 DWARF 验证普通 ARM32 指令位置。IP 和 R1 分别用同三份 K1e pipe 记录的原版和修正版。LLVM 地址收据的 282,871 个 IP/R1 样本各自与质量报告的目标样本总数一致。 [诊断统计和输入 SHA](evidence/36-k3a/pipe-gap-summary.json) · [逐函数和逐分支](evidence/36-k3a/pipe-gap-functions.json)

### 逐行权重和函数间排序

每个函数沿 GCOV 行偏移对齐，把原 IP 和 R1 的同名叶函数内联上下文及 discriminator 聚合到源码行，无观测的样本行记 0。各向量按本函数总重归一化，平均秩处理并列。有效行数不足或任一向量秩恒定时，该函数的 ρ 未定义。DWARF 子集仅保留 K-BASE 有对应指令的同名同文件行。

| 口径 | 方法 | 有效 / 50 | 最小 | P25 | 中位 ρ | P75 | 最大 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GCOV 记录的源码行 | 原 IP | 21 | −0.287 | 0.243 | 0.293 | 0.395 | 0.744 |
| GCOV 记录的源码行 | R1 | 21 | −0.287 | 0.243 | 0.293 | 0.395 | 0.744 |
| K-BASE 指令可映射行 | 原 IP | 20 | −1.000 | 0.372 | 0.553 | 0.769 | 0.866 |
| K-BASE 指令可映射行 | R1 | 20 | −1.000 | 0.372 | 0.553 | 0.769 | 0.866 |

全源码行口径的分布为 2 个负相关、4 个在 0 至 0.25、12 个在 0.25 至 0.50、3 个在 0.50 至 0.75。两种采样在 21 个有效函数上的逐行 ρ 完全相同。函数间以 GCOV 入口数对比 IP/R1 叶函数样本总重，前 50 的 ρ 为 **0.234 / 0.213**，全部 2,073 个可匹配 GCOV 外层函数为 **0.485 / 0.476**。

### 条件分支和指令类别

从 K-BASE A32 机器码划出块，比较直接条件分支的目标与顺序后继。每块取可对齐行的最大权重，复用 LLVM 初始块权重的取最大值规则。这个比较使用机器码的同一函数后继，涵盖 LLVM 权重传播之前的可见行。378 个函数内双后继分支中，277 个至少一侧缺少可对齐 GCOV 行。剩余 101 个有两个可评分后继，GCOV 在 37 个上打平、64 个给出方向。IP 和 R1 都有 47 个打平、13 个同向、4 个反向。双边可判时一致率为 **13/17（76.5%）**，以全体 GCOV 给出方向的分支作分母则为 **13/64（20.3%）**。 [LLVM 块权重定义](https://github.com/llvm/llvm-project/blob/llvmorg-22.1.8/llvm/include/llvm/Transforms/Utils/SampleProfileLoaderBaseImpl.h#L264-L274)

指令类别的分子用采样地址的计数，分母对每条可映射的机器指令使用其所在源码行的 GCOV 执行计数。该分母是动态指令数的近似，同一行的指令共享计数。表中单位为每百万次近似执行的样本数。只用原 ELF 对应的外层 C 函数体，排除其他内联源位置、无调试位置和没有正 GCOV 行计数的地址。影响 PC 的返回和跳转归入分支，其他访存操作含栈读写。

| 指令类别 | 静态指令 | GCOV 执行近似 | 原 IP 样本 | R1 样本 | 原 IP 率 | R1 率 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| load/store | 231 | 2,735,986,707 | 4,226 | 4,226 | 1.545 | 1.545 |
| 乘除 | 8 | 56,379,903 | 0 | 0 | 0.000 | 0.000 |
| 分支 | 244 | 4,051,428,562 | 103,178 | 51,902 | 25.467 | 12.811 |
| 其他 ALU | 446 | 6,749,302,102 | 2,561 | 2,561 | 0.379 | 0.379 |

另有 8 条有正计数的系统或屏障指令，样本为 0。原 IP 的分支类样本有 **98.8%** 集中在 `_raw_spin_unlock_irqrestore` 和 `arch_local_irq_enable`，R1 中为 **97.6%**。去掉这两个函数，分支率均为 0.310，load/store 仍为 1.545，约为其他 ALU 的 4.07 倍。访存相对 ALU 的权重偏高，原始总偏差主要集中在 IRQ 恢复辅助函数的返回指令。分子是观察到的采样 PC，行级执行近似与指令级退役次数的差异限制了指令延迟解释。

## 结论

在能比较的热函数中，函数间热度排序的对应程度低于可映射行的函数内排序。函数内仍有明显的观测不足，64 个有 GCOV 方向的分支中有 47 个无法用采样权重区分。R1 改变了 IRQ 附近的地址权重，逐行秩和可判分支方向在本组数据中维持原值。HYB-v2 可以进入 K3b，频率估计留待评审。

两项分析均在独占 host-gbs.lock、6 GiB 上限、5 GiB high、CPU 200%、零 swap 和 idle I/O 下运行。构造第一次 I/O 门禁未通过，10 分钟后复查通过。诊断解析器补齐了 profgen 地址收据尾部的元数据记录类型，最终用同一批输入重跑并独立核对目标样本数。 [构造资源](evidence/36-k3a/hybrid-host.jsonl) · [诊断资源](evidence/36-k3a/diagnostic-host.jsonl)
