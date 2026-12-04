"""Recheck an A3 archive and its extracted members against the pull receipt."""
import json

from afdo_wf.common import require, sha256
from afdo_wf.layout_archive import relative


def verify_block_archive(directory, name):
    receipt = directory / f"{name}-verified-pull.json"
    proof = json.loads(receipt.read_text())
    require(sha256(directory / f"{name}.tar") == proof["archive_sha256"], "A3 archive SHA differs")
    extracted = directory / name
    for member, identity in proof["members"].items():
        require(relative(member) == member, "A3 member path is not normalized")
        path = extracted / member
        require(path.resolve().is_relative_to(extracted.resolve()), "A3 member is outside its extraction root")
        if identity["type"] == "f":
            require(path.is_file() and not path.is_symlink() and sha256(path) == identity["sha256"],
                    f"A3 member SHA differs for {member}")
        elif identity["type"] == "d":
            require(path.is_dir() and not path.is_symlink(), f"A3 member directory differs for {member}")
        else:
            require(identity["type"] == "l" and not path.exists() and not path.is_symlink(),
                    f"A3 archived symlink was unexpectedly materialized for {member}")
    return sha256(receipt)
