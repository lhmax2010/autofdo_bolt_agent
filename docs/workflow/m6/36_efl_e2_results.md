# 36 · EFL E2 实验结果

2026-12-04T07:44:14.980241-08:00。实验停止。准备阶段停止。board/prep-unit/terminal.json Traceback (most recent call last): / boardio.Stop: board command: cd /opt/afdo_agent/work/efl-e2-prep-gh2000/AA && test -f /usr/lib/edje/modules/feedback/v-1.25/module.so && test ! -e lib/edje/modules/feedback/v -> /bin/sh: line 2: cmp: command not found / Traceback (most recent call last): {'exit_code': 1, 'signal': None, 'ended_at': '2026-12-04T15:44:14.815081+00:00', 'progress': {'block': None, 'round': None, 'stage': 'exclusive board lock acquired'}}

已核验 0 个正式区块，完整 Williams 周期 0 个，分析纳入 0 个区块。正式技术失败轮数 0。

八场景及逐臂模块一致性尚未核验。

A/A 方差和样本量 N 未确定。

OF-1、OF-ALL、TLM-ALL 列表覆盖字节数未完成。

TLM-ALL / OF-1、TLM-ALL / OF-ALL、OF-ALL / OF-1 均无可分析的完整周期。留出场景、稳态与驻留页亦无正式估计。

主机 /home 可用 121.49 GiB。
最后板上收据的 /opt 可用 634.61 MiB，剩余 70,465 个 inode。[各次板锁内的起止值](evidence/efl-e2-20261204/board-terminal.json)

## 核对恢复后的最终结果

首次部署的工具退出回执见上文。恢复后改用板上 SHA-256 比对，下面给出本轮最终封口数据。

2026-12-04T08:38:55.942837-08:00。预登记的完整区块已全部完成。

已核验 16 个正式区块，完整 Williams 周期 4 个，分析纳入 16 个区块。正式技术失败轮数 0。

训练场景为 Button, Entry, List, Image, Table, Progressbar。留出场景为 Calendar, Slider。

逐场景系统 EFL 路径数为 {'Button': 1, 'Entry': 1, 'List': 1, 'Image': 1, 'Table': 1, 'Progressbar': 1, 'Calendar': 1, 'Slider': 1}。逐对象路径和 SHA 见 [模块记录](evidence/efl-e2-formal-20261204/scenes.json)。

| 场景 | A/A 配对对数方差 | 每轮耗时中位数（秒） |
| --- | ---: | ---: |
| Button | 0.001740012 | 2.72 |
| Entry | 0.00180688 | 2.88 |
| List | 0.0006907182 | 2.78 |
| Image | 0.001799232 | 2.80 |
| Table | 0.001841489 | 2.64 |
| Progressbar | 0.001927526 | 3.38 |
| Calendar | 0.001739636 | 2.81 |
| Slider | 0.002276033 | 3.25 |

主终点 A/A 配对对数方差 0.0002334359。区块数 N = 16。

列表覆盖字节数为 {'OF-1': 865454, 'OF-ALL': 1030118, 'TLM-ALL': 1030120}。

| 终点 | 对比 | 耗时变化 | 98.3333% 同时区间 | 判定 |
| --- | --- | ---: | --- | --- |
| primary | TLM-ALL / OF-1 | -2.386% | [-3.412%, -1.349%] | 不确定 |
| primary | TLM-ALL / OF-ALL | -0.025% | [-1.076%, +1.037%] | 等价 |
| primary | OF-ALL / OF-1 | -2.361% | [-3.388%, -1.324%] | 不确定 |
| Calendar | TLM-ALL / OF-1 | +1.336% | [-2.029%, +4.818%] | 不确定 |
| Calendar | TLM-ALL / OF-ALL | +1.113% | [-2.245%, +4.587%] | 不确定 |
| Calendar | OF-ALL / OF-1 | +0.220% | [-3.108%, +3.664%] | 不确定 |
| Slider | TLM-ALL / OF-1 | -1.622% | [-4.146%, +0.969%] | 不确定 |
| Slider | TLM-ALL / OF-ALL | -2.082% | [-4.594%, +0.496%] | 不确定 |
| Slider | OF-ALL / OF-1 | +0.470% | [-2.107%, +3.116%] | 不确定 |
| steady | OF-1 / DEF | +4.328% | [-1.247%, +10.217%] | 非劣未证实 |
| steady | OF-ALL / DEF | +4.859% | [-0.744%, +10.778%] | 非劣未证实 |
| steady | TLM-ALL / DEF | +2.063% | [-3.391%, +7.824%] | 非劣未证实 |

[逐库尺寸及布局](evidence/efl-e2-formal-20261204/arm-gates-host.json) · [稳态后逐库驻留页中位数及各项结果](evidence/efl-e2-formal-20261204/results.json)


| 臂 | 76 项 ELF 文件字节 | .text 字节总计 | 私有 ELF 稳态后驻留页数（逐库中位数之和） |
| --- | ---: | ---: | ---: |
| DEF | 76,576,756 | 7,882,516 | 1144.0 |
| OF-1 | 76,579,380 | 7,882,584 | 1110.0 |
| OF-ALL | 76,579,716 | 7,882,560 | 1129.0 |
| TLM-ALL | 76,579,828 | 7,882,624 | 1122.0 |

主机 /home 可用 120.26 GiB。
最后板上收据的 /opt 可用 631.58 MiB，剩余 70,465 个 inode。[各次板锁内的起止值](evidence/efl-e2-formal-20261204/board-terminal.json)
