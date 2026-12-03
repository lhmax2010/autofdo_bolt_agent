# M6 L3 · P 入场 D 的参照重建裁定

PM 于 2026-12-03（PST）在任何 P 族计时数据产生前批准重建 D 的比较基准。上次 D 因原 S5 PGO 构建树按旧保留策略删除而停在缺证据处。原停点及报告 21 的 A–C 结果继续保留。本裁定先推送并读回，再开始参照构建。[原修订](21_l3_p_admission_amendment.md) · [D 停点](22_l3_p_admission_amended_stop.md)

## S5-REF 重建及核对

- 在 WORKDIR 独立目录中，使用 S5 的 `rebuild.json` 记录的源码、原 spec、构建锁和依赖重建 PGO。S5 收据 SHA-256 为 `82c3e54afb47a9364a7e0ad38a006eb2197c5236daa3eb18fc59e630c12a5cde`，原 spec 为 `735dfd6889208068ab8f89c35c5576f63583c03e09c796bc9d3b04aef7ef20ef`，封存 profdata 为 `05171082558d2bc7706a85255832f4c6bb83618f9b3cdd4cf9250179c0bef221`。
- 按 S5 收据的 PGO 输出逐项复验已记录的 SHA-256，包括收据登记的安装库、ELF 或对象。报告列出每项的预期 SHA 与实际 SHA。任何一项不一致即停止 P。
- 参照通过后，才用 M6 封存 spec 和同一 profdata 构建 P-DEF。按编译单元记录 guard 的命中和修正。九臂共享 P-DEF 这批对象及相同的 guard 决定。

| D 子项 | 门禁 |
| --- | --- |
| a | P-DEF 的过期或不匹配警告为 0。发现任何一条时逐条记录，检查是否仅涉及声明的 guard 单元。 |
| b | 报告 S5-REF 与 P-DEF 已应用 profile 函数集合的两个方向差异数，逐项绑定编译单元。仅允许 guard 单元出现差异。 |
| c | 逐对象比较 ET_REL SHA-256。guard 单元以外的对象须逐字节一致。 |
| d | 核验 P 九臂的 ET_REL 完全相同，臂间只在链接阶段有差异。 |

四项均满足才入场。否则停止并报告，本次入场尝试结束。继续遵守不用 sudo 和 2026-12-05 05:20:32 PST 截止规则。长时间控制器使用 user systemd 临时服务，并记录心跳和终态收据。

## 门禁保留清单

未关闭的门禁所引用的构建树、ET_REL 和 profile 审计数据都保留。以下路径相对于 WORKDIR，包含其完整目录树和搬移前核验过的外部引用：

| 路径 | 保留内容 |
| --- | --- |
| `temp/m6-p-reference-20261203/S5-REF/` | 参照构建树、原对象、spec 和 profile 使用证据、命令与输出、消费审计、产物及 SHA。 |
| `temp/m6-p-reference-20261203/P-DEF/` | 基准发布构建树、原对象、链接捕获与重放输入、guard 记录、产物及 SHA、消费审计。 |
| `temp/m6-p-reference-20261203/evidence/` | S5 原始收据、所有输入/输出身份、两向应用函数差异、逐对象核对及控制器收据。 |
| `temp/m6-pm-poc-20261203/m2b/formal/stages/convert/001/pgo.profdata` | S5 封存 profdata 原件。 |
| `temp/m6-pm-poc-20261203/m2b/formal/receipts/rebuild.json` | S5 原始重建收据。 |

入场后沿用九臂、72 区块、三个场景和 P1 板上流程。正式计时完成前仅检查健康和完整性。异常退出后从下一未完成区块接续，连续两次异常即停止。A2 保持暂停。[P 补登记](16_l3_addendum.md) · [P1 流程与结果](19_l3_p1_completed.md)
