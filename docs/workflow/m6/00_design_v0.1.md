# M6 设计 v0.1：启动布局研究（Orderfile 与 LLD PGO 启动排序）

| 项目 | 内容 |
|---|---|
| 版本 | v0.1（初稿，待 PM 与评审确认后锁定） |
| 目标 | 回答三个问题：① 启动函数顺序能否由 AutoFDO 采样得到，还是必须插桩；② "AutoFDO 优化代码、插桩优化链接"的混合方案是否可行；③ Chrome 式 Orderfile 与 LLD PGO 启动排序（时序 PGO + `--bp-startup-sort`）哪个更好 |
| 对象 | FFmpeg（沿用 M1/M2 的包、冻结依赖、spec、媒体与工作流），目标 DSO：libavcodec、libavformat、libavutil |
| 板子 | RPi4 armv7l Thumb-2（主，最接近 TV），RPi5 aarch64（复核） |
| 依据 | WebEngine Orderfile 报告（只用其公开结论作背景，不引用原文）；M1、M2a、M2b 设计与报告；workflow v0.3 |
| 不在本阶段 | 改动 WebEngine 或其他包；GCC 构建；BOLT（M4）；函数内冷热拆分；ThinLTO |
| 标注 | **[已证实]** 已有证据；**[需核实]** L0 必须在 LLVM 22.1.8 源码或实测中确认；**[预登记]** 看结果前锁定 |

---

## 0. 背景与核心问题

1. **Orderfile 本质上是插桩得到的。** Chrome/WebEngine 方式用 `-finstrument-function-entry-bare` 在每个非内联函数入口插入回调，记录启动过程中函数首次执行的顺序，再由 LLD `--symbol-ordering-file` 把这些函数排到前面。它解决的是**启动时加载多少代码页**（主缺页、代码常驻量、启动时间），不是稳态 CPU 速度。
2. **我们的 AutoFDO/PGO 只解决稳态速度。** profile 按执行频度排序。启动代码多数只执行一次，在频度 profile 中被判为冷代码，所以 AutoFDO/PGO 不会自动带来 Orderfile 的效果。我们现有构建已经隐式得到 LLD 调用图排序：M1 构建记录显示 FFmpeg 97/97 条编译命令带 `-ffunction-sections -fdata-sections` **[已证实：M1 attempt-11 rebuild 记录]**，有 profile 时编译器输出 `.llvm.call-graph-profile`，LLD 默认按它排列热函数 **[需核实]**。但这部分的贡献从未单独测过。
3. **LLD 已有基于 PGO 的启动排序。** 插桩 PGO 加时序插桩后，profile 同时记录计数和函数首次执行的时间顺序；LLD 用 `--irpgo-profile=<profdata> --bp-startup-sort=function` 以平衡划分排列启动函数（ELF 支持于 2025 年 2 月合入，提交 6ab034b）**[需核实：LLVM 22.1.8 中存在及行为]**。这样一次插桩构建可以同时给出 PGO 计数和启动顺序。
4. **两者可以同时使用。** LLD 自 2025 年 1 月（提交 bcc1e58）起允许 `--symbol-ordering-file` 与调用图 profile 共存：列表中的函数按列表排，其余函数仍按调用图排 **[需核实：LLVM 22.1.8]**。

本阶段测三种"顺序来源"和两种"顺序使用方式"，并测它们与 AutoFDO/PGO 代码优化的组合：

| 顺序来源 | 怎么得到 | 构建成本 |
|---|---|---|
| E：函数入口插桩（Chrome Orderfile） | `-finstrument-function-entry-bare` + 我们自己的记录运行时 | 一个专用插桩构建 |
| T：时序 PGO（LLD PGO 方案） | `-fprofile-generate -mllvm -pgo-temporal-instrumentation` | 与 PGOGEN 合并为同一插桩构建 |
| S：AutoFDO 采样 | 板上启动场景 `perf record`，按首次出现时间排序 | 无额外构建 |

| 顺序使用方式 | LLD 选项 |
|---|---|
| 列表 | `--symbol-ordering-file=<list>` |
| 平衡划分 | `--irpgo-profile=<profdata> --bp-startup-sort=function` |

---

