# M6 与 Orderfile Generation 共享资产索引

证据基线为 `autofdo_bolt_agent` 的固定提交 `765306b6130a0f504cb6ce7d44f54580aac8e0f2`（以下称 Agent）。除另有标注，仓库内的源路径和历史报告均以该提交解析。FFmpeg 源码来自 Tizen Gerrit `platform/upstream/ffmpeg` 的 `5fe76358596f66e955f005094e6f34ca525ab23d`；LLVM 基线来自 `platform/upstream/llvm` 的 `f999bd406c0a70fe8107aa992164fe6945c5d46a`（LLVM 22.1.8）。构建依赖以原 GBS 仓库、resolved buildconf、包 SHA 和链接收据为准。源工作区的 `temp/` 路径用于定位原件，读者只有 Git 快照时需从 M6 侧取得这些保留副本。共享目录中的归档脚本保持原字节；复现条目指出历史入口及所需输入。[Agent 固定提交](https://github.com/lhmax2010/autofdo_bolt_agent/tree/765306b6130a0f504cb6ce7d44f54580aac8e0f2) · [工具与导出格式](FORMAT.md) · [目录 SHA-256](SHA256SUMS) · [共享的历史脚本](existing/manifest.json) · [设计 v0.2.2](../../workflow/m6/00_design_v0.2.2.md)

## 1. ARM32 Thumb-2 入口运行时

- **来源与依赖**。Agent 的 `workflow/packages/ffmpeg/build/m6_entry_runtime.c` 和 `launch-layout.patch`，接入上述 FFmpeg。依赖 ARM EABI/Thumb-2、Clang 的 `-finstrument-function-entry-bare`、glibc ELF 装载器、`dl_iterate_phdr` 和装载 ELF 中的 GNU build-id。
- **输入、输出及复现**。按第 3 项生成带入口插桩的采集构建，向进程传入 `AFDO_M6_ENTRY_LOG`。hook 保留现场并取 Thumb LR，进程内首次观测按顺序写入 `M6-entry-v2` TSV。原列为序号、提供方 build-id、LR 减 ELF load bias、load bias；首尾记录用于检查完整性。用第 2 项读回原件检查记录数和丢失标记。[运行时源码](../../../workflow/packages/ffmpeg/build/m6_entry_runtime.c) · [接入补丁](../../../workflow/packages/ffmpeg/build/launch-layout.patch) · [L0 验收](../../workflow/m6/04_l0_acceptance_l1_stop.md) · [入口原件](entry/raw/) · [L1 入口一致性](../../workflow/m6/evidence/l1-platform-baseline/entry-summary.json)

## 2. 入口偏移转符号与提供方归属

- **来源与依赖**。Agent 的 `workflow/afdo_wf/launch_layout.py` 中 `entry_trace`、`inspect_elf`、`freeze_entry_providers` 和 `symbolize`。输入为 TSV、对应提供方的 ELF / 匹配 build-id 的 debug ELF，依赖 Python、ELF 符号表和 ARM Thumb 地址规则。
- **输入、输出及复现**。先将提供方 ELF 按 build-id 建索引，再以 `(LR_relative & ~1) - 1` 选前一条调用指令内的字节。按覆盖该地址的已定义、带大小的函数范围解析并保存别名。该工具返回按提供方分组的函数起始地址与别名。原始 JSONL 则保存每条采集记录，并另按可执行 PT_LOAD 计算文件偏移，用匹配的 debug ELF 运行 `addr2line -a -f -i` 查内联上下文。可用原 TSV、部署身份与 [格式公式](FORMAT.md) 核对转换。[符号工具](../../../workflow/afdo_wf/launch_layout.py) · [采集方身份](entry/providers.json) · [L2 生成脚本](../../workflow/m6/evidence/l2-20261202/process-sources.py)

## 3. 采集构建 C_E、C_A、C_U

Agent 的 L0/L3 构建脚本与接入补丁接受固定 FFmpeg tree、GBS `armv7l` 冻结仓和 config、构建工作目录及资源门禁。输出 Tizen RPM、已解包的采集 ELF/debug ELF、构建锁。脚本入口均用 `--workdir --output --workflow --gate`；复现时用 `objects/build-settings.json` 的实际 GBS argv 和宏指定构建，核对 ELF SHA，再以同一 `startup-common.sh`、BBB 720p、CPU3、单线程运行各原采集脚本。需冻结 Tizen Clang、compiler-rt、LLD、媒体和 RPi4 平台。

| 构建 | 实际设置 | 原始输出 |
| --- | --- | --- |
| C_E | `m6_layout=entry`，无编译 profile | 逐轮 `.entry` |
| C_A | `m6_layout=entry`、`with_autofdo=1`，M1 AutoFDO | 逐轮 `.entry` |
| C_U | `m6_layout=combined`、`with_pgogen=1`，入口加 IR temporal instrumentation | 逐轮 `.entry`、`%m-%p.profraw` |

[L0 构建](existing/l0-build-launch.py) · [L3 构建](existing/l3-build-l3.py) · [L2 采集](existing/l2-collect-startup.sh) · [L3 采集](existing/l3-collect-l3.sh) · [实际宏和参数](objects/build-settings.json) · [L0 依赖验收](../../workflow/m6/evidence/v022/l0b-glibc-provenance.json) · [L2](../../workflow/m6/07_l2_u_family.md) · [L3](../../workflow/m6/09_l3_execution.md)

## 4. 排序输入、生成器与实际列表

Agent 的 L2 `process-sources.py <WORKDIR> <L2原目录> <构建attempt>` 与 L3 `layouts-l3.py` 保存原合并入口。对照原采集锁和 ELF 身份，从按轮原件生成下面的排序输入，再由 `workflow/afdo_wf/layout_relink.py` 对每库重放固定的 LLD 链接。每条 [实用输入清单](lists/manifest.json) 记录 arm、库、原件路径、原链接收据 SHA、输入 SHA。共 42 份 U/A/P1 实际使用的链接输入，含补列的 TF、OF-X、TL-NOCG。DEF、NOCG 通过默认设置或禁用调用图排序控制。P 在入场停止点，A2 暂停。数据使用了三个目标库 avcodec、avformat、avutil。

| 名称 | 所需输入、工具和输出 |
| --- | --- |
| OF | 已符号化的入口序列。进程内对名称去重，对每个出现过的名称取各轮首次名次的中位数，并用发布符号地址和名称稳定破同分。U-OF、A-OF-X 使用 C_E；A-OF 使用 C_A。产出逐库 UTF-8 LLD symbol orderfile，每行一个符号。 |
| TL | 同库时序 profraw 经冻结 `llvm-profdata merge` 变成 indexed temporal profdata，然后 `llvm-profdata order` 输出排序，再按对应 ELF 的名称和库边界处理以生成 LLD orderfile。U/A 的时序输入来自 C_U，P1 来自独立 P1 PGOGEN。 |
| BP | 依赖冻结 LLD 的 `--irpgo-profile=<library.profdata>` 和 `--bp-startup-sort=function`。这里的实际输入为按库合并时序 profdata；排序在 LLD 内部完成。清单收录实际使用的二进制 profile。 |
| FT | 逐轮 F 的 fault address 和 MMAP 映射到文件页，补记驻留且未显式缺页的 ELF 首页，将有交集的函数按最早页排序，跨轮合并名次。U 用 U-DEF 的 F，A 用 A-DEF 的 F。输出逐库 LLD orderfile。 |
| SO | U 族的冻结 `perf record -e cycles -c 1000003` 样本，由已核对 build-id 的映射解析 IP。按样本首次命中函数的先后建立逐轮名次，再跨轮合并为逐库 LLD orderfile。 |

[L2 列表源码](../../workflow/m6/evidence/l2-20261202/process-sources.py) · [L3 列表源码归档](existing/l3-layouts-l3.py) · [重链工具](../../../workflow/afdo_wf/layout_relink.py) · [U 布局证据](../../workflow/m6/evidence/l2-20261202/layouts-layout-artifacts.json) · [A 布局证据](../../workflow/m6/evidence/l3-a-20261202/layouts-manifest.json) · [P1 结果](../../workflow/m6/19_l3_p1_completed.md) · [A2 暂停与列表封存](../../workflow/m6/18_l3_a2_paused.md) · [P 入场停止](../../workflow/m6/20_l3_p_admission_spec_stop.md)

## 5. 发布构建参数、profile 与同一对象

- **来源、依赖及复现**。固定 Agent/FFmpeg/LLVM 均见页首。构建使用冻结 Tizen armv7l GBS sysroot、Clang/LLD 22.1.8、匹配依赖 RPM。输入为上述源码和补丁、冻结 GBS config 及下表 profile；输出为 ELF/RPM、调试文件和 ET_REL。实际 `CFLAGS`、`ASFLAGS`、`LDFLAGS`、宏及 spec/patch/config SHA 在附表，包含 `-mthumb`、`-ffunction-sections`、`-fdebug-info-for-profiling`、`-funique-internal-linkage-names`、`-fuse-ld=lld`、`--build-id=sha1`。保留内部 linkage 名后缀和编译单元身份，以实际发布 ELF 验证排序符号。用 `m6_capture_link.sh` 捕获、`layout_link_provenance.py` 封存联系，再用 `layout_relink.py` 复放相同对象。P1 的 `libavutil/timestamp.o` 加 `-fno-builtin-log10` 并有独立声明差异；P1 各臂共享修正后的对象。[参数与锁](objects/build-settings.json) · [发布对象 SHA 与 build-id](objects/publication-identity.json) · [链接采集](../../../workflow/packages/ffmpeg/build/m6_capture_link.sh) · [链接封存](../../../workflow/afdo_wf/layout_link_provenance.py) · [P1 构建差异](../../workflow/m6/evidence/p1-build-audit-20261202/README.md)

| 构建/封存身份 | SHA-256 与用途 |
| --- | --- |
| U-DEF / C_E | 无编译 profile。 |
| A-DEF / C_A | `bab0130ccf4b72952092cfbdcd0c19b820bb2e85cb7843d9ecff667225be8485`，M1 RPi4 extbinary，`-fprofile-sample-use`。 |
| C_U | 无输入编译 profile。生成的三个时序 profdata 的 SHA 见 [时序清单](temporal/manifest.json)。 |
| P1-DEF | `f446404a121b4af5eb87c3dde28c9b70231d557c9f10242215a40b159e4e19c7`，P1 indexed 编译用 `-fprofile-use`。[P1 profile lock](../../workflow/m6/evidence/l3-resume-p1-20261202/p1-profile-lock.json) |
| M2b RPi4 S4/S5 | `05171082558d2bc7706a85255832f4c6bb83618f9b3cdd4cf9250179c0bef221`，indexed PGO 候选。[S4 profile lock](../../workflow/m2b/evidence/rpi4-s3-tmpfs-s4-20261203/pgo-profile-lock.json) · [S5 与 M6 入场](../../workflow/m6/20_l3_p_admission_spec_stop.md) |

## 6. AutoFDO / PGO profile 提取与转换

- **AutoFDO**。Agent 的 `workflow/board/collect.sh`、`workflow/afdo_wf/live.py` 与 `profgen.py`，LLVM 转换源码 `llvm/tools/llvm-profgen/` 在 Gerrit `platform/upstream/llvm` 的 `c8942ae1b53099a78a97dca2b64427af6e58432b`（`sandbox/lhmax2025/afdo_profgen`）。从硬件 cycles 的 perf.data 取带映射/周期/IP 的 perf script 文本及 build-id 列表，配合匹配的 ARM32 ELF、debug DWARF 和冻结 LLVM。重放 `profgen.command` 构造的 `llvm-profgen --ip-samples`，沿用 period 权重与 `max/none/none/none` 策略，生成每 DSO extbinary 与质量 JSON。按原策略用 `llvm-profdata merge --sample --extbinary` 合并，`--sample --text` 检查跨库函数树冲突。[采样脚本](../../../workflow/board/collect.sh) · [提取和合并](../../../workflow/afdo_wf/profgen.py) · [冻结 LLVM 工具和补丁](../../profgen/delivery/01_release.md)
- **IR PGO**。Agent 的 `workflow/board/pgo_train.sh`、`workflow/afdo_wf/pgo.py` 和 `pgo_live.py` 接收 PGOGEN ELF 与训练输入，调用 compiler-rt 输出 profraw。M2b S3 用 `%m` 在 tmpfs 合并并有 `%p` 对照，S4 用冻结 `llvm-profdata merge` 生成 indexed profdata，并以 `show --counts --ic-targets --binary-ids` 等核对计数和 provider。P1 时序及编译输入的分组和合并原收据单列。输出为 indexed profile、计数审计、跨库碰撞审计和封存 SHA。[训练脚本](../../../workflow/board/pgo_train.sh) · [PGO 转换和归属](../../../workflow/afdo_wf/pgo.py) · [M2b S3/S4](../../workflow/m2b/12_rpi4_s3_tmpfs_s4.md) · [P1 编译合并收据](../../workflow/m6/evidence/l3-resume-p1-20261202/sources-compile-merge.json)

## 7. 调用图提取与权重语义

输入为固定 LLVM 22.1.8 生成的 IR、ELF 目标文件或匹配的 indexed PGO profile，依赖该工具链的 `llvm-readobj`、`llvm-profdata`、`llvm-nm` 和 `readelf`。输出分别为调用图符号对和边权、CFG 流量或带 target 的值计数。使用第 13 项复现脚本重放诊断路径，可以用 `llvm-readobj --cg-profile <ELF>` 检查图节，用 `readelf -Wr -x .llvm.call-graph-profile <ET_REL>` 和 `llvm-nm --undefined-only <ET_REL>` 核对 ARM 重定位及符号，或用 `llvm-profdata show --counts --ic-targets --function=<name> <profdata>` 检查指定函数。符号与计数的原始来源须随导出的边保存。

| 权重来源 | 来源路径及语义 |
| --- | --- |
| **估计 · 编译器 CGProfile 直接边** | 固定 LLVM 的 `llvm/lib/Transforms/Instrumentation/CGProfile.cpp` 取 BFI 的 `getBlockProfileCount`，对同一 caller/callee 累加。生成 IR `CG Profile`、汇编 `.cg_profile` 和 ELF 图节，再供 LLD 布局。权重可借助样本或 PGO 挂入的计数，也受优化后 CFG、内联和目标 TTI 影响。 |
| **派生 · PGO CFG 块/边** | 同一 LLVM 的 `llvm/lib/Transforms/Instrumentation/PGOInstrumentation.cpp`，以 IR 插桩的实测计数器和函数 hash 匹配 CFG，经生成树和流量守恒补出未直接插桩的边与块。计数器槽位需同一构建及 CFG 解码。当前资产提供 compiler 路径和实际计数审计，调用图诊断未产出独立的完整 CFG 导出。 |
| **实测 · 插桩间接调用 value profile** | 同一树的 `compiler-rt/lib/profile/InstrProfilingValue.c` 和 `llvm/lib/ProfileData/InstrProf.cpp`。训练中在插桩间接调用点记实际目标频数，indexed profile 保存可解析的目标和计数。可用 `show --ic-targets` 提取；CGProfile 至多从相应 IR metadata 取 8 项并跳过不可解析目标。采样模式提供的 profile 权重按其采样来源解读。 |

P1 的实跑例中 `av_ts_make_time_string2 → llvm.log10.f64` 权重 1830 来自 CGProfile，函数的间接调用点数为 0，机器指令重定位名称为 `log10`。三条证据分别来自 IR、indexed profile 和 ET_REL。[诊断与实测命令](../../workflow/m6/13_p1_arm_callgraph_diagnosis.md) · [计数输出](../../workflow/m6/evidence/l3-p1-callgraph-20261202/P1-profile.stdout) · [IR 和重定位](../../workflow/m6/evidence/l3-p1-callgraph-20261202/compiler-and-relocation-evidence.txt)

## 8. 缺页 trace 与文件页映射

- **来源与依赖**。Agent 的 L1 `f-probe.sh`、`ffmpeg-f-probe.sh`、`startup-common.sh`，L2 `collect-sf.sh` 和 `process-sources.py`，以及 L3 P1 F 脚本。依赖锁定 PLAT、perf 6.12.80（含 libLLVM 运行依赖）、媒体、原部署 ELF、每库 build-id 和 4096 B 页。
- **输入、输出及复现**。用 F 脚本规范运行 `perf record -e major-faults,page-faults -c 1 -d`，输出 perf.data；用 `perf script --show-mmap-events --show-lost-events -F time,pid,tid,event,ip,addr,dso` 解码。IP 表示触发处指令地址，`addr` 是故障地址。按 PID 与采样前最近的有效 MMAP 对齐，算 `offset = mmap_file_offset + addr - mmap_start`，再取 `floor(offset / 4096)`。按文件页保留首触，过滤丢失或无法归属事件，驻留位图用于补记 ELF 首页。复算从已有 perf script 及 build-id 清单开始，页面、顺序和工作集结果可查 L1/L2/P1 收据。
- **设置与回执**。计时使用 PLAT 的 fault-around 4096 B、read-ahead 128 KiB。历史 F 脚本只在各自的 F 运行临时把 `read_ahead_kb` 改为 0，用 EXIT/signal 路径恢复 128 并读回两项。F 数据和计时数据各有证据索引。[受控探针](../../workflow/m6/evidence/l1-platform-baseline/f-probe.sh) · [FFmpeg F 采集](../../workflow/m6/evidence/l1-platform-baseline/ffmpeg-f-probe.sh) · [平台断言脚本](../../workflow/m6/evidence/l1-platform-baseline/startup-common.sh) · [L2 采集](existing/l2-collect-sf.sh) · [页映射](../../workflow/m6/evidence/l2-20261202/process-sources.py) · [原值](../../workflow/m6/evidence/l1-platform-baseline/platform.json) · [F 结果](../../workflow/m6/evidence/l1-platform-baseline/ffmpeg-f.json) · [L1 恢复](../../workflow/m6/evidence/l1-platform-baseline/final-board-state.txt) · [L2 恢复](../../workflow/m6/evidence/l2-20261202/final-board-state.txt) · [P1 F 脚本](existing/p1-diagnostic-f.sh) · [P1 F 证据](../../workflow/m6/evidence/p1-complete-20261203/native-f-diagnostics.json)

## 9. Williams、联合模型、同时调整与 A/A

- **来源、输入和输出**。Agent 的 `l1-coverage-correction/seal_williams.py`、`aa_label_swap.py`，`l2-sensitivity-20261202/seal_l3.py`、`analyze.py` 和 `workflow/afdo_wf/layout_inference.py`，以及 L3 分析脚本。依赖原 Python 环境、Agent `workflow` Python 包、原参数和逐轮计时 JSON。生成完整 Williams 周期、分层顺序、模型和对比 JSON。
- **复现**。用两个封存脚本各自的 `--help` 所列输入指向同版 evidence，输出到副本，核对 SHA、每层位置数和一阶相邻数。逐块读取轮次并验封存序列，按每个终点拟合 `ln(t) ~ 臂 + 区块内分类位置 + 区块固定效应`，对比转回百分比，双侧 t 区间用 `1 - 0.05/6`（99.1667%）。描述性等价界为 ±3%。A/A 以 32 个区块内独立交换标签，保持原时间、位置和层，用单侧精确二项下界进行覆盖门禁。L1 t 为 20/10,000，L3 两臂联合模型为 27/10,000。BCa 的门禁未通过。原始 L3 封存表的 A 64、P1 24 区块分别已执行；P 72 的九臂完整四层周期另有先验补登记。[L1 更正与封存](../../workflow/m6/06_l1_parameter_seal.md) · [Williams](../../workflow/m6/evidence/l1-coverage-correction/seal_williams.py) · [A/A](../../workflow/m6/evidence/l1-coverage-correction/aa_label_swap.py) · [A/A 收据](../../workflow/m6/evidence/l1-platform-baseline/aa-round-receipts.json) · [L3 封存](../../workflow/m6/evidence/l2-sensitivity-20261202/seal_l3.py) · [联合模型](../../../workflow/afdo_wf/layout_inference.py) · [L3 分析脚本](existing/l3-analyze-l3.py) · [联合覆盖与参数报告](../../workflow/m6/08_l2_sensitivity_l3_seal.md) · [P 补登记](../../workflow/m6/16_l3_addendum.md)

## 10. M1 稳态非劣效 harness

- **来源与依赖**。Agent 的 `workflow/board/measure.sh`、`start_gate.sh`、`telemetry.sh` 和 `workflow/afdo_wf/stats.py`、`live.py`。依赖固定 ARM32 运行文件及库、媒体 hash、热态输入、CPU 和遥测平台门禁。M6 A 稳态使用这些 M1 规则及阶段脚本 `a-steady-l3.py`、`a-steady.sh`。
- **输入、输出及复现**。将每对部署和 workload、采样/遥测配置交给测量 harness，预热、执行预试并按配对方差估 N，封存 AB/BA 顺序。正式对照按轮存 wall time、状态、遥测及前后正确性。离线统计按配对对数差和标记规则输出区间与判定。M6 C4 的已封存判定比较调整区间上界与 +1%（正数为变慢），原 11 对全部留档。[M1 设计](../../workflow/01_afdo_bolt_workflow_design_v0.3.md) · [测量](../../../workflow/board/measure.sh) · [统计](../../../workflow/afdo_wf/stats.py) · [M1 运行索引](../../workflow/runs/m1-ffmpeg-rpi4-thumb-01/index.json) · [M6 稳态 harness](existing/a-steady-l3.py) · [计划](../../workflow/m6/evidence/l3-a-20261202/steady-plan.json) · [结果](../../workflow/m6/evidence/l3-a-20261202/steady-result.json)

## 11. L0–L3 原始数据和报告入口

Agent 证据格式包括 JSON/JSONL、TSV、原命令和 stdout/stderr、perf.data、profile 和二进制生产收据。可从下表定位每阶段的报告及索引，按索引中的原数据路径重算 SHA，再用各阶段固定脚本复算。依赖 Agent 固定 checkout，访问 Git 外的原件还需工作区归档。共享目录已包含入口与时序的指定原始子集。

| 阶段 | 报告与证据 |
| --- | --- |
| L0 | [可行性 01](../../workflow/m6/01_l0_feasibility.md) · [v0.2 复核 02](../../workflow/m6/02_l0_v02.md) · [v0.2.2 停点 03](../../workflow/m6/03_l0_v022_stop.md) · [验收 04](../../workflow/m6/04_l0_acceptance_l1_stop.md) · [工具和最小件 SHA](../../workflow/m6/evidence/l0/SHA256SUMS) · [实际构建来源](../../workflow/m6/evidence/v022/l0b-glibc-provenance.json) |
| L1 | [平台与 A/A 05](../../workflow/m6/05_l1_platform_baseline.md) · [覆盖更正 06](../../workflow/m6/06_l1_parameter_seal.md) · [原始索引](../../workflow/m6/evidence/l1-platform-baseline/raw-index.json) · [封存](../../workflow/m6/evidence/l1-coverage-correction/l2-parameters.json) |
| L2 | [U 族 07](../../workflow/m6/07_l2_u_family.md) · [联合分析 08](../../workflow/m6/08_l2_sensitivity_l3_seal.md) · [原始索引](../../workflow/m6/evidence/l2-20261202/raw-index.json) · [采集锁](../../workflow/m6/evidence/l2-20261202/layouts-collection-lock.json) |
| L3 | [执行 09](../../workflow/m6/09_l3_execution.md) · [独立启动 10](../../workflow/m6/10_l3_independent_start.md) · [P1 链接 11](../../workflow/m6/11_l3_p1_link_stop.md) · [A 12](../../workflow/m6/12_l3_a_family.md) · [调用图 13](../../workflow/m6/13_p1_arm_callgraph_diagnosis.md) · [补丁 14](../../workflow/m6/14_llvm_cgprofile_intrinsic_patch.md) · [P1 计时停点 15](../../workflow/m6/15_l3_p1_timing_stop.md) · [补登记 16](../../workflow/m6/16_l3_addendum.md) · [PoC 17](../../workflow/m6/17_l3_poc_execution_preparation.md) · [A2 暂停 18](../../workflow/m6/18_l3_a2_paused.md) · [P1 完成 19](../../workflow/m6/19_l3_p1_completed.md) · [P 入场停止 20](../../workflow/m6/20_l3_p_admission_spec_stop.md) |
| L3 原件 | [启动采集索引](../../workflow/m6/evidence/l3-20261202/raw-index.json) · [A 原始索引](../../workflow/m6/evidence/l3-a-20261202/raw-index.json) · [P1 采集和构建索引](../../workflow/m6/evidence/l3-resume-p1-20261202/index.json) · [P1 核验区块](../../workflow/m6/evidence/p1-complete-20261203/verified-complete-blocks.json) · [P1 F](../../workflow/m6/evidence/p1-complete-20261203/native-f-diagnostics.json) · [P 入场与原 PGO 证据](../../workflow/m6/20_l3_p_admission_spec_stop.md) |

## 12. RPi4 PMU 核查

Agent 的历史 `docs/probe/evidence/05/01_environment_hardware.txt` 保存驱动、工具和 root 计数探测。当前读回以 PLAT 内核 GNU build-id `395733b9c917cb98309b39cc3ec379c03ac36b3f` 定位运行身份；源码提交与该运行内核的构建同一性见 L1 报告中的证据边界。复现需要 RPi4 独占锁空闲、SDB、读取 `/sys/kernel/notes` 和 event sources、可读的内核日志，以及 UID 5001 执行最小 ARM EABI 探针的权限。探测输入为 cycles 和 task-clock 的事件类型和范围，输出为逐命令原文、系统调用 errno 及退出码，具体顺序和本轮证据见 PMU 事实报告。[本次 PMU 事实](PMU_FACTS.md) · [历史探测 05](../../probe/05_rpi4_pmu_image_and_prefreeze.md) · [历史原文](../../probe/evidence/05/01_environment_hardware.txt) · [PLAT 身份边界](../../workflow/m6/05_l1_platform_baseline.md)

## 13. ARM CGProfile intrinsic 最小复现与补丁

- **来源与依赖**。Agent 报告 13 目录中的 `repro.c`、`repro.proftext`、`reproduce.sh` 及报告 14 候选补丁。补丁以固定 Tizen LLVM `f999bd406c0a70fe8107aa992164fe6945c5d46a` 为基线，修改 `llvm/lib/Transforms/Instrumentation/CGProfile.cpp` 并附 Thumb/AArch64 lit 用例。复现依赖冻结 Clang、LLD、llvm-profdata、armv7-Tizen sysroot、配套库与加载器。
- **输入、输出及复现**。保留脚本内的架构参数和 profile 文本，映射本地冻结工具路径后重放，比较普通 ARM、禁用 ICP、单元级 `-fno-builtin-log10` 及 AArch64 对照的 IR、nm、重定位和链接状态。修复草案对 intrinsic 跳过边权累加，真实 libcall 边在该方案中会丢失。现成证据是 `git apply --check` 通过，补丁后的 LLVM 构建和 lit 状态待验证。[最小 C 文件](../../workflow/m6/evidence/l3-p1-callgraph-20261202/repro.c) · [profile 文本](../../workflow/m6/evidence/l3-p1-callgraph-20261202/repro.proftext) · [复现脚本](../../workflow/m6/evidence/l3-p1-callgraph-20261202/reproduce.sh) · [实跑输出](../../workflow/m6/evidence/l3-p1-callgraph-20261202/reproduce-run.txt) · [原件 SHA](../../workflow/m6/evidence/l3-p1-callgraph-20261202/raw-index.json) · [候选补丁](../../workflow/m6/evidence/cgprofile-intrinsic-draft/0001-cgprofile-skip-intrinsic-symbols.patch) · [报告 14](../../workflow/m6/14_llvm_cgprofile_intrinsic_patch.md)
