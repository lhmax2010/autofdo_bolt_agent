from pipeline import *
def main():
 while not (D/'state/prep-passed.json').exists():
  cutoff()
  # The board worker records the first decisive scientific or resource gate.
  # A missing utility or a transport error can be diagnosed from its terminal
  # receipt while keeping the future final report available.
  signed=D/'state/prep-stop-confirmed.json'
  if signed.exists():
   publish_outcome(load(signed)['reason']);return
  time.sleep(3)
 while not (D/'board/prep/terminal-board.json').is_file():time.sleep(1)
 for attempt in (1,2):
  completed=subprocess.run([sys.executable,'-Bu',D/'code/pipeline.py'])
  if completed.returncode==0:return
  if (D/'state/technical-exit.json').exists():
   rec=load(D/'state/technical-exit.json')
   write(D/'state'/f'preformal-technical-{attempt}.json',rec)
  if attempt==1:time.sleep(60)
 publish_outcome('正式计时前准备控制器连续两次技术退出；详见终态收据。')
if __name__=='__main__':main()