## 1. 变体

所有变体使用同一源码、补丁、spec、冻结依赖与工具链，构建锁规则与 M2b 相同：相对 BASE 只允许声明的 profile 与链接选项不同。

### 1.1 只改链接（隔离布局效果，编译不使用 profile）

| 变体 | 编译 | 链接 | 用途 |
|---|---|---|---|
| BASE | 无 profile | 默认 | 基线 |
| L-OF | 无 profile | `--symbol-ordering-file`（来源 E） | Chrome 方式 |
| L-BP | 无 profile | `--irpgo-profile` + `--bp-startup-sort=function`（来源 T） | LLD PGO 方式 |
| L-SO | 无 profile | `--symbol-ordering-file`（来源 S） | AutoFDO 能否得到顺序 |

### 1.2 组合（代码优化 + 链接优化）

| 变体 | 编译 | 链接 | 用途 |
|---|---|---|---|
| AFDO | M1 锁定 profile（`bab0130c…`） | 默认（含调用图排序） | 现有 AutoFDO 参照 |
| AFDO+OF | 同上 | 列表（来源 E，**插桩构建也使用同一 AFDO profile 编译**，保证非内联函数集合一致） | 用户提出的"AutoFDO 优化代码、插桩优化链接" |
| AFDO+BP | 同上 | 平衡划分（来源 T） | 同上，使用 LLD PGO 方式 |
| PGO | M2b RPi4 锁定 profdata | 默认（含调用图排序） | 现有插桩 PGO 参照 |
| PGO+BP | 同一时序插桩构建得到的 profdata 同时用于 `-fprofile-use` 与 `--irpgo-profile` | 平衡划分 | 一次插桩、两种优化 |
| PGO+OF | M2b profdata | 列表（来源 E，插桩构建使用同一 PGO profile 编译） | 对照 |
| PGO-noCG | M2b profdata | `--call-graph-profile-sort=none` | 消融：量化现有隐式调用图排序的贡献 |

注：时序插桩是否改变计数结果需在 L0 核实。若改变，PGO+BP 的计数部分改用 M2b 已锁定 profdata，时序部分单独插桩采集，并在报告中注明。

---

## 2. 训练与测试场景 **[预登记]**

| 角色 | 场景 | 说明 |
|---|---|---|
| 训练 | BBB 720p 冷启动解码（与现有训练输入相同） | E、T、S 三种来源使用相同的训练运行次数与命令 |
| 测试：已训练路径 | ToS 720p 冷启动，解码前 N 帧到 null | 主场景 |
| 测试：未训练路径 | 现有媒体中训练未覆盖的路径，L1 从现有材料中选定并在 L2 前锁定（例如只解码音轨，或只做 demux/probe） | 检验泛化，对应 WebEngine 报告中未训练的 eManual |
| 稳态防回退 | 现有 ToS 720p 解码计时（M1 方法） | 只对进入 L3 的候选做 |

不新增外部媒体。训练与测试输入按 SHA 分离并核对。

---

## 3. 冷启动测量模式（新增）

工作流目前只测稳态解码，需要新增 `cold-launch` 测量模式。

### 3.1 冷状态的建立
- 每次运行前，对目标 DSO 与 ffmpeg 可执行文件执行 `posix_fadvise(POSIX_FADV_DONTNEED)`，再用 `mincore` 确认驻留页为 0。不用全局 `drop_caches`，以免影响板上其他状态。无法清空时，该轮标记为技术失败。
- 两种条件：
  - **无压力**：只清目标文件缓存。
  - **内存压力**：用 cgroup v2 `memory.max` 限制测试进程。L1 先确认板子支持 cgroup v2 内存控制器；不支持时改用固定大小的 mlock 占位进程。限额在 L1 按预登记准则校准：BASE 在该限额下的主缺页数至少为无压力时的 1.5 倍，且不出现 OOM。校准后锁定，L2 起不再改。
- 再次启动（对应报告中的再进入）：在压力条件下，同一变体第一次运行结束后间隔固定时间再运行一次，单独记录。

