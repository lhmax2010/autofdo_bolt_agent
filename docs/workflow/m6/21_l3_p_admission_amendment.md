# M6 L3 · P 族入场门禁修订

PM 于 2026-12-03（PST）裁定修订 P 族 §6.2 的 spec 一致性门禁。裁定在本次入场检查开始前登记，并先于任何 P 族正式计时数据。原门禁按原始 spec SHA 判为 `inconsistent-S5`，原报告和收据保留。M6 的封存 spec 由 M2b 原始 spec 加仓库布局补丁派生，修订以 A–D 四项共同检验这一派生关系和 profile 消费一致性。[原门禁停点](20_l3_p_admission_spec_stop.md) · [原门禁收据](evidence/p-admission-s5-20261203/original-spec-check.json)

| 检查 | 通过条件 |
| --- | --- |
| A · S5 原始 spec | S5 收据记录的原始 spec SHA-256 为 `735dfd6889208068ab8f89c35c5576f63583c03e09c796bc9d3b04aef7ef20ef`。 |
| B · 封存 spec 派生 | 在 Agent 固定提交 `765306b6130a0f504cb6ce7d44f54580aac8e0f2` 取 `workflow/packages/ffmpeg/build/launch-layout.patch`，记录补丁 SHA-256，仅把其 spec 部分应用于 A 的原件。逐字节与 M6 封存 spec 比较，并核对其 SHA-256 为 `070058e8e77ec1d9af501aa88b69e7ae0891a3dddd258373e44fa9e4b1149c87`。 |
| C · 差异分类 | 逐处列出原 spec 和 M6 封存 spec 的改动，按链接/布局、采集构建专用、发布对象编译选项分类。凡影响发布对象的编译选项均逐项写明，并说明对 profile 名称、hash 或计数匹配的影响。按封存 spec 和原锁执行，任何额外编译差异须可见。 |
| D · P-DEF 验证 | 使用 M6 封存 spec 和 SHA-256 为 `05171082558d2bc7706a85255832f4c6bb83618f9b3cdd4cf9250179c0bef221` 的封存 profdata 构建 P-DEF。过期或不匹配警告为零，profile 消费审计通过。对照 S5 PGO 已应用 profile 的函数集合，报告两个方向的差异数，S5 已应用而 P-DEF 缺失的函数数必须为 0。另按对应编译单元逐项比较 ET_REL 字节，若不一致，结论须说明差异是否完全来自 C 所列选项。 |

A–D 全部通过并在 2026-12-05 05:20:32 PST 前完成入场判定时，才开始 P 族正式计时。任一项未通过即停止并报告，按本次裁定结束入场尝试。此前的源码、profile SHA、S5 审计和正确性证据仍为输入。[封存 profile 与 S5 证据](20_l3_p_admission_spec_stop.md) · [原 §6.2](00_design_v0.2.2.md)

入场后采用已封存的九臂、72 区块 Williams 序列及三个场景。C1–C6、描述性对比、平台断言与已封存参数沿原登记执行。计时完成前仅检查技术重试、oracle、平台和文件完整性。A2 沿用暂停决定。[补登记](16_l3_addendum.md) · [A2 状态](18_l3_a2_paused.md)
