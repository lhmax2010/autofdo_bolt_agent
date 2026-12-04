# K 系列主机临时目录整理

盘点限于 WORKDIR 内已完成的 K1 至 K4b 阶段。按文件系统分配大小排列，同一阶段内用 du 合并硬链接。权限不足的部分单列。镜像、profile、构建锁、日志、收据、K4c/K5a 使用的树及可识别的已引用证据保留。

| 阶段目录 | 已读取 GiB | 构建树/输入 GiB | 日志 GiB | 产物/归档 GiB | 其它 GiB | 完整盘点 |
|---|---:|---:|---:|---:|---:|---|
| `temp/kernel-afdo-k1/base-0fac5de6` | 17.057 | 12.976 | 0.003 | 3.085 | 0.993 | 部分可读，9 行诊断 |
| `temp/kernel-afdo-k0/k2c` | 14.819 | 10.872 | 0.273 | 3.672 | 0.002 | 部分可读，9 行诊断 |
| `temp/kernel-afdo-k0/k4b` | 14.513 | 14.435 | 0.077 | 0.000 | 0.001 | 是 |
| `temp/kernel-afdo-k1/k1e` | 13.463 | 9.087 | 0.181 | 2.500 | 1.695 | 部分可读，6 行诊断 |
| `temp/kernel-afdo-k0/k1f-2` | 12.581 | 9.441 | 0.078 | 2.019 | 1.044 | 部分可读，6 行诊断 |
| `temp/kernel-afdo-k0/k2b-continue` | 10.639 | 9.101 | 0.081 | 0.858 | 0.598 | 部分可读，3 行诊断 |
| `temp/kernel-afdo-k0/k3` | 6.794 | 5.541 | 0.095 | 1.154 | 0.004 | 部分可读，3 行诊断 |
| `temp/kernel-afdo-k1/kbase` | 6.536 | 2.923 | 0.002 | 2.872 | 0.739 | 部分可读，3 行诊断 |
| `temp/kernel-afdo-k1/profgen-k1b` | 2.621 | 0.071 | 0.030 | 0.000 | 2.520 | 是 |
| `temp/kernel-afdo-k0/k1f-1e` | 2.591 | 0.000 | 0.001 | 2.228 | 0.362 | 是 |
| `temp/kernel-afdo-k0/k2b` | 1.632 | 1.619 | 0.000 | 0.000 | 0.013 | 是 |
| `temp/kernel-afdo-k1/k1d-c-extra` | 1.100 | 0.002 | 0.000 | 0.067 | 1.032 | 是 |
| `temp/kernel-afdo-k0/k1f-1d` | 0.694 | 0.000 | 0.000 | 0.000 | 0.693 | 是 |
| `temp/kernel-afdo-k1/baseline-rpi4-02` | 0.293 | 0.000 | 0.001 | 0.174 | 0.118 | 是 |
| `temp/kernel-afdo-k1/k1d-a` | 0.182 | 0.000 | 0.000 | 0.042 | 0.140 | 是 |
| `temp/kernel-afdo-k0/k1f-2-resume` | 0.174 | 0.000 | 0.017 | 0.106 | 0.052 | 是 |
| `temp/kernel-afdo-k0/k2a` | 0.170 | 0.000 | 0.000 | 0.002 | 0.168 | 是 |
| `temp/kernel-afdo-k0/k1f-3` | 0.143 | 0.000 | 0.016 | 0.075 | 0.052 | 是 |
| `temp/kernel-afdo-k1/k1c-review` | 0.046 | 0.000 | 0.000 | 0.000 | 0.046 | 是 |
| `temp/kernel-afdo-k0/k1f-1b` | 0.025 | 0.000 | 0.000 | 0.000 | 0.024 | 是 |
| `temp/kernel-afdo-k1/baseline-rpi4-01` | 0.021 | 0.000 | 0.000 | 0.005 | 0.016 | 是 |
| `temp/kernel-afdo-k1/k1d-c-closeout` | 0.015 | 0.000 | 0.000 | 0.000 | 0.015 | 是 |
| `temp/kernel-afdo-k0/k1f-2-thermal` | 0.007 | 0.000 | 0.006 | 0.000 | 0.001 | 是 |
| `temp/kernel-afdo-k1/k1d-c` | 0.007 | 0.000 | 0.000 | 0.000 | 0.007 | 是 |
| `temp/kernel-afdo-k0/k1f-1c` | 0.006 | 0.000 | 0.000 | 0.000 | 0.005 | 是 |
| `temp/kernel-afdo-k0/k4a` | 0.001 | 0.000 | 0.000 | 0.000 | 0.001 | 是 |
| `temp/kernel-afdo-k0/k3c` | 0.001 | 0.000 | 0.000 | 0.000 | 0.001 | 是 |
| `temp/kernel-afdo-k1/hdmi-idle-rpi4-01` | 0.001 | 0.000 | 0.001 | 0.000 | 0.000 | 是 |

实际删除 432 个文件，按删除前分配块计 106,762,240 B。/home 可用空间从 130,209,701,888 B 到 130,088,067,072 B。共享主机的 df 差额包含其它作业的写入。

[预先发布的逐文件清单](evidence/50-weekend-cleanup/manifest.json) · [终态](evidence/50-weekend-cleanup/terminal.json)
