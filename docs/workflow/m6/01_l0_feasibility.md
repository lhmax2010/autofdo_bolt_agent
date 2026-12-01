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
