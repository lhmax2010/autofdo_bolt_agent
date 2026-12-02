# K4a 定向 GCOV 与 pipe 留一 profile 准备

**两项离线准备已完成。** 定向补丁将 GCOV 扩到两个 C 编译单元。按归档估算，继续使用 XZ 时镜像可留在 15.88 MB 额度内。去掉 pipe 的 GCOV profile 已封存，原 pipe 前 50 热函数中 43 个仍为热、7 个进入温区。 [证据索引](evidence/39-k4a/index.json)

## 定向加入两个对象

核查源为板用 K `0fac5de6a63091d141ad1cd3ed9d9e92b8dde708`。补丁基于 K2b 已归档的 XZ 源码 `14d2c5b1435e0a4a2b67dae45bc549092b6171dd`，只修改两个 Makefile，并通过该树的 `git apply --check`。补丁 SHA-256 为 `e9288b88ab5699f681ae0e22f6487e9e1484defce3363c6fc2985f7ad129a127`。两个对象均已链接进 K2b vmlinux，但均不在原 327 个链接 GCNO 的清单中。 [补丁草稿](evidence/39-k4a/0001-k4a-extend-selective-gcov.patch) · [源码、配置与链接收据](evidence/39-k4a/source-receipt.json)

| 目标函数 | K 中的定义和分支 | 新增对象及 Makefile规则 |
| --- | --- | --- |
| `rcu_all_qs` | `kernel/rcu/tree_plugin.h:972–993`，非 PREEMPT_RCU 分支，由 `kernel/rcu/tree.c:5783` 引入。归档普通版 TREE_RCU=y，PREEMPT_RCU 关闭 | `kernel/rcu/tree.o`，在 `kernel/rcu/Makefile:16` 的 tree 规则之后加入 `GCOV_PROFILE_tree.o := y` |
| `set_ptes` | `arch/arm/mm/mmu.c:1810–1828`，归档普通版 MMU=y、ARM_LPAE=y | `arch/arm/mm/mmu.o`，在 `arch/arm/mm/Makefile:10` 的 mmu 对象规则旁加入 `GCOV_PROFILE_mmu.o := y` |

两个目标定义均无 `noinstr`、`__no_profile` 或独立早期执行节的标注。Kbuild 支持对象级覆盖，归档 Clang 配置有 `CC_HAS_NO_PROFILE_FN_ATTR=y`。`tree.o` 内仍有 `rcu_irq_work_resched` 的 `noinstr` 定义（`kernel/rcu/tree.c:584`），由原属性保留排除。`mmu.o` 内还包含 `early_mm_init`、`paging_init` 等 `__init` 代码，后续需要用实际 GCNO 和首启检查确认整对象的影响。维持 K2b 六目录和 `GCOV_PROFILE_ALL=n`。uaccess 本轮排除，归档源中有 `copy_from_user.S:107–117` 的弱入口与 `uaccess_with_memcpy.c:259–280` 的 C 包装器。K3c 该镜像上的同名强符号落在后者。 [K2a A32 noinstr 探针](evidence/29-k2a/r2/fixture/arm-noinstr-proof.json) · [K3c 链接核对](38_k3c_hybrid_gap_and_gcov_all.md)

### Pipe 的增量覆盖估计

K2b 的 3 个 pipe 段只为原插桩集提供计数，行总重为 16,087,370,793。两个新对象均无归档 GCDA。原有直接调用点的三段行计数如下。使用 K3c 的 A32 直接调用核对关联调用者和目标。 [直接调用指令](evidence/38-k3c/direct-calls.txt) · [行计数、归属与估算](evidence/39-k4a/coverage-and-size.json)

| 新对象 | K2b 原插桩调用点 | 3 段调用点行计数 | K1e pipe 可新增行权重 |
| --- | --- | ---: | ---: |
| `kernel/rcu/tree.o` | `__cond_resched`（`kernel/sched/core.c:7263`） | 30,045,003 | 661 |
| `arch/arm/mm/mmu.o` | `__kmap_local_pfn_prot`（`mm/highmem.c:567`） | 28,182,576 | 197 |

用 K2b 行计数做一个最小范围的情景。若只为上述每个调用点计数配一行新目标正文，能得到 58,227,579 行次代理量，相当于原 GCOV pipe 行总重的 0.362%。这是调用点暴露量，实际目标计数还取决于被调用函数的分支、其它调用者和实际 GCOV 行归属。

