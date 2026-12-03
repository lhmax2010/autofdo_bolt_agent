"""Bind a new P1 session to the published prefix of accepted Williams blocks."""
from hashlib import sha256
import json
from pathlib import Path


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def verify_prefix(manifest, parameters, workspace, family_name="P1"):
    published = json.loads(manifest.read_text())
    assert digest(parameters) == published["parameters_sha256"]
    family = json.loads(parameters.read_text())["williams"]["families"][family_name]
    schedule = [(stratum["session"], stratum["installation_assignment"], row)
                for stratum in family["strata"] for row in stratum["sequences"]]
    records = published["blocks"]
    assert published["verified_blocks"] == len(records) <= len(schedule) == family["n"]
    for number, (record, expected) in enumerate(zip(records, schedule), 1):
        result = Path(record["result"]).resolve(strict=True)
        assert result.is_relative_to(workspace) and result.name == "result.json"
        assert digest(result) == record["result_sha256"]
        block = json.loads(result.read_text())
        assert block["block"] == number == record["block"]
        assert (block["session"], block["stratum"], block["order"]) == expected
        assert len(block["rounds"]) == len(expected[2]) * 3
        rounds = result.parent / f"try-{block['try_index']}"
        receipt = rounds / "verified-pull.json"
        assert digest(receipt) == record["pull_receipt_sha256"]
        transport = json.loads(receipt.read_text())
        assert digest(rounds / "block.tar") == transport["tar_sha256"] == record["archive_sha256"]
        assert {file.name: digest(file) for file in (rounds / "rounds").iterdir()} == transport["members"]
        for scenario in ("tos1", "tos60", "sintel"):
            rows = [row for row in block["rounds"] if row["scenario"] == scenario]
            assert [row["arm"] for row in rows] == expected[2]
            assert all((row["fault_around_bytes"], row["read_ahead_kb"]) == (4096, 128)
                       and row["elapsed_ns"] > 0 for row in rows)
    return records


def stage(manifest, parameters, workspace, case, family_name="P1"):
    records = verify_prefix(manifest, parameters, workspace, family_name)
    case.mkdir()
    for record in records:
        source = Path(record["result"]).parent
        (case / f"block-{record['block']:03}").symlink_to(source, target_is_directory=True)
    return len(records)
