"""Read an E1 journal after its process exits, including signal termination."""
import json
from pathlib import Path
import struct
import sys

HEADER = struct.Struct('<8sIIII')
ROW = struct.Struct('<IIQQ64s')


def read_trace(path):
    with Path(path).open('rb') as stream:
        magic, cap, size, count, dropped = HEADER.unpack(stream.read(HEADER.size))
        if (magic, size, cap) != (b'M6E1LR1\0', ROW.size, 131072) or count > cap:
            raise ValueError('Invalid E1 header')
        rows, incomplete = [], []
        for index in range(count):
            committed, length, offset, bias, identity = ROW.unpack(stream.read(size))
            if committed != 1:
                incomplete.append(index)
                continue
            if length > len(identity):
                raise ValueError('Invalid build ID')
            rows.append(dict(sequence=index, build_id=identity[:length].hex(),
                             relative_lr=offset, load_bias=bias))
    return dict(count=count, dropped=dropped, incomplete=incomplete, rows=rows)


if __name__ == '__main__':
    print(json.dumps(read_trace(sys.argv[1])))
