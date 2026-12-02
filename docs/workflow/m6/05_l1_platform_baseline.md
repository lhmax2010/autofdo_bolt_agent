# M6 L1 · PLAT 原值、页缓存与测量装置

本轮在 Raspberry Pi 4 Model B Rev 1.5 的正常 PLAT 启动下执行。架构为 armv7l，内核为 `6.12.80-arm-rpi4-v7l`，build-id 为 `395733b9c917cb98309b39cc3ec379c03ac36b3f`。所有板上步骤持 RPi4 独占锁，仅使用已登记的 Board SDB 端点。 [平台身份与原值](evidence/l1-platform-baseline/platform.json)

## PM 裁决与下一版设计登记

- L1 开始时锁定 PLAT 原值 `fault_around_bytes=4096`、`read_ahead_kb=128`。计时轮须在前后均读回这两个值，任一不符该轮作废。此项取代 v0.2.2 §4.3 中固定断言 65536 的要求，列入下一版设计。已封存的设计 v0.2.2 仍保留原文。
- F 机制运行只把 `/sys/block/mmcblk0/queue/read_ahead_kb` 临时设为 0，退出路径用 trap 恢复为 128，并读回两项值。运行中始终保持 `fault_around_bytes=4096`。F 与计时数据分别归档。
- 本板页大小为 4096 B。平台已关闭 fault-around，代码页缺页沿这条路径只映射被访问页。额外读入页来自文件预读。动态加载器另可显式读取 ELF 头部，这部分在 F 中由退出时的驻留位图补记并单列。正常预读会放大文件页驻留范围，且 4 KiB 粒度的单页映射会改变启动布局所消除的缺页数。布局收益须用 L2/L3 的配对计时检验。

## 4096 的来源

在板上用普通身份和临时 root 对 `/etc`（含 sysctl、启动脚本和 resourced 配置）、`/usr/etc`、`/usr/lib/systemd`、`/usr/lib/tmpfiles.d`、`/usr/lib/resourced` 与 `/usr/libexec` 的普通文本文件进行同一只读搜索，未找到设置项。搜索限于 2 MiB 以下普通文件，同一文件系统，未解析二进制。在普通身份下部分路径受 Smack 限制，root 复查的这些搜索目录未报权限错误。`resourced.service` 展开为 `ExecStart=/usr/bin/resourced`，无相关参数。现机未提供 `/proc/config.gz` 或 `/boot/config-6.12.80-arm-rpi4-v7l`。 [只读搜索记录](evidence/l1-platform-baseline/provenance.txt)

已归档 K 提交 `0fac5de6a63091d141ad1cd3ed9d9e92b8dde708` 的 `mm/memory.c:5194–5195` 为 `65536 >> PAGE_SHIFT`，`5296–5297` 对单页关闭该路径。`K1a`、`K-BASE-S2` 的 .config 均为 `CONFIG_PAGE_SHIFT=12`，故所检源码默认值为 65536 B。归档 K 构建产物与本次 PLAT build-id 未建立同一性。**4096 的实际来源仍未知**，现有证据无法区分 PLAT 代码默认值差异、用户态启动设置或其他初始化路径。TV 产品镜像是否采用该值也未知。 [K 源码与配置索引](evidence/l1-platform-baseline/provenance.txt) · [PLAT 配对证据缺口](../../kernel/autofdo/00_feasibility.md)

## 冷状态、F、正确性和采集构建

三态演示使用同一个私有 `libavcodec` inode。978 页全驻留，执行整文件 `POSIX_FADV_DONTNEED` 后为 0，正常设置下触碰页 128 后驻留 32 页。受控 F 探针依次触碰 128、512、768，每个设置下都从 0 页开始；F=0 预读只驻留这 3 页，正常预读驻留 96 页。两边按有生效映射的故障地址重建的首触序列均为 128、512、768，每页两类事件合并为一次。 [三态与受控 F](evidence/l1-platform-baseline/cache-probe.json)

