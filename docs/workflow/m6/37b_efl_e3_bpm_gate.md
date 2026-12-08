# 37b · EFL E3 主机门禁回执

2026-12-08 09:19 PST 完成实测。**BPM-ALL 未通过覆盖门禁**。实际覆盖 833,814 字节，占 E2 的 OF-ALL 基准 1,030,118 字节的 80.94%，距门槛 1,019,817 字节差 186,003 字节。四臂 ET_REL 身份通过。

重链接在主机用户 systemd 单元内执行，持有 host-gbs.lock，nice 19、ionice idle。复用 79746def 封存的 E2 各提供方 profile、对象、链接配方和 LLVM 22.1.8。对 31 个有训练 profile 的提供方仅增加 BP 排序、verbose 和 Map 输出，其余 45 个沿用 DEF。链接前与 E2 核对 profile SHA，逐库核对冻结名单。1,226 个显式输入与 E2 一致。四臂分别核验 76 份实际 Map，按提供方累计各 1,655 项实际 ET_REL（含提取的归档成员），DEF、OF-ALL、TLM-ALL、BPM-ALL 对封存成员及 SHA 的差异数均为 0。先前的 DEF 对照重放回执一并归档。

### Map 核验与覆盖口径

LLD 的 ELF BP 排序器对符号名调用 getRootSymbol，且候选可来自多个输出节。逐输出节识别与训练名字根吻合的连续输入节前缀，用 ELF 原始符号和 Map 绑定，两项总和（输入节数、字节数）逐库与原 LLD verbose 一致。以 libecore 为例，394 个启动输入节包括 .text 的 382 个（69,674 字节）和 .data.rel.ro 的 12 个（192 字节），合计 69,866 字节。这解释了 37a 中把 394 全部作为 .text 节处理时的核对差异。37a 历史记录保留。

31 库的 BP verbose 启动输入节合计 **998,353 字节**；其中 .text 占 **994,554 字节**。在各库 .text 的已证前缀中只计完整落入前缀、能在最终 ELF 精确解析的冻结轨迹函数，清除 ARM Thumb 位，并按地址区间取并集，得到 833,814 字节。即使把 verbose 的所有启动节字节都算入，仍比门槛少 21,464 字节。

工作目录为 `/home/linhao/Toolchain/development/llvm_autofdo_bolt_agent/temp/efl-e3-resume-20261208`。主机复测入口依次为 `code/link_all.py`、`code/gate.py`，环境变量 E3_WORK 指向该目录。实际链接响应文件、ELF 与完整 Map 位于其 output 子目录。下表列出有训练 profile 的提供方。

| 提供方 | OF-ALL 字节 | BPM 启动区覆盖的轨迹函数字节 |
|---|---:|---:|
| `/usr/lib/libevas.so.1.25.1` | 276,956 | 198,684 |
| `/usr/lib/libelementary.so.1.25.100` | 210,966 | 130,278 |
| `/usr/lib/libedje.so.1.25.1` | 150,168 | 147,050 |
| `/usr/lib/libeina.so.1.25.1` | 80,610 | 77,140 |
| `/usr/lib/evas/modules/engines/gl_generic/v-1.25/module.so` | 76,162 | 74,576 |
| `/usr/lib/libecore.so.1.25.1` | 47,524 | 40,644 |
| `/usr/lib/libeo.so.1.25.1` | 35,498 | 29,956 |
| `/usr/lib/libecore_wl2.so.1.25.1` | 32,802 | 26,048 |
| `/usr/lib/libefl.so.1.25.1` | 21,990 | 18,568 |
| `/usr/lib/libeet.so.1.25.1` | 21,266 | 17,684 |
| `/usr/lib/evas/modules/engines/wayland_egl/v-1.25/module.so` | 13,400 | 12,096 |
| `/usr/lib/ecore_evas/engines/wayland/v-1.25/module.so` | 12,944 | 11,840 |
| `/usr/lib/libemile.so.1.25.1` | 9,012 | 9,012 |
| `/usr/lib/libefreet.so.1.25.1` | 8,862 | 8,830 |
| `/usr/lib/libecore_evas.so.1.25.1` | 8,652 | 8,236 |
| `/usr/lib/libembryo.so.1.25.1` | 7,034 | 7,034 |
| `/usr/lib/libeldbus.so.1.25.1` | 4,502 | 4,502 |
| `/usr/lib/libeio.so.1.25.1` | 2,964 | 2,920 |
| `/usr/lib/libecore_con.so.1.25.1` | 2,948 | 2,948 |
| `/usr/lib/libecore_file.so.1.25.1` | 1,252 | 1,252 |
| `/usr/lib/libecore_imf.so.1.25.1` | 1,122 | 1,122 |
| `/usr/lib/libecore_input_evas.so.1.25.1` | 1,084 | 1,084 |
| `/usr/lib/libecore_input.so.1.25.1` | 848 | 848 |
| `/usr/lib/libecore_ipc.so.1.25.1` | 440 | 440 |
| `/usr/lib/libecore_audio.so.1.25.1` | 328 | 328 |
| `/usr/lib/libector.so.1.25.1` | 276 | 276 |
| `/usr/lib/elementary/modules/copypasteUI_ctxpopup/v-1.25/module.so` | 268 | 268 |
| `/usr/lib/elementary/modules/prefs/v-1.25/module.so` | 96 | 96 |
| `/usr/lib/edje/modules/elm/v-1.25/module.so` | 92 | 0 |
| `/usr/lib/ecore_wl2/engines/dmabuf/v-1.25/module.so` | 52 | 52 |
| `/usr/lib/elementary/modules/web/none/v-1.25/module.so` | 0 | 2 |

[门禁汇总](evidence/efl-e3-bpm-gate-20261208/gate.json) · [逐库逐臂成员核对](evidence/efl-e3-bpm-gate-20261208/providers.json) · [逐库 LLD 原始输出与 SHA](evidence/efl-e3-bpm-gate-20261208/link-receipts.json) · [DEF 重放](evidence/efl-e3-bpm-gate-20261208/def-replay.json)
