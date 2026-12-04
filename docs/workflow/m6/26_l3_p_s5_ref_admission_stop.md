# M6 L3 · S5-REF 载荷通过，P 入场停在 ET_REL 门禁

按 25 号裁定，S5-REF 通过参照核验。P-DEF 在原冻结 M6 sysroot 的只读用户命名空间内构建成功。D 的 c 项发现 7 个未使用 guard 修正的对象 SHA 不同，P 于 2026-12-03 18:31 PST 停止，早于截止。P 正式计时 **0/72 区块**，技术重试 0，暂无预计完成时间。C5、C6 未运行，A2 保持暂停。[预先登记的裁定](25_l3_p_s5_ref_ruling.md) · [终态收据](evidence/p-s5-ref-ruling-20261204/controller-terminal.json)

## S5-REF 参照核验

原报告中安装 DSO、独立 debug ELF 和两库 `.text` 摘要对应的 16 项均一致。重新按旧、新 RPM 原件逐包核对，22 包共有 762 个载荷路径，新增 0，缺失 0，共有文件摘要差异 0。RPM 和 cpio 的全包 SHA 差异依 25 号裁定继续留档。[逐包清单核对](evidence/p-s5-ref-ruling-20261204/payload-check.json) · [原参照输出证据](evidence/p-reference-rebuild-20261203/reference-comparison.json)

## D 的 a–d

| 项目 | 结果 |
| --- | --- |
| a · 过期或不匹配警告 | 通过，0 条。构建 guard 修正列表为空。 |
| b · 已应用 profile 函数集 | 停止条件触发后未执行，双向差异数未测得。 |
| c · S5-REF 与 P-DEF 的 ET_REL | 未通过。双方各 687 个对象，路径无增减，680 个逐字节相同，7 个 SHA 不同，7 个均在 guard 范围之外。 |
| d · 九臂 ET_REL 身份 | 停止后未构建其余臂，未执行核验。 |

不同对象为 `fftools/opt_common.o` 及 `libavcodec`、`libavfilter`、`libavformat`、`libavutil`、`libswresample`、`libswscale` 的 `version.o`。两份生成的 `config.h` 仅 `FFMPEG_CONFIGURATION` 所含的 `-fuse-ld=lld` 不同。七个对象各自包含对应构建的配置字符串。逐对象 SHA 与逐节差异随附。25 号裁定要求 guard 范围外逐字节一致，本轮按该门禁停在这里。[D 原始核验](evidence/p-s5-ref-ruling-20261204/initial-d-check.json) · [配置字符串及逐节差异](evidence/p-s5-ref-ruling-20261204/et-rel-config-difference.json) · [S5-REF 对象 SHA](evidence/p-s5-ref-ruling-20261204/s5-ref-object-sha256.json) · [P-DEF 对象 SHA](evidence/p-s5-ref-ruling-20261204/pdef-object-sha256.json)

S5-REF 与 P-DEF 两份构建树、对象和审计资料保留在 23 号报告指定的 WORKDIR 路径。未调用 sudo，未取板，未修补或重新训练。Git 交付只含文本证据。磁盘状况见停点读回。[P-DEF 构建输入](evidence/p-s5-ref-ruling-20261204/pdef-inputs.json) · [停点磁盘](evidence/p-s5-ref-ruling-20261204/df.txt)
