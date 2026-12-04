# EFL 普通构建环境

**方案 A 已完成。** 主机在用户命名空间内使用 Tizen 原生 rpmbuild、M6 LLVM 22.1.8 和冻结依赖编译了 EFL。71 个 ARMv7l 二进制 RPM 的包名与替代快照完全相同，另产出 1 个源 RPM。实际包内有 **35 个顶层共享库和 41 个可装载模块**，共 76 个 ARM ET_DYN。逐项核对公开快照在 `/usr/lib/` 的 144 个共享对象及链接路径，缺失 0，新增 0。每个实文件都读到了非空 `.text` 和 GNU build-id。[逐库清单](evidence/efl-build-env-20261204/libraries.tsv) · [RPM 产物 SHA](evidence/efl-build-env-20261204/rpm-outputs.tsv)

| 实测项目 | 结果 |
| --- | --- |
| 原生 `rpmbuild -ba` 耗时 | 328.312 秒（5 分 28 秒），12 月 4 日 05:07:16 至 05:12:44 PST |
| 成功控制器用时 | 约 5 分 56 秒，含持锁后构造 sysroot、RPM 数据库与工具检查 |
| 成功 systemd 单元内存峰值 | 2,160,021,504 字节，约 2.01 GiB，含子进程与计入 cgroup 的缓存 |
| 编译检查 | 1,546 条 Clang C 命令及 1 条 Clang++ 命令全部通过架构、分节、命名和最终 `-O3` 检查，profile/插桩开关为 0 |
| 链接检查 | 129 条 ELF 链接规则全部使用 LLD 和 SHA-1 build-id，另有 9 条静态归档规则 |

成功单元为 `efl-rootless-20261204-4.service`，退出码 0。持锁入场时作业可用内存为 14,500,429,824 字节，I/O full avg60 为 1.93%，调度为 nice 19、ionice idle。运行期间资源监视器采样并保留心跳。所有操作均在主机完成。[构建、内存与终态收据](evidence/efl-build-env-20261204/receipt.json) · [编译与链接审计](evidence/efl-build-env-20261204/compile-audit.json) · [运行资源记录](evidence/efl-build-env-20261204/runtime-resources.jsonl)

## 输入与版本边界

RPi4 PLAT 的固定快照为 `tizen-unified-toolchain_20261104.160709`。公开镜像目录和对应 RPM 目录均返回 HTTP 404。11 月 25 日的 Unified 快照引用已下线的 11 月 17 日 Base。此次使用可同时取得的最近配套快照，Unified 的 `build.xml` 明确指定了 Base 的 ID。[PLAT 及 HTTP 回执](evidence/efl-e0-20261204/http.tsv) · [仓库 URL、元数据和源 RPM SHA](evidence/efl-build-env-20261204/snapshots.json)

| 输入 | 固定身份 |
| --- | --- |
| Unified | `tizen-unified-toolchain_20261127.023012` |
| Base | `tizen-base-toolchain_20261126.003222` |
| EFL | `1.25.1-0`，Tizen `platform/upstream/efl@515314b5cf255032969b8a0be447084550fd4302` |
| 原始 spec | `a8bdab523e4cd805c40f58a21b4f43187145f39fb1c36a5cf9d15fbf0efcb91e` |
| M6 GBS buildconf | `4f9f17e1e3aa7d97b4018c7925491502882c3c1b767735e7b8bb3df1b9d4d489` |
| M6 Clang | ARMv7l `22.1.8-4.1`，加速入口 `/emul/usr/bin/clang-22` 的 SHA-256 为 `75ca0210e0a0e3084dcd0d0c237124ffc3c9b0b9d9a51f3a2ff7a91d7e6d4af2` |

替代快照的 EFL 版本、源码提交及 spec SHA 与 E0 在 12 月 1 日参考镜像中核到的一致。11 月 4 日 PLAT 的 EFL 版本与依赖发行号差异仍未知。包体和 SDK 保存在 `WORKDIR/temp/efl-build-env-20261204/`。[E0 来源回执](evidence/efl-e0-20261204/spec-receipt.json)

