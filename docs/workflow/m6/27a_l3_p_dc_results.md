# P 族 D-c 核验结果

**停止 P，未入场。** 2026-12-04 05:29:40 PST 前完成核验，早于入场截止。固定裁定的 main 提交为 `2729b63672f92fd3562df4687ed77ae63d6b4ea4`，已于核验前读回。两份保留树的 687 个路径和各自原封存 SHA 全数复验，其中 680 对逐字节相同。guard 单元为空。[27 号裁定](27_l3_p_dc_ruling_and_schedule.md) · [登记读回](evidence/p-dc-20261204/registration-readback.txt) · [逐节、逐字节及重定位证据](evidence/p-dc-20261204/byte-audit.json)

| 对象 | configure 仅增 LLD | 节列表、类型、标志及大小规则 | (3) 未获准的节内容字节 | (4) 屏蔽允许字后剩余可执行差异字节 |
| --- | --- | --- | ---: | ---: |
| fftools/opt_common.o | 通过 | 通过 | 111 | 9 |
| libavcodec/version.o | 通过 | 通过 | 3 | 0 |
| libavfilter/version.o | 通过 | 通过 | 3 | 0 |
| libavformat/version.o | 通过 | 通过 | 3 | 0 |
| libavutil/version.o | 通过 | 通过 | 3 | 0 |
| libswresample/version.o | 通过 | 通过 | 3 | 0 |
| libswscale/version.o | 通过 | 通过 | 3 | 0 |

七对对象内均找到各自的完整 configure 字符串；两串全文在证据的 `configurations` 中。新串在 `--extra-ldflags` 内增加 `-fuse-ld=lld `。同名同序节逐项核对，按节内偏移比较内容，重定位需在两边都有相同的 ARM REL 类型与目标。配置节内偏移范围、获准字的新旧值、节名、类型及符号、未获准的每个字节均列在原始 JSON 中，ELF 头及节文件偏移另列。表中只计节内容。

六个 version.o 各有一个 `.debug_info` 直接值和两个 `.symtab` 字节无法由允许的重定位字覆盖。以 libavcodec 为例，`.debug_info+0x79` 的差异在指向 `.rodata.str1.1` 的 R_ARM_ABS32 字内，可放行；同节 `+0x6d` 不在该类重定位内。opt_common.o 的 111 个未获准字节分布于 `.text.show_buildconf`（9）、ARM extab（1）、`.debug_info`（3）、`.debug_frame`（1）和 `.symtab`（97）。七对均触发 (3)，其中 opt_common.o 同时触发 (4)。这些内容已足以触发停止条件。[复核程序](evidence/p-dc-20261204/audit.py) · [拒绝位置的重定位核对](evidence/p-dc-20261204/details.py)

D-a 沿用 26 号的 0 条过期或不匹配警告。D-b 和 D-d 按裁定在 D-c 停止后未执行，双向函数差异及九臂对象一致性均未取得结果。P 计时 **0/72**，技术重试 **0**，无预计完成时间；S5-REF、P-DEF 与审计数据保留。[26 号原始结果](26_l3_p_s5_ref_admission_stop.md) · [控制器终态](evidence/p-dc-20261204/controller-terminal.json)
