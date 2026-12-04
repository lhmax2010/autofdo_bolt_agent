# EFL E1 多场景实验准备

**C_E 主机构建通过，普通版已在 PLAT 渲染 Button 首帧。** K4c 在普通版检查后重新取得板锁。C_E 的实板首帧、入口记录及追加的冷态复核将在交接后写入同目录的 `33a_efl_e1_board_completion.md` 与逐项回执。

## C_E 采集构建与采集器

C_E 复用了 32 号的只读 sysroot、EFL 1.25.1-0 源码、ARM 版 LLVM 22.1.8 和 LLD。逐项比较 Meson 的 1,546 条 C 命令和 1 条 C++ 命令：每条都增加了一个 `-finstrument-function-entry-bare`，移除此项后，所有参数和顺序均与普通构建相同。两版都没有编译 profile。配方另加入采集运行时的链接与构建期搜索路径。构建及产物打包使用独占 host-gbs.lock、nice 19、idle I/O，重型作业在主机上运行。[普通构建与固定输入](32_efl_build_env.md) · [spec 差异](evidence/efl-e1-20261204/efl.spec.diff) · [编译参数与工具身份](evidence/efl-e1-20261204/compile-audit.json)

构建生成 71 个 ARMv7l 二进制 RPM。主机于 05:45:11 PST 取得构建锁，05:59:13 完成，共 14 分 2 秒，包含运行时夹具和 I/O 让行。[构建终态](evidence/efl-e1-20261204/host-build.json) · [复现方法](evidence/efl-e1-20261204/REPRODUCE.md)

记录器复用 M6 裸入口回调和 GNU build-id 提供方归属。每个 PID 有自己的小端 journal，每个新调用点在共享文件映射中预留一个序号，填入 DSO build-id、加载偏移和已清 Thumb 位的相对 LR，最后置提交标志。重复进入只查原子哈希表；首次进入才查 ELF 头并写记录。无需在信号处理器中遍历加载器或做文件 I/O。进程被信号终止后已提交行仍可读，读取器单列未提交序号和容量耗尽次数。并发首次进入按成功预留序号排列。每进程容量 131,072 行，每行 88 字节，文件按需占用实际页。相同地址被卸载后再用于新模块会复用去重键，正式训练应核对模块生命周期。此次检查范围是单次进程退出，未测试断电后的文件持久性。

ARM 夹具覆盖主线程和工作线程重复调用、fork 后子进程独立记录、子进程 `_exit`、父进程正常退出和 SIGKILL。两种父进程结局均得到两个独立 PID 文件，父子分别记录三个及两个唯一入口，全部有 build-id，丢弃和未提交都为零。[运行时](evidence/efl-e1-20261204/src/entry.c) · [提供方解析](evidence/efl-e1-20261204/src/provider.inc) · [ARM 夹具](evidence/efl-e1-20261204/src/fixture.c) · [回归测试](evidence/efl-e1-20261204/src/test_trace.py) · [解码器](evidence/efl-e1-20261204/src/trace.py)

## 首帧定义与读数

独立 launcher 完成参数、环境和回执文件准备后，在调用 `execv` 前读取 `CLOCK_MONOTONIC`。预加载的 shim 匹配场景窗口的内部名称，在其 canvas 上注册 `EVAS_CALLBACK_RENDER_POST`。首个窗口可见且更新区域非空的回调记录终点。随后用 Ecore job 保存进程映射并执行 `efl_exit(0)`。只有起止时间、提交标志与正常退出码齐全才接受回执，父进程 watchdog 到期计为失败。这个终点测量 Evas 渲染完成，显示器实际扫描输出的时刻未经测量。实板报告时钟分辨率 1 ns，回调和调度误差未标定。准备阶段仅核验首帧事件，未比较耗时。[launcher](evidence/efl-e1-20261204/src/frame_exec.c) · [窗口回调](evidence/efl-e1-20261204/src/frame_shim.c) · [回执格式](evidence/efl-e1-20261204/src/frame.h) · [核验程序](evidence/efl-e1-20261204/src/read_frame.py)

主机 buffer 引擎的烟测进入动态装载器后退出 127，主机构建根缺少平台图形运行时 `libhal-api-tbm.so.1`。显示验证使用真实 PLAT Wayland 会话。Button 的调用为 `frame-exec RECEIPT /绝对路径/frame-shim.so buttons /usr/bin/elementary_test -to Button`。每次单独指定私有 HOME、cache、config、data 和 LD_LIBRARY_PATH。

## RPi4 只读核查

**a. 软件与 ABI。** 目标为 ARMv7l PLAT，内核 build-id 为 `395733b9c917cb98309b39cc3ec379c03ac36b3f`。在 1,233 个已安装包中，替代快照的 71 个 EFL 子包有 31 个在板上，31 个都是 1.25.1-0。实际 elementary-tools 与构建源码均指向 `platform/upstream/efl@515314b5cf255032969b8a0be447084550fd4302`。32 号冻结的 299 个构建根包中，58 个与板上同版，102 个版本不同，139 个未装。表中含主机构建工具及开发包。Wayland client 1.23.1-0、libtdm 3.4.0-0 一致，libtbm 为板上 4.8.7-1 / 构建 4.9.0-1，Wayland extension client 为 1.3.88-0 / 1.3.91-0，glibc 为 2.40-2.5 / 2.40-1.12。板上 EGL/GLES 由 coregl 0.4.0-0 提供。[逐包对照](evidence/efl-e1-20261204/abi-board.tsv) · [图形提供包与依赖](evidence/efl-e1-20261204/application-providers.txt)