另用 K2b 对照收据中已合并的 K1e pipe 样本作独立估计。将归档 DWARF 行与 K-BASE 链接区间匹配到编译单元。241,933 已识别 C 行权重中，原 327 个 GCNO 对应 220,676（91.21%），增加这两个对象可再覆盖 858，约 **+0.355 个百分点**，达到 **91.57%**。这是同负载周期采样的 C 行权重代理，支持新增范围较小的判断。旧的 91.44% 以五种训练负载合并为分母。 [旧选择口径](30_k2b_selective_gcov.md) · [估计输入及 SHA](evidence/39-k4a/coverage-and-size.json)

### 镜像预算

K2b 已归档的 XZ zImage 为 11,408,536 B，当前历史额度 15,880,192 B，包含保留 512 KiB 和原子写入预留的条件。两目标对象在 K-BASE 链接 map 的初始化分配输入为 71,417 B。用 K2a 七对象的实际 GCOV 增长系数估算，新增初始化字节约 105,484–222,559 B。按高值全部加入现有压缩镜像的情景为 **11,631,095 B**，余 4,249,097 B。普通 .text 增量高值 138,054 B，低于归档选择性版本的 300,208 B 对齐余量。额外计入 2 MiB 对齐扰动的灵敏度情景仍为 13,728,247 B。 gzip 归档起点为 17,378,248 B，已超过额度。压缩与链接的估计需用 K4b 实际产物核对。 [K2a 七对象测量](29_k2a_irq_shadow_and_gcov.md) · [K2b 镜像记录](31_k2b_kgcov_training.md) · [容量公式](evidence/39-k4a/coverage-and-size.json)

## K-AFDO-GCOV-LOO

使用 K2b 原转换器已封存的逐段未缩放计数文本。它们沿用了 GCDA/GCNO 时间戳校验、K-BASE 唯一链接名与声明源码定位、block 0 入口次数、同一行按块最大值、源文件过滤与外层根筛选。用 LLVM 22.1.8 `llvm-profdata merge --sample --extbinary` 对全部 15 段做等权对照重放，逐字节复现原封存。候选只保留 3 会话的 mmfault、tmpfs、syscall、ToS 共 12 段，并采用同一条命令。独立逐函数求和核对 total、head、行偏移与计数，验证全量等于保留加剔除。两份读回均无 FS discriminator，候选通过 `llvm-profdata show --sample` 及文本读回。阈值从 extbinary SummarySection 解码并按 K3a 的 99% / 99.999% 规则重算。 [分段 SHA、合并证明和 50 函数对照](evidence/39-k4a/loo-receipt.json) · [命令](evidence/39-k4a/commands.log)

| Profile | 根函数 | 热阈值 | 冷阈值 | 总行权重 |
| --- | ---: | ---: | ---: | ---: |
| K-AFDO-GCOV | 2,151 | 267,764 | 54 | 62,571,612,853 |
| K-AFDO-GCOV-LOO | 2,063 | 174,772 | 48 | 46,484,242,060 |

候选减少 88 个 profile 根。按独立的 pipe-only K2b 入口计数排名，原 Top 50 的入口 `head+1` 与最大行权重两种口径均为 **43 热、7 温、0 冷、0 缺失**。降为温区的函数如下。其余 43 个的计数与分类已逐项归档。 [逐函数原值和留一值](evidence/39-k4a/loo-receipt.json)

| Pipe 排名 | 函数 | 原 head+1 | LOO head+1 | LOO 最大行权重 |
| ---: | --- | ---: | ---: | ---: |
| 21 | `kill_fasync` | 21,446,017 | 20,224 | 20,223 |
| 27 | `timestamp_truncate` | 16,433,229 | 172,410 | 172,409 |
| 28 | `current_time` | 16,433,191 | 172,407 | 172,406 |
| 32 | `_copy_from_iter` | 16,222,055 | 39,338 | 39,337 |
| 40 | `clear_user` | 11,130,385 | 173,898 | 173,897 |
| 41 | `__rseq_handle_notify_resume` | 11,117,900 | 162,712 | 162,711 |
| 47 | `prepare_to_wait_event` | 10,551,281 | 44,716 | 44,715 |

封存 SHA-256 为 `3e9bede8a33d5faf12bf839062a576b18b40caff731dbfaff0e613f4d788bc21`。 [候选 profile](evidence/39-k4a/K-AFDO-GCOV-LOO.prof) · [SHA 文件](evidence/39-k4a/K-AFDO-GCOV-LOO.prof.sha256)

本轮只读主机归档，在低 CPU/I/O 优先级下完成。K4b 的构建与板上验证留待 M6 L2 结束后的另行通知。 [资源收据](evidence/39-k4a/run.time) · [重放脚本](evidence/39-k4a/prepare.py)
