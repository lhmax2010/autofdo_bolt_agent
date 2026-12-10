# K5b 补丁级别配对结果

状态 **RECOVERY_REQUIRED**。RecoveryRequired('300 second reboot deadline: reboot-plat')；RecoveryRequired("RPi4 identity unavailable during recovery: ''")

采用 53 号功能对等标准。K4c 旧臂加载模块，K′ 两臂使用内建驱动，测量时间亦不同。Wi-Fi PHY 与 PLAT 同样不可用时准入；蓝牙要求 hci0 枚举，允许早期未加载 BCM4345C0.hcd。

首启 B 验收通过，boot-id 724c228d-a4ff-4eea-8711-65c8de5de3fa。

首启 C 验收通过，boot-id 7df419b0-579d-4231-91a4-b2fe06cc53f3。

有效区块 4/10。

## 前次首启诊断与交还

# K5b 补丁级别配对结果

状态 **STOP**。Stop('builtin-interfaces: rc=0, missing marker=K5_BUILTINS_OK')

PLAT 验收通过于 2026-12-09T06:37:40.418-08:00。板锁由共同持锁的上层控制器在完成交接后释放。

板锁已于 2026-12-09T06:41:04.557-08:00 释放，可以交接给 M6 E4。

## 12 月 9 日　K′-BASE 首启停止的离线诊断

**按 b 处理，K5b 停在 0/10。** K′ 的 Broadcom 驱动已编入且探测到了芯片。现有证据指向板载 Wi-Fi PHY 未能注册；蓝牙控制器已枚举为 hci0，但 PLAT 能加载的控制器补丁在 K′ 早期启动时未找到。归档无法支持“十项功能都已在场，只丢了成功标记”的判断。以下记录区分原始输出、日志推断和离线对照。

### 最后一条成功检查

对象为 B 臂首次尝试，boot-id 为 `d160c6f0-91de-4b43-9683-a9ddb5ed9b54`。异常归档 SHA-256 为 `3c23e522efb2c22c4efa599e9be643e7f4167e972eacd33222787fa46ddbd3e2`，其中 33 个文件逐一核对通过。板端 tee 文件恰有 24 字节，含末尾 LF。其全文如下。

```text
bow              v1.2.0
```

主机 SDB stdout 为 537 字节，包含两条 find 参数顺序警告和同一行 bow，使用 CRLF。主机 stderr 为 0 字节。板端 tee 保存的是探针 stdout；两端都没有成功标记。主机在约 0.235 秒内结束调用，收据中的进程返回码为 0。 [原始主机输出](evidence/54-k5b-builtin-diagnosis/host.stdout) · [原始板端输出](evidence/54-k5b-builtin-diagnosis/board.stdout) · [实际调用、时钟和返回码](evidence/54-k5b-builtin-diagnosis/host-command.json)

| 原脚本执行顺序 | 档案支持的判断 |
|---|---|
| 1. 启用 `set -eu`，检查空 `/proc/modules` | 已越过；独立快照中的 modules 也为空。 |
| 2. 检查 `/dev/log_main` 字符设备、`/proc/tsm` | 两项已越过。设备清单也记录了 log_main，dmesg 记录 logger 创建设备。 |
| 3. 检查固定 extcon 目录，失败则 find 枚举类设备 | 已进入备用路径并越过。两条 find 警告早于 bow。备用判断只要求任一 extcon 实例。 |
| 4. `dmsetup targets` 查询 bow | 最后一个直接输出成功的检查，返回目标版本 v1.2.0。 |
| 5. 检查 `/sys/class/ieee80211` 至少一个条目 | 最可能的首个失败断言。两种 Wi-Fi 固件名都返回 ENOENT，之后出现 SDIO HT 时钟超时。没有采到该目录清单。 |
| 6. 检查 `/sys/class/bluetooth` 至少一个条目 | 没有独立执行记录；dmesg 确实枚举出 hci0。 |
| 7. 在 `/proc/kallsyms` 中依次 grep 五个初始化符号 | 没有每个 grep 的记录和当时的 kallsyms 快照。五个名字均在 B 的归档 System.map 中。 |
| 8. 输出 `K5_BUILTINS_OK` | 主机和板端均未见。 |

