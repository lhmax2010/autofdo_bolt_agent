# K5a 补丁级更新与旧 GCOV profile 构建

主机状态：**等待构建**。

在板用 0fac5de6 和已验证的 AutoFDO 打包提交 3a2602c3 上依次应用 6.12.81 至 6.12.87。逐版复算的 Git 树与 48 号收据相同。稳定更新记录为 687 files changed, 7700 insertions(+), 4237 deletions(-)。按旧、新 C 与头文件定义和增删行相交计算，识别到 1,194 个文件/函数名组合；2,151 个训练根中 2 个受到直接编辑：copy_process、taskstats_exit。宏展开和头文件间接影响不计入该数。

## 两臂共用的内建配置

| 模块 | 内建方式及作用 |
|---|---|
| hci_uart、btbcm | BT_HCIUART、BT_BCM 取 y，保留 UART 蓝牙传输与 Broadcom 初始化。 |
| brcmfmac、brcmutil | BRCMFMAC、BRCMUTIL 取 y，保留 SDIO 无线网络和公共代码。 |
| dm_bow、extcon_usb_fixed、inform_reboot | 从冻结的 Tizen 模块包取原版源码，经 Kbuild 链入内核，提供块设备写前备份、USB 连接状态与重启通知。 |
| kdbus、logger、proc_tsm | 同一来源，提供系统总线、平台日志和进程统计。保留外置构建的 THREAD_GROUP_CPUTIME_SUPPORT=1 与日志缓冲区设置。 |

两臂使用同一来源树 8cacca24b2d70c2f3d19efcf35f44bff223476ed。配置只提升入场实测所用的十个模块及依赖，保留其它无关配置。冻结外部源码包 SHA-256 为 ef770d5e8af0532fe4f80748a699e13710025fb0c1218f6504bc9eee1d80dbf5。[内建适配](evidence/52-k5a/builtin.patch) · [逐版本收据](evidence/52-k5a/source.json)

实测 .config、最终内建状态、镜像上限、AppliedSamples 和未应用权重分类、pipe 前 50 的链接位置及两轮复现，以构建完成收据为准。当前没有完成两臂验收。

最近一次资源等待记录的 /home 可用空间为 39.28 GiB，新构建门限为 60 GiB。

## 构建前的配置展开

用冻结的 conf 单独运行 olddefconfig。旧输入先逐字节重现 K4b 配置，再展开新的两臂输入。新配置逐字节一致，SHA-256 为 ac020bd03703952f457e818502b8378fe697da5cf654ca0613aeb9eb416b4ce1，四个无线/蓝牙选项和 Tizen 内建组选项均为 y。此检查确认配置展开；十项功能的最终链接和启动仍须单独验收。[配置与差异](evidence/52-k5a-preview/olddefconfig.diff) · [收据](evidence/52-k5a-preview/receipt.json)
