from config import *
from statistics import mean
import math,subprocess,sys,random
def materialize():
 # Use the exact frozen M6 model with its two local dependencies.
 package=D/'model/afdo_wf';package.mkdir(exist_ok=True,parents=True)
 revision=subprocess.check_output(['git','-C',WT,'rev-parse','d413d5cf^{commit}'],text=True).strip()
 for name in ('common','stats','layout_inference'):
  dst=package/(name+'.py')
  data=subprocess.check_output(['git','-C',WT,'show',revision+':workflow/afdo_wf/'+name+'.py'])
  if not dst.exists():dst.write_bytes(data)
  assert dst.read_bytes()==data
 sys.path.insert(0,str(package.parent))
 return revision
revision=materialize()
from afdo_wf.layout_inference import JointFit,launch_power
contrasts=[('TLM-ALL','OF-1'),('TLM-ALL','OF-ALL'),('OF-ALL','OF-1')]
def schedule():
 scenes=load(EV/'scenes.json');aa=load(EV/'aa.json');sd=math.sqrt(aa['primary_paired_log_variance'])
 power={n:launch_power(n,4,sd,0.05/3) for n in (16,32)}
 n=next((k for k,p in power.items() if min(p['superiority'],p['equivalence'])>=.80),32)
 blocks=[];rng=random.Random(20261204)
 cycle_orders=[]
 for c in range(n//4):
  rows=list(range(4));rng.shuffle(rows);cycle_orders.append(rows)
 for idx in range(n):
  cycle,row=divmod(idx,4);session=cycle%2;placement=cycle//2%2
  labels=[ARMS[(x+cycle_orders[cycle][row])%4] for x in (0,1,3,2)]
  rotation=(idx+cycle)%8
  case=list(scenes['selected']);ordered=case[rotation:]+case[:rotation]
  blocks.append(dict(block=idx+1,cycle=cycle+1,session=session+1,placement=placement+1,arms=labels,scenes=ordered))
 return dict(blocks=blocks,N=n,williams_row_seed=20261204,model_commit=revision,power=power,alpha=0.05/3,primary=contrasts,train=scenes['train'],hold=scenes['hold'],module_paths=scenes['system_efl'],cutoff= datetime.fromtimestamp(CUT,ZONE).isoformat())
def register():
 p=schedule();write(EV/'schedule.json',p)
 aa=load(EV/'aa.json');lic=load(EV/'lists.json');s=load(EV/'scenes.json')
 text=f"""# 35 · EFL E2 多场景正式实验登记

登记时间 {now()}。本登记在四臂板上门禁通过后、第一份正式计时收据产生前推送。完整设计、逐场景模块路径和全部列表摘要见随附证据。

训练场景依次为 {', '.join(s['train'])}。留出场景为 {', '.join(s['hold'])}。OF-1 预先指定 Button，OF-ALL 使用全部六个训练场景，两臂调用同一份 Chromium 合并器。TLM-ALL 将同批训练轨迹写成 LLVM temporal profile 并调用 llvm-profdata order。按提供 DSO 处理 Thumb 返回地址，剔除歧义绑定。逐库列表、profile SHA 及覆盖见 lists.json。三臂列表分别覆盖 {lic['totals']} 字节。可下载 [OF-1](evidence/efl-e2-formal-20261204/symbol-lists/OF-1.tsv)、[OF-ALL](evidence/efl-e2-formal-20261204/symbol-lists/OF-ALL.tsv) 和 [TLM-ALL](evidence/efl-e2-formal-20261204/symbol-lists/TLM-ALL.tsv)。

八个窗口逐个复核 /proc/self/maps。系统模块的逐文件 SHA-256 为 {s['system_sha256']}。ecore_wl2.c 先枚举编译时的 PACKAGE_LIB_DIR/ecore_wl2/engines，再枚举 ECORE_WL2_SURFACE_MODULE_DIR，后者只增加路径。四臂均须映射同一系统文件，其余私有对象按各臂清单核验。冷态控制覆盖各臂私有 DSO 和模块，系统模块保持平台状态。

A/A 共 {aa['blocks']} 个区块。六场景等权配对对数方差为 {aa['primary_paired_log_variance']:.9g}。按四个会话与位置组合各一个完整四行周期向上取整，以两项设计功效均达到 80% 为目标，最高 32 区块。本次 N = {p['N']}。每周期的四行顺序以固定随机种子 20261204 打乱。每周期用一个实际新部署的私有目录及全新 inode，并按两个安装位置顺序分配四臂。每个会话重新建立控制进程并记录平台断言。

主终点从 exec 前 CLOCK_MONOTONIC 时间戳到目标窗口首次 Evas render-post。区块内对六个训练场景的 log 时间等权平均，再以区块截距及臂、顺位项拟合 M6 联合 t 模型。主要对比依次为 TLM-ALL / OF-1、TLM-ALL / OF-ALL、OF-ALL / OF-1。双侧置信水平 98.3333%，判等界 ±3%，区间完全低于 −3% 或高于 +3% 分别判实用加快或变慢，否则按区间判等价或不确定。两个留出场景各自单列。正式稳态每轮先核对私有 ELF 页清零，运行同一离屏场景，预热 12 帧，再记录固定像素内容的 120 帧墙钟，另与 DEF 比较，+1% 非劣界；记录文件尺寸、.text 和稳态后 mincore 驻留页。负数表示耗时下降。

正式试验只接收平台断言、冷态核验、模块映射、首帧/像素 oracle、回拉校验通过的轮次。每轮最多一次技术重试。主机空间、板空间及 inode 不达标即停。异常控制器从最后核验区块续跑，连续两次异常退出停。2026-12-05 06:00 PST 封口，截止时只分析已经完成的完整四区块周期，少于两个周期只描述。封口前只做健康检查。

[场景与系统模块](evidence/efl-e2-formal-20261204/scenes.json) · [A/A](evidence/efl-e2-formal-20261204/aa.json) · [列表](evidence/efl-e2-formal-20261204/lists.json) · [四臂门禁](evidence/efl-e2-formal-20261204/board-gates.json) · [Williams 序列与功效](evidence/efl-e2-formal-20261204/schedule.json)
"""
 (D/'publication/35_efl_e2_registration.md').write_text(text)
def publish(label):
 subprocess.run([sys.executable,str(D/'publish.py'),label],check=True)
