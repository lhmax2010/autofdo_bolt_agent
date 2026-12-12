# K6 正式登记：分批 GCOV 扩大 K′ 的 AutoFDO 覆盖

检验扩大插桩覆盖能否在相同 6.12.87 K′ 内建配置上带来超过 1% 的额外收益。WIDE 与 NEW 直接配对，BASE 为不带 profile 的描述性参照。沿用 [56 号 K5c 登记及其全部补充](56_k5c_registration.md)、[53 号板上门禁及补充](53_k5b_registration.md)，本页明确 K6 的变更。

## 插桩范围

以 [30 号](30_k2b_selective_gcov.md) 的 K1e 合并 profile、15 份符号化结果和链接 map 重放直接编译单元的 C 行归属。含内联上下文，函数和调用点总计不重复计入。分母 692,526，其中 2 个权重的 C 目录不唯一，再计入 12 个来源不明权重作保守分母。第一组 kernel/sched、kernel/locking、fs、mm、lib、kernel 合计 633,262（91.44%）。第二组选权重最高的五个目录，以 6.12.87 BASE 的 vmlinux.a 实际成员和 ELF 符号冻结对象清单。对象数是对训练构建的预期，部署前逐个核对。

| 目录 | K1e C 行权重 | 可插桩对象数 | 第二组 |
|---|---:|---:|---|
| `arch/arm/lib` | 21,321 | 3 | 是 |
| `kernel/time` | 19,054 | 24 | 是 |
| `arch/arm/kernel` | 6,641 | 35 | 是 |
| `arch/arm/mm` | 3,539 | 17 | 是 |
| `kernel/rcu` | 2,399 | 5 | 是 |
| `drivers/char` | 1,321 | 4 | 否 |
| `block` | 788 | 42 | 否 |
| `security` | 628 | 6 | 否 |
| `kernel/cgroup` | 599 | 8 | 否 |
| `security/smack` | 482 | 3 | 否 |
| `drivers/gpu/drm` | 419 | 71 | 否 |
| `kernel/events` | 327 | 5 | 否 |
| `net/core` | 190 | 49 | 否 |
| `fs/ext4` | 186 | 35 | 否 |
| `fs/proc` | 141 | 27 | 否 |
| `ipc` | 13 | 9 | 否 |
| `drivers/base` | 2 | 27 | 否 |

第二组名义权重 52,954。入口汇编、独立解压器、vDSO 和纯数据或非直接 C 对象不插桩。同一 C 对象内的 `noinstr` 例程保留内建 `no_profile_instrument_function`，构建后用 GCNO 验证这些例程不产生计数；普通 C 函数据实纳入。扣除 vDSO 和 `noinstr` 的实测权重，第二组可覆盖 52,937，两组合计 686,199 / 692,526（99.086%），保守口径 99.085%。这衡量原 profile 的加权覆盖，不代表接近全部内核对象。第二组预期 84 个节点，训练 XZ 镜像上限 15,880,192 B，实测超限或对象清单不符不部署。[目录、排除项及逐对象证据](evidence/58-k6/selection.json) · [预期 GCDA](evidence/58-k6/expected-gcda.txt)

## 训练和合并

同版 Clang/LLVM 22.1.8，K5a 冻结源码和 K′ 内建配置，只插桩第二组构建 K′-kgcov2。板上 tryboot，内建接口按 K5b 对等标准，含已登记的 Wi-Fi PHY 和蓝牙固件两项差异。三个独立启动，各按 K5c 的 CPU3 负载、顺序与导出规则执行 pipe 60 s、32 MiB × 118 的 mmfault 60 s、48 MiB tmpfs 60 s、syscall basic 30 s、ToS 720p 单线程解码 120 s，每段先清零，15 份归档及所有成员做 SHA-256。训练安静门禁先尝试 6 个连续窗口严格低于 2.91%，30 分钟到时以最近 600 s 中位数 ≤2.91% 放行，保留原窗口与判定。正式首启及计时不使用该回退。

先回放 K5c 第一组 15 份原始归档并复现封存 NEW SHA，再校验第二组 15 份归档后分别以配对 GCNO/GCDA、同一锁定转换器、K′-BASE 的 ELF/DWARF 声明与唯一链接名转换。每段等权，同行块最大值，无内联或 FS discriminator。记录原始声明键和通过匹配的链接名交集。若两个组命中同一个可接受的链接名，记录两侧来源，保留第一组并在第二组全部导出中排除该名，避免重复加权。以 `llvm-profdata merge --sample --extbinary` 合并 30 份，经文本读回核对第一组函数未改变。按 99% / 99.999% 计算 WIDE 自身热冷阈值，分类使用入口 head+1。报告根函数数、行权重、Top 50、重合和 SHA。

