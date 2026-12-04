"""Read after process termination. A valid render and a clean exit are both required."""
import json
from pathlib import Path
import struct
import sys

def read(path, exit_code):
    magic,pid,res,start,end,complete,_ = struct.unpack('<IIQQQII',Path(path).read_bytes())
    if magic != 0x45314631 or not pid or not res or not start or complete != 1 or end < start or exit_code != 0:
        raise ValueError('incomplete frame or abnormal exit')
    return dict(pid=pid,clock='CLOCK_MONOTONIC',resolution_ns=res,start_ns=start,end_ns=end,elapsed_ns=end-start)

if __name__ == '__main__':
    print(json.dumps(read(sys.argv[1],int(sys.argv[2]))))