`control.run` 记录的是主机 `sdb -s … shell` 进程的 returncode。原命令确实使用 `bash -o pipefail` 和子 shell 中的 `set -eu`。它没有回传板端 Bash 的数值退出状态、失败行或独立的 stderr 流。主机的 0 只能证明本次 SDB 命令以 0 结束；快照不足以定位 SDB 内部丢失状态的具体环节。离线用归档的 bow 行和原脚本后半段分别模拟空 Wi-Fi 类、空蓝牙类、缺失首个符号，三次 Bash 都以 1 退出，tee 均只留下完全相同的 bow 行。因此不能仅凭输出唯一定位三处静默断言中的哪一处。板端副本和主机输出一致，也没有超时证据。 [离线对照脚本](evidence/54-k5b-builtin-diagnosis/check.py) · [逐步命令与结果](evidence/54-k5b-builtin-diagnosis/check.json)

### 十个原模块的对应关系

| PLAT 模块 | K′ 配置与候选快照证据 |
|---|---|
| brcmfmac、brcmutil | `CONFIG_BRCMFMAC=y`、`CONFIG_BRCMFMAC_SDIO=y`、`CONFIG_BRCMUTIL=y`、`CONFIG_CFG80211=y`。签名和固件请求证明 SDIO 驱动进入了探测。K′ 约 1.55 秒两次请求 BIN 均返回 −2，2.55 秒出现 HT 超时。归档源码中，固件回调遇错跳往释放驱动路径（brcmfmac/sdio.c:4418、4625）；成功路径才会进入 attach 和 wiphy_register（sdio.c:4593、cfg80211.c:8601）。PLAT 回切后约 12.18 秒也有相同的 BIN 缺失与 HT 超时，不能认定 Wi-Fi 故障始于 K′。两次 SDB 连通均可通过有线 eth0。 |
| hci_uart、btbcm | `CONFIG_BT_HCIUART=y`、`CONFIG_BT_HCIUART_BCM=y`、`CONFIG_BT_BCM=y`。K′ 注册 Broadcom HCI UART 并探测到 BCM4345C0 hci0，报告 build 0000、补丁未找到。PLAT 从同一 build 0000 加载 `brcm/BCM4345C0.hcd` 后明确报告 build 0280。这是实际的初始化差异。原蓝牙类目录检查本身不区分固件版本。 |
| dm_bow、extcon_usb_fixed、proc_tsm | `CONFIG_TIZEN_K5_BUILTINS=y`。对应 bow 目标、extcon 类条目和 /proc/tsm。extcon 实例归属在本次快照中未单独记录。 |
| logger、kdbus | 同一内建配置。dmesg 有 logger 创建设备、kdbus initialized；快照有 log_main 和 D-Bus method return。 |
| inform_reboot | 同一内建配置。归档 System.map 含 inform_reboot_init 和初始化表条目。本次探针没有留下单独的运行时功能结果。 |

[候选与交还 PLAT 的日志对照、配置及源文件 SHA](evidence/54-k5b-builtin-diagnosis/comparison.json) · [52 号内建清单](evidence/52-k5a/builtins.json)

### 提交 PM 的最小修复方案

两臂共同保留十个内建驱动及现有配置，优先验证能否仅通过 `CONFIG_EXTRA_FIRMWARE` 和 `CONFIG_EXTRA_FIRMWARE_DIR` 在早期提供固件。现值为 `CONFIG_FW_LOADER=y`、`CONFIG_EXTRA_FIRMWARE=""`。蓝牙候选是 PLAT 已成功使用的 `brcm/BCM4345C0.hcd`。Wi-Fi 先确认冻结来源中 BCM43455 对应的 BIN 和板型 NVRAM，按实际驱动和板型确认 CLM 是否需要，逐文件锁定身份。PLAT 自身也未成功取得 Wi-Fi BIN，归档无法证明固件齐全或嵌入后 HT 超时一定消失。两臂需用同一份可封存的固件输入；缺少输入时，这个仅改配置的方案尚不可实施。

两臂现有 zImage 分别为 15,203,424 B、15,215,056 B，距 15,880,192 B 上限余 676,768 B、665,136 B。加入固件后的压缩大小须实测。若 PM 采用修复方案，验收应分别保存每项状态与目录原文、Wi-Fi PHY 名称、hci0 补丁版本和板端退出码，只在全部成功后输出末行标记。另一项待 PM 决定的问题是是否要求 PLAT 自身未展示的 Wi-Fi PHY 功能。当前登记和门禁保持有效。

