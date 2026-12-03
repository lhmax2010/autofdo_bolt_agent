# WORKDIR 清理（2026-12-02）

开工 2026-12-02T06:49:01-08:00，结束 2026-12-02T20:01:05-08:00。直接删除 2 项，估算释放 **12,935,168 B（0.01 GiB）**。估算来自删除前分配块，分区 df 同期包含其他任务变化。

| 时点 | /home 可用字节 | 可用 GiB |
| --- | ---: | ---: |
| 开工 | 219,098,628,096 | 204.05 |
| 删除前 | 494,635,712,512 | 460.67 |
| 结束 | 473,740,652,544 | 441.21 |

## 删除与归档

| 路径 | 任务 | 字节 | 文件数 | 判据 |
| --- | --- | ---: | ---: | --- |
| temp/disk-cleanup-20261130b/release-wt | disk-cleanup-20261130b/release-wt | 1,040,384 | 103 | clean, age>24h, integrated in origin/release |
| temp/disk-cleanup-20261201/report-wt | disk-cleanup-20261201/report-wt | 11,894,784 | 1043 | clean, age>24h, integrated in origin/main |

本轮新增打包 0 项。上一轮已归档的 S6 数据及原校验清单保留。首次运行在原门禁解除后完成两项 worktree 删除，后因结果记录字段冲突停止。继续时复核现存路径并修正记录代码，无法核实的变动未计入释放量。

## 跳过项

