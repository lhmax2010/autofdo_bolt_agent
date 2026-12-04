# M6 L3 · S5-REF 参照重建的判定修订

PM 在任何 P 族计时数据产生前修订 23 号裁定的 S5-REF 判据。24 号报告及原件证据保留，原 RPM 和 cpio 的 SHA 差异仍登记。RPM 头部及包体的 mtime 可随构建而变，二者的全包 SHA 退出入场判据。[重建裁定](23_l3_p_admission_reference_rebuild.md) · [重建结果](24_l3_p_reference_rebuild_stop.md)

- 判定使用已安装 DSO、独立 debug ELF 和两库 `.text` 摘要的逐字节一致性。24 号报告对应的 16 项提取文件与节摘要均一致。
- 比对 22 个 RPM 中共有载荷文件的摘要，须零差异。另按原包和重建包逐包比较文件清单。新增或缺失项如涉及 DSO、ELF、头文件、`.pc` 或 profile 即停止 P。其余清单差异记录路径与类型。
- 本修订推送并读回后才继续构建 P-DEF。按 23 号报告完成 D 的 a–d。c 项使用保留的 S5-REF 的 687 个 `.o`，逐对象计算 SHA。guard 单元和九臂共享对象逐项留档。截止仍为 2026-12-05 05:20:32 PST。

入场通过后执行封存的九臂、72 区块和三个场景，遵守 P1 的板上流程。A2 继续暂停。[原重建比较](evidence/p-reference-rebuild-20261203/reference-comparison.json) · [封存补登记](16_l3_addendum.md)
