# M6 L0 主机可行性与 L0b 停止报告

2026-12-01 PST。设计原文 SHA-256 为 `518579ccf8a99b8bc65f374f22c8c1cb011ae0cb36d8bdbd7822145a1032dfa0`，入库提交 `e2e1b866`。本地 LLVM 源码为 `f999bd406c0a70fe8107aa992164fe6945c5d46a`，`cmake/Modules/LLVMVersion.cmake:3–11` 确认为 22.1.8。以下源文件路径以 `src/llvm/` 为根。 [设计原文](00_design_v0.1.md)

**停止点为 L0 §5.1 的排序取证行为。** `--print-symbol-order` 选项存在，但既不为本设计的纯 L-OF 链接写出结果，也不为 L-BP 链接写出结果。它在 hfsort 路径中写的是显式顺序覆盖前的调用图顺序。L0b §3 要求的 LLD 实际排序函数数、以及设计 §3.2 的列表匹配率交叉核对，不能按当前证据口径完成。

## 选项与源码逐项核对

| 项目 | 判定与行为 | 源码位置 |
| --- | --- | --- |
| `-finstrument-function-entry-bare` | **[已证实]** Clang 给合格函数添加 `instrument-function-entry-inlined`，后端在内联之后插入入口调用。ARMv7 使用无实参的 `__cyg_profile_func_enter_bare`。`no_instrument_function`、naked 和 available-externally 函数有明确跳过条件。 | `clang/include/clang/Options/Options.td:3045–3048`，`clang/lib/CodeGen/CodeGenFunction.cpp:571–578,1159–1167`，`llvm/lib/CodeGen/TargetPassConfig.cpp:891–895`，`llvm/lib/Transforms/Utils/EntryExitInstrumenter.cpp:25–38,51–74,103–139,168–178` |
| `-mllvm -pgo-temporal-instrumentation` | **[已证实]** 开启时标记 temporal profile，在常规 IR PGO 计数前另外插入 timestamp 探针。raw reader 读取首槽并转入 trace，首槽不作为函数计数输出。这一结构不能证明 FFmpeg 两种真实构建的计数相等。 | `llvm/lib/Transforms/Instrumentation/PGOInstrumentation.cpp:282–284,456–470,1009–1039`，`llvm/lib/Transforms/Instrumentation/InstrProfiling.cpp:1177–1206`，`llvm/lib/ProfileData/InstrProfReader.cpp:483–498,749–775` |
| `llvm-profdata merge` | **[已证实]** 读取并保留时序 trace，indexed writer 写入 trace 与 stream size。默认蓄水池 100 条，每条最多 10,000 项，可用 `--temporal-profile-trace-reservoir-size` 与 `--temporal-profile-max-trace-length` 设置。满池时作随机替换。源码注明跨次合并改变蓄水池大小可能带来偏差。 | `llvm/tools/llvm-profdata/llvm-profdata.cpp:265–277,851–856,972–977`，`llvm/lib/ProfileData/InstrProfWriter.cpp:333–374,608–618` |
| `llvm-profdata order` | **[已证实]** 读取时序 trace，对符号节点运行 Balanced Partitioning，输出函数名和函数数。可选 test trace 的内建统计按 32 函数每页估计。 | `llvm/tools/llvm-profdata/llvm-profdata.cpp:62–67,3409–3469` |
| LLD `--irpgo-profile`、`--bp-startup-sort=function` | **[已证实]** `function` 启用启动函数 BP，必须提供 profile，与显式 `--call-graph-ordering-file` 互斥。通过时序 trace 名匹配输入节。对 IRPGO 内部符号先解析并丢弃源文件前缀，再归一到 root symbol，同名可命中多个输入节。真实 FFmpeg 的重名与 thunk 影响仍待实测。 | `lld/ELF/Options.td:148–153`，`lld/ELF/Driver.cpp:1218–1243`，`lld/ELF/Writer.cpp:1104–1117`，`lld/ELF/BPSectionOrderer.cpp:65–100`，`lld/include/lld/Common/BPSectionOrdererBase.inc:168–197` |
| LLD `--verbose-bp-section-orderer` | **[已证实]** 汇报排序节数、字节和启动函数类别的节数。在 Thumb 样例中显示 4 个 startup sections、8 B。此计数的实现单位是节。 | `lld/ELF/Options.td:158–159`，`lld/ELF/Driver.cpp:1230–1235`，`lld/include/lld/Common/BPSectionOrdererBase.inc:346–365` |
| LLD `--symbol-ordering-file` 与调用图排序 | **[已证实]** 本地 `git merge-base --is-ancestor bcc1e58 HEAD` 退出 0，完整提交为 `bcc1e584483c8246b651290b0c2d696bd57006a9`。对于对象内嵌调用图，先算图顺序，再覆盖显式列表命中的输入节优先级，其他节保持图顺序。外部 `--call-graph-ordering-file` 与显式列表仍互斥。LLD 默认 `cdsort`，在启用且存在调用图的情况下读取对象图。编译端 `CGProfilePass` 借助函数入口计数及调用点所在块的 profile 计数生成边。 | `lld/ELF/Options.td:479–480`，`lld/ELF/Driver.cpp:1188–1197,1922–1927,3510–3518`，`lld/ELF/Writer.cpp:1100–1117,1130–1149`，`llvm/lib/Passes/PassBuilderPipelines.cpp:1667–1668`，`llvm/lib/Transforms/Instrumentation/CGProfile.cpp:48–87` |
| LLD `--no-warn-symbol-ordering` | **[已证实]** 可关闭 orderfile 匹配告警。最小样例的缺失符号告警确实被压制，正式匹配率证据仍须保留告警。 | `lld/ELF/Options.td:569–571`，`lld/ELF/Driver.cpp:1614–1615`，`lld/ELF/Writer.cpp:1143,1162–1166` |
| LLD `--print-symbol-order` | **[不成立，作为 L0b 最终排序取证]** 选项已注册。只有 C³/hfsort 引用输出路径，`cdsort` 在另一分支直接返回。显式 orderfile 覆盖在调用图秩生成之后。纯 L-OF 和 L-BP 的样例均链接成功，却未生成指定输出文件。 | `lld/ELF/Options.td:403–404`，`lld/ELF/Driver.cpp:1528`，`lld/ELF/Writer.cpp:1104–1117,1130–1149`，`lld/ELF/CallGraphSort.cpp:237–264,325–346` |

