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
