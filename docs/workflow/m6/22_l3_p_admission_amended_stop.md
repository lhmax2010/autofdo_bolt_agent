# M6 L3 · 修订后 P 族入场停在 D

2026-12-03 06:33 PST 完成入场判定，早于 2026-12-05 05:20:32 PST 截止。A、B、C 通过，D 缺失可用于比较的原 S5 PGO 证据，P 族停止。正式计时为 **0/72 区块**，技术重试 0，无预计完成时间。C5、C6 未运行。A2 继续暂停。[预先推送的修订](21_l3_p_admission_amendment.md) · [逐项机器回执](evidence/p-admission-amended-20261203/result.json) · [原门禁停点](20_l3_p_admission_spec_stop.md) · [P 族封存计划](16_l3_addendum.md) · [A2 暂停](18_l3_a2_paused.md)

| 门禁 | 结果 | 核对 |
| --- | --- | --- |
| A | 通过 | 原 S5 `rebuild.json` 的 SHA-256 为 `82c3e54afb47a9364a7e0ad38a006eb2197c5236daa3eb18fc59e630c12a5cde`。收据的 PGO 构建锁记录 spec SHA-256 为 `735dfd6889208068ab8f89c35c5576f63583c03e09c796bc9d3b04aef7ef20ef`，与磁盘原件一致。 |
| B | 通过 | 从 `765306b6130a0f504cb6ce7d44f54580aac8e0f2` 读取的 `launch-layout.patch` SHA-256 为 `667b2bb9aafd38e76df153e190c95a6af7aea17ed8afc1829651bad8c11ccf7b`；spec 部分 SHA-256 为 `310c8647ec6eac8d230fd6151f0fc011d3dbf739222d12adaf502a154c64ff71`。独立副本应用补丁时 fuzz 为 0，`cmp` 逐字节通过，输出 SHA-256 为 `070058e8e77ec1d9af501aa88b69e7ae0891a3dddd258373e44fa9e4b1149c87`。 |
| C | 通过 | 已复核全部五个 spec 差异块，见下表。P-DEF 的 `base` 分支未直接增加发布对象编译选项。 |
| D | 未通过 | 原 S5 的 PGO 构建树已按此前收尾回执删除，缺少 ET_REL 原件或完整逐对象 SHA，既有消费回执也缺少全量已应用 profile 的函数集合。P-DEF 未启动，差异数和逐字节比较均未建立。 |

[原件核对](evidence/p-admission-amended-20261203/input-checks.txt) · [补丁重放](evidence/p-admission-amended-20261203/spec-replay.log) · [补丁与派生 SHA-256](evidence/p-admission-amended-20261203/derived-sha256.txt) · [完整 spec 差异](evidence/p-admission-amended-20261203/spec.diff)

## C · Spec 改动分类

行号指派生后的 M6 spec。表中的 profile 匹配影响依据各分支的选项及已有构建锁；P-DEF 的实际编译和 profile 匹配属于 D。