WIDE 一轮构建，消费源码、内建配置和 GZIP 与 NEW 相同。审计过期/不匹配警告、AppliedSamples 正值函数数（NEW 为 2,050）、pipe 前 50 函数在两臂的放置、镜像大小及构建身份，验收后在首次 WIDE 启动之前封存。主机重型步骤独占 host-gbs.lock，nice 19、ionice idle、MemoryMax 6 GiB，不与本会话计时重叠。

## 三臂比较和停止规则

A 为封存 K′-BASE（`6a0d6aea0381ec03678ae0d1ec00c22462e11292`），B 为封存 K′-AFDO-NEW（`4fb3180da5d48902bf287d183af2b4ee30835a6c`），C 为新 K′-AFDO-WIDE。每区块三臂各独立 tryboot，种子 20261211，五对正反顺序打散，顺序锁定为 CAB、ACB、BCA、ACB、CBA、BCA、BAC、CBA、ABC、ABC，任意两臂各先行五次。先完成三臂首启验收。原安静、温度、频率和功能门禁不变，每项 1 次预热、3 轮计时取几何平均。forkexec 沿用 CPU3、12,774 次 fork/exec/wait、静态 empty 和程序内 elapsed_ns，仅正式比较，不新增训练负载。

主要对比 WIDE / NEW，pipe 为唯一主终点，mmfault、syscall、tmpfs、forkexec、ToS 为次要终点。WIDE / BASE 为描述性。按区块配对取 log 耗时比，20,000 次 bootstrap、95% 区间、配对 t 区间、expm1，按 1% 实用界和原遥测失衡规则判定。外部构建只观测不作废，按计时窗中任一臂是否观测到外部构建分层复算 pipe，样本不足时注明。外部 SDB 客户端访问该板或计时连接/身份偏离按原规则使整块作废。意外失联等 5 分钟，只对登记端点定向重连一次并核验序列号和 boot-id。计划中的重启沿用 300 秒入场预算。只复用现有 SDB server；独占板锁贯穿部署、训练及正式比较，提权限于 56 号范围，用毕 root off；p6 只读。完成后清理经校验的板端收据，恢复和核对 PLAT 完整 FAT、p6、cmdline、governor、tryboot=0、root off、UID 5001 后释放板锁。[锁定顺序、臂与工具身份](evidence/58-k6/plan.json)

## 平台变更

RPi4 的旧地址为 192.168.108.26，K6 只使用 192.168.108.13:26101，序列号 100000004694d889。旧址可能有其他设备，不用于 K6。

启动时 `ethernet-mac-setup.service` 在 ConnMan 之前把 eth0 的 MAC 设成 `2c:cf:67:a0:72:b5`，对应的持久 Wired profile 用 manual 分配 .26。启动后约 15.35 s MAC unit 执行完毕，约 15.78 s ConnMan 入场，约 18.41 s 载波接通。持久 settings 记录 .26，ConnMan dlog 确认 PM 干预时由旧服务删除该地址，再在 MAC 换成 `fe:92:16:81:08:13` 后给新服务配置 .13。当前 journal 已轮转，最早的分配日志缺失，不将这些时间当作精确的 IPv4 添加时间。启动参数未指定 ip=，未发现其他 DHCP 客户端或 networkd，/var/lib/connman 由持久 ext4 提供。此前通配 provisioning 文件内容在重启后未丢，旧 Wired settings 甚至带该文件的配置引用，但实际的原 MAC profile 仍使用 .26。

系统服务 drop-in `/etc/systemd/system/ethernet-mac-setup.service.d/10-rpi4-eth0-mac.conf` 的 SHA-256 为 `db4c60ed48c70491d98bab9e493ac62bc0945ce72fec582c44711585c88786da`，在 ConnMan 启动前固定已经验证可用的板端 MAC。原 unit 保留，撤下历史试验的 `rpi4-static.config`，通过板上 ConnMan 原生服务配置保存 .13/24、网关 192.168.108.1 和 DNS 221.131.143.69。ConnMan 重新加载后，旧 MAC 的 settings 不再存在，原文件已回拉封存。未使用后备服务。

```ini
[Service]
ExecStart=
ExecStart=/usr/sbin/ip link set eth0 down
ExecStart=/usr/sbin/ip link set eth0 address fe:92:16:81:08:13
ExecStart=/usr/sbin/ip link set eth0 up
```

