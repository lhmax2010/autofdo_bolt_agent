"""Independently bind accepted live blocks and their handoffs to a resumable receipt."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys


def read(path):
    return json.loads(path.read_text())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


run, family, output = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
plan = read(run / "job.json")["parameters"]
parameters = Path(plan["path"])
assert digest(parameters) == plan["sha256"]
schedule = read(parameters)["williams"]["families"][family]
rows = [(group["session"], group["installation_assignment"], row)
        for group in schedule["strata"] for row in group["sequences"]]
case = run / "board-measure" / f"measure-{family}"
accepted = sorted(case.glob("block-*/result.json"))
if not accepted and family == "P1":
    accepted = [Path(item["result"]) for item in read(run/"resume-prefix.json")["blocks"]]
assert len(accepted) <= len(rows) == schedule["n"]
telemetry = Counter()
blocks = []
for ordinal, (path, expected) in enumerate(zip(accepted, rows), 1):
    record = read(path)
    assert record["block"] == ordinal
    assert (record["session"], record["stratum"], record["order"]) == expected
    assert len(record["rounds"]) == len(expected[-1])*3
    for scenario in ("tos1", "tos60", "sintel"):
        selected = [row for row in record["rounds"] if row["scenario"] == scenario]
        assert [row["arm"] for row in selected] == expected[-1]
        for row in selected:
            assert (row["fault_around_bytes"], row["read_ahead_kb"]) == (4096,128)
            assert row["elapsed_ns"] > 0 and all(value > 0 for value in row["counters"].values())
            telemetry[row["telemetry"]["classification"]] += 1
    attempt = path.parent / f"try-{record['try_index']}"
    receipt = attempt / "verified-pull.json"
    transport = read(receipt)
    assert digest(attempt / "block.tar") == transport["tar_sha256"]
    assert {file.name: digest(file) for file in (attempt / "rounds").iterdir()} == transport["members"]
    lock = read(path.parent/'board-handoff.json')
    blocks.append(dict(block=ordinal, result=str(path.resolve()), result_sha256=digest(path),
                       sequence=expected[-1], pulled_files=len(transport["members"]),
                       archive_sha256=transport["tar_sha256"], pull_receipt_sha256=digest(receipt),
                       technical_retry=record["try_index"]-1, board_held=lock["acquired"],
                       board_released=lock["released"]))

gap_seconds = []
for left, right in zip(blocks, blocks[1:]):
    gap_seconds.append(dict(after=left["block"], before=right["block"],
                            from_epoch=left["board_released"], until_epoch=right["board_held"],
                            seconds=right["board_held"]-left["board_released"]))
output.write_text(json.dumps(dict(family=family, parameters_sha256=plan["sha256"],
    sealed_blocks=len(rows), verified_blocks=len(blocks), verified_rounds=sum(telemetry.values()),
    telemetry=telemetry, blocks=blocks, interblock_handoffs=gap_seconds), indent=2)+"\n")
print(f'{family}: {len(blocks)}/{len(rows)} blocks; {sum(telemetry.values())} timing rounds, '
      f'{sum(row["pulled_files"] for row in blocks)} pulled files')
