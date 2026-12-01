# 2026-12-01 WORKDIR 磁盘清理第三轮

开工 2026-11-30T21:15:21-08:00。结束 2026-11-30T21:29:31-08:00。
按用户最新指令立即执行。
确认删除 6 棵 BUILD，可回收分配块估算合计 **34,285,015,040 B**。

| 采样点 | /home 可用字节 |
| --- | ---: |
| 开工 | 68,781,699,072 |
| 结束 | 96,338,980,864 |
两次 df 相差 +27,557,281,792 B。分区变化包含同期其他活动。

## BUILD 执行结果

| 任务 | 结果 | 估算释放字节 | 说明 |
| --- | --- | ---: | --- |
| K-GCOV | deleted | 5,394,030,592 | 保留集与占用门禁通过 |
| K-BASE-S2 | deleted | 5,790,912,512 | 保留集与占用门禁通过 |
| K2c GCOV | deleted | 5,804,617,728 | 保留集与占用门禁通过 |
| K2c R1 | deleted | 5,808,922,624 | 保留集与占用门禁通过 |
| K2c HYB | deleted | 5,808,689,152 | 保留集与占用门禁通过 |
| LLVM release | deleted | 5,677,842,432 | 保留集与占用门禁通过 |

普通文件以 mtime 与 ctime 较晚者检查 24 小时。各树检查如下。

### K-GCOV

BUILD 路径为 `temp/kernel-afdo-k0/k2b-continue/kgcov/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD`。
第一轮清单确认已删除 `temp/kernel-afdo-k0/k2b-continue/kgcov/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/drivers`。其父目录与第二轮所记录的时间戳一致，目录时间不计入本轮普通文件检查。

### K-BASE-S2

BUILD 路径为 `temp/kernel-afdo-k0/k1f-2/kbase-s2/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD`。
第一轮清单确认已删除 `temp/kernel-afdo-k0/k1f-2/kbase-s2/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/drivers`。其父目录与第二轮所记录的时间戳一致，目录时间不计入本轮普通文件检查。

### K2c GCOV

BUILD 路径为 `temp/kernel-afdo-k0/k2c/gcov/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD`。
第一轮清单确认已删除 `temp/kernel-afdo-k0/k2c/gcov/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/drivers`。其父目录与第二轮所记录的时间戳一致，目录时间不计入本轮普通文件检查。

### K2c R1

BUILD 路径为 `temp/kernel-afdo-k0/k2c/r1/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD`。
第一轮清单确认已删除 `temp/kernel-afdo-k0/k2c/r1/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/drivers`。其父目录与第二轮所记录的时间戳一致，目录时间不计入本轮普通文件检查。

### K2c HYB

BUILD 路径为 `temp/kernel-afdo-k0/k2c/hyb/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD`。
第一轮清单确认已删除 `temp/kernel-afdo-k0/k2c/hyb/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/drivers`。其父目录与第二轮所记录的时间戳一致，目录时间不计入本轮普通文件检查。

### LLVM release

BUILD 路径为 `temp/GBS-ROOT-LLVM-RELEASE-20261114c/local/BUILD-ROOTS/scratch.x86_64.0/home/abuild/rpmbuild/BUILD`。
保留工具及 RPM 的复现附记先提交并读回，提交为 `9932122f1f942d33c55e4daea17ccbf7d2f8c290`。

K3 相关 337 项的复核结果为 **前后 SHA-256 全部一致**。

首轮 LLVM 进程检查误匹配清理脚本本身，未执行删除。重查仅排除正在运行的核对进程自身，继续检查其他进程、脚本、打开文件及挂载。两次结果均保存在执行证据。

## 两次 11 月 30 日报告的空间差

第一轮结束为 130,968,342,528 B，第二轮开工为 123,344,850,944 B，第二轮结束为 122,524,340,224 B，因此两份报告末值相差 **8,444,002,304 B**。
可逐文件归因的项目增量为五个内核阶段的 artifacts 与 LLVM 保留工具，共 772,096,000 B。
余差 **7,671,906,304 B** 涵盖该分区其他变化。两个时点没有对应的项目逐目录快照，无法把余差拆成项目内其他增长与 WORKDIR 外增长。WORKDIR 外只使用 df 差值。

第三轮定向盘点未发现名为 K3、HYB-v2 或 M2b RPi4 的任务产物目录。

## K3b HYB-v2 自动收尾

状态为 **pending**。未找到唯一的已提交 K3b HYB-v2 阶段报告

逐文件 SHA、近期文件和原始 df 见 [执行证据](evidence/2026-12-01/run.json)。
