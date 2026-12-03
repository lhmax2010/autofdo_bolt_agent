# WORKDIR 清理续轮 · 已推送的确切路径清单

开工 2026-12-02T22:43:53-08:00，结束 2026-12-02T22:57:47-08:00。清单提交 `152f11ab664b9e77f69d1c6e2e1d67948fa47198` 已在 main 读回后，执行器才核验清单和迁移 SHA 并开始删除。本轮核实释放 **36,810,752 B（0.03 GiB）**，执行退出码 0。分区 df 还包含同机其他任务的空间变化。

上轮规则下尚未入报告的 accepted BUILD 日志另计 1,327,755,264 B，未计入本轮。既有报告、证据与索引保留原样。

| 时点 | /home 可用字节 | GiB |
| --- | ---: | ---: |
| 开工 | 435,648,483,328 | 405.73 |
| 结束 | 435,211,329,536 | 405.32 |

共核验 650 条旧路径到保留路径的 SHA 映射，其中含上轮已经保全的文件。本轮无新增证据打包。

## 执行明细

| 已验收阶段 | BUILD 绝对路径 | 已处理项 | 分配块释放 B |
| --- | --- | ---: | ---: |
| m2b-runtime-source-20261125/run-3/PGO | `/home/linhao/Toolchain/development/llvm_autofdo_bolt_agent/temp/m2b-runtime-source-20261125/run-3/roots/PGO-1795696948652551929/local/BUILD-ROOTS/scratch.aarch64.0/home/abuild/rpmbuild/BUILD` | 1,403 | 36,810,752 |

## 跳过项

| 路径 | 阶段 | 原因 |
| --- | --- | --- |
| `/home/linhao/Toolchain/development/llvm_autofdo_bolt_agent/temp/m2b-runtime-source-20261125/run-3/roots/PGOGEN-1795687082982352539/local/BUILD-ROOTS/scratch.aarch64.0/home/abuild/rpmbuild/BUILD` | m2b-runtime-source-20261125/run-3/PGOGEN | PGOGEN retention requires its frozen function/object index |

超过单次 5,000 跟踪文件的 worktree 仍保留。已登记有未提交改动的 worktree 未纳入清单。清单限于已验收的 RPi5 BUILD 余项，活跃的 M6、M2b RPi4、内核 K4b 及工具链和冻结仓库均在范围外。

执行器共记录 3 次暂停复查，使用空闲 I/O 与 nice 19，每批最多 2 GiB 和 5,000 项。

[计划](evidence/2026-12-02-manifest/delete-plan.json) · [确切路径](evidence/2026-12-02-manifest/exact-paths.jsonl) · [SHA 迁移清单](evidence/2026-12-02-manifest/migration.json) · [原始执行记录](evidence/2026-12-02-manifest/apply-results.jsonl) · [结束 df](evidence/2026-12-02-manifest/df-finish.txt)

首次执行在第一条成功 unlink 后触发 Python 日志参数重名。对照已读回的首条路径和现场，复核只有首条消失，计入 8,192 B。原日志原样入库，重启执行器使用同一份发布清单。执行结果与清单逐项相同。 [首次日志](evidence/2026-12-02-manifest/apply-initial.log) · [首条复核](evidence/2026-12-02-manifest/first-unlink-reconciliation.json)