**状态**　B 首启验收停止，C 未启动，正式区块 0/10。已封存的交还记录为 PLAT、tryboot=0、UID 5001，板锁于 06:41:04 PST 释放。本次诊断全程离线。K5b 当前无 pipe 或次要终点估计，也无收益保留比例；若后续获准完成，保留比例的分母使用 51 号 K4c 实测全量收益 −7.107%（约 −7.11%），并注明配置与时间差异。

## 12 月 9 日晚　普通重启后的扩展恢复核对

**RECOVERY_REQUIRED，4/10。** 传统 PLAT 检查通过，新增的早期历史对照有差异。保留原持锁 PID 1763360，第 5 区块待 PM 裁定。两次 C 臂尝试的作废收据和前四个有效区块均已保留。

### 已核实的板子状态

定向连接序列号 100000004694d889。普通重启前 boot-id 为 73efa0dd-3f2a-48d9-8de7-39c5eac70fc6，重启后为 08335f87-1060-44ca-9842-84963556d7a3。PLAT build-id 为 395733b9c917cb98309b39cc3ec379c03ac36b3f，U-Boot、tryboot=0、root off、UID 5001、schedutil、perf_event_paranoid=2、cmdline SHA 1a132093c6e7220e981bd54c1a6a7bf780a19927c9787d3c9dcb7149eff106b4。413 个原文件及最近一次已验收换槽后的完整 418 项 FAT 清单一致，FAT 清单 SHA 14b9e4de5b654aee6ed9e7bf2de1b1ab2e3810e92f323ccc38682e965da7e018。p6 只读，两套登记清单分别为 PLAT 73 项、K-BASE 72 项，逐项相同。板上保留中断时 C 臂候选槽。恢复期间复用现有 server，普通重启后 64.1 秒获得首条命令结果。

### 运行参数

| 项 | 项目早期 .26 实测 | 本次普通重启后 | 同序列号 K 系列参照 |
|---|---:|---:|---|
| MemTotal（KiB） | 1,507,996 | 3,976,476 | K1a 为 3,976,476 |
| min_free_kbytes（KiB） | 3,388 | 3336 | K1a 内存总量相同，未取得同次 sysctl |
| zram0 disksize（B） | 617,676,800 | 1,628,766,208 | K1a 有 swap 容量记录 |
| /dev/zram0 swap（KiB） | 603,196 | 1,590,588 | K1a 也是 1,590,588，优先级 0 |
| swappiness / page-cluster | 60 / 3 | 60 / 3 | |
| watermark_scale_factor / vfs_cache_pressure | 10 / 100 | 10 / 100 | |
| zram 算法 / LRU gen | lzo-rle / 0x0001 | lzo-rle / 0x0001 | |
| CPU 策略与频率上下限 | 原始 schedutil；600000–1500000 kHz | schedutil；600000–1500000 kHz | 与入场 governor 一致 |

最早内存诊断记录了 total_mem=1600，取自相同地址和 20261104.160709 镜像。其内存容量条件与 K1a 和本次不同，不能据此把差异归因于外部压力测试。本次 swap 已启用，采样时用量 0。overcommit_memory/ratio/kbytes 为 0/50/0，未查得对应的早期板端值，按本次采集时间登记观测基线。drop_caches 为写触发接口，仅记录权限与本次启动的 drop_pagecache=0、drop_slab=0。未写入触发器。UID 5001 无权读取的项列在证据中；zram mm_stat 第四字段可读，为 0。压力、频率瞬时值与换页计数保留原值，不当作静态配置。

### glibc 文件与包

当前系统镜像标识 tizen-unified-toolchain_20261104.160709，RPM 为 glibc-2.40-2.5.armv7l，getconf 为 glibc 2.40。K1a 封存同一 NEVRA 的 RPM，包 SHA 为 2018989849d297782a38aac4f680adf58560f8f5ad47750d8f42711beaaffcc3；本次采到归属该包的 17 个库中，17 个逐文件 SHA-256 与封存 RPM 载荷摘要相同。较早的 06 号探测对应 20261028.105834 镜像；早期 RPi4 包清单记录 glibc 2.40-1.6.armv7l。两个有早期板端文件 SHA 的项目对照如下。

