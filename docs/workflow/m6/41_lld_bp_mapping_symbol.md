# 41 · LLD ELF BP 的 ARM 映射符号修正

2026-12-08T20:31:54.012094-08:00。
冻结 LLVM 22.1.8 源码 f999bd406c0a70fe8107aa992164fe6945c5d46a。在 lld/ELF/BPSectionOrderer.cpp 的 runBalancedPartitioning 中，addSection 原先以 try_emplace 只记录第一个非 SECTION 符号，并立即用这个名称建立 profile 索引。公共 BPSectionOrdererBase.inc 消费此索引。对 ARM，$t、$a、$d（含点后缀）均可先于局部函数；对 AArch64，同类为 $x、$d。

补丁限于 LOCAL / NOTYPE 和相应 e_machine。按原顺序收集节，已有代表是映射符号时改用第一个 STT_FUNC 或 STT_OBJECT，收集完再建根名索引。只有映射符号的节保持原代表。

git format-patch SHA-256 `e75b04c383f6469de88266a004d03d30652a5e48b026dc91e43060e2f10e4cf3`。新 LLD SHA-256 `2f4bf344dcf66be297ab99da7b5773836bf1e74b5070c7b5b5a9d4a10baa443b`。本地工具 `/home/linhao/Toolchain/development/llvm_autofdo_bolt_agent/temp/tools/lld-bp-mapsym-e75b04c383f6/ld.lld`。

构建只生成 LLD，链接冻结 x86_64 SDK 的 libLLVM 22.1.8。SDK 将静态 LLVM 归档拆包，独立构建以只读挂载的 CMake 导出副本跳过未使用的归档存在性检查；链接器实际依赖仍由构建系统解析。测试使用冻结版本的 llvm-mc、llvm-profdata、llvm-nm 和 lit，FileCheck、split-file 来自主机单独解包的 llvm-18-tools。EFL 重链接保留冻结 ARM 驱动的实际目标参数，替换为主机执行的补丁版 LLD；非 BP 原始 ELF 的 SHA 作为独立控制。


同一 ARM 对象和 profile 下，原 LLD 将 0 个函数放入启动区，顺序 cold → hot，复现用例如期失败。补丁版将 1 个函数（2 字节）放入启动区，顺序 hot → cold。补丁版通过 6/6 项 lit 测试，其中新增 Thumb 用例 1 项，既有 ELF 2 项、Mach-O 3 项。[最小对象与符号顺序](evidence/lld-bp-mapping-symbol/reproducer.json) · [原版失败日志](evidence/lld-bp-mapping-symbol/lit-old.txt) · [补丁版 lit 日志](evidence/lld-bp-mapping-symbol/lit-new.txt)

| FFmpeg A3 库 | DEF | OF | OFH | TL | TLM | BPM |
|---|---|---|---|---|---|---|
| avcodec | 相同 | 相同 | 相同 | 相同 | 相同 | 相同 |
| avformat | 相同 | 相同 | 相同 | 相同 | 相同 | 相同 |
| avutil | 相同 | 相同 | 相同 | 相同 | 相同 | 相同 |

EFL DEF：已比较 76 个提供方，逐字节相同 76。

EFL OF-ALL：已比较 76 个提供方，逐字节相同 76。

EFL TLM-ALL：已比较 76 个提供方，逐字节相同 76。

A3 的 A-BPM 在全部三库同样逐字节一致，可归因的二进制差异为 0。所有旧版重链接 SHA 均与 A3 封存记录核对。[18 次成对重链接](evidence/lld-bp-mapping-symbol/ffmpeg.json)

BPM-ALL 启动覆盖 1,030,120 B，OF-ALL 1,030,118 B，门槛 1,019,817 B。实际 Map 的启动区节数和字节以 LLD verbose 校验，按 Thumb 函数地址并集计数。76 个提供方、1655 个逐库 ET_REL 成员，差异 0。门禁 True。

[英文提交补丁](evidence/lld-bp-mapping-symbol/0001-lld-elf-bp-arm-mapping-symbol.patch) · [回执与复现源码](evidence/lld-bp-mapping-symbol/)