实际 BBB 60 帧以 U-DEF 运行，两种设置下各有一次机制记录。下表按首次文件页合并 `page-faults` 与 `major-faults`，并将驻留且未见缺页事件的 ELF 首页补入。目标采样丢失记录、无法归属的目标样本及文件外偏移均为 0。

| DSO | F 首次页 / 退出驻留页 | 正常首次页 / 退出驻留页 | F 工作集与 .text 交集（B） |
| --- | ---: | ---: | ---: |
| libavcodec | 198 / 199 | 198 / 597 | 421,980 |
| libavformat | 111 / 111 | 111 / 181 | 271,532 |
| libavutil | 71 / 72 | 71 / 136 | 145,652 |

退出驻留量是观察时点的缓存状态。正常预读改变这些页是否需要从设备读入，未令 fault-around 重新启用。 [实际 FFmpeg F 证据](evidence/l1-platform-baseline/ffmpeg-f.json)

两个 BASE 副本、C_E 和 C_U 的非计时输出一致。诊断 shim 对 `wrapped_avframe` 接受的 I420 可见像素逐帧计算 SHA-256，对流复制交给 muxer 的编码包计算 SHA-256；已核对三个 DSO 加载路径与部署 SHA。四者分别输出 BBB 60 帧、ToS 1 帧和 Sintel 60 个包。正常计时只使用原始 FFmpeg 与原始目标 DSO。 [输出与部署](evidence/l1-platform-baseline/oracles.txt)

C_E 与 C_U 各有 10 次真板冷启动入口采集，均使用 BBB 60 帧、CPU3 和单解码线程。入口记录未截断或丢记录。两组列表按同一规则合并首次名次，覆盖按 U-DEF 符号和 F 的 .text 文件偏移核对。

| DSO | C_E 名称存在 | C_U 名称存在 | Jaccard | 共有名称 Kendall τ-b | 名单命中 F 文本字节 C_E / C_U |
| --- | ---: | ---: | ---: | ---: | ---: |
| libavcodec | 255 / 255 | 247 / 252 | 0.9351 | 1.0000 | 225,544 / 226,020 |
| libavformat | 176 / 176 | 179 / 190 | 0.9162 | 0.9988 | 104,424 / 104,336 |
| libavutil | 184 / 184 | 185 / 189 | 0.9529 | 0.9945 | 38,860 / 39,112 |

`libavformat` 的名称存在率低 5.79 个百分点，触发 §2.2 阈值。U-OF 与 A-OF-X 采用 C_E 入口列表，T 仍采用 C_U。 [入口证据](evidence/l1-platform-baseline/entry-summary.json)

## 压力校准

内存 cgroup v1 可用。专用 cgroup 内的进程在 1 秒复查中留在本组，试验前后保存 PSI、限额、memory.stat、failcnt、max 使用量、oom_control、swap 及 zram 记录。针对 ToS 单帧先预登记 256、128、96、64、48 和 32 MiB 六档。每档 6 对受限/无限制 BASE，交替先后，每个条件同 cgroup 内执行首次和间隔 1 秒再次运行。以首次触达且再次启动出现 major fault 的目标页数为指标。非目标库和 tmpfs 输入均保持驻留。各档 6 对差均为 0，区间均为 [0, 0]。峰值约 15 MiB。这个网格没有合格档位，按 §4.2 锁定无压力冷启动作为主终点，再次启动终点不报告。20 次无 OOM/LMK 验证仅用于候选限额，本轮无候选。证据范围限于这组六档与本次单帧工作集。 [压力预登记](evidence/l1-platform-baseline/pressure-plan.json) · [逐档结果](evidence/l1-platform-baseline/pressure-result.json)

额外只读观察覆盖运行中的实际 FFmpeg PID。7 次观察均留在专用 cgroup，未观察到 resourced 移出。校准结束时专用 cgroup 已销毁。 [进程 cgroup 记录](evidence/l1-platform-baseline/resourced-cgroup.txt)

## A/A 区间覆盖停点

**下列旧覆盖结果的方法无效，已更正。** 历史结果原样保留。以 [标签交换复算与封存记录](06_l1_parameter_seal.md) 为当前结论。