重启前 eth0 MAC `fe:92:16:81:08:13`，IPv4 `192.168.108.13/24`。普通重启 1 后为 `fe:92:16:81:08:13`、`192.168.108.13/24`，boot-id `969080fb-7307-4a85-afa8-96b6b81436fe`；普通重启 2 后为 `fe:92:16:81:08:13`、`192.168.108.13/24`，boot-id `fdc8339d-db6c-4cfe-a308-838c77303e06`。两次都只出现一个 IPv4 地址并核对序列号。交还 PLAT build-id `395733b9c917cb98309b39cc3ec379c03ac36b3f`，UID 5001/root off、schedutil、tryboot=0、cmdline、FAT 418 项和只读 p6 73/72 项通过。系统分区仍为只读，未改持久挂载配置、启动分区或 p6。本项变更只涉及网络，不在 PLAT 复核与测量范围内。[验证与最终文件 SHA](evidence/58-k6/platform-network.json) · [变更前后 SHA](evidence/58-k6/network-change.json) · [启动与 ConnMan 证据](evidence/58-k6/startup-diagnosis.json)

## 显示基准修订（K6 重跑）

首次训练启动因显示门禁停止。回切 PLAT 后在原独占板锁下恢复候选槽及 tryboot 指向。PLAT 的 FAT 418 项、p6 73/72 项、cmdline、schedutil、tryboot=0、root off、UID 5001 和 build-id 395733b9c917cb98309b39cc3ec379c03ac36b3f 全部通过。原锁持有者贯穿恢复及重跑。

首启 normalized FDT 的逐项差异如下。

| 节点 | 属性或名称 | 原值 | 首启实测 |
|---|---|---|---|
| `/aliases` | `display0` | `/chosen/framebuffer@3e876000` | `/chosen/framebuffer@3e29a000` |
| `/chosen` | `framebuffer node name` | `framebuffer@3e876000` | `framebuffer@3e29a000` |
| `/chosen/framebuffer` | `stride` | `0x1400` | `0x1e00` |
| `/chosen/framebuffer` | `height` | `0x2d0` | `0x500` |
| `/chosen/framebuffer` | `width` | `0x500` | `0x780` |
| `/chosen/framebuffer` | `reg` | `0x3e876000 0x384000` | `0x3e29a000 0x960000` |

现场显示接线变化。当前 PLAT 的 framebuffer virtual_size 为 4096×2160，连接器实测如下。

| 连接器 | 状态 | 上报的模式（不重复列出） |
|---|---|---|
| HDMI-A-1 | disconnected | — |
| HDMI-A-2 | connected | 4096x2160, 3840x2160, 2560x1440, 1920x1080, 1920x1080i, 1680x1050, 1600x900, 1280x1024, 1440x900, 1280x800, 1152x864, 1280x720, 1024x768, 832x624, 800x600, 720x576, 720x576i, 720x480, 720x480i, 640x480, 720x400 |

当前 PLAT normalized FDT 的 SHA-256 为 `cb964489d0eb17507dd718ca80042178b02812f46c6e36429c22a9a78cad91c1`。同一接线下，首启 tryboot 树的 display0 和 simple-framebuffer 节点与新采集的 PLAT 树一致，登记 tryboot normalized FDT 的 SHA-256 为 `442af305059899d52c983c44d3dae862123c1be95c04c68523d8e696a547b157`。分别按启动路径复核完整 normalized FDT，沿用原随机种子和复位状态归一化规则。固件 simple-framebuffer 为 1920×1280，运行态 framebuffer virtual_size 单独核对。

三个臂在同一显示状态下配对，比较按原顺序和终点分析。每次训练、三臂首启、每个正式区块均复核 HDMI 连接器状态、完整 modes 列表和 framebuffer virtual_size。板上训练和计时窗口前后核查状态并保存 DRM 热插拔事件。检测到显示变化时作废当前区块、停止并报 PM。BASE 和 NEW 复用封存镜像，K′-kgcov2 也复用已通过 84 对象及尺寸门禁的原镜像。网络仍以平台变更段落为准。

[显示实测](evidence/58-k6-display/display.json) · [PLAT normalized FDT](evidence/58-k6-display/plat-normalized.dts) · [tryboot normalized FDT](evidence/58-k6-display/tryboot-normalized.dts) · [首次差异全文](evidence/58-k6-display/original-normalized-fdt.diff) · [PLAT 恢复收据](evidence/58-k6-display/recovered-plat.json) · [锁定 SHA](evidence/58-k6-display/display-registration.json)

## 身份核验与显示止损补充

