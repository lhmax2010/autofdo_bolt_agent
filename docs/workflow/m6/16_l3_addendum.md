# M6 L3 · P 与 A2 补登记

本次补充仅形成 M6 PoC 报告。保留原 C1–C6 的对比定义、门槛、联合 t 模型和双侧 99.1667% 区间。启动实用界与等价界为 ±3%，稳态采用 M1 的 1% 非劣判据。P1 沿用既有 24 区块计划，单独报告。 [原参数封存](08_l2_sensitivity_l3_seal.md) · [补登记参数](evidence/l3-addendum-20261203/parameters.json) · [SHA-256](evidence/l3-addendum-20261203/parameters.sha256)

| 族 | 臂 | Williams 周期 | 总区块数 |
| --- | --- | ---: | ---: |
| P | P-DEF、P-NOCG、P-OF、P-OF-C、P-OFH、P-TL、P-TL-NOCG、P-BP、P-FT | 18 | 72 |
| A2 | A-DEF、A-OF、A-OF-C、A-OFH | 4 | 16 |

PM 于 2026-12-03 批准 P 族上限为 72。9 臂需 18 序列，四层各一个完整周期至少 72 区块。原上限用于限制执行规模，其他族仍使用 70。封存以 L1 A/A 方差及原 80% 把握度规则选择最小合格周期，逐层核对每个位置及一阶相邻平衡。 [封存代码](evidence/l3-addendum-20261203/seal.py)

OFH 在各库的原 OF 列表中按该族编译 profile 的热阈值剔除计数严格高于阈值的函数，保留其余次序，并记录剔除的函数数和字节数。OF-C 使用冻结入口记录的每次运行、每进程首次调用序列，应用 Chromium `tools/cygprofile/cluster.py` 的邻域合并与聚类。A-OF-C 使用 C_A。 [Chromium 源码及提交](https://chromium.googlesource.com/chromium/src/+/37a4eaa13593ee0aa0228e8bc0a6113de6aac9bb/tools/cygprofile/cluster.py)

- P 族稳态各与 P-DEF 对比。候选为 P-TL（C5）、P-OF、P-OF-C、P-OFH。A2 稳态为 A-OF、A-OF-C、A-OFH 分别与 A-DEF 对比。
- 描述性对比为 P-OF-C 对 P-TL、P-OF 对 P-TL、P-OF-C 对 P-OF、A-OF-C 对 A-OF、P-OFH 对 P-OF、A-OFH 对 A-OF。报告启动、稳态及 ±3% 区间判定。
- P 入场须通过 M2b RPi4 S5 与设计 §6.2 的一致性核对。48 小时从 A 和 P1 正式计时全部完成时起算。P1 优先，M2b 板上阶段在 P1 区块之间让行，A2 在 P1 后上板。