| 文件 | 早期板端 SHA-256 | 本次板端 SHA-256 |
|---|---|---|
| /usr/lib/libc.so.6 | `5265d103c649dee96819be42f444c31fe1045d49c0abf7c095459e13366a0d82` | `e4715e52f512a20c97d52f22a664e80787e1d5744f1248124a45559e2beb1937` |
| /usr/lib/ld-linux.so.3 | `d5498e47b0a67a510cb1897aa885e3ccd4b4c3aa2bb0356edc51f8d5f1a11f42` | `44dd91c1e3d888075461de672f03747c622c44777b8f505ad81a3bca4333d489` |

libm、libpthread、libdl、librt 等的路径、归属与完整 SHA 在证据中。没有同镜像历史板端逐文件 SHA 的项目，以 2026-12-09T21:18:52.980516-08:00 为本次板端观测基线，封存 RPM 作为独立参照。原始库搜索还命中其他包的相似名称，已按 RPM 所有者区分。当前包内容一致与早期跨镜像差异同时记录；没有证据表明这些库被本次外部任务替换。

**待 PM 裁定**：后续是否采用同序列号 K1a 内存基线及当前镜像同 NEVRA 的冻结包核验 glibc，并将更早的限内存配置和旧镜像单列为历史对照。未获裁定前保持板锁及停止状态。[原始读数、逐库比对、时间与来源 SHA](evidence/54-k5b-pm-recovery/comparison.json) · [外部访问与恢复登记](53_k5b_registration.md)

## 2026-12-09 PM 裁定与续跑

内存与 swap 参数（包括 MemTotal、swap 容量及 vm.min_free_kbytes）的对照限定为序列号 100000004694d889 的 K1a 及后续内核阶段 PLAT 收据。系统 glibc 的判定参照当前镜像对应的 glibc-2.40-2.5.armv7l 冻结 RPM。total_mem=1600 的早期配置及 glibc 2.40-1.6 的早期镜像保留为历史对照。

按修订后的基准，PM 已接受 21:18:57 PST 完成的 PLAT 复核并解除 RECOVERY_REQUIRED。MemTotal 为 3,976,476 KiB，swap 容量为 1,590,588 KiB，与 K1a 相符。当前 17/17 个 glibc 库的 SHA-256 与冻结包相符。四个已接受区块继续有效，第 5 区块前两次作废的原始收据保留。

## PM 裁定后的正式比较

终态 complete，有效区块 10/10。


PLAT 通过全部标准交还核对，root off，UID 5001。板锁释放时间 2026-12-09T23:56:38.171-08:00。

|终点|耗时变化|bootstrap 95% CI|t 95% CI|判定|
|---|---:|---|---|---|
|pipe|-3.850%|-4.210% 至 -3.527%|-4.266% 至 -3.432%|faster|
|tmpfs|-1.305%|-1.812% 至 -0.833%|-1.903% 至 -0.704%|inconclusive|
|syscall|-1.440%|-1.751% 至 -1.147%|-1.811% 至 -1.069%|faster|
|mmfault|-1.257%|-2.050% 至 -0.441%|-2.223% 至 -0.281%|inconclusive|
|tos|-0.334%|-0.606% 至 -0.042%|-0.679% 至 +0.012%|equivalent|

相对 K4c 全量收益 −7.107%，pipe 点估计的保留比例为 54.18%。两个时期的模块配置（旧内核模块，K′ 内建）及测量时间不同，仅作参考。

## 外部构建分层敏感性分析

任一臂计时命令窗口观测到构建即归入有构建层。历史区块以原有 GBS、depanneur、rpmbuild 定期采样为依据，新区块还覆盖编译器、make、ninja 与链接器。无构建表示监测期间未观测到。标准配对 log 比、20,000 次 bootstrap、t 区间及遥测门禁在各层单独计算；样本不足不作方向推断。

| pipe 比较 | 分层 | 区块编号 | 估计 | bootstrap 95% CI | t 95% CI | 判定 |
|---|---|---|---:|---|---|---|
| C/B | 有 | 1,2,4,5,6,7,8,9,10 | -3.802% | -4.196% 至 -3.469% | -4.260% 至 -3.342% | faster |
| C/B | 无 | 3 | -4.281%（单区块） | — | — | inconclusive |
| C/B 两层判定 | 至少一层不足两个区块，无法判断一致性 | | | | | |

[收据目录](evidence/54-k5b-baseline-resume)
