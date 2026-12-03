# A2 · OF-C 与 OFH 列表封存

OF-C 由 C_A 原 10 次实机入口记录生成。OFH 使用封存 AFDO 样本 profile 的热阈值 2，剔除入口计数估计严格大于 2 的匹配函数，保留原 OF 的其余顺序。字节数按被移除的 ELF 函数地址区间并集计。 [逐符号及输入 SHA](order-seal.json)

| 库 | OF-C 名称 | OFH 移除名称 | OFH 移除字节 | OFH 保留名称 |
| --- | ---: | ---: | ---: | ---: |
| libavcodec | 265 | 56 | 139,270 | 209 |
| libavformat | 171 | 0 | 0 | 171 |
| libavutil | 185 | 11 | 3,860 | 174 |

封存输入与处理规则见 [执行准备](../../17_l3_poc_execution_preparation.md) 和 [补登记](../../16_l3_addendum.md)。
