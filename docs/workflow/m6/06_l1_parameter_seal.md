# M6 L1 覆盖更正与参数封存

L1 的 A/A 覆盖门禁通过，主区间方法为 t。复算只用已封存的 32 个 A/A 区块和 64 个匹配的计时收据，在主机离线执行。两个副本的文件字节一致。L2 按裁决排在 M2b RPi4 的训练、非计时正确性及板锁释放之后。 [计时收据](evidence/l1-platform-baseline/aa-round-receipts.json) · [复算结果](evidence/l1-coverage-correction/result.json)

## 覆盖检查更正

[原 L1 报告](05_l1_platform_baseline.md#aa-区间覆盖停点) 的 42/1,200（t）和 57/1,200（BCa）保留，标为 **方法无效，已更正**。原外层有放回抽样可重复同一区块、低估区块间方差，而且以观测效应为中心。更正后的每份零假设数据保留四层各 8 个区块；每区块独立以 1/2 概率交换两个副本的标签，同时取反对数时间比和区块内位置差。固定层与位置协变量模型沿用 v0.2.2 §6.1 的口径。BCa 的 2,000 次内部重抽仍用于拟合间隔。 [计算清单与种子](evidence/l1-coverage-correction/plan.json) · [复算代码](evidence/l1-coverage-correction/aa_label_swap.py)

区间置信度为双侧 `1 − 0.05/6`。排除 0 的比例取单侧 95% Clopper–Pearson 精确下界，与 0.8333% 比较。

| 方法 | 排除 0 | 排除比例 | 单侧 95% 下界 | 门禁 |
| --- | ---: | ---: | ---: | --- |
| t | 20 / 10,000 | 0.200% | 0.1326% | 通过，选为主方法 |
| BCa | 59 / 1,000 | 5.90% | 4.7223% | 未通过 |

BCa 的 2,000,000 份有效内部抽样之外另有 38 份位置协变量不可识别的内部重抽，均按原处理跳过并补足。外层零假设数据全部完成。已用原计时逐项复核分层、先后位置、平台设置及 32 个原始对数比，并以解析边界夹具核对精确二项下界。 [输入 SHA、抽样指纹和计数](evidence/l1-coverage-correction/result.json) · [验证记录](evidence/l1-coverage-correction/verification.txt)

## 封存设置

- **主终点**为无压力、私有目标 DSO 冷缓存下的 ToS 720p 单帧完成时间，输入与非目标库保持热。ToS 单帧峰值约 15 MiB，低于网格最小档 32 MiB，六档均无合格的重复缺页差。按预登记回退，再次启动终点不报告。目标文件冷缓存表示其他应用挤出代码页后的再次启动。单次启动内的内存压力抖动移出本里程碑，记入下一版设计的范围说明。网格保持封存时的六档。 [压力结果](evidence/l1-platform-baseline/pressure-result.json)
- **采集与工作集**为 K=10、F 的目标 DSO 代码页。U 族纳入 U-FT，合计 7 臂。按 §2.2 的 5 个百分点触发规则，U-OF 与 A-OF-X 用 C_E 入口列表，T 用 C_U。 [F 验证](evidence/l1-platform-baseline/ffmpeg-f.json) · [入口列表判定](evidence/l1-platform-baseline/entry-summary.json)
- **区块数**为 U/A 各 56、P/P1 各 24。四个 `会话 × 安装位置` 层均为完整 Williams 周期。U/A 周期 14，P/P1 周期 6。封存前随机生成臂编号和层内顺序；全部 16 个周期通过位置和一阶前后相邻平衡核对。
- **每 DSO 研究门禁**为启动字节覆盖率至少 70%，附带字节不超过工作集字节数。未通过的臂仍测量并标记。
- **PLAT 断言**为 `fault_around_bytes=4096`、`read_ahead_kb=128`；计时轮前后不符即作废。F 专用运行只临时设置 `read_ahead_kb=0`，恢复并读回 128。

封存文件 SHA-256 为 `e6980fd5b6216da6ea8ef2980a262c3ccf1b8cc95a1c2aaa01e12cd44d1d160b`，包含证据 SHA、随机种子、臂标签和各层逐区块顺序。设计 v0.2.2 保持原有 SHA。 [参数包](evidence/l1-coverage-correction/l2-parameters.json) · [SHA-256](evidence/l1-coverage-correction/l2-parameters.sha256)

## L2 取板准备

已排定 L2 按 v0.2.2 §7 执行 E/T/S/F 本机采集、U 七臂 Williams 测量、C1–C3、U 族描述性对比及页数模型校核。本批 L1 复算无板上运行。封存时远端最新 M2b RPi4 记录仍停在 S0 可达性门禁，尚无完成训练与正确性的收据。板锁当时空闲，文件中保留上一轮 M6 L1 的持有者信息。只有 M2b 完成板上步骤并释放板锁后，L2 才可取板；等待时每 30 分钟仅检查板锁。 [M2b RPi4 记录](../m2b/07_rpi4_execution.md)
