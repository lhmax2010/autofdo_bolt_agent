# 37 · EFL E3 正式登记

2026-12-08T10:28:11.198586-08:00。三臂 DEF、OF-ALL、修正 TLM-ALL 已通过板上首帧、模块身份与稳态像素/PMU 门禁。训练场景 Button, Entry, List, Image, Table, Progressbar；留出场景 Calendar, Slider, Flip, Panes。A/A 12 区块，以相同 DEF 的 AA/AB 私有副本配对对数差估计方差，AC 为第三个 Williams 顺位对照。稳态同时半宽（%）实测 {'cycles': 7.941916655333606, 'instructions': 0.0032250042468158747}，24 区块预计 {'cycles': 4.981896025922991, 'instructions': 0.002051624347581319}。

正式 N=24。三臂奇数 Williams 每周期六个序列。两个会话 × 两种安装位置各纳入一个完整周期，24 是上限 32 以内唯一满足四层完整周期的区块数。以区块截距、臂与顺位的联合 t 模型拟合；区块内场景 log 值等权。主要对比为四留出场景 TLM-ALL / OF-ALL（±3% 等价），稳态 OF-ALL / DEF 及 TLM-ALL / DEF（+1% 非劣）。Bonferroni /3，双侧同时水平 98.3333%；每个稳态对比再在 cycles 与 instructions 两分量内分摊，各双侧 99.1667%，两上界都小于 +1% 才判非劣。墙钟为辅助。稳态均按 960 帧归一。

每轮核验私有映射、冷页、平台、像素/首帧 oracle 和归档；封口前只做健康检查。03:00 PST 前结束，控制器预留至少 180 秒做清理；只分析已核验的完整周期，少于两周期只描述。异常从最后一个已核验区块后恢复，连续两次异常停止。训练、各留出、墙钟、尺寸、驻留页和各臂对 DEF 单列。[顺位・A/A](evidence/efl-e3-night-board/schedule.json) · [主机修正](37c_efl_e3_bpm_fix.md)
