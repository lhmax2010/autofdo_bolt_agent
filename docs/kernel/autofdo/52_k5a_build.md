# K5a 更新内核与旧 GCOV profile

本轮状态 **STOP**。起始 2026-12-08T02:22:08.953-08:00，结束 2026-12-08T02:22:09.118-08:00。

在 6.12.87 上以相同的十项内建配置比较无 profile 与原 GCOV profile。稳定补丁涉及 687 个文件、1,194 个可识别的函数位置、2/2,151 个直接编辑的旧训练根（copy_process、taskstats_exit）。[内建清单](evidence/52-k5a/builtins.json) · [配置展开](evidence/52-k5a-preview/receipt.json)

首次取得独占锁时，可用内存 18.18 GiB，/home 可用 134.23 GiB，I/O full avg60 47.37%。作业内存上限 6 GiB，nice 19，idle I/O。


停止于 admission。原因 RuntimeError('private mount: Operation not permitted\n')。缺少完整构建收据的项目保持未验证。

[门禁读数](evidence/52-k5a-dec08/admissions.jsonl) · [终态收据](evidence/52-k5a-dec08/terminal.json)
