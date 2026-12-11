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