| M6 spec 行 | 分类 | 改动与对 P-DEF profile 匹配的影响 |
| --- | --- | --- |
| 27–28 | 链接/布局 | 增加 `m6_layout`，默认 `base`，并登记链接捕获脚本 `Source2105`。负责选择布局与链接工具。 |
| 29–31 | 采集构建专用 | 仅入口或组合模式加入运行时源码 `Source2100`。 |
| 32–39 | 链接/布局 | 仅 orderfile 模式登记三个库的符号列表，BP 模式登记时序 profdata。 |
| 285 | 链接/布局 | 初始化空的 `M6_LDFLAGS`。 |
| 286–288 | 采集构建专用 | 仅 temporal/combined 加 `-mllvm -pgo-temporal-instrumentation`，影响采集目标的插桩。 |
| 289–303 | 采集构建专用 | 入口/组合模式选择 `-mthumb` 或 `-marm` 构建 `libm6entry.so`，加入其加载路径、链接参数及 `-finstrument-function-entry-bare`。这些选项只在采集分支生效。 |
| 317 | 链接/布局 | `--extra-ldflags` 增加 `-fuse-ld=lld` 及 `$M6_LDFLAGS`，保留原 build-id 与 PGO 链接设置。P-DEF 的 `M6_LDFLAGS` 为空。选择链接器可能影响配置探测或链接产物，实际对象仍需 D 验证。 |
| 320–321、335 | 链接/布局 | 复制链接捕获脚本，设置 `M6_RAW_LD`、`M6_LINK_CAPTURE` 和 `M6_CAPTURE_LINKS`。支持捕获和复放链接输入。 |
| 323–332 | 链接/布局 | 按库注入 `--symbol-ordering-file`，或注入 BP 的 `--irpgo-profile`、`--bp-startup-sort=function` 与诊断参数。P-DEF 使用默认链接分支。 |
| 336–337 | 发布对象构建环境 | 将 `LC_ALL=C`、make 的 target 输出同步推广到所有变体。原 S5 的 PGO 分支已有两项设置，新增行未引入编译器或 profile 参数。 |
| 349–351、412–414 | 采集构建专用 | 入口/组合模式安装 `libm6entry.so` 并列入 RPM 文件清单。 |

发布对象编译选项方面，S5 PGO 与已有 M6 BASE 构建锁均有 `-ffunction-sections`、`-fdata-sections`、`-fdebug-info-for-profiling`、`-funique-internal-linkage-names` 和 `-mthumb`。其中 `-funique-internal-linkage-names` 会影响局部函数的 profile 查找键，故沿用已记录设置；差异中无新增、移除或替换。S5 的编译 guard 修正列表为空。已知的 `-fno-builtin-log10` 为 P1 实际修正，未出现在本次 spec 差异中。该选项可能改变单元的 lowered 调用和 IR CFG hash，比较 P-DEF 时需要按实际命令判定。[选项核对](evidence/p-admission-amended-20261203/result.json) · [P1 声明差异](evidence/p1-build-audit-20261202/README.md)

## D · 原始比较基准缺口

封存 profdata 的 SHA-256 已重算并匹配 `05171082558d2bc7706a85255832f4c6bb83618f9b3cdd4cf9250179c0bef221`。S5 的 PGO 消费审计原结论为通过，证据包括目标库的覆盖量、text hash 差异、警告检查与热点的 **PGOGEN** 对象归属。S5 构建日志可识别 686 个编译目标名。以上收据未封存原 **PGO** 已应用函数全集或逐 ET_REL SHA。收尾回执只保留了五份配置和日志文件，原 BUILD 路径已不存在。[S5 消费收据](evidence/p-admission-s5-20261203/pgo-consumption.json) · [S5 PGO 原保留回执](evidence/p-admission-amended-20261203/s5-pgo-retention.json)

两方向已应用函数差异数均未测得。ET_REL 逐字节是否一致、以及任何差异是否可完全归因于 C，均未能判定。P-DEF 的过期/不匹配警告数和消费审计同样没有新结果。既有 GBS 路径还经 `depanneur` 调用 `sudo /usr/bin/build`，本轮只读取驱动代码核对，没有调用该路径。停止点没有新构建、修补或训练。[D 核查与驱动行号](evidence/p-admission-amended-20261203/result.json)

## 共享资产与磁盘

共享资产提交 `f58bb869a6024fca5d92a901462e51fe119f8e5c` 已从 `main` 读回并复验 175 项 SHA-256。RPi4 已注册 Cortex-A72 PMU；UID 5001 的默认范围两事件均为 EACCES，仅限用户态时均成功。PMU 探测未切换 root。P 入场检查未取板。

停点 `/home` 可用 355,229,147,136 字节（约 330.83 GiB）。本轮没有清理构建目录，没有登记联合实验族。[资产索引](../../shared/orderfile_joint/ASSET_INDEX.md) · [PMU 原始证据](../../shared/orderfile_joint/PMU_FACTS.md) · [停点 df](evidence/p-admission-amended-20261203/df-stop.txt)