| 路径 | 任务 | 原因 |
| --- | --- | --- |
| temp/m2a-rpi5-prep-20261119/continuation/formal-attempt-01/roots/resolve-1795501827536165439/local/cache | M2a 已完成依赖解析 | 完整缓存目录保留，已提交对象存在路径级引用 |
| temp/disk-cleanup-20261130/report-wt | disk-cleanup-20261130/report-wt | Git 对象索引仍有路径引用 ['d5610d1b2531dfcd529e9c0fd3e41d8475763af5', 'docs/maintenance/evidence/2026-11-30/skipped.json'] |
| temp/disk-cleanup-20261130b/main-wt | disk-cleanup-20261130b/main-wt | 工作树有未提交或忽略的额外内容 |
| temp/m2b-stage-a/release-wt | m2b-stage-a/release-wt | Git 对象索引仍有路径引用 ['d5610d1b2531dfcd529e9c0fd3e41d8475763af5', 'docs/maintenance/evidence/2026-11-30/skipped.json'] |
| temp/m2b-stage-c-20261127/release-wt | m2b-stage-c-20261127/release-wt | Git 对象索引仍有路径引用 ['d5610d1b2531dfcd529e9c0fd3e41d8475763af5', 'docs/maintenance/evidence/2026-11-30/skipped.json'] |
| temp/m5-acceptance-docs/release-wt | m5-acceptance-docs/release-wt | Git 对象索引仍有路径引用 ['d5610d1b2531dfcd529e9c0fd3e41d8475763af5', 'docs/maintenance/evidence/2026-11-30/skipped.json'] |
| temp/m5-coldstart/release-wt | m5-coldstart/release-wt | 工作树有未提交或忽略的额外内容 |
| temp/m5-skill-review-wt | m5-skill-review-wt | 整棵 worktree 会一次处理 22538 个 Git 文件，超过 5000 上限 |
| temp/m5-phase1-wt | m5-phase1-wt | 整棵 worktree 会一次处理 22537 个 Git 文件，超过 5000 上限 |
| temp/m5-shared-lock-wt | m5-shared-lock-wt | 整棵 worktree 会一次处理 22541 个 Git 文件，超过 5000 上限 |
| temp/m1-ffmpeg-rpi4-thumb-01/attempt-07/formal/roots/AFDO-1794914772791581398/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD | 旧构建根 BUILD | 证据文件级引用 temp/m1-ffmpeg-rpi4-thumb-01/attempt-07/formal/roots/AFDO-1794914772791581398/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/ffmpeg-8.0.1/libavcodec/h2645_parse.opt.yaml |
| temp/m1-ffmpeg-rpi4-thumb-01/attempt-08/formal/roots/AFDO-1794917591939092102/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD | 旧构建根 BUILD | 证据文件级引用 temp/m1-ffmpeg-rpi4-thumb-01/attempt-08/formal/roots/AFDO-1794917591939092102/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/ffmpeg-8.0.1/libavcodec/allcodecs.opt.yaml |
| temp/m1-ffmpeg-rpi4-thumb-01/attempt-09/formal/roots/AFDO-1794931404463170817/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD | 旧构建根 BUILD | 证据文件级引用 temp/m1-ffmpeg-rpi4-thumb-01/attempt-09/formal/roots/AFDO-1794931404463170817/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/ffmpeg-8.0.1/libavcodec/h2645_parse.opt.yaml |
| temp/m1-ffmpeg-rpi4-thumb-01/attempt-10/formal/roots/AFDO-1794938941832022668/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD | 旧构建根 BUILD | 证据文件级引用 temp/m1-ffmpeg-rpi4-thumb-01/attempt-10/formal/roots/AFDO-1794938941832022668/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD/ffmpeg-8.0.1/libavcodec/h2645_parse.opt.yaml |
| temp/m2a-rpi5-prep-20261119/continuation/formal-attempt-01/roots/BASE-1795502251126026964/local/BUILD-ROOTS/scratch.aarch64.0/home/abuild/rpmbuild/BUILD | 旧构建根 BUILD | 含保留型文件 temp/m2a-rpi5-prep-20261119/continuation/formal-attempt-01/roots/BASE-1795502251126026964/local/BUILD-ROOTS/scratch.aarch64.0/home/abuild/rpmbuild/BUILD/ffmpeg-8.0.1/ffbuild/.config |
| temp/m2a-rpi5-prep-20261119/continuation/formal-attempt-01/roots/BASE-r-1795503082170554703/local/BUILD-ROOTS/scratch.aarch64.0/home/abuild/rpmbuild/BUILD | 旧构建根 BUILD | 含保留型文件 temp/m2a-rpi5-prep-20261119/continuation/formal-attempt-01/roots/BASE-r-1795503082170554703/local/BUILD-ROOTS/scratch.aarch64.0/home/abuild/rpmbuild/BUILD/ffmpeg-8.0.1/ffbuild/.config |
| temp/m2a-rpi5-prep-20261119/continuation/formal-attempt-01/roots/resolve-1795501827536165439/local/BUILD-ROOTS/scratch.aarch64.0/home/abuild/rpmbuild/BUILD | 旧构建根 BUILD | 含保留型文件 temp/m2a-rpi5-prep-20261119/continuation/formal-attempt-01/roots/resolve-1795501827536165439/local/BUILD-ROOTS/scratch.aarch64.0/home/abuild/rpmbuild/BUILD/ffmpeg-8.0.1/ffbuild/.config |
| temp/m2a-rpi5-prep-20261119/continuation/formal-attempt-01/roots/BASE-r-1795503586147393132/local/BUILD-ROOTS/scratch.aarch64.0/home/abuild/rpmbuild/BUILD | 旧构建根 BUILD | 含保留型文件 temp/m2a-rpi5-prep-20261119/continuation/formal-attempt-01/roots/BASE-r-1795503586147393132/local/BUILD-ROOTS/scratch.aarch64.0/home/abuild/rpmbuild/BUILD/ffmpeg-8.0.1/packaging/autofdo.extbinary |
| temp/m2a-rpi5-prep-20261119/continuation/formal-attempt-01/roots/AFDO-1795503234123641688/local/BUILD-ROOTS/scratch.aarch64.0/home/abuild/rpmbuild/BUILD | 旧构建根 BUILD | 证据文件级引用 temp/m2a-rpi5-prep-20261119/continuation/formal-attempt-01/roots/AFDO-1795503234123641688/local/BUILD-ROOTS/scratch.aarch64.0/home/abuild/rpmbuild/BUILD/ffmpeg-8.0.1/libavcodec/aom_film_grain.opt.yaml |
| temp/m2a-rpi5-prep-20261119/continuation/formal-attempt-01/roots/AFDO-1795503738550576990/local/BUILD-ROOTS/scratch.aarch64.0/home/abuild/rpmbuild/BUILD | 旧构建根 BUILD | 证据文件级引用 temp/m2a-rpi5-prep-20261119/continuation/formal-attempt-01/roots/AFDO-1795503738550576990/local/BUILD-ROOTS/scratch.aarch64.0/home/abuild/rpmbuild/BUILD/ffmpeg-8.0.1/libavcodec/h2645_parse.opt.yaml |
| temp/m2b-runtime-source-20261125/run-3/roots/PGO-1795696948652551929/local/BUILD-ROOTS/scratch.aarch64.0/home/abuild/rpmbuild/BUILD | 旧构建根 BUILD | 证据文件级引用 temp/m2b-runtime-source-20261125/run-3/roots/PGO-1795696948652551929/local/BUILD-ROOTS/scratch.aarch64.0/home/abuild/rpmbuild/BUILD/ffmpeg-8.0.1/libavcodec/h264_cabac.o |
| temp/m2b-runtime-source-20261125/run/roots/BASE-1795673947990801670/local/BUILD-ROOTS/scratch.aarch64.0/home/abuild/rpmbuild/BUILD | 旧构建根 BUILD | 含保留型文件 temp/m2b-runtime-source-20261125/run/roots/BASE-1795673947990801670/local/BUILD-ROOTS/scratch.aarch64.0/home/abuild/rpmbuild/BUILD/ffmpeg-8.0.1/ffbuild/.config |
| temp/m2b-runtime-source-20261125/run-3/roots/BASE-1795683901025685061/local/BUILD-ROOTS/scratch.aarch64.0/home/abuild/rpmbuild/BUILD | 旧构建根 BUILD | 证据文件级引用 temp/m2b-runtime-source-20261125/run-3/roots/BASE-1795683901025685061/local/BUILD-ROOTS/scratch.aarch64.0/home/abuild/rpmbuild/BUILD/ffmpeg-8.0.1/libavcodec/h264_cabac.o |
| temp/m2b-runtime-source-20261125/run-3/roots/BASE-r-1795694045069517199/local/BUILD-ROOTS/scratch.aarch64.0/home/abuild/rpmbuild/BUILD | 旧构建根 BUILD | 含保留型文件 temp/m2b-runtime-source-20261125/run-3/roots/BASE-r-1795694045069517199/local/BUILD-ROOTS/scratch.aarch64.0/home/abuild/rpmbuild/BUILD/ffmpeg-8.0.1/ffbuild/.config |
| temp/m2b-runtime-source-20261125/run-3/roots/AFDO-1795694894406273603/local/BUILD-ROOTS/scratch.aarch64.0/home/abuild/rpmbuild/BUILD | 旧构建根 BUILD | 证据文件级引用 temp/m2b-runtime-source-20261125/run-3/roots/AFDO-1795694894406273603/local/BUILD-ROOTS/scratch.aarch64.0/home/abuild/rpmbuild/BUILD/ffmpeg-8.0.1/libavcodec/h2645_parse.opt.yaml |
| temp/m2b-runtime-source-20261125/run-3/roots/PGOGEN-1795687082982352539/local/BUILD-ROOTS/scratch.aarch64.0/home/abuild/rpmbuild/BUILD | 旧构建根 BUILD | 含保留型文件 temp/m2b-runtime-source-20261125/run-3/roots/PGOGEN-1795687082982352539/local/BUILD-ROOTS/scratch.aarch64.0/home/abuild/rpmbuild/BUILD/ffmpeg-8.0.1/default_15853201381332895877_0.profraw |
| temp/m2b-runtime-source-20261125/run/roots/PGOGEN-1795674098442901824/local/BUILD-ROOTS/scratch.aarch64.0/home/abuild/rpmbuild/BUILD | 旧构建根 BUILD | 含保留型文件 temp/m2b-runtime-source-20261125/run/roots/PGOGEN-1795674098442901824/local/BUILD-ROOTS/scratch.aarch64.0/home/abuild/rpmbuild/BUILD/ffmpeg-8.0.1/default_15853201381332895877_0.profraw |
| temp/kernel-afdo-k0/k1f-2/kbase-s2-attempt-01/gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD | 旧构建根 BUILD | 补查确认验收或失败停点。仅单列核验 drivers 副本；该路径整体保留。 |
| temp/kernel-afdo-k1/base-0fac5de6/gbs-root-04/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD | 旧构建根 BUILD | 未查到本轮允许清理且验收结束的对应阶段 |
| temp/disk-cleanup-20261130/m2b-rpi5-s6-maps.tar.partial | 已替换的 S6 归档试跑 | 重启复查时已不存在，无法从前次异常日志核定释放字节 |
| temp/m6-launch-layout-20261201 | M6 活跃或冻结引用 | 活跃目录或受保护证据 |
| temp/m2b-rpi4-execution | M2b RPi4 活跃或冻结引用 | 活跃目录或受保护证据 |
| temp/kernel-afdo-k0 | K4b 与历史内核保留集 | 活跃目录或受保护证据 |
| temp/gbs-deps-archive | 冻结和可复现性依赖 | 活跃目录或受保护证据 |
| temp/m2b-runtime-source-20261125/run-3 | 已封存的 M2b RPi5 证据及剩余原件 | 活跃目录或受保护证据 |

