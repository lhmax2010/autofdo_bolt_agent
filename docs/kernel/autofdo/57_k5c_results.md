# K5c 在更新内核上重训的结果

**2026-12-10 01:13:15 PST，训练部署前的 PLAT 清单复核停止，状态 RECOVERY_REQUIRED。** 本次只有主机构建结果及提权前的板端读数。训练导出 0/15，正式配对 0/10；目前无法判断 profile 过期与配置差异各自贡献多少。

## 主机训练镜像

6.12.87 K′-kgcov XZ 镜像为 11,567,496 B，低于 15,880,192 B 上限，build-id 为 `1b93de3c0d8e03bfff8df0f6d0186e3183dacfda`。SHA-256 为 `11bb10305bd02dab95cd732c5e5ebbaa3d0348aed450ed409c321421c979ef2f`。与 K2b 的逐对象覆盖清单对照，327/327 相符，增加 0、缺少 0。保留原始镜像、vmlinux、GCNO 与构建日志。[构建身份](evidence/57-k5c/host/products.json) · [输入与命令](evidence/57-k5c/host/recipe.json) · [配置差异](evidence/57-k5c/host/training-olddefconfig.diff)

## 停止点与板锁

控制器取得独占板锁后定向连接，核实序列号 100000004694d889、PLAT build-id 395733b9c917cb98309b39cc3ec379c03ac36b3f、boot-id 51ed7226-1016-47a4-aa43-ce45c7dc70a2、U-Boot、tryboot=0、UID 5001、原始 cmdline、schedutil 和 perf_event_paranoid=2。boot-id 与 K5b 交还相同。随后在申请清单只读挂载所需的 root 之前，主机抛出：

```text
RuntimeError: RPi4 availability or registration changed during read-only preflight
```

K5c 将已持锁收据写为 training-control/lease.json，复用的 K4c 代码查找 board-lock.json，因而走入取锁前的检查分支。实际持锁者是 kernel-k5c-training.service 的 PID 613551。此次没有提权、候选部署、tryboot 或训练；本次 FAT 和 p6 清单尚未复核。训练控制器保留板锁。[设备读数](evidence/57-k5c/admission-platform.json) · [停止收据](evidence/57-k5c/training-control/terminal.json)

已修正本地持锁校验：读当前阶段实际收据，按 /proc/locks 的设备和 inode 核对独占持有者的 PID，拒绝排队、读锁、缺锁及 PID 不符。主机验证用实际锁行和四个反例通过；修正尚未在板上执行。建议 PM 批准沿用本次镜像，保持板锁交接连续，从 PLAT 完整复核续跑。[锁证据及离线测试](evidence/57-k5c/lease-diagnosis.json)

首次自动发布因 Git 将统一差异文本的空白上下文当成尾随空格而中止。报告控制器随后以既有的 olddefconfig.diff 命名约定保留原始差异，并执行推送与远端校验。[56 号登记](56_k5c_registration.md) · [49 号产品路线](49_lab_count_product_route_draft.md)

## 连续持锁恢复授权

持锁核验修正的提交为 `1c264e666a94bd06d8c5e96a5e631f9a4e578a12`。2026-12-10T02:08:00.904-08:00 开始重新复核，原控制器继续持有独占板锁。

完整 PLAT 复核通过，2026-12-10T02:08:15.407-08:00 解除 RECOVERY_REQUIRED。boot-id 51ed7226-1016-47a4-aa43-ce45c7dc70a2，UID 5001，完整 FAT 418 项，p6 两份清单分别为 73 和 72 项。持锁恢复路径提交 `27bc7f658939b69764474a8ea3da05624e1e8120`。

## 连续持锁恢复的结果

记录时间 2026-12-10T02:42:02.084-08:00。

状态 STOP。阶段 training。

原始错误：

```text
Stop('run: rc=0, missing marker=QUIET_OK')
```

K′-kgcov 普通 XZ 镜像 11,567,496 B，build-id 1b93de3c0d8e03bfff8df0f6d0186e3183dacfda，链接节点 327/327。增加 []，缺少 []。

训练导出 5/15，正式比较 0/10 个有效区块。

[预登记](56_k5c_registration.md) · [逐阶段收据与配对原件](evidence/57-k5c)

第 2 个训练启动已通过内核身份与设备功能核查。2026-12-10T02:39:13-08:00 安静门禁返回 QUIET_GATE_TIMEOUT。120 个约 5 秒窗口中有 75 个全板忙时低于 2.91%，最长连续 5 个，要求连续 6 个。全板忙时中位 2.516%。本次没有开始第 2 会话的第一个负载。第 1 会话五段 GCDA 均已回拉，逐段核对 327 个节点。 K5c 于 02:41:53 PST 完成 PLAT 交还并释放板锁。[门禁原始窗口](evidence/57-k5c-quiet/quiet-gate.tsv)

## 第 2、3 个训练会话续跑授权

PM 批准延长训练安静等待并引入末 10 分钟中位数判定。训练采集执行计数，GCOV 插桩与内建配置的 Wi-Fi 和蓝牙重试可增加整板背景负载；当前收据不能分别量化三者的贡献。正式计时保留原门禁。第 1 会话五个归档已在主机重新核对。
