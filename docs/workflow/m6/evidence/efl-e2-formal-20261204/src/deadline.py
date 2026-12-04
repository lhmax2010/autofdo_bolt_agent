from pipeline import *
# Independent final-publication fallback if an external lock or crashed service
# prevents the ordinary control path from issuing its terminal receipt.
while time.time()<CUT+600:
 if (D/'state/reported.json').exists():sys.exit(0)
 time.sleep(min(30,max(0,CUT+600-time.time())))
while not (D/'state/reported.json').exists():
 try:
  reason='06:00 PST 已封口。独立截止控制器按已完整核验的区块出具报告。'
  if not (D/'state/pipeline-stop.json').exists():
   write(D/'state/pipeline-stop.json',dict(time=now(),reason=reason,stage=load(D/'state/progress.json')))
  publish_outcome(reason)
 except Exception:
  traceback.print_exc()
  if time.time()>CUT+6500:raise
  time.sleep(30)
