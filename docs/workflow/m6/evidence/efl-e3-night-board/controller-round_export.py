"""Export verified observations only at the A/A registration or formal reporting boundary."""
import csv
import hashlib
import json
from pathlib import Path

def export_verified_rounds(campaign, mode, output):
    receipts = sorted((campaign / 'state' / mode).glob('*.json'))
    fields = ('block', 'cycle', 'position', 'arm', 'scene', 'mode', 'elapsed_ns',
              'cycles', 'instructions', 'oracle', 'retry', 'cold_zero', 'cold_count',
              'board_kib', 'board_inodes', 'wall_seconds', 'archive_sha256', 'complete_cycle')
    cycle_blocks = len(receipts) // 6 * 6
    with output.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, delimiter='\t',lineterminator='\n')
        writer.writeheader()
        for index, path in enumerate(receipts, 1):
            receipt = json.loads(path.read_text())
            raw = Path(receipt['file']).read_bytes()
            if receipt['block'] != index or hashlib.sha256(raw).hexdigest() != receipt['sha256']:
                raise ValueError(f'block receipt mismatch: {path}')
            for row in json.loads(raw):
                values = {field: row[field] for field in fields if field in row}
                values.update(cycle=receipt['cycle'], archive_sha256=row['archive']['archive_sha256'],
                              complete_cycle=int(index <= cycle_blocks))
                writer.writerow(values)
