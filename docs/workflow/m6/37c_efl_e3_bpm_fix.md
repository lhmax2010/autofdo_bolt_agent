# 37c · EFL E3 启动函数缺口与夜间臂选择

本轮在主机 2026-12-08T09:29:48.229613-08:00 完成。修正 profile 后 BPM-ALL 覆盖 833,814 字节，低于 1,019,817 字节门槛。正式实验采用 **DEF、OF-ALL、修正 TLM-ALL**。TLM 实际覆盖 1,030,120 字节。四臂 76 个提供方分别核对实际 Map 和 ET_REL 成员，差异均为 0；显式输入路径 1,226 项。

OF-ALL 中有 1,070 个函数未进入旧 BPM 启动区，逐库地址并集为 196,306 字节。186,003 字节是距 99% 门槛的差额。OF-ALL 对 BPM 的净覆盖差为 196,304 字节，二者名单还存在反向覆盖。

## 原因与修正试验

逐个从 OF-ALL、训练 trace、Map 的输入对象及其符号表回溯：全部遗漏均已进入训练序列，均为 ELF LOCAL / DEFAULT，且每个遗漏节的第一个非 SECTION 符号都是 ARM Thumb 映射符 $t。冻结 LLD 的 lld/ELF/BPSectionOrderer.cpp 中 addSection 对每个节只登记首次成功的 secToSym.try_emplace；它先扫描全局、再扫描对象局部符号。对这批局部函数，$t 抢先占位，实际 FUNC 名未登记。因而 BP 将这些节留在启动前缀之外。逐库 Map 前缀的节数和总字节与 LLD verbose 独立吻合。

转换器从既有训练序列出发，对局部函数使用其 ET_REL 的 STT_FILE 与真实链接名拼成 文件;函数，保留 .cold、.llvm. 和 .__uniq. 后缀，保持运行边界、先后顺序及提供方。别名保留原追踪身份，不把共享地址当作 ICF 证明。LLVM getParsedIRPGOName 会去除文件前缀；LLD getRootSymbol 进一步剥除 .llvm. 和 .__uniq. 的根名后缀。即便正确补齐文件，函数名仍无法匹配只登记了 $t 的节。将 trace 改成 $t 会把许多无关节冒认为同一函数，不满足同一批训练轨迹的身份约束。冻结对象、链接器和门槛均沿用。

31 份 profile 重新用 LLVM 22.1.8 merge、order，BPM 全部重链接。TLM 有 12 个提供方共 328 个序位变化，符号集合相同；变化库重新链接并复核安装后布局，其他库复用已验证的产物。逐库的新版 profile SHA、列表 SHA、Map SHA 及字节附后。四项转换器回归测试通过。

## 遗漏分类

| 分类（名称标签可重叠） | 函数数 | 字节 |
|---|---:|---:|
| LOCAL | 1,070 | 196,306 |
| GLOBAL | 0 | 0 |
| HIDDEN | 0 | 0 |
| DEFAULT | 1,070 | 196,306 |
| <64 B | 582 | 18,724 |
| 64–255 B | 351 | 45,350 |
| ≥256 B | 137 | 132,232 |
| C普通名 | 0 | 0 |
| .llvm. | 0 | 0 |
| .cold | 0 | 0 |
| .__uniq. | 1,070 | 196,306 |
| Eo生成源码 | 166 | 7,852 |
| EFL命名（非生成证明） | 667 | 128,206 |
| 同地址别名 | 0 | 0 |
| 同根static | 21 | 1,416 |
| 已证明 ICF | 0 | 0 |

| 提供方 | 遗漏函数 | 遗漏字节（并集） |
|---|---:|---:|
| `/usr/lib/libelementary.so.1.25.100` | 430 | 80,688 |
| `/usr/lib/libevas.so.1.25.1` | 345 | 78,272 |
| `/usr/lib/libecore.so.1.25.1` | 75 | 6,880 |
| `/usr/lib/libecore_wl2.so.1.25.1` | 28 | 6,754 |
| `/usr/lib/libeo.so.1.25.1` | 37 | 5,542 |
| `/usr/lib/libeet.so.1.25.1` | 10 | 3,582 |
| `/usr/lib/libeina.so.1.25.1` | 15 | 3,470 |
| `/usr/lib/libefl.so.1.25.1` | 64 | 3,422 |
| `/usr/lib/libedje.so.1.25.1` | 36 | 3,118 |
| `/usr/lib/evas/modules/engines/gl_generic/v-1.25/module.so` | 4 | 1,586 |
| `/usr/lib/evas/modules/engines/wayland_egl/v-1.25/module.so` | 2 | 1,304 |
| `/usr/lib/ecore_evas/engines/wayland/v-1.25/module.so` | 17 | 1,104 |
| `/usr/lib/libecore_evas.so.1.25.1` | 3 | 416 |
| `/usr/lib/edje/modules/elm/v-1.25/module.so` | 2 | 92 |
| `/usr/lib/libeio.so.1.25.1` | 1 | 44 |
| `/usr/lib/libefreet.so.1.25.1` | 1 | 32 |
| `/usr/lib/libecore_audio.so.1.25.1` | 0 | 0 |
| `/usr/lib/libecore_con.so.1.25.1` | 0 | 0 |
| `/usr/lib/libecore_file.so.1.25.1` | 0 | 0 |
| `/usr/lib/libecore_imf.so.1.25.1` | 0 | 0 |
| `/usr/lib/libecore_input.so.1.25.1` | 0 | 0 |
| `/usr/lib/libecore_input_evas.so.1.25.1` | 0 | 0 |
| `/usr/lib/libecore_ipc.so.1.25.1` | 0 | 0 |
| `/usr/lib/ecore_wl2/engines/dmabuf/v-1.25/module.so` | 0 | 0 |
| `/usr/lib/libector.so.1.25.1` | 0 | 0 |
| `/usr/lib/libeldbus.so.1.25.1` | 0 | 0 |
| `/usr/lib/elementary/modules/copypasteUI_ctxpopup/v-1.25/module.so` | 0 | 0 |
| `/usr/lib/elementary/modules/prefs/v-1.25/module.so` | 0 | 0 |
| `/usr/lib/elementary/modules/web/none/v-1.25/module.so` | 0 | 0 |
| `/usr/lib/libembryo.so.1.25.1` | 0 | 0 |
| `/usr/lib/libemile.so.1.25.1` | 0 | 0 |

[逐函数证据](evidence/efl-e3-night-host/missing-functions.json) · [逐库 BP verbose](evidence/efl-e3-night-host/verbose.json) · [修正 profile 与覆盖](evidence/efl-e3-night-host/corrected.json) · [TLM 排名变化](evidence/efl-e3-night-host/tlm-rank-differences.json) · [部署和对象核验](evidence/efl-e3-night-host/arm-check.json)
