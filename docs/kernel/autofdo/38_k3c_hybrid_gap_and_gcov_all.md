# K3c HYB-v2 的 pipe 差距与全内核 GCOV 静态可行性

**建议暂缓全内核 GCOV。** 两次各自相对 K-BASE 的配对测量中，HYB-v2 的 pipe 为 −3.194%，K-AFDO-GCOV 为 −7.027%，改进幅度相差 3.833 个百分点。合并后 GCOV pipe Top 50 的 profile 热度分类和链接区域均未变。HYB-v2 加入 R1 上下文后，已观察 pipe 路径周围的代码与布局也发生变化，L1I refill 的反向变化最值得跟踪。现有归档不足以把差距量化归因到具体函数、指令或链接顺序。 [K2c GCOV 测量](32_k2c_gcov.md) · [K3b HYB-v2 测量](37_k3b_hybrid_v2_measurement.md) · [证据索引](evidence/38-k3c/index.json)

## R1 函数与 pipe 调用链

从 K3a 三段已合并 GCOV pipe profile 按入口次数沿用同一前 50。读取三个 K1e 原始 `perf.data`，固定 CPU3、comm=`sched-pipe`，使用 K-BASE 的已验证 build-id 与 ARM32 ELF 有尺寸符号映射栈帧。叶 PC 原样，父帧用 A32 返回地址减 4。只纳入含 `pipe_read` 或 `pipe_write` 且含一个 Top 50 函数的栈，共 124,235 条，涉及 64 个已解析函数名，其中 14 个在 Top 50。对 846 个 R1 根按相对栈序找调用者与被调用者，主要口径得到 15 个；放宽 pipe 入口条件后有 27 个。定时器、软中断与 TCP 路径可出现在任务被中断的栈上，表中栈关系包含这类同栈。高频三条相邻边经 K-BASE A32 `bl` 验证。 [K3a 选取规则](36_k3a_hybrid_v2_and_pipe_gap.md) · [逐边方向和频次](evidence/38-k3c/stacks.json) · [三条直接调用](evidence/38-k3c/direct-calls.txt)

权重取已封存 HYB-v2 的最终值，R1 缩放因子为 99,004。入口使用初始 `head+1`，15 个函数均为 1。表中的热度倍数按该根及其内联上下文的最大单行计数除以 220,564，自己的最大行另列。每行列出最常见的 Top 50 栈关系，完整多边关系和 846 个新增根见收据。 [profile 权重与分类](evidence/38-k3c/weights.json)

| R1 外层函数 | Top 50 关系，调用方向 | 函数头总重 | 本体最大行 | 含内联最大行 | 相对热阈值 |
| --- | --- | --- | --- | --- | --- |
| `arm_copy_from_user` | `_copy_from_iter` → `arm_copy_from_user` ×4,460（相邻） | 943,904,136 | 495,218,008 | 495,218,008 | 2245.23× 热 |
| `rcu_all_qs` | `__cond_resched` → `rcu_all_qs` ×667（相邻） | 180,484,292 | 79,599,216 | 79,599,216 | 360.89× 热 |
| `set_ptes` | `__kmap_local_pfn_prot` → `set_ptes` ×240（相邻） | 94,548,820 | 30,295,224 | 30,295,224 | 137.35× 热 |
| `__run_timer_base` | `_raw_spin_unlock_irqrestore` → `__run_timer_base` ×12 | 3,069,124 | 792,032 | 1,881,076 | 8.53× 热 |
| `run_timer_softirq` | `_raw_spin_unlock_irqrestore` → `run_timer_softirq` ×12 | 34,948,412 | 0 | 23,661,956 | 107.28× 热 |
| `call_timer_fn` | `call_timer_fn` → `_raw_spin_unlock_irqrestore` ×6（相邻） | 13,167,532 | 13,068,528 | 13,068,528 | 59.25× 热 |
| `rcu_core` | `__kmap_local_pfn_prot` → `rcu_core` ×3 | 14,058,568 | 1,089,044 | 6,435,260 | 29.18× 热 |
| `__dev_queue_xmit` | `_raw_spin_unlock_irqrestore` → `__dev_queue_xmit` ×1 | 396,016 | 99,004 | 198,008 | 0.90× 未达热阈值 |
| `__tcp_transmit_skb` | `_raw_spin_unlock_irqrestore` → `__tcp_transmit_skb` ×1 | 495,020 | 99,004 | 99,004 | 0.45× 未达热阈值 |
| `ip_finish_output2` | `_raw_spin_unlock_irqrestore` → `ip_finish_output2` ×1 | 693,028 | 99,004 | 99,004 | 0.45× 未达热阈值 |
| `note_gp_changes` | `__kmap_local_pfn_prot` → `note_gp_changes` ×1 | 10,593,428 | 9,009,364 | 9,009,364 | 40.85× 热 |
| `rcu_report_qs_rdp` | `__kmap_local_pfn_prot` → `rcu_report_qs_rdp` ×1 | 1,584,064 | 990,040 | 990,040 | 4.49× 热 |
| `tcp_keepalive_timer` | `_raw_spin_unlock_irqrestore` → `tcp_keepalive_timer` ×1 | 198,008 | 99,004 | 99,004 | 0.45× 未达热阈值 |
| `tcp_xmit_probe_skb` | `_raw_spin_unlock_irqrestore` → `tcp_xmit_probe_skb` ×1 | 297,012 | 0 | 297,012 | 1.35× 热 |
| `tmigr_handle_remote` | `_raw_spin_unlock_irqrestore` → `tmigr_handle_remote` ×1 | 2,574,104 | 990,040 | 990,040 | 4.49× 热 |

