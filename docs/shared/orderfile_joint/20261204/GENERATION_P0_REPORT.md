# Generation P0 · A-DEF 参考重链接与部署核验

A-DEF 三库都从封存输入重链。参考未剥离 ELF 与原 strip 前链接产物逐字节一致。三库部署等价回执均为 **NOT_EQUIVALENT**。固定验证器发现部署 ELF 均缺少参考 ELF 中的 ABI 节 `.ARM.attributes`。[固定接口](https://github.com/lhmax2010/lld_optimization/blob/ad5a546c14c5127dcd9a139a78e6a59e3fbaf305/Orderfile/workflow/joint_generation/deployment.py) · [ABI 差异和打包日志](receipts/abi-comparison.json)

只读资产根目录为 `/home/linhao/Toolchain/development/llvm_autofdo_bolt_agent/shared/orderfile_joint_assets/20261204/`。本地交付包括参考未剥离 ELF、Map、实际上板或采集的 ELF、输入闭包、response 和回执。参考 ELF 同时用作参考符号表。Git 交付包含清单、SHA 和文本回执。[资产清单](manifest.json) · [控制器终态](receipts/controller-terminal.json)

| A-DEF 库 | 冻结 ET_REL | reference link receipt | 部署等价回执 |
| --- | ---: | --- | --- |
| libavcodec | 367 | [退出 0，匹配原 SHA](receipts/A-DEF-libavcodec-reference-link.json) | [NOT_EQUIVALENT · ABI](receipts/A-DEF-libavcodec-deployment-equivalence.json) |
| libavformat | 116 | [退出 0，匹配原 SHA](receipts/A-DEF-libavformat-reference-link.json) | [NOT_EQUIVALENT · ABI](receipts/A-DEF-libavformat-deployment-equivalence.json) |
| libavutil | 103 | [退出 0，匹配原 SHA](receipts/A-DEF-libavutil-reference-link.json) | [NOT_EQUIVALENT · ABI](receipts/A-DEF-libavutil-deployment-equivalence.json) |

每库只传 `<ld.lld> @response.txt -o <参考 ELF> -Map <Map>`。原 response 含 why-extract 诊断，调用未追加此诊断或排序选项。原链接器 SHA 为 `332c68b5da35dd8faa120ac609b94d62570492ea03f9460f88985d13f590b8a3`。response、ET_REL 和三个封存 AutoFDO profile 副本均核对 SHA。各 A-DEF 部署 ELF SHA 匹配已共享的发布身份和 A 族上板清单。[独立字段核对](receipts/independent-field-checks.json)

在 WORKDIR 的独立文件副本中，六对 ELF 均由原 `verify_equivalence` 复核。固定签名的 ABI header、segments、alloc sections、dynamic symbols、versions、relocations 和 unwind 均相等。ABI 节组中仅 `.ARM.attributes` 在已部署的 RPM 提取件上缺失。原 GBS 日志记录 RPM 的 debug 提取步骤。参考与部署的 Build ID 也不同，回执分别记录原值，固定验证器按既定规则屏蔽 Build ID 内容。[节与 RPM 日志](receipts/abi-comparison.json)

固定 `validate_release` 在独立副本拒绝第一个不等价回执，原文为 `libavcodec: unbound deployment equivalence receipt`。按原代码的字段、排序及 JSON 编码，候选三库闭包 SHA 为 `9c5c45ca29a69daee75b6493f6d80a076ee6ed0f5c7c12514f8440a4f3746236`。准入闭包字段 `joint_closure_sha256` 为 `null`。[固定验证器返回](validate-release.json) · [候选配置](release-config.json)

## C_U 时序训练身份

C_U 三库 response 和 ET_REL 均可用，参考重链的 ELF SHA 均匹配原 strip 前产物，Map 已交付。采集 ELF 的 SHA 与 Build ID 匹配已共享的 provider 身份，每库 Build ID 对应 10 轮原始时序记录。参考 ELF 与训练 ELF 逐字节不同，固定验证器均返回 **NOT_EQUIVALENT**，失败项也是缺少 `.ARM.attributes`。[libavcodec](receipts/C_U-libavcodec-deployment-equivalence.json) · [libavformat](receipts/C_U-libavformat-deployment-equivalence.json) · [libavutil](receipts/C_U-libavutil-deployment-equivalence.json)

## J1、J2、J8 与历史名单规则

Generation 保留完整训练身份及有证据的 inline-only 项，先排序，再用一致的 ET_REL、Map、ELF 和 TU 证据投影至 Release。以下为 M6 既有名单的实际处理，联合族尚未登记。[固定身份规则](https://github.com/lhmax2010/lld_optimization/blob/ad5a546c14c5127dcd9a139a78e6a59e3fbaf305/Orderfile/workflow/joint_generation/SHARED_IDENTITY_SCHEMA.md) · [M6 名单生成索引](../ASSET_INDEX.md)

| M6 名单 | 实际顺序 | 与共同后投影规则的差异 |
| --- | --- | --- |
| A-OF | 从 C_A 的采集 build-id 和 Thumb 调用点绑定提供方及别名。用名称逐轮首次去重、取中位名次，以 A-DEF 已知符号地址及名称破平局。排序后交给 LLD。 | 排序键已折叠到名称，排序过程使用了 Release 地址，也没有排序后逐项证明 TU、范围与 inline-only 身份。 |
| A-OF-X | 原样复用 C_E 生成的 U-OF 次序。U-OF 逐轮按名称去重，取中位名次，使用 U-DEF 地址及名称破平局。A 侧交由 LLD 按名匹配。 | A-DEF 没有重新排序，也没有共同契约要求的显式 Release 身份投影。 |
| A-OFH | 在已排序的 A-OF 上过滤，保持其余次序。先用完整名字匹配 profile，必要时尝试唯一规范名。遇歧义或缺计数保留。 | 热度过滤沿用历史 OF 的名称、名次及平局规则，未在共同的完整训练身份和后投影闭包上重算。 |

J8 的现有 OFH 热阈值是 **2**，编译 profile SHA 为 `bab0130ccf4b72952092cfbdcd0c19b820bb2e85cb7843d9ecff667225be8485`。采用上下文无关的入口样本估计，仅删除严格高于阈值的匹配名称。

| 库 | 删除函数名数量 | 删除范围并集字节 |
| --- | ---: | ---: |
| libavcodec | 56 | 139,270 |
| libavformat | 0 | 0 |
| libavutil | 11 | 3,860 |

[逐符号清单](receipts/J8-OFH-removed.json) · [原冻结收据](../../../workflow/m6/evidence/a2-order-seal-20261203/order-seal.json)

本次未改冻结名单、Generation 仓库或板上状态。