## 最小链接核对

使用发布构建中已归档的 LLVM 工具，LLD 和 llvm-profdata 均报告 22.1.8。已核验 LLVM RPM SHA 为 `26907d7f933805db5768ffcb5b1f3330aa9abee5bb2a45b8dbf72f5818f68390`。使用本地 LLVM 的 `lld/test/ELF/bp-section-orderer.s` 的时序夹具和 `cgprofile-print.s` 的 ELF 符号；另以 Thumb-2 的六个独立函数节复现。首轮夹具提取仅识别 `#---` 分隔符，修正以兼容该文件的 `;--- a.s` 分隔符后，链接与十项断言全部通过。 [复现命令](evidence/l0/order-report-smoke.sh) · [工具 SHA](evidence/l0/tools.sha256) · [断言](evidence/l0/assertions.txt)

| Thumb-2 链接样例 | ELF 符号地址顺序 | `--print-symbol-order` |
| --- | --- | --- |
| BASE | `_start D C B L1 A` | 未请求 |
| L-OF | `A L1 B C _start D` | 无文件 |
| L-BP | `A B C L1 _start D` | 无文件。verbose 为 4 个 startup sections |

同一时序输入 merge 后保留 1 条、4 项 trace，将最大长度设为 2 后仍保留 1 条 trace，长度变为 2。order 输出 4 个函数。另一个有内嵌调用图的 ELF 经 hfsort 打印 `B C D A`，显式 orderfile 生效后实际地址顺序为 `D C B A`。这组用例独立检验输出文件缺失和输出文件内容早于显式覆盖。 [输出文件有无](evidence/l0/print-output.txt) · [Thumb-2 BP 日志](evidence/l0/thumb-bp-link.txt) · [图排序输出](evidence/l0/hfsort.order) · [最终顺序](evidence/l0/hfsort.final.txt)

## L0 与 L0b 交付状态

