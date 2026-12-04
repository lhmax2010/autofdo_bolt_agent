# K5a 补丁级更新与旧计数 profile

**K5a 在源码集成阶段停止。** 板用提交所在的 Tizen 分支没有更新版本。逐个合入上游稳定版时，6.12.81 至 6.12.87 可干净合入，6.12.88 首次在三份 MMC 文件产生冲突。累计合入 6.12.120 则有 26 个文件冲突。未获得完整的新源码，两个候选均未开建。[逐版本应用收据](evidence/48-k5a/release-integration.json)

板用 K 为 `0fac5de6a63091d141ad1cd3ed9d9e92b8dde708`，Tizen tizen tip 为 `42aeefac58edeb081aff440f0b60be71cbe49755`。Tizen 分支与板源的左右提交数（K 在左）为 `2	0`。选择的更新来源为 https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git，上游基线 `00d7934ffcc35e65b113ba4991c8a3338bd85fc1`，目标 `fa3ff5a9ce6f5ada4510bda0d8b891018a0be4b7`，版本 6.12.120。归档增量补丁 SHA-256 为 `bcd8e9ed074b175bae43e7864e79049043290dfaab90255afa042801fe5a31ab`。[来源与原始 SHA](evidence/48-k5a/source.json)

上游增量，尚未得到已验收的 K′：9439 个变更文件，9439 files changed, 288740 insertions(+), 108870 deletions(-)。C、头文件及汇编 diff 的命名 hunk 上下文有 25528 个不同的文件/名字组合（语法近似，未覆盖无函数名的新增定义）。旧 GCOV 2,151 个根中，旧声明和函数体行区间与补丁相交者 109 个；变更文件中另有 26 个根缺少可判定的函数体边界。直接编辑计数不涵盖由头文件间接引起的代码生成变化。

按 K-BASE+0008 到三方结果统计，排除全部冲突文件，对其余 .c/.h 的旧、新源码分别识别函数体；与实际增删行相交的文件/函数名组合共 26599 个。2151 个根中匹配到 108 个变更函数，另有 0 个位于冲突路径或边界待判。这个数是可归属部分，宏生成函数可能漏计。[逐函数和未决项](evidence/48-k5a/c-function-impact.json)

以 6.12.80 为三方基线，保留 Tizen 板源和 ARM32 AutoFDO 回移植，合并发现 26 个未决路径。完整文件和冲突类型已封存。构建带冲突标记的树会使 BASE 与消费结论失去依据。

- `Documentation/hwmon/ina2xx.rst`
- `arch/arm/mm/fault.c`
- `drivers/dma/dw-axi-dmac/dw-axi-dmac-platform.c`
- `drivers/gpio/gpiolib.c`
- `drivers/gpu/drm/v3d/v3d_drv.h`
- `drivers/gpu/drm/v3d/v3d_fence.c`
- `drivers/gpu/drm/v3d/v3d_gem.c`
- `drivers/gpu/drm/v3d/v3d_sched.c`
- `drivers/gpu/drm/vc4/vc4_hdmi.c`
- `drivers/gpu/drm/vc4/vc4_v3d.c`
- `drivers/hid/hid-ids.h`
- `drivers/hid/hid-quirks.c`
- `drivers/hwmon/Kconfig`
- `drivers/hwmon/ina2xx.c`
- `drivers/media/i2c/imx219.c`
- `drivers/mmc/core/card.h`
- `drivers/mmc/core/quirks.h`
- `drivers/mmc/host/sdhci-of-dwcmshc.c`
- `drivers/net/ethernet/broadcom/genet/bcmgenet.c`
- `drivers/net/wireless/broadcom/brcm80211/brcmfmac/p2p.c`
- `drivers/of/overlay.c`
- `drivers/usb/host/xhci-pci.c`
- `drivers/video/fbdev/core/fbcon.c`
- `include/linux/mmc/card.h`
- `net/bluetooth/hci_sync.c`
- `net/bluetooth/sco.c`

冲突涉及板上实际使用的路径。MMC 的两侧分别更新板用 SD 卡擦除规则和上游 eMMC 擦除时间规则。累计合并还涉及 ARM32 缺页异常中重新启用 IRQ 的时机、VC4 HDMI 关闭时的像素时钟与链路处理，以及 V3D 出错时持锁清除活动任务的路径。直接选择任一侧可能丢掉另一侧的行为。K5b 前需要一棵保留板级修正、并完成这些移植审查的 6.12.120 树。[冲突文件、blob 和行号](evidence/48-k5a/conflict-context.json)

K′ 消费审计未完成。旧源码正 AppliedSamples 为 2,142。K′ 过期警告、按原因丢弃的行权重和前 50 实际放置未获完整实测。

两臂镜像大小、容量和两轮复现均未验证。

### K5b 板上设计草稿

以同一 K′ 上的 K′-BASE 和 K′-AFDO-OLD 两臂做 10 个配对区块，pipe 为唯一主终点，次要终点为 tmpfs、syscall、mmfault、ToS。沿用 K3b 的配对 log 比、20,000 次区块 bootstrap、配对 t 区间、±1% 实用界及遥测门禁。先登记随机种子和 AB/BA 平衡次序。41 号草稿的双臂历史中位为每区块 23.33 分钟，正式计时估算 3 小时 53 分，再留 45–70 分钟做部署、身份、模块和 PLAT 交还，合计约 4 小时 38 分至 5 小时 03 分。锁等待和温度重试另计。旧内核的收益作历史参照；若需区分补丁本身与 profile 老化，应增加在 K′ 重新训练的对照臂。板上收益待测。[41 号预算](41_k4c_registration_draft.md)

| 模块方案 | 可行条件与风险 | PM 待定 |
|---|---|---|
| 复用只读 p6 中现有 K-BASE 模块 | 比对真实 release、所有 58 个模块的 vermagic 和所有导入符号 CRC、导出符号、依赖及相关结构布局。补丁级别默认进入 release；仅字符串匹配不足以证明 ABI。须核验模块实际加载与 10/10、dlog、D-Bus。 | 是否接受经 ABI 审查的兼容 release 命名，及不同 build-id 的维护策略。 |
| 把 K′ 自有模块放在独立的启动镜像或 initramfs | 用 K′ 构建包内与 6 个 extra 模块，重新 depmod。设计早期加载或只读模块查找路径，提前核算 FAT 空间、initramfs 解压内存及 A/B 回滚。p6 原样。 | 新启动介质、容量、路径和首次启动授权。 |
| 所需驱动编入内核 | 先核实 10 个所需模块都有可内建实现，包括 Tizen 的外部模块。对称构建两臂，重验 15,880,192 B、服务与 PMU。配置变化使结果与原平台的外推另有限制。 | 是否接受新的实验配置、接口与镜像预算。 |

上述方案均须先取得新镜像、完整 ABI 证据和独立板窗。K2b 曾测得同 release 条件下 `module_layout` CRC 随 CONFIG_CONSTRUCTORS 改变。不得用忽略 vermagic 或跳过 modversion 校验代替兼容性验证。[K2b 实测](30_k2b_selective_gcov.md)


[K4b 消费基准](40_k4b_loo_build.md) · [上游版本](https://www.kernel.org/releases.json)