## 两版消费、代码生成与布局

两个原始保留 ELF 的 GNU build-id 均与构建收据匹配。热区与冷区按配套 map 的输入节和链接符号标记识别，最终输出同属 .text。Top 50 在两版均有 38 个带尺寸的非内联正文，其中 25 个在热区、4 个在冷区、9 个位于其它 .text。38 个正文中 15 个在所扫调用者中也出现内联实例，另有 3 个只有内联实例，余下 9 个在扫描范围内未找到可归属实例。内联检查使用两版 DWARF，范围为所观察路径及 Top 50 的正文，4 B 步进。静态地址覆盖以完整已发射函数区间及所见内联 PC 计算，可能包括未执行字节和 literal pool。 [全部地址、尺寸、内联和窗口](evidence/38-k3c/layout.json) · [逐函数对照](evidence/38-k3c/functions.tsv)

以下位置为代表性函数。未在 Top 50 的 `pipe_read`、`pipe_write` 作为实际栈入口额外列入。

| 函数 | K-AFDO-GCOV 地址 / 大小 / 区域 | HYB-v2 地址 / 大小 / 区域 |
| --- | --- | --- |
| `pipe_read` | `0xc024e794` / 968 B / .text.hot | `0xc0273d00` / 928 B / .text.hot |
| `pipe_write` | `0xc024eb5c` / 1484 B / .text.hot | `0xc02740a0` / 1468 B / .text.hot |
| `_copy_from_iter` | `0xc0bb910c` / 1884 B / .text，另见内联 `copy_page_from_iter`@0xc024fdc8 | `0xc0b22190` / 1988 B / .text，另见内联 `copy_page_from_iter`@0xc0263aa8 |
| `__schedule` | `0xc152c0dc` / 2680 B / .text（.sched.text） | `0xc152f838` / 2652 B / .text（.sched.text） |
| `mutex_lock` | `0xc152d9cc` / 80 B / .text（.sched.text） | `0xc153163c` / 80 B / .text（.sched.text） |
| `_raw_spin_unlock_irqrestore` | `0xc1533a2c` / 80 B / .text（.spinlock.text） | `0xc1537508` / 80 B / .text（.spinlock.text） |
| `arch_local_irq_restore` | `0xc028091c` / 28 B / .text.hot，另见内联 `vfs_write`@0xc0213be0 | `0xc02ca7cc` / 28 B / .text.hot，另见内联 `uncharge_batch`@0xc021c2e8 |
| `update_curr` | `0xc025f04c` / 1312 B / .text.hot | `0xc02bbb20` / 1236 B / .text.hot |
| `arm_copy_from_user` | `0xc0aa2998` / 80 B / .text | `0xc025b15c` / 80 B / .text.hot |
| `rcu_all_qs` | `0xc0ab4038` / 256 B / .text | `0xc0270624` / 412 B / .text.hot |
| `set_ptes` | `0xc0a9d480` / 184 B / .text | `0xc025c7e4` / 224 B / .text.hot |
| `run_timer_softirq` | `0xc0bd4a98` / 84 B / .text | `0xc0259e3c` / 3504 B / .text.hot |
| `vfs_write` | `0xc0213b08` / 1124 B / .text.unlikely，另见内联 `ksys_write`@0xc0279b44 | `0xc0227970` / 1120 B / .text.unlikely，另见内联 `ksys_write`@0xc028e6d4 |

| 函数集合 | GCOV 的 4 KiB 页 / 64 KiB 窗口 / 64 B 块 | HYB-v2 的 4 KiB 页 / 64 KiB 窗口 / 64 B 块 |
| --- | --- | --- |
| pipe 栈所有已解析函数 | 51 / 22 / 893 | 47 / 19 / 897 |
| 栈中 14 个 Top 50 | 10 / 8 / 114 | 10 / 6 / 119 |
| GCOV Top 50 | 43 / 19 / 432 | 43 / 19 / 419 |
| 主口径 15 个 R1 | 17 / 8 / 265 | 13 / 5 / 265 |

