# M6 A3 · AutoFDO 布局冲突与修正臂登记

A3 取代已暂停的 A2。P 的入场及联合实验族暂停。A3 使用固定的 A-DEF ARM Thumb-2 三库对象和 AutoFDO 编译 profile，仅重链接。每个臂采用相同冻结 `llvm-strip --strip-unneeded`。A-DEF 的未剥离默认重链逐字节匹配历史参考，基础运行时本轮用相同剥离命令生成。带宽、链接器、逐对象封存及逐臂布局回执均入档。[封存对象](../../shared/orderfile_joint/20261204/manifest.json) · [布局和 profile 证据](evidence/a3-20261204/host-gates.json)

| 臂 | 链接输入与差异 |
| --- | --- |
| A-DEF | 原 LLD 默认调用图排序。 |
| A-OF | 原封存的 C_A 匹配入口名单。 |
| A-OFH | 原封存 OFH，热阈值 2，三库从原 OF 移除 56/0/11 个名称。 |
| A-TL | 原封存的非匹配时序 PGO 名单。 |
| A-TLM | C_A 顺序转换为时序 profile，`llvm-profdata order` 生成名单，LLD 使用 `--symbol-ordering-file` 并保留调用图回填。 |
| A-BPM | 与 TLM 同一时序 profdata，用 `--irpgo-profile` 和 `--bp-startup-sort=function`。 |

转换函数首先核对 Thumb LR 的调用点公式，按采集提供方与运行边界读取每轮首次序列。匹配发布 ELF 时优先使用完整 linkage 名，只有规范名唯一时换为发布拼写。歧义、缺失和截断在准入证据中登记。十轮分别保留为十条 trace，等权重。profile 中的零计数记录仅用于 LLVM 序列表的名称绑定。转换脚本和最小测试已推送为 `74ffb6e9888823cdf977ba73fab82951a8ac809b`。每库文本、indexed profdata、TLM 和既有名单用 SHA 固定。[转换及测试](evidence/a3-20261204/source/a3_temporal.py) · [实际序列和 SHA](evidence/a3-20261204/host-gates.json)

准入以 Map 的启动输入段及已解析函数范围并集核对，两修正臂各库需达到 A-OF 的 99%。BPM 另外核对 LLD 的 startup section 计数和字节。每臂读取封存响应和相同对象，绑定 ToS、Sintel、稳态 oracle 的原摘要与 provider 路径。若修正臂在 21:30 PST 前无法通过，移除该臂并按最终臂集封存完整 Williams 周期。最终计时臂和排除原因以参数与门禁文件为准。[Map 前缀核验](evidence/a3-20261204/startup-prefix-map-audit.json) · [板上 oracle 与臂集](evidence/a3-20261204/board-gates.json)

每区块按同一 Williams 顺序完成三个场景。启动主终点为 ToS 首帧，次要终点为 Sintel 未训练输入流复制（60 个包）。没有 ToS 60 帧计时。按 A 族使用私有 inode、热输入和非目标依赖、逐目标 DSO 冷页核验，使用同一单调计时器。稳态使用 M1 的完整 ToS GStreamer 单解码线程基准，计时前每臂两次预热。因冷启动与稳态同区块，稳态计时前逐轮重验热媒体和三库页，避免上一场景的冷态驱逐进入稳态窗口。稳态解码后采集三库 mincore。平台保持 fault-around 4096 B、read-ahead 128 KiB 和原 schedutil。频率作为观察数据，沿用温度、欠压和遥测缺口检查。PMU 不纳入本轮，未在启动登记前完成仅用户态继承计数包装器验证。[部署、时间戳和原值终态](evidence/a3-20261204/preflight-final-state.json) · [计时脚本](evidence/a3-20261204/source/round.sh)

按种子 20261204 使用 A 族的四层，即会话 one/two × 位置 ab/ba，在每层保持完整平衡周期，四层轮转。六臂时每周期六序列，区块是分析单元。分析完成至少两个完整周期且至少 12 区块时运行。03:00 PST 后不开新区块，已开始区块收尾并保存，分析只使用截止前核验完成的完整周期。间断从最后一个验收区块续跑，连续两次异常退出停止。计划与参数的远端读回发生在任何计时前。[固定区块计划](evidence/a3-20261204/parameters.json)

每场景拟合对数墙钟的联合模型，包含臂、分类位置和区块固定效应。六个主对比均用 99.1667% 双侧 t 区间。C1、C2 的稳态损失为下界大于零，非劣为上界低于 +1%。C3 的启动等价需整个区间落入 ±3%。C4 的启动判定为等价或整个区间低于 −3%。C5 的启动更快需上界低于 −3%。C6 的稳态非劣需上界低于 +1%。完成度不足时只报告完整周期的描述性结果。遥测失衡或标记区块超过 20% 时，将相应判定封顶为不确定。[分析脚本](evidence/a3-20261204/source/analyze.py)
