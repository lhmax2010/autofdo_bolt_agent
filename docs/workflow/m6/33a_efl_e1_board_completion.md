# EFL E1 板上终态与入口审计

**C_E 主机构建成功，板上 Button 普通版首帧通过，插桩版首帧及入口记录通过。** 本轮完成多场景草案，正式计时尚未开始。

构建产出 71 个 RPM，74/76 个库或模块含运行时依赖及入口引用。最初将此检查用于全部 76 项，打包核对以退出码 1 停止。源码与符号表复核确认 libefreet_mime、libefreet_trash 两个兼容库没有 EFL 函数体，仅有 7 个 C 运行库启动函数；实际 MIME 与 Trash 函数位于已插桩的 libefreet。随后按逐库函数清单重新核验了同一批 RPM。两次单元终态均已保留。[准备及多场景设计](33_efl_e1_preparation.md) · [C_E 产物清单](evidence/efl-e1-20261204/ce-manifest.json) · [单元与本地产物回执](evidence/efl-e1-20261204/receipts.json)

补充对实际可执行文件作 loader 解析，5 个程序解析到 EFL 库。未执行这些应用的业务流程；本次保存了 Button 的运行时映射。[逐应用与库对照](evidence/efl-e1-20261204/consumer-loaders.tsv)

**d. 同一 Button 场景的两次私有部署。** 每次先核对私有目录属主、已传包的 SHA 及全部文件 SHA，退出后按原目录 inode 清理并核验路径消失。两个版本互相独立。

| 检查 | 普通版 | C_E |
| --- | --- | --- |
| ldd -r 退出码 | 0 | 0 |
| 未解析符号或库 | 0 | 0 |
| 目标窗口回调 | 是 | 是 |
| 应用退出码 | 0 | 0 |
| 时钟分辨率（ns） | 1 | 1 |
| 已清理私有目录 | 是 | 是 |

C_E 共 1 个 PID journal，提交 3,706 条，涉及 24 个 build-id。未知 build-id 0，超出可执行文件段 0，重复 0，未提交 0，容量丢弃 0。每条按本次 C_E 产物的可执行 PT_LOAD 验证相对 LR。[逐 PID 与逐库审计](evidence/efl-e1-20261204/trace-audit.json)

普通版实际映射 28 个私有顶层库和 2 个私有 EFL 模块。另有 7 个模块来自系统目录，包括 Evas 的 gl_generic 和 wayland_egl。C_E 的对应计数为 29、2、7，私有顶层计数含日志运行时。板上此次读取的版本及首帧结果仅支持已运行场景的私有 ABI 判断。系统路径加载的模块在 C_E 采集中的入口覆盖仍有限；正式实验之前需锁定其身份、保持各臂一致，并明确是否纳入排序目标。[普通版板回执](evidence/efl-e1-20261204/def-button.json) · [插桩版板回执](evidence/efl-e1-20261204/ce-button.json)

**e. 冷态。** 对新部署普通库逐个触页，再使用 M6 的 posix_fadvise(DONTNEED) 与 mincore 核对，第一轮 33/35 个顶层实文件全部清零。libelementary.so.1.25.100 残留 23/4,375 页，libevas.so.1.25.1 残留 256/2,710 页。用新建私有副本 fsync 后，独立复核如下。

| 私有路径 | 总页 | 触页后 | DONTNEED 后 | 再次 mincore |
| --- | ---: | ---: | ---: | ---: |
| lib/libelementary.so.1.25.100 | 4375 | 4375 | 0 | 0 |
| lib/libevas.so.1.25.1 | 2710 | 2710 | 0 | 0 |

本次 C_E 私有文件清零 77/77。正式冷态判据须逐次核验目标文件的实际驻留，残留页数非零即拒收该轮。系统模块以及其他进程共享的图形栈另列；测试未驱逐这些文件，也未修改全局缓存或平台参数。[独立冷态复核](evidence/efl-e1-20261204/cold-recheck.txt) · [私有文件同步工具](evidence/efl-e1-20261204/src/sync_private.c)
