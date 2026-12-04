# K4c 留一训练的配对结果

终态 **STOP**，有效区块 **2/10**。A 为 K-BASE，B 为全量 GCOV，C 为 GCOV-LOO。种子 20261204，pipe 为唯一主终点。

有效区块不足，pipe 三项比较、次要终点区间和收益保留比例均不可按登记估计。

## 权限门禁

第 3 区块 B 臂、C 臂的主机收据记录了独立于启动验收的计时提权。run_formal.py 的 measured() 在 snapshot() 后执行 root(md, True)，板端 measure.sh 又断言 UID 为 0，并在计时准备中挂载 tmpfs 和写 governor。PM 周末仅授权启动切换、部署及 PLAT 恢复提权。确认这一冲突时 C 臂已经运行，控制器等它完成收据回拉并返回 PLAT 后停止；未继续 A 臂。前两个区块保留，部分第 3 区块未进入统计。

## 交板与收据

- initial 的 p3 可用 inode 为 11,073，可用空间 314,376,192 B。
- post-cleanup 的 p3 可用 inode 为 70,466，可用空间 656,314,368 B。
- handoff 的 p3 可用 inode 为 70,465，可用空间 665,849,856 B。

PLAT build-id `395733b9c917cb98309b39cc3ec379c03ac36b3f`，boot-id `deb2950b-1c4f-4039-92a2-693f3041accd`，UID 5001，root off，perf_event_paranoid=2，governor=schedutil，U-Boot tryboot=0，cmdline SHA `1a132093c6e7220e981bd54c1a6a7bf780a19927c9787d3c9dcb7149eff106b4`。FAT 共 418 个文件，含 413 个原文件；p6 只读，PLAT 73 个、共享 K-BASE 72 个文件 SHA 核对。

板锁于 2026-12-04T07:43:30.631-08:00 释放。

本轮计时收据在 tmpfs 写入，回拉核对后清理。K4c 结束后本周末内核不再申请板锁，新增的历史 p3 清理已撤出队列。[登记](42_k4c_registration.md) · [逐区块与收据汇总](47_k4c_rerun.md) · [终态](evidence/47-k4c/terminal.json)
