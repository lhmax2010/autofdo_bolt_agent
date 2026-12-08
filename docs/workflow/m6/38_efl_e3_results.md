# 38 · EFL E3 主机容量暂停记录

2026-12-07T21:30:06-08:00，主机 `/home` 可用 **39.07 GiB**（41,955,291,136 字节），距 PM 要求的 60 GiB 还差 **20.93 GiB**。控制器在申请重链接构建锁和访问 RPi4 前暂停了 E3。[原始 df、锁快照与控制器单元名](evidence/efl-e3-20261207/host-preflight.json)

| 项目 | 此次结果 |
| --- | --- |
| BPM-ALL 入场 | 尚未链接，ET_REL 一致性和启动区覆盖均未核验。E2 封存的 OF-ALL 覆盖 1,030,118 字节，E3 的 99% 门槛为至少 1,019,817 字节。 |
| 留出场景 | 保留 Calendar、Slider。新增两个测试项尚未通过各臂首帧验证，尚未选定。 |
| 稳态与 A/A | 拟在热启动后的固定内容、固定帧数区间，以 UID 5001 采集仅用户态的 cycles 和 instructions，并同时记录墙钟时间。PMU 可用性、像素一致性和 A/A 方差待板上验证。1% 同时区间半宽目标尚无实测值。 |
| 登记与计时 | A/A 0 区块，N 未确定，37 号登记尚未生成。正式计时 0 区块、0 个完整周期。 |
| 四项主要对比 | 训练场景 BPM-ALL 对 OF-ALL 和 TLM-ALL、留出场景 BPM-ALL 对 OF-ALL、稳态 OF-ALL 对 DEF 均未执行，估计与区间均缺。 |
| 描述项 | 各臂对 DEF、TLM-ALL 对 OF-ALL 复测、E3 尺寸与驻留页均未测。 |

此次未连接开发板，板上当前可用字节和 inode 均无本轮读数。实验从主机容量检查处暂停。[E2 封存的逐库列表与覆盖字节](evidence/efl-e2-formal-20261204/lists.json)

## 2026-12-08 夜间三臂实验最终结果（接续 38b）

2026-12-08T11:10:28.545946-08:00。终态 complete。全部预登记区块已封口。

修正内部链接名后，BPM-ALL 仍覆盖 833,814 B，未达 1,019,817 B。1,070 个遗漏函数的 ELF 输入节以 $t 为首个候选符号。采用 DEF、OF-ALL、修正 TLM-ALL（1,030,120 B）；ET_REL 差异为 0。[诊断与修正](37c_efl_e3_bpm_fix.md)

逐场景完成资格门禁的集合为 ['Flip', 'Panes', 'Button', 'Entry', 'List', 'Image', 'Table', 'Progressbar', 'Calendar', 'Slider']。Flip、Panes 的通过轮次分别为 Flip 6/6, Panes 6/6。

A/A 12 区块。稳态 cycles / instructions 同时半宽为 {'cycles': 7.941916655333606, 'instructions': 0.0032250042468158747}%，正式 N=24，预计半宽 {'cycles': 4.981896025922991, 'instructions': 0.002051624347581319}%。[定稿](37_efl_e3_registration.md)

正式完成 24 区块，4 个完整周期，分析纳入 24 区块，正式技术重试 0 次。

| 终点与对比 | 估计 % | 区间 % | 判定 |
|---|---:|---|---|
| train OF-ALL/DEF | -7.582 | [-8.332, -6.826] | 实用加快 |
| train TLM-ALL/DEF | -7.980 | [-8.726, -7.227] | 实用加快 |
| train TLM-ALL/OF-ALL | -0.430 | [-1.238, +0.384] | 等价 |
| hold OF-ALL/DEF | -5.520 | [-6.676, -4.349] | 实用加快 |
| hold TLM-ALL/DEF | -6.715 | [-7.857, -5.560] | 实用加快 |
| hold TLM-ALL/OF-ALL | -1.265 | [-2.474, -0.042] | 等价 |
| Calendar OF-ALL/DEF | -5.519 | [-7.417, -3.582] | 实用加快 |
| Calendar TLM-ALL/DEF | -7.049 | [-8.916, -5.143] | 实用加快 |
| Calendar TLM-ALL/OF-ALL | -1.619 | [-3.595, +0.398] | 不确定 |
| Slider OF-ALL/DEF | -3.816 | [-6.050, -1.529] | 不确定 |
| Slider TLM-ALL/DEF | -4.476 | [-6.694, -2.204] | 不确定 |
| Slider TLM-ALL/OF-ALL | -0.686 | [-2.992, +1.676] | 等价 |
| Flip OF-ALL/DEF | -5.439 | [-7.565, -3.264] | 实用加快 |
| Flip TLM-ALL/DEF | -6.882 | [-8.976, -4.740] | 实用加快 |
| Flip TLM-ALL/OF-ALL | -1.526 | [-3.740, +0.739] | 不确定 |
| Panes OF-ALL/DEF | -7.274 | [-9.133, -5.376] | 实用加快 |
| Panes TLM-ALL/DEF | -8.413 | [-10.249, -6.539] | 实用加快 |
| Panes TLM-ALL/OF-ALL | -1.229 | [-3.209, +0.792] | 不确定 |
| cycles OF-ALL/DEF | -0.948 | [-3.935, +2.132] | 未证实非劣 |
| cycles TLM-ALL/DEF | +1.236 | [-1.817, +4.384] | 未证实非劣 |
| cycles TLM-ALL/OF-ALL | +2.205 | [-0.877, +5.383] | 未证实非劣 |
| instructions OF-ALL/DEF | +0.002 | [-0.000, +0.003] | 非劣 |
| instructions TLM-ALL/DEF | +0.001 | [-0.000, +0.003] | 非劣 |
| instructions TLM-ALL/OF-ALL | -0.000 | [-0.002, +0.001] | 非劣 |
| elapsed_ns OF-ALL/DEF | -1.026 | [-3.709, +1.732] | 未证实非劣 |
| elapsed_ns TLM-ALL/DEF | +1.140 | [-1.602, +3.958] | 未证实非劣 |
| elapsed_ns TLM-ALL/OF-ALL | +2.188 | [-0.582, +5.035] | 未证实非劣 |

主要对比联合判定：{'留出 TLM-ALL/OF-ALL': '等价', '稳态 OF-ALL/DEF': '未证实非劣', '稳态 TLM-ALL/DEF': '未证实非劣'}。稳态两项计数共同判定；墙钟单列。

| 臂 | ELF 字节 | .text 字节 | 稳态逐库中位驻留页之和 |
|---|---:|---:|---:|
| DEF | 76,576,756 | 7,882,516 | 1144.0 |
| OF-ALL | 76,579,716 | 7,882,560 | 1129.0 |
| TLM-ALL | 76,579,828 | 7,882,608 | 1122.0 |

主机 /home 可用 84.47 GiB。板上 /opt 最后读数为 632.27 MiB，70,465 个可用 inode。

[机读结果、逐库驻留页及清理回执](evidence/efl-e3-night-board/results.json)