| 交付 | 状态 |
| --- | --- |
| 入口记录运行时、Thumb 符号化与单元测试 | 停止条件触发，未开始。已完成入口插入和 ARMv7 调用约定的源码核对。 |
| FFmpeg BASE、E、T 冻结构建与构建锁 | 未开始。无本轮 BUILD 树可收尾，回收 0 B。 |
| 实际有无时序插桩的逐函数计数对照 | 未测。合成 trace 用例验证工具行为，未使用 FFmpeg 的训练 profile。 |
| qemu 场景运行、E/T 训练顺序、FFmpeg L-OF/L-BP 链接 | 未开始。 |
| BASE、L-OF、L-BP × 测试／未训练场景 × 三个 DSO 的 4 KiB／64 KiB／128 KiB 模型、地址跨度和相对减少比例 | 无结果。页数模型原计划仅用于机制估计。 |

本轮仅执行源码检查与小型主机链接样例。没有请求板锁或重型构建锁。设计 v0.1 维持原文，待确认最终顺序和排序函数数的证据口径后再继续。

## PM 裁决与 L0／L0b 续做记录

2026-12-01 PST。以下口径取代上文的排序取证停点以及 v0.1 §3.2、L0b §3 指定的打印顺序核对，设计文件继续使用原 SHA。`--print-symbol-order` 仅用于 C³/hfsort 调用图排序。

1. 最终顺序取链接产物的 .text 内已定义函数符号，按地址排序。可用 `llvm-nm --numeric-sort` 或 `readelf`。使用 separate debuginfo 时，以 build-id 和 .text 地址、大小核对配对。
2. L-OF 和组合变体按列表原始条目数作分母，最终 ELF 中存在的已定义函数条目为分子。保留 LLD 原始告警与计数。对已匹配条目计算 Kendall τ，地址相同按并列处理。报告前缀字节、匹配范围及其中非列表函数的字节数；用实际地址判断是否位于 .text 前部。
3. L-BP 和组合变体以合并 profile 的 temporal trace 函数集合为参照，报告每个 DSO 的命中、匹配率、命中区间和非 trace 函数字节数。另附 LLD verbose 的节数和字节统计。
4. `lld/ELF/Driver.cpp:3510–3518` 在 GC／ICF 后读取对象内嵌调用图。随后 `lld/ELF/Writer.cpp:1104–1117` 的 BP 与调用图计算是互斥分支。启用 BP 时直接以它构建排序表，未进入调用图排序分支，也未用调用图填充 BP 未命中的节。如同时传独立 orderfile，调用图或 BP 排序表建立后才覆写列表项的优先级，见 `Writer.cpp:1119–1149`。

同一 Thumb-2 夹具把内嵌边写入 `.llvm.call-graph-profile`。仅调用图为 `D C B A L1 _start`，仅 BP 和“内嵌图 + BP”都为 `A B C L1 _start D`。两个 BP 的原始 verbose 日志逐字节一致，报告四节共 8 B。图和 BP 对未命中函数 D 的位置也不同，支持 BP 路径没有调用图回填。 [最小汇编](evidence/pm-continuation/combo.s) · [仅调用图](evidence/pm-continuation/cg.symbols) · [仅 BP](evidence/pm-continuation/bp.symbols) · [合用](evidence/pm-continuation/combined.symbols)

入口运行时由 E 单独链接。回调以归一后的返回地址去重，互斥保护首次顺序，进程退出按 ELF program headers 求 load bias、写出 build-id 与相对返回地址。离线查找前一字节所在的已定义函数区间，防止返回地址恰在下一符号边界。读取时核对 footer、溢出、build-id 和函数区间。页窗口使用完整函数虚拟地址区间并去重，每个 DSO 分别相对于 ELF 地址 0 划格。重叠的别名不重复计入执行代码字节。主机 PIE 六线程回归与 Thumb 地址、计数、匹配歧义、τ 和窗口测试等共九项通过。Clang 22.1.8 的 Thumb 汇编取证中，内联 helper 没有独立标签，外层函数保留一个 bare 回调。 [单元测试](evidence/pm-continuation/unit-tests.txt) · [Thumb clang 汇编](evidence/pm-continuation/arm-entry.s)

L0b 预登记 **N=60**、每场景三次。BBB 720p 解码用于训练，ToS 720p 解码用于测试。未训练路径选 Sintel 1080p 视频流直拷到 null，并禁用额外 stream-info 探测。它覆盖 demux、packet 和 mux 路径，避免以另一段 H.264 解码重复训练路径。分别保留每轮集合，并报告相对于三轮并集的差异。源媒体按已有输入清单 SHA 核对。真实 FFmpeg 的页数模型属于机制估计，启动时间仍需实测。

