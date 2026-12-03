# 共享文件格式与身份校验

从本目录执行 `sha256sum -c SHA256SUMS`。清单覆盖本目录中除清单自身外的所有交付文件。清单和 JSON 中的 SHA-256 均按文件原字节计算。JSON 清单中的 `file` 相对本目录，`source` 或历史绝对路径指向原始封存位置。原件可用性见[资产索引](ASSET_INDEX.md)。

## C_E / C_A 入口 JSON Lines

[entry/C_E.jsonl](entry/C_E.jsonl) 来自 L2 的 C_E，[entry/C_A.jsonl](entry/C_A.jsonl) 来自 L3 的 C_A。UTF-8，每行一个 JSON 对象，每个文件按原采集轮次拼接，各轮内部严格沿用二进制写出的记录序号。[运行边界和原件 SHA](entry/runs.json) · [采集方 ELF 和调试符号身份](entry/providers.json) · [逐组校验量](entry/summary.json)

| 字段 | 类型与语义 |
| --- | --- |
| `scenario` | 场景键，现有两批均为 `BBB-720p-cold-60-frames`，冷启动、60 帧、CPU3、单解码线程。 |
| `collector`、`run` | 采集构建与原始轮次，轮次从 1 开始。 |
| `pid`、`process_ref` | OS PID，整数或 `null`。原 `.entry` 及这两批逐轮收据均未保存 PID，全部为 `null`。`process_ref` 对应单进程原文件（例如 `C_E-01`），可用 `(collector, run, process_ref)` 保持边界。 |
| `dso_build_id`、`provider` | 采集时 ELF GNU build-id（小写十六进制字符串）与提供方短名。可执行文件 ffmpeg 也是一个提供方。以 `(collector, dso_build_id)` 联查提供方清单。 |
| `first_entry_index` | 非负整数。进程内首次记录某入口插桩调用点的序号，从 0 开始，跨提供方计数。多个调用点可能解析为同一符号，JSONL 保留每条原始记录。 |
| `return_pc_elf_relative`、`load_bias` | 十进制整数，单位字节。前者为原始 Thumb LR 减加载偏差，后者为 ELF 加载偏差。 |
| `callsite_elf_vaddr`、`file_offset` | 十进制整数，单位字节。Thumb 调用点取 `(return_pc_elf_relative & ~1) - 1`，落在返回地址前调用指令覆盖的字节内。用唯一匹配的可执行 PT_LOAD 算 `p_offset + callsite_elf_vaddr - p_vaddr`，得到**采集 ELF** 中的文件偏移。无法确认时偏移为 `null`。 |
| `symbol`、`symbols` | ELF linkage 名称。唯一绑定时 `symbol` 有值，`symbols` 保存匹配名称集合。 |
| `binding`、`reason` | `EXACT` 表示唯一 ELF 函数范围及匹配 build-id，`AMBIGUOUS` 表示多个候选或地址范围有歧义，`UNKNOWN` 表示证据不足；未能唯一解析时 `reason` 说明原因。 |
| `dwarf_frames` | 匹配 build-id 的独立调试信息经 `addr2line -f -i` 得出的栈，顺序从内至外。每帧有 `symbol` 与 `location`。多帧表示观测点有内联上下文，可保留 inline 实例身份。 |

首条原始导出示例

```json
{"scenario":"BBB-720p-cold-60-frames","collector":"C_E","run":1,"pid":null,"process_ref":"C_E-01","dso_build_id":"21787b7bdda3cddb694b414942da58a67960dc04","first_entry_index":0,"return_pc_elf_relative":334946,"load_bias":4718592,"provider":"ffmpeg","file_offset":269409,"callsite_elf_vaddr":334945,"symbol":"main","symbols":["main"],"binding":"EXACT","dwarf_frames":[{"symbol":"main","location":"/usr/src/debug/ffmpeg-8.0.1-1.arm/fftools/ffmpeg.c:965"}],"reason":null}
```

C_E 的 10 轮共 8,770 条，C_A 的 10 轮共 8,720 条，每组涉及 7 个提供方。实际记录均为 `EXACT`，未见多帧内联上下文。对应 `.entry` 按字节保存在 [entry/raw](entry/raw/)；原 TSV 首行给出协议版本、记录数及溢出计数，尾行给出解析失败和 late 计数。JSONL 的顺序含义与原件相同。每个 `run` 只有一个原文件。C_U 文件名中的 PID 仅属于 C_U。

## C_U 时序 profile

[temporal/manifest.json](temporal/manifest.json) 登记 10 轮 × 7 模块的 70 个 `.profraw`。文件名沿用 `C_U-<轮次>.<LLVM 模块池标识>-<PID>.profraw`，清单同时记录模块 build-id、大小、SHA 和原件路径。原件是 LLVM 22.1.8 的二进制 instrumentation profile，按原 `%m-%p` 输出。

[temporal/merged](temporal/merged/) 保存 M6 实际使用的三份目标库 indexed profdata（avcodec、avformat、avutil）。每份合并输入的文件顺序、选项、SHA 和 10 条时序 trace 的验收数见清单。可用冻结版本的 `llvm-profdata show --temporal-profile-traces --binary-ids <profdata>` 检查 trace 和身份，`llvm-profdata order <profdata> -o <file>` 重放 TL 生成。复核 merge 命令时，按清单顺序提供输入并使用冻结工具。合并原件已随本包提供。[采集锁](../../workflow/m6/evidence/l2-20261202/layouts-collection-lock.json) · [封存的生成逻辑](../../workflow/m6/evidence/l2-20261202/process-sources.py)

## 同发布对象的 E1 映射

[objects/publication-identity.json](objects/publication-identity.json) 登记各发布基准的 ELF build-id、部署和 debug ELF SHA。U-DEF、A-DEF、P1-DEF 以及采集方 C_U 的三个目标库各有一份冻结链接输入清单。清单中的 `members` 源输入哈希和归档成员顺序来自原收据，交付前逐项重算了冻结副本的 SHA。链接输入包括 ET_REL、归档及 DSO 依赖。原 ELF 与 ET_REL 保留在源工作区目录。C_E、C_A 的提供方由部署 ELF 和 debug SHA 标识，原阶段未冻结它们的 ET_REL 供重链。[编译设置](objects/build-settings.json) · [实际列表和 BP 输入](lists/manifest.json)

E1 消费端先核对选定发布基准的 ELF / ET_REL SHA，再用采集 build-id、符号和可得的 DWARF 帧将采集记录映射到该基准。生成符号列表时保持提供方库边界，沿用对应发布构建的 linkage 名。采集 ELF 的偏移只在同一 build-id 中解释。