已观察路径中有 11 个函数从普通 .text 进入热区，另有 1 个从普通 .text 进入冷区。三条直接边对应的 R1 函数均由普通 .text 进入热区，`rcu_all_qs` 从 256 B 增至 412 B，`set_ptes` 从 184 B 增至 224 B。另有 `run_timer_softirq` 从 84 B 增至 3,504 B。HYB-v2 的全局热区由 334,492 B 扩至 559,656 B，带 call-graph profile 的对象由 159 增至 388。pipe 路径静态覆盖页与窗口缩小，64 B 块数从 893 到 897。静态覆盖不提供动态访问顺序、缓存组竞争或频度。 [区间与覆盖并集](evidence/38-k3c/layout.json)

共同的 2,151 个 GCOV 根逐项比对。热阈值由 267,764 降至 220,564，冷阈值由 54 升至 60。按 `head+1` 有 37 个温→热、12 个温→冷。按最大行计数有 39 个温→热、9 个温→冷，含内联与仅本体的数量相同。Top 50 和已观察 pipe 路径中共同的 GCOV 根均无这三种分类变化。846 个新增 R1 根在 GCOV 中无记录，其中 294 个根的上下文至少有一条热行，235 个根自己的行达到热阈值。 [迁移函数及两边数值](evidence/38-k3c/weights.json)

已有诊断重放的前 20 列表重合 16 个函数，归档记录覆盖率 16/16 相同，正值 AppliedSamples 汇总在 15 个发生变化。HYB-v2 同时带 FS discriminator 标记，GCOV 文件无该标记。LLVM 依标记选择完整或基础调用点 discriminator，见 `SampleProf.cpp:292–305`、`SampleProfReader.cpp:846–856`。两版归档无法把该项与新增 R1 内联及布局输入的效应分别估计。 [已有重放对照](evidence/38-k3c/consumption-overlap.json) · [profile 标记](evidence/36-k3a/hyb-v2-gate.json)

机制计数中，pipe 的 L1I refill 相对各自 K-BASE 为 GCOV −23.594%、HYB-v2 +14.029%，内核 cycles 为 −5.316%、−1.973%，内核指令为 −5.817%、−4.859%。r02 与 r10 的降幅在 HYB-v2 更大。证据支持 HYB-v2 改变了热路径周围的最终代码与取指行为，现有数据不足以确定 L1I refill 增量的具体来源及其对墙钟的独立贡献。两个效应估计来自独立的 K-BASE 配对。 [GCOV 机制计数](evidence/32-k2c-gcov/board/mechanism-analysis.json) · [HYB-v2 机制计数](evidence/37-k3b/board/mechanism-analysis.json)

## 全内核 GCOV 静态可行性

Linux 6.12.80 / ARM32 可配置。K-BASE `7fffbec5` 的 `arch/arm/Kconfig:32` 选择 `ARCH_HAS_GCOV_PROFILE_ALL`。`kernel/gcov/Kconfig:4–10,37–51` 要求 DEBUG_FS、关闭 COMPILE_TEST、满足架构门禁，并由 GCOV_KERNEL 启用 CONSTRUCTORS。归档 arm-rpi4 配置符合前提，K2a 已在同源配置通过 olddefconfig。 `scripts/Makefile.lib:153–160,233–234` 依对象、目录、全局选项决定 C 编译是否加覆盖参数，默认全量包括内建与模块。全量仍需独立 release、模块及 ABI 核验。 [K2a 配置收据](evidence/29-k2a/r2/gcov-config.diff) · [K2b ABI](31_k2b_kgcov_training.md)