ARM 版 Tizen rpmspec 展开出 63 项直接 BuildRequires。使用固定 repomd 所指的 primary 与 filelists 解析版本及文件提供关系。加入 Ninja、pkg-config 和 rpmbuild 后，首轮闭包为 236 个 RPM。为建立完整根目录，另纳入 S5-REF 的基础包名并固定 8 个 M6 LLVM/QEMU 包，最终冻结 299 个 RPM，共 333,655,165 字节。291 个来自上述公开快照，8 个来自 M6 已封存仓库，所有包体 SHA-256 已验证。完整包集通过空 RPM 数据库的依赖事务测试。[直接依赖](evidence/efl-build-env-20261204/buildrequires.txt) · [逐包来源、版本与 SHA](evidence/efl-build-env-20261204/packages.json)

EFL 配方保留原 Meson 功能选项。C 与 C++ 采用 M6 的 ARMv7-A、Thumb-2、NEON、softfp、16 字节栈对齐、最终 `-O3`、PIC、函数与数据独立分节、profiling 调试信息及唯一内部链接名，LLD 生成 SHA-1 build-id。普通构建关闭 profile 和插桩，Ninja 并发限定为 2。共享构建锁为 `WORKDIR/temp/host-gbs.lock`，独占持有期间使用 nice 19 和 idle I/O 类。入场门槛为作业可用内存至少 10 GiB、I/O full avg60 至多 20%、可用磁盘至少 50 GiB。[M6 参数依据](../../shared/orderfile_joint/objects/build-settings.json) · [EFL 配方差异](evidence/efl-build-env-20261204/efl.spec.diff)

## sysroot 建立过程与复用

1. 最初直接复制 S5-REF 的基础环境，遇到四个受限文件，rsync 退出 23，包括 `glibc_post_upgrade` 和 `unix_update`。随后在独立 RPM 数据库中装入 S5 的 108 个包头，预演向其中追加 176 个包的事务。系统的 OpenSSL 和 zlib 发行号无法满足 `libopenssl3-devel` 和 `minizip` 的精确版本要求，于等待锁期间结束了这条补包路径。
2. 改用同一批已验 SHA 的完整 RPM 载荷，逐包在隔离目录中展开。第一次展开遇到 `filesystem` 包将 `/usr/bin` 设为 0555，下一包无法写入。第二次只在私有暂存目录补充目录所有者写权限，构建阶段再将整个 sysroot 只读挂载。Tizen `rpm --initdb`、`rpm -i --justdb` 均成功，rpmbuild 的原生 BuildRequires 检查保留。RPM 包脚本未在主机执行。
3. 可复用环境位于 `WORKDIR/temp/efl-build-env-20261204/materialized4/`。构建时只读绑定 S5 的 `/emul`，沿用已记录的 abuild RPM 宏与 rpmrc。源码、已适配 spec、RPM 产物分别位于同级 `prepared-sources/`、`materialized-top/SPECS/` 和 `materialized-top/RPMS/armv7l/`。完整调用、驱动和日志路径及 SHA 见构建收据。复用时另建可写 rpmbuild 顶层目录、`/tmp` 与 `/var/tmp`，持同一主机锁。
4. 主题工具输出了 17 条 Fontconfig 缓存目录不可写信息。Ninja 的 2,324 项任务、安装、RPM 打包和共享库清单核对均完成。本轮验收到 ARM ELF 与包内容为止，显示效果和板上运行仍属于 E0 后续检查。

## 产物清单

下表列出主要库。完整 TSV 含 76 项，按安装路径区分同名模块和两份 Elementary，逐项列有提供包、库路径、`.text` 字节、文件 SHA-256 和 build-id。76 个实文件路径还与 E0 的 12 月 1 日参考快照清单进行了交叉核对，差集为空。[全部 76 项](evidence/efl-build-env-20261204/libraries.tsv)

| 库 | .text 字节 | GNU build-id |
| --- | ---: | --- |
| `libefl.so.1.25.1` | 150,784 | `ca925a4bc981ae5badff3dc8d801b8f864b9dd16` |
| `libeina.so.1.25.1` | 243,452 | `1a64a8b289a2de31c8748219426f5d01cb08f13b` |
| `libecore.so.1.25.1` | 211,120 | `d27212c6c451b3d95d4aec5eb801946cdabf1258` |
| `libevas.so.1.25.1` | 1,146,516 | `5fdabf675d792f28f600a5e02f2d9394b379d050` |
| `libelementary.so.1.25.1` | 1,869,888 | `6a82091c601ce2decdba04dd8ee3f66455dd71d2` |
| `libelementary.so.1.25.100` | 1,885,592 | `9734824a31d190e0345a0d83427847591b5dee3a` |