原独占板锁仍由 PID 4147455 持有。重新只读核验 Raspberry Pi 4 Model B Rev 1.5、MAC fe:92:16:81:08:13、序列号 100000004694d889、PLAT build-id 395733b9c917cb98309b39cc3ec379c03ac36b3f 和恢复收据的 boot-id 31b6fd73-258d-48dd-ad75-ac68c169cefb。当前 /proc/device-tree 是指向 /sys/firmware/devicetree/base 的链接，两条路径及 /proc/cpuinfo 均返回同一序列号。之前的单条缺文件报错无法定位该次会话中的目标或命名空间。已确认控制器将非序列号文本误判为 SerialMismatch。

每次定向 SDB 连接先从 /proc/device-tree/serial-number、/sys/firmware/devicetree/base/serial-number、/proc/cpuinfo 的 Serial 行依次取第一个有效值，并核对登记 MAC 及当前启动对应的 build-id。全部来源无有效值时记读取失败，按原重连规则处理。读到不同序列号或确定的 MAC、build-id 不匹配时立即断开并停止。在预期重启期间仅承认上一个已核验及本次选择的 build-id，接受启动时再核对新 boot-id 和本次选择的 build-id。

重跑开始前及每个区块开始前记录 HDMI 连接器状态、modes 和 framebuffer virtual_size。每次因显示变化作废时保存对应区块与尝试编号。首个作废只可在 PLAT 回切及登记显示基准核对通过后按原顺序重试，累计两次即停止并报 PM。显示基准、镜像、训练和统计继续沿用上述登记。

[只读身份原始收据](evidence/58-k6-identity/read-only-identity.txt) · [控制器 SHA 与门禁](evidence/58-k6-identity/identity-registration.json)

## 显示验收范围修订

现场仍为 4096×2160 的 framebuffer virtual_size。HDMI 对端在输入切换或待机期间可上报不同的 modes。此前因此在训练开机前停止，未产生训练导出或有效区块。

显示验收只核对两项。运行态 /sys/class/graphics/fb0/virtual_size 必须为 4096×2160。normalized FDT 中 simple-framebuffer 的 width、height、stride、reg 必须与登记值一致，即 <0x780>、<0x500>、<0x1e00>、<0x3e29a000 0x960000>。现有 PLAT 和 tryboot 两份归一化树及非显示 FDT 检查继续生效。

每次开机和每个区块前后保存 HDMI connector status、modes 及 framebuffer virtual_size，FDT 的显示别名和节点名称均随读数保存。连接器状态、modes、display0 及 framebuffer 节点名的变化只记证据。训练及计时窗口前后核对 framebuffer virtual_size。

尺寸或四项 FDT 属性不符，作废当次训练启动或当次区块尝试。首次发生时，回切并核验 PLAT 后按原顺序重做，作废记录从训练贯穿正式阶段累计。达到两次，停止并报 PM。身份、板锁、p6 只读、镜像及其他登记规则沿用。

[上次停止的显示读数](evidence/58-k6-framebuffer/previous-display-readout.txt) · [修订门禁和 SHA](evidence/58-k6-framebuffer/framebuffer-registration.json)

## 显示记录、分层分析与作废重做规则

本节替代此前的显示验收及显示止损。显示状态取决于 HDMI 对端，训练和正式区块均记录每次开机的 framebuffer virtual_size、连接器 status 和 modes，以及 FDT 的显示别名和 framebuffer 节点属性。区块开始和结束另记录当时显示状态。候选镜像验收继续比较非显示 FDT。显示字段、连接状态、模式或尺寸的差异不影响入场或区块有效性。

同一区块三臂候选开机的已知 framebuffer 尺寸不一致，即标记显示不一致。主结果纳入所有有效配对区块。敏感性分析剔除已知显示不一致区块，另标明缺读数的区块。按尺寸分层仅纳入三臂尺寸均已知且一致的区块。各层和剔除后的 pipe 估计使用登记的配对法，样本不足时列出区块数。外部构建的原分层继续保留。

达到以下情形停下并报 PM：设备身份核验失败，登记分区或 PLAT 项目有非预期改动或无法恢复，登记重连耗尽，安全边界可能被突破，封存镜像 SHA 或构建身份不符。其余可恢复偏差逐次记录原始错误、处置理由及读数。按锁定流程作废并重做，同一环节连续五次作废则暂停该环节并继续独立的环节。WIDE 依赖全部 15 份合格训练导出。锁定区块序号及配对分析保留，缺项与暂停原因写入 59 号。板锁保持连续，提权范围、镜像身份及 p6 只读规则继续生效。

[修订规则、控制器 SHA 与锁收据](evidence/58-k6-observations/observations-registration.json)
