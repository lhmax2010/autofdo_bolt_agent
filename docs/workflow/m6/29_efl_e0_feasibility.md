# EFL E0 · 主机可行性调查

RPi4 PLAT 的已核验镜像是 `tizen-unified-toolchain_20261104.160709_tizen-headed-armv7l`。其公开的固定镜像目录和 RPM 目录均返回 HTTP 404，目前缺少精确映射到 PLAT 的 EFL 包清单与二进制。用官方较新参考镜像完成了初步规格与库清点，并标明参考镜像身份。E0 全程只在主机完成。[PLAT 身份原记录](../m1/01_ffmpeg_target_build.md) · [固定及参考 URL 回执](evidence/efl-e0-20261204/http.tsv)

## 源码、构建与已安装组件

- 官方参考镜像 `tizen-unified-toolchain_20261201.022643_tizen-headed-armv7l` 随包清单中，EFL 为 **1.25.1-0**，VCS 为 Tizen `platform/upstream/efl`、`515314b5cf255032969b8a0be447084550fd4302`。从对应源 RPM 核验并提取 `efl.spec`，SHA-256 为 `a8bdab523e4cd805c40f58a21b4f43187145f39fb1c36a5cf9d15fbf0efcb91e`。spec 使用 Meson。[官方镜像目录](https://cdn.download.tizen.org/snapshots/TIZEN/Tizen/Tizen-Unified-Toolchain/reference/images/standard/tizen-headed-armv7l/) · [官方源 RPM 目录](https://cdn.download.tizen.org/snapshots/TIZEN/Tizen/Tizen-Unified-Toolchain/reference/repos/standard/source/) · [spec 回执](evidence/efl-e0-20261204/spec-receipt.json)
- 参考镜像内有 Enlightenment、Wayland 组件和 `app-core-efl`。文件清单列出 `/usr/bin/elementary_test`、对应 desktop 文件、`elementary_config` 和 `enlightenment`。这些结论适用于该参考镜像。PLAT 上的包版本、实际显示会话和应用可用性待独立核验。[镜像清单摘录及原件 SHA](evidence/efl-e0-20261204/image-inventory.json)
- **GBS 构建未完成，未启动。** 本机标准 GBS 的 depanneur 在初始化时执行 `sudo /bin/echo -n`，并以 `sudo /usr/bin/build` 运行构建。无 sudo 约束下该入口不可用。PLAT 同版 EFL 及冻结依赖闭包也未找齐。本轮构建耗时未测得。[本机 GBS 路径证据](evidence/efl-e0-20261204/host-gbs-requirement.txt)

## 库大小与依赖

从官方参考镜像同源的 ARMv7l RPM 中提取共享对象。下表函数数是定义在动态符号表中的 STT_FUNC 数。已下载的包索引未提供与本批 ELF 匹配的 debug 包，完整函数数未获得。已清点 76 个共享对象（含模块）。TSV 对逐库 `.text`、函数数与 DT_NEEDED 分别记录。Elementary 的通用和 Tizen 变体分别计量。

| 库 | .text 字节 | 动态定义函数 |
| --- | ---: | ---: |
| libelementary.so.1.25.1 | 1,726,256 | 4,555 |
| libelementary.so.1.25.100 | 1,737,424 | 4,555 |
| libevas.so.1.25.1 | 999,552 | 1,790 |
| libeina.so.1.25.1 | 210,152 | 810 |
| libecore.so.1.25.1 | 197,476 | 414 |
| libefl.so.1.25.1 | 142,824 | 600 |

Elementary 直接依赖 Evas、Ecore、Edje 等组件，Ecore-Wl2 还依赖 Wayland client/server 及 Tizen 协议库。DT_NEEDED 表明最低装载闭包。Evas 引擎和主题模块等经运行时装载的文件需另从 maps 或已安装模块清单验收。[官方 ARM RPM](https://cdn.download.tizen.org/snapshots/TIZEN/Tizen/Tizen-Unified-Toolchain/reference/repos/standard/packages/armv7l/) · [逐库清单](evidence/efl-e0-20261204/libraries.tsv) · [RPM、ELF 和来源 SHA](evidence/efl-e0-20261204/full-rpm-elf-inventory.json)

## 插桩与建议实验

EFL 的 C 及 Meson 目标适合在其冻结依赖和插件装载边界齐备后验证 Thumb-2 入口及 LLVM temporal 插桩。建议先用独立采集构建，对 EFL 应用和选定 DSO 加入口插桩，保留 build-id、DWARF 和内部链接名。在独立时序采集臂仅启用 LLVM temporal，可用同一正确性 oracle 检查布局前后的输出。多线程首次入口竞争、跨 DSO 装载、短生命子进程、动态插件、构建期 Eolian/Edje 工具及缓存写入都可能增加开销或改变 trace。按进程和模块归档，检查溢出与晚到事件，排除构建期工具，限制缓冲与磁盘预算。插桩产物只用于采集；独立发布对象承载正式计时。

建议分别用无 compositor 的缓冲渲染、同一 Wayland 会话内的首次窗口呈现、固定列表/主题和图片解码交互场景。先核验无插桩默认、入口名单及 temporal/BP 三臂，匹配的 AutoFDO profile 可在取得后形成第二个对象族。启动主终点为进程到首个可验证帧，辅以主缺页和帧提交到呈现的时间。稳态用固定输入的帧时间、p95、丢帧与端到端墙钟；场景内配对验证截图或缓冲像素及可重复的事件序列。上线前须核验适用的 compositor、Wayland socket、EFL 目标库和插件 build-id、实际启动命令及冷缓存隔离。

参考源 RPM 文件与 spec 中未发现 EFL AutoFDO 输入，镜像文件清单未给出 EFL 编译 profile 证据。现有 PLAT 或其构建端是否有另存 EFL AutoFDO profile 未确认。后续需要在获准的板上核对包所有权、桌面会话、`elementary_test` 和后端、真实 provider/maps、目标库冷页与帧 oracle。当前未开展上板验证或计时。
