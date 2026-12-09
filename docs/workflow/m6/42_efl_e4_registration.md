# 42 · EFL E4 登记

2026-12-08T20:31:54.012094-08:00，正式数据 0。四臂 DEF、OF-ALL、TLM-ALL 沿用 E3 部署，BPM-ALL 为 41 号门禁的补丁版输出。部署包 SHA 见 [四臂身份清单](evidence/lld-bp-mapping-symbol/deployment-identities.json)。启动主对比为训练场景 BPM/OF、留出场景 BPM/OF 和留出场景 BPM/TLM。训练场景 Button, Entry, List, Image, Table, Progressbar；留出场景 Calendar, Slider, Flip, Panes。每个区块内等权平均 log 首帧时间，联合 t 模型调整区块和顺位，Bonferroni /3，双侧 98.3333% 区间，完全在 ±3% 内判等价，完全低于 −3% 判实用加快，完全高于 +3% 判实用变慢。

以 E3 全部 24 个正式区块中各可用臂间配对 log 比值的最大标准差保守估算。训练 0.017000、留出 0.024892。以启动等价及更快两项功效均 ≥80% 选择会话与安装位置边际平衡的整周期 N，上限 24。登记 N=24，四臂 Williams 每周期 4 区块。[逐候选功效与冻结顺位](evidence/lld-bp-mapping-symbol/schedule.json)

沿用 E3 的 PLAT、UID 5001、冷页与模块核验、首帧 oracle 和离屏固定内容 120 帧预热、960 帧计数的稳态测量。每轮至少 200 MiB 与 5,000 个可用 inode。各臂对 DEF、单场景、TLM/OF、每帧 instructions、cycles 与墙钟、尺寸与驻留页作描述。接到 K5b 完成及已释放板锁的回执后，逐臂验证相同的十场景、模块和像素签名；登记读回后才能计时。完整区块核验续跑，连续两次异常停止。最终只分析完整周期，少于两周期仅描述。