### 3.2 指标
| 指标 | 方法 | 角色 |
|---|---|---|
| 启动时间 | ffmpeg 进程墙钟时间（解码前 N 帧），由板上包装器测量 | **主指标 [预登记]：内存压力条件下的冷启动时间** |
| 主缺页数 | 包装器 `wait4` 的 `ru_majflt` | 次 |
| 目标 DSO 读入页数 | 运行后对目标 DSO 执行 `mincore`，统计驻留页（含预读） | 次（机制） |
| 代码常驻量 | 运行中按固定帧数读取目标 DSO 的 `r-xp` 映射 `Rss`（`/proc/<pid>/smaps`），方法在 L1 确定 | 次 |
| 列表匹配率 | LLD 警告计数、`--print-symbol-order` 与最终符号顺序对比 | 构建门禁 |
| BP 排序统计 | `--verbose-bp-section-orderer` | 记录 |
| 静态尺寸 | `.text`、文件大小、目标 DSO 的 LZO/gzip 压缩大小 | 记录 |

包装器为一个小型静态程序，在 GBS 中构建并按 SHA 锁定。部署在 `/opt/afdo_agent`，不在板上安装 RPM。

### 3.3 统计
- 沿用配对 AB/BA 区块与区块 bootstrap。
- 冷启动噪声来自 SD 卡 I/O，大于稳态解码。因此 L1 先做 BASE 对 BASE 的 A/A 预试，按预试结果确定 N 和时间指标的等价界 ε_launch（预登记前提议 3%，最终值由预试决定并在 L2 前锁定）。
- 主缺页与读入页数接近确定值，报告中位数与配对差，不用于判定。
- 稳态防回退沿用 ε=1%：候选须为"等价"或"更快"。

---

## 4. 阶段

| 阶段 | 内容 | 板子 | 估计 |
|---|---|---|---|
| **L0** 主机可行性 | 核实工具链与选项；实现入口记录运行时与符号化；构建 E/T 插桩变体并在主机做冒烟 | 否 | 1–2 天 |
| **L1** 测量模式 | 实现 `cold-launch` 模式；校准压力限额；BASE A/A 预试；锁定 N、ε_launch、未训练场景 | RPi4 | 2 天 |
| **L2** 只改链接 | 采集 E、T、S 三种来源；比较 BASE、L-OF、L-BP、L-SO；回答问题 ① 和问题 ③ 的布局部分 | RPi4 | 2–3 天 |
| **L3** 组合 | AFDO、AFDO+OF、AFDO+BP、PGO、PGO+BP、PGO+OF、PGO-noCG；冷启动加稳态防回退；回答问题 ② 和问题 ③ 的完整比较 | RPi4 | 3–4 天 |
| **L4** 复核与结论 | RPi5 复测 L3 中最好的两个组合；结论报告与工作流集成方案 | RPi5 | 2 天 |
| L5（可选） | `--bp-compression-sort` 对压缩尺寸的影响（对应 SquashFS 只读分区） | 否 | 1 天 |

依赖：L3 需要 M2b RPi4 的 PGO profdata。L1 起各阶段与 K3b、M2b RPi4 共用 RPi4 板锁。L0 只占主机。

---

## 5. L0 必须核实的项目 **[需核实]**

1. LLVM 22.1.8 中以下选项存在，且行为与本设计一致：
   - `-finstrument-function-entry-bare`：是否在内联之后插入，只覆盖最终非内联的函数。
   - `-mllvm -pgo-temporal-instrumentation`。
   - `llvm-profdata merge` 是否保留时序 trace（以及 trace 蓄水池大小参数），`llvm-profdata order` 是否可用。
   - LLD `--irpgo-profile`、`--bp-startup-sort=function`、`--verbose-bp-section-orderer`、`--symbol-ordering-file` 与调用图排序的优先级、`--no-warn-symbol-ordering`、`--print-symbol-order`。
   每项引用源码文件与行号。
2. 入口记录运行时（`__cyg_profile_func_enter_bare`）：
   - 用 `__builtin_return_address(0)` 记录调用点，每个函数只记录首次。
   - 记录用无锁或低开销结构，多线程安全，进程退出时写出带 build-id 的文件。
   - 离线符号化到包含该地址的函数符号；Thumb 地址先清除最低位。
   - 只在插桩构建中链接，不进入任何被测构建。