## 让行与证据

清理按低优先级执行，每批之间暂停。初始清理按原暂停规则执行。PM 更正后，仅当 I/O full avg60 高于 20%，或本项目构建路径与目标重叠时暂停。清理过程不持共享构建或 RPi4 板锁。暂停时间、进程和 PSI 读数逐次保存在日志。候选盘点文档中的路径列举用于互相校对，生产证据与可复现性引用继续作为保留依据。
 [暂停与继续](evidence/2026-12-02/pauses.jsonl) · [执行明细](evidence/2026-12-02/operations.jsonl) · [Git 引用核对](evidence/2026-12-02/references.json) · [结束 df](evidence/2026-12-02/df-after.txt)

## 其他旧 worktree 复查

| 路径 | 文件数或状态 | 保留原因 |
| --- | ---: | --- |
| temp/m2a-rpi5-gcc-fix-wt | 22,498 | 单次 worktree 移除超过 5,000 文件上限 |
| temp/m2a-rpi5-wt | 22,493 | 单次 worktree 移除超过 5,000 文件上限 |
| temp/m5-coldstart/main-wt | 22,556 | 单次 worktree 移除超过 5,000 文件上限 |
| temp/m2b-stage-a/main-wt | 98 | 有未提交或额外内容 |
| temp/m2b-stage-b-20261125/wt | 199 | 有未提交或额外内容 |
| temp/m2b-stage-c-20261127/recovery-wt | 206 | 有未提交或额外内容 |
| temp/m2b-stage-c-20261127/wt | 205 | 有未提交或额外内容 |
| temp/m2b-zero-dso-20261126/final-wt | 202 | 有未提交或额外内容 |
| temp/m2b-zero-dso-20261126/wt | 197 | 有未提交或额外内容 |

未执行额外删除。本节复查的路径不改变本轮释放字节。

## PM 补充后的 BUILD 分批清理

已登记候选为 M2a 与 M2b RPi5 已验收阶段的 BUILD。先查原路径是否仍由收据校验器绑定。不可重定向的校验路径保留。其余按 Git 引用清单提取、逐项核 SHA，写新旧路径索引，再按 2 GiB 和 5,000 文件上限拆批。旧 worktree 的改动清单为只读盘点。 [未提交改动摘要](evidence/2026-12-02/dirty-20261202-pm.json)

本次重查暂停记录为 2026-12-02T21:51:47-08:00，I/O full avg60 39.72%。尚无新增清理释放字节。本报告的开工与结束 df 对应此前已完成的批次。