- 保持 `noinstr`、`__cpuidle` 与其它 `__no_profile` 路径排除。`include/linux/compiler_types.h:385–402`、`include/linux/compiler_attributes.h:251–255` 给 Clang 跳过单函数的属性，K2a 的 A32 notes 探针已验证。通用入口 C 若进入配置，保持 `kernel/entry/common.c:74,215–236,328,369–389` 的标注。ARM32 现用的 `arch/arm/kernel/entry-armv.S`、`entry-common.S`、`head.S`、`head-common.S` 等汇编入口天然不走 C 插桩。 [noinstr 试验证据](evidence/29-k2a/r2/fixture/arm-noinstr-proof.json)
- 保持独立链接的 `arch/arm/boot/compressed/`、`arch/arm/vdso/` 独立 C 对象与 host 工具在全局 GCOV 之外。引用见 `arch/arm/boot/compressed/Makefile:9–15,91–100,148–151` 和 `arch/arm/vdso/Makefile:6–23,39–44`。不要为这两个目录设置局部 `GCOV_PROFILE := y`。已显式保持关闭的 ARM 可见测试对象为 `lib/test_bitmap.o`。 [已有排除清单](evidence/29-k2a/r2/gcov-exclusions-relative.txt)
- 首轮全量方案应把 `init/main.o` 和 `kernel/gcov/{base,fs,clang}.o` 作为保守排除。前者含 `start_kernel` 和构造器调度，后者负责登记、清零和导出。启动、次级 CPU 和异常恢复经 C 入口的最早调用还需审计，例见 `arch/arm/kernel/setup.c:1102`、`arch/arm/mm/fault.c:646–663`。普通 `__init` 自身不会关闭 GCOV。当前源码未声明整目录 ARM 启动 C 均需排除，静态估算保留这一不确定性。

同一 arm-rpi4 vmlinux map 中按 C 对象输入代码大小计量。选择性 GCOV 对应 323 个带 C 代码的已链接单元，占 11.97% 静态 C 代码字节。全局选项减去上述保守排除和已标注段，可覆盖约 2,836/2,837 个 C 单元和 99.95% C 代码字节。这是启动审计前的静态上界，不含模块和未能判定源文件的输入。91.44% 的原口径是 K1e 五负载的 C 行权重，选择性覆盖 633,262/692,526。全量在该口径最多再纳入 59,264 权重，即 8.56 个百分点。分母内有 2 权重无法唯一归属。 [目录选择](evidence/30-k2b/selection.json) · [静态 C 对象统计](evidence/38-k3c/layout.json)

### 规模与训练成本

| 量 | 归档观测 | 全量估算及假设 |
| --- | --- | --- |
| 构建 | K-BASE 完整 GBS 5,131 s。选择性 1,315 s 得到 XZ 镜像，4,942 s 打包被守卫终止 | 约额外 4–24 min 的排程情景。假设 C 编译占原墙钟 50–80%，新增被插桩编译的 C 代码占 88%，单位编译开销增加 10–40%。完整打包耗时未测 |
| zImage | K-BASE gzip 15.0 MB。选择性 gzip 17.4 MB、XZ 11.4 MB | 按新增计数随 C 字节或 TU 数线性增长，gzip 35.1–36.2 MB，套用选择性压缩比时 XZ 23.1–23.7 MB。归档 boot_a 可用镜像上限 15,880,192 B，情景值超出 |
| 链接内存粗估 | .text 为 BASE 20.05 MB、选择性 24.87 MB。选择性链接地址跨度增加 4.97 MB | 同模型推得 .text 60.3–62.3 MB，链接跨度增量 41.5–43.6 MB。跨度含对齐空洞，实际驻留及模块、debugfs 开销待验证 |
| pipe 训练 | 固定 250,000 次，同配置负载日志中位 6.250 s（K1e 带 perf）与 10.978 s（选择性 GCOV），比值 1.76× | 假设新增动态区域每单位 C 行权重开销相同，示例为 BASE 的 1.83×。原对照跨内核与采集方式，且 91.44% 来自五负载合并 |
| pipe 导出 | 每段 327 节点、2.286 MB tar，从开始导出到打包完成 9 s | 每 TU 体积和导出速率不变时约 20.1 MB、79 s 每段。读出期间仍有计数变化，逐文件快照偏差可能扩大 |

上表是与实测选择性数据绑定的静态情景。对象级独立外推曾给出 gzip 约 39 MB，与本次情景都超出现有单镜像空间。XZ 压缩比、全量链接、启动、真实运行开销与模块增长仍待验证。 [七对象试验](29_k2a_irq_shadow_and_gcov.md) · [选择性构建记录](31_k2b_kgcov_training.md) · [数据和公式](evidence/38-k3c/gcov-all-estimates.json)

建议优先做范围小且可解释的验证。可将选择性 GCOV 扩到 `kernel/rcu/tree.o`、`arch/arm/mm/mmu.o`、`arch/arm/lib/uaccess_with_memcpy.o`，再针对三条已确认调用比较计数与 R1 权重。全量 GCOV 等有独立启动空间和明确的增量覆盖需求再评估。

本轮仅读主机归档，CPU 与 I/O 使用低优先级。首次解析发现记录中基准进程的 comm 为 `sched-pipe`，改按该名字和 CPU3 核对。函数正文按源码 C 对象匹配，头文件定义用 ELF 正文核验。 [资源测量](evidence/38-k3c/analysis.time) · [分析脚本](evidence/38-k3c/diagnose.py)