两份安装副本的 FFmpeg 与目标 DSO 逐文件 SHA 一致，目标 DSO 使用不同 inode。定向预分配后，A/B 的 libavcodec extent 数为 3/2，libavformat 为 1/1，libavutil 为 1/1。两次独立会话各按正、反安装位置分层，每层 8 个区块，AB/BA 各 4 个。包装器以单调时钟从 fork 前到 wait4 返回计时，同时记录进程主缺页数。每个计时收据均记录前后两项平台断言。64 轮均退出 0，墙钟 289.859–308.265 ms，窗口温度 52.582–56.478°C，频率始终 1,500 MHz，欠压读数为 0。32 个区块均无遥测标记或缺失，无需技术重试。 [预登记计划](evidence/l1-platform-baseline/aa-plan.json) · [64 轮计时收据](evidence/l1-platform-baseline/aa-round-receipts.json)

A/A 原数据的相对时间差为 −0.036%，对数残差标准差 0.013625。以会话 × 安装位置为固定层、区块内先后差为协变量，双侧调整置信度为 99.1667%。下表的覆盖检查对这 32 个实测区块在层内重抽 1,200 份 A/A 数据，分别重算区间，每份 BCa 区间内部重抽 20,000 次。

| 区间 | 原 A/A 的相对时间区间 | 覆盖检查排除 0 | 门禁上限 |
| --- | ---: | ---: | ---: |
| t | [−0.719%, +0.652%] | 42 / 1,200（3.50%） | 0.8333% |
| BCa | [−0.490%, +0.771%] | 57 / 1,200（4.75%） | 0.8333% |

**L1 停在 §6.1 覆盖检查。** t 超限后按设计切换 BCa 复查，BCa 仍超限。A/A 的区间覆盖仍未验收。模型算出四层完整周期的候选最小区块数 U/A 各 56、P/P1 各 24，供审阅。正式 N、Williams 表、研究门禁阈值与 L1 参数包均未封存。K=10 已用于本轮入口诊断。F 实机验证通过，支持将 F 代码页用作工作集并考虑 U-FT，作为待审阅参数。没有执行排序臂之间的计时；L2 尚未开始。 [区间与把握度](evidence/l1-platform-baseline/aa-result.json) · [复算代码](evidence/l1-platform-baseline/analyze-aa.py)

## 恢复、测试和证据范围

12 月 2 日 00:22:10 PST 释放 RPi4 板锁。读回同一 PLAT boot-id、UID 5001、governor schedutil、RPM 1233、`fault_around_bytes=4096`、`read_ahead_kb=128`，清理待办 0。专用部署和 tmpfs 目录均已核验清理。主机共享构建锁已释放。审阅期间 RPi4 可由 M2b 按板锁接手。 [板上最终状态](evidence/l1-platform-baseline/final-board-state.txt) · [清理收据](evidence/l1-platform-baseline/final-cleanup.json) · [板锁收据](evidence/l1-platform-baseline/board-lock.json)

本轮测试为主线 316 项通过、release 的 M6 专项 19 项通过。全程使用现有 FFmpeg/工具链产物；只交叉编译缓存探针和独立正确性诊断 shim，未启动 GBS 构建。未使用全局 drop_caches。机制和采集使用本轮专有的 `/tmp/m6-l1-*` tmpfs 路径，沿用了 M6 的 tmpfs 用途，前缀不同于 STATUS 原有的 `/tmp/afdo_probe/` 约定。路径、清理、保留原件与命令 SHA 见索引。初次部署的普通身份遇到 Smack 拒绝，随后临时 root 核对 SHA 并执行。独立诊断期间 C_U 的默认 profile 输出在只读当前目录被拒绝，原文保留；部署版本探测在本实验目录另留下 7 个默认 profile，已逐个校验拉回并删除，未用于任何训练或结果。收集目录一次 SDB 删除回执中断，核对剩余 36 文件均已 verified-pull 后继续清理。部署和采集问题均出现在 A/A 计时之前，遗留诊断产物在最终清理时核销。 [原始证据路径与 SHA](evidence/l1-platform-baseline/raw-index.json)