**b. 窗口权限。** PLAT 的 display-manager.service 处于 active/running，主进程是 /usr/bin/enlightenment。/run/wayland-0 属于 root:display，UID 5001 是 display 组成员。只在测试子进程内设置 XDG_RUNTIME_DIR=/run、WAYLAND_DISPLAY=wayland-0 和 ELM_ENGINE=wayland_egl，以实际命名窗口渲染回执验证了访问。板锁由 K4c 交还后取得，每次检查在同一把锁下确认 UID 和 PLAT 身份，未取得 root 权限。[合成器及 elementary-tools 身份](evidence/efl-e1-20261204/platform-compositor.txt)

**c. 场景与应用。** /usr/bin/elementary_test 的 SHA-256 为 `c1ebce51c57843cd2c85b66c93091aae6789e9011e9876bbaab3ccd60197f4f2`。相同源码的注册表给出 306 个可通过 -to 选择的条目，在板上 ELF 中逐项命中对应的 NUL 结尾名称。此轮实际打开 Button。17 个已安装包声明依赖 libelementary.so.1。elementary_config、elementary_quicklaunch 的装载依赖含 Elementary、Evas、Ecore、Eina、Edje 等，elementary_codegen 的装载依赖含 Eina、Evas、Ecore 和 Edje。逐程序清单区分 loader 解析与本次 Button 进程实际映射。[306 项与处理函数](evidence/efl-e1-20261204/board-cases.tsv) · [板上依赖查询](evidence/efl-e1-20261204/application-providers.txt)

**d. 同场景功能检查。** 普通版向 `/opt/afdo_agent/work/` 下新建的 UID 5001 私有目录部署全部 76 个 ELF。归档和私有文件 SHA 校验通过，`ldd -r /usr/bin/elementary_test` 退出 0，未发现缺库或未解析符号。Button 窗口触发目标回调并以 0 退出，实际映射 28 个私有顶层库、2 个私有模块和 7 个系统模块，含平台 Evas 的 gl_generic、wayland_egl。普通版私有部署在这个场景与板上图形栈可配合使用，其他场景仍需逐个验证。已核对属主与 inode，清理并确认私有路径消失。C_E 的功能结论需等该臂的真实板上回执。[普通版首帧、映射与退出](evidence/efl-e1-20261204/def-button.json) · [逐 ELF 身份](evidence/efl-e1-20261204/def-manifest.json)

**e. 冷态控制。** 对 35 个普通版私有顶层 DSO 逐个触页，用 M6 的 fadvise(DONTNEED) 驱逐、用 mincore 核验。首次检查 33/35 全部清零。libelementary.so.1.25.100 残留 23/4,375 页，libevas.so.1.25.1 残留 256/2,710 页。基于首次检查，逐次 mincore 达到零驻留才可接纳正式轮次。两个文件的私有副本已安排 fsync 后独立复核。系统路径的模块须另行界定和锁定，未触碰系统缓存设置。[逐库原始页数](evidence/efl-e1-20261204/def-button.json)

## 多场景草案

用相同的普通发布 ET_REL 链接全部臂。四个训练场景为 `elementary_test -to Button`、`Entry`、`List`、`Image`，覆盖按钮、文本输入、条目容器和图片装载。预留 `Calendar` 与 `Slider`，其 trace 不进入训练或参数选择。窗口名分别为 `buttons`、`entry`、`list`、`image test`、`calendar`、`slider`。这些名称来自本次 EFL 源码。板上须逐项确认真实窗口、首帧和加载的提供方。采集 C_E 与计时发布臂分开。采集记录保留场景、运行、PID、DSO build-id、首次序号及 ARM LR。用 `(LR & ~1) - 1` 定位调用点，解析身份、别名和内联歧义，先按训练身份排序，再投影到同一发布对象。

| 臂 | 链接输入 |
| --- | --- |
| DEF | 原 LLD 默认排列 |
| OF-1 | 只用预选 Button 场景，跨运行合并首次进入序列 |
| OF-ALL | 四场景等量、同权的原始序列，使用已核对的 Chromium 合并方法 |
| TLM-ALL | 与 OF-ALL 相同的场景、运行及 provider 身份，生成 temporal traces，用固定版 llvm-profdata order 输出逐库列表 |

OF-1 与 OF-ALL 使用同一种合并器，避免把场景数与合并方法混淆。优先对比 TLM-ALL/OF-1 检查实际策略差异，TLM-ALL/OF-ALL 分辨排序方法，OF-ALL/OF-1 分辨多场景训练。首稿保留四臂。若后续采用 BPM-ALL，将单独复核 BP 消费、改为五臂十序列并重新估算区块数。

主终点是六场景等权的冷启动首帧时间几何平均，两个留出场景另列。每个区块全部臂跑完相同六场景，平衡或轮转场景次序，在区块内先计算各场景对数臂比，再取等权平均。以区块为单位按 M6 的会话 × 安装位置四层、位置差协变量做联合 t 模型；场景内观察值不可当作独立区块。上述三个主对比预拟 Bonferroni 双侧 98.3333% 同时区间（族错误率 5%），启动实用界 ±3%。稳态另测固定内容与固定帧数的墙钟时间，预拟 +1% 非劣界，另列各 ELF 的文件字节、.text 与驻留页。

**规划 32 区块**，四层各 8 区块，每层包含两个完整的四臂 Williams 周期。合计 768 次冷启动。按每次含驱逐、核验与复位 15–30 秒的预算，加 15% 技术开销，冷启动板时约 **3.7–7.4 小时**；采集、稳态、交接等待另计。该范围是排期假设。正式登记前须以 EFL A/A 核对覆盖、方差、功效及每轮耗时，再按整周期定 N。E1 准备阶段未开展正式计时，也未登记联合族。