3. 名称匹配：列表与时序 profile 中的函数名在被测构建中的匹配率。重点检查静态函数重名、IRPGO 对内部链接函数的命名（文件名前缀）在 LLD 中的映射，以及 Thumb-2 下 LLD 范围扩展 thunk 是否影响排序。
4. 时序插桩是否改变计数 profile（同一训练下，有无时序插桩的 profdata 计数对比）。
5. 主机冒烟：BASE、E 插桩、T 插桩三个 FFmpeg 构建，在 GBS 环境中完成一次合成运行，产出列表与 profdata，并由 LLD 读入。全部通过才进入 L1。

---

## 6. 判定规则 **[预登记]**

1. **问题 ①：AutoFDO 能否得到启动顺序。** 以 E 列表为参照，计算 S 列表的召回率（E 中函数被 S 覆盖的比例）。同时满足以下两条，才判定 AutoFDO 可替代插桩：
   - L-SO 在主指标上相对 L-OF 为等价（ε_launch 内）；
   - L-SO 的目标 DSO 读入页数减少量达到 L-OF 的 80% 以上。
   否则结论为"启动顺序需要插桩"。同时报告采样覆盖的理论上限：启动时长 × 采样率 × 核数，与 E 中的函数数比较。
2. **问题 ②：混合方案是否可行。** 同时满足以下三条为可行：
   - AFDO+OF（或 AFDO+BP）的稳态解码相对 AFDO 为等价；
   - 冷启动主指标相对 L-OF（或 L-BP）为等价或更快；
   - 列表匹配率 ≥ 95%。
3. **问题 ③：Orderfile 与 LLD PGO 方式哪个更好。** 在 L2（L-OF 对 L-BP）和 L3（AFDO+OF 对 AFDO+BP、PGO+OF 对 PGO+BP）两个层面比较：
   - 主指标有显著差异（CI 完全超出 ε_launch）的一方胜出；
   - 等价时按成本选择：需要的插桩构建数、列表维护成本、对名称漂移的稳健性（匹配率）、未训练场景的表现；
   - 结论须分别写明"已有插桩 PGO 的包"与"没有插桩 PGO 的包"各自的推荐。
4. **隐式调用图排序的贡献**：PGO 对 PGO-noCG 的稳态与冷启动差异，单独报告。

---

## 7. 工作流集成（以 L4 结论为准）

- 新增链接顺序设置 `ordering: none | orderfile | bp-startup | sampled`，与 `method: afdo | pgo` 独立组合。
- 新增阶段：`collect-order`（插桩启动运行）、`convert-order`（生成列表或合并时序 profile）。`rebuild` 增加链接选项，`measure` 增加 `cold-launch` 模式。
- **门禁**：列表匹配率低于阈值时构建失败。阈值暂定 95%，以 L2/L3 实测分布确定后锁定。不允许使用 `--no-warn-symbol-ordering` 隐藏不匹配。
- **陈旧检测**：每次构建记录匹配率；每次测量记录目标 DSO 读入页数。两者相对上次验收值退化超过阈值时，提示重新生成顺序。
- 运行时、符号化脚本与选项写入 `SKILL.md` 与 `explain` 输出，release 同步代码，不放报告。

---

## 8. 风险

| 风险 | 应对 |
|---|---|
| SD 卡 I/O 噪声大，冷启动测量不稳定 | A/A 预试定 N；必要时改用 USB SSD 并在两种存储上都记录；主缺页与读入页数作为机制佐证 |
| FFmpeg 启动太短，差异淹没在进程创建中 | 解码帧数 N 在 L1 校准，使 BASE 启动时间中目标 DSO 加载占主导；同时报告读入页数 |
| 名称不匹配导致静默失效 | 匹配率门禁；组合变体的插桩构建使用同一编译 profile |
| 时序插桩改变计数 | L0 核对；必要时计数与时序分开采集 |
| FFmpeg 结论不能代表 WebEngine 等大型库 | 本阶段只回答方法问题；M3（GStreamer）或其他启动关键库再验证 |
| 板子时间与 K3b、M2b RPi4 冲突 | 共用 RPi4 板锁；L0 不占板 |