构建准备复用 M1 的锁定 RPM-MD 和 GCC/Clang 依赖清单，计划把已归档的 ARM `compiler-rt-22.1.8-1.6` 与 M1 108 包封成一个公共仓库，用于所有本轮变体。该 ARM runtime 的 SHA 为 `f8228b43c73a2e0b94cff958525f0d0b4a14631bc1b933345388c01ed2a4e625`，历史证据为 raw 版本 10。本轮另安排普通 PGOGEN（P）用于与 T 比较逐函数计数。六组宏以同一 spec 通过本地 `rpmspec` 展开及 BuildRequires 等价核对。已有 GBS armv7l 根中的 readelf 与 bash 已通过 QEMU 5.2.0 `-L` 的轻量探测。构建锁、真实 FFmpeg 运行和自动收尾由实跑收据证明。 [宏核对](evidence/pm-continuation/variant-preparation.txt) · [QEMU 预检](evidence/pm-continuation/qemu_precheck.txt)

**当前 GBS 状态为资源排队。** 首次检查可用空间 44,967,567,360 B，低于 50 GiB；下一次检查仍不足。等待每 600 秒取样，起跑等待上限 7200 秒。当前没有本轮的真实 FFmpeg 构建、有无时序插桩的逐函数计数对照、L0b 页数结果或可删除的 BUILD 树。 [开工等待收据](evidence/pm-continuation/start-gate-receipt.json)

## PM 裁决 · 共享锁与 L-TL

2026-12-01 PST。用户释放磁盘后复查 WORKDIR 所在文件系统。起跑门禁仍为 50 GiB，运行中低于 20 GiB 时只停止本任务单元。每次 GBS 在取得 `temp/host-gbs.lock` 独占锁后复查主机门禁，调用结束即释放。各变体记录门禁采样的启动前可用字节、退出后可用字节和验收清理前 BUILD 树实际分配字节。

L0b 增加 L-TL。它用与 L-BP 相同的已合并 T profdata 运行 `llvm-profdata order`，按 T 构建的 DSO 符号归属拆为三个 orderfile，通过 `--symbol-ordering-file` 链接。列表内保持工具输出先后，保留未归属项、跨 DSO 同名项、无法匹配的名称与 LLD 告警供核对。页数仍从实际 ELF 的符号地址和大小计算。L3 增加 AFDO+TL 与 PGO+TL，待相应阶段授权后试验。

`llvm-profdata order` 将函数作为排序节点，其可选的留出 trace 评估按每页 32 个函数估计。LLD BP 使用输入节的实际大小，两个顺序可能不同。L-TL 使用显式列表，存在对象内嵌调用图时，未命中节保留调用图优先级。原生 L-BP 的未命中节仍无调用图回填。源码见 `llvm/tools/llvm-profdata/llvm-profdata.cpp:3425–3445`、`lld/include/lld/Common/BPSectionOrdererBase.inc:168–214`、`lld/ELF/Writer.cpp:1100–1149`。

Thumb-2 小样例用同一份时序 profile 生成 TL 列表 `A B C L1`，带内嵌调用图的 ELF 最终顺序为 `A B C L1 D _start`，LLD 无匹配告警。第一次构造取证 ELF 时缺少 build-id，被读取器拒绝。加上正式构建使用的 SHA-1 build-id 后通过。该样例核验取证路径。 [原始函数列表](evidence/pm-tl/tool-order.txt) · [ELF 地址顺序](evidence/pm-tl/final-order.txt) · [SHA-256](evidence/pm-tl/SHA256SUMS)

用户释放磁盘后复查可用空间为 267,592,507,392 B。109 份依赖与原封存媒体已复核。调度交接保留原等待收据，第一次恢复因准备过的媒体已存在而停止，未执行 GBS。随后按准备收据读取原路径并逐项重验 SHA。05:42:30 PST，M6 获取独占锁，锁内发现另一构建仍有 GBS 和 rpmbuild 进程。本轮继续按原规则排队。主线 299 项测试通过，release 296 项通过、3 项按既有条件跳过。 [排队收据](evidence/pm-tl/build-queue.json)
