# M6 L3 · S5-REF 参照重建停点

2026-12-03 08:13:53 PST。已完成 S5-REF 构建并核对 46 项已登记的 PGO 构建输出或节摘要，其中 16 项一致。参照核对未通过，P 停在 D。 正式计时 **0/72 区块**，技术重试 0，暂无预计完成时间。[先行登记的 23 号报告](23_l3_p_admission_reference_rebuild.md) · [停止摘要](evidence/p-reference-rebuild-20261203/summary.json)

## 构建方法与参照结果

以 S5 原冻结 sysroot 为只读输入，使用用户命名空间以原 `abuild` UID 1000 在新目录运行保留的 Tizen `rpmbuild` 命令。验证了 S5 收据、原 spec 和封存 profdata 的 SHA，以及 sysroot 中 108 个依赖包的 RPM 头部身份。编译及产物目录在 WORKDIR，保留命令和回执。未使用 sudo。[输入身份](evidence/p-reference-rebuild-20261203/reference-inputs.json) · [冻结依赖核对](evidence/p-reference-rebuild-20261203/installed-rpm-verification.json) · [用户命名空间预检](evidence/p-reference-rebuild-20261203/rootless-preflight.txt) · [控制器启动与单元名](evidence/p-reference-rebuild-20261203/controller-launch.json)

| 原 S5 输出 | 已核对 | 一致 |
| --- | ---: | ---: |
| S5 单独记录的两个目标库 .text 节 SHA | 2 | 2 |
| 原 PGO 的 RPM 文件全字节 SHA | 22 | 0 |
| 原提取收据记录的 cpio 包体 | 8 | 0 |
| 已提取的文件，包括安装 DSO、两份 debug ELF 和许可证 | 14 | 14 |

已记录的安装 DSO 与独立 debug ELF 均逐字节一致。
在 22 个 SHA 不同的 RPM 中，22 个包出现载荷文件 mtime 差异，0 个包出现共有载荷文件摘要差异。逐包明细包含文件清单变化和旧、新头部字段。
重建树保留 687 个 `.o`。S5 收据没有原 PGO ET_REL 的逐对象 SHA。

[逐项预期和实际 SHA](evidence/p-reference-rebuild-20261203/reference-comparison.json)

## D 的 a–d 与后续状态

| 子项 | 结果 |
| --- | --- |
| a | 未执行，P-DEF 告警数未测得。 |
| b | 未执行，已应用 profile 函数的双向差异数未测得。 |
| c | 未执行，未比较 S5-REF 与 P-DEF 的 ET_REL。 |
| d | 未执行，未构建 P 族九臂并核对共享对象。 |

停止发生在 P-DEF 之前，P 族 guard 单元列表未产生。按 23 号裁定保留 S5-REF 目录、已生成对象和审计证据。未开展修补、重新训练或新计时。A2 仍暂停，本轮未登记联合实验族。

`/home` 可用 342,867,230,720 字节（319.32 GiB）。未做磁盘清理。[df 原文](evidence/p-reference-rebuild-20261203/df.txt)
