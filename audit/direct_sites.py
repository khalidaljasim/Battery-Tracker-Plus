"""Targeted DEX operand lookup for vendor and crank call sites.

Use saved item boundaries, then cross-check candidate PCs against instructions.
No class traversal, whole-app decoding or assumptions about reflective dispatch.
"""

import csv
import hashlib
import json
import re
import struct
import sys
from bisect import bisect_right
from pathlib import Path
from types import SimpleNamespace

from androguard.core.dex import DalvikPacker, LinearSweepAlgorithm

ROOT = Path(sys.argv[1])
API = b"Lcom/dc/bm7_tracker/retrifit/ApiStores;"
CRANK = b"Lcom/dc/bm7_tracker/db/dao/CrankDao;"
HASHES = json.loads(Path(__file__).with_name("COVERAGE.json").read_text())[
    "expected_hashes"
]


def find(data, offsets):
    def word(pos):
        return struct.unpack_from("<I", data, pos)[0]

    def name(index):
        pos = word(word(60) + 4 * index)
        while data[pos] & 128:
            pos += 1
        return data[pos + 1 : data.index(b"\0", pos + 1)]

    owners = {
        i for i in range(word(64)) if name(word(word(68) + 4 * i)) in (API, CRANK)
    }
    targets = {}
    for index in range(word(88)):
        owner, _, method = struct.unpack_from("<HHI", data, word(92) + 8 * index)
        if owner not in owners:
            continue
        interface = name(word(word(68) + 4 * owner)) == API
        if interface or name(method) == b"hasSameTime":
            targets[index] = (
                name(method).decode(),
                (0x72, 0x78) if interface else (0x6E, 0x74),
            )
    boundaries = {}

    def matches(off, pc):
        if off not in boundaries:
            n = word(off + 12)
            code = bytearray(data[off + 16 : off + 16 + 2 * n])
            context = SimpleNamespace(
                packer=DalvikPacker(word(40)), get_odex_format=lambda: False
            )
            positions = {}
            pos = 0
            for instr in LinearSweepAlgorithm.get_instructions(context, n, code, 0):
                positions[pos] = instr.get_name()
                pos += instr.get_length() // 2
            assert pos == n
            boundaries[off] = positions
        if pc not in boundaries[off]:
            start = max(i for i in boundaries[off] if i < pc)
            print(
                f"Excluded interior operand {off:x}+{pc:04x} within {start:04x} {boundaries[off][start]}"
            )
            return False
        return True

    sites = {label: [] for label, _ in targets.values()}
    for idx, (label, opcodes) in targets.items():
        operand = struct.pack("<H", idx)
        for match in re.finditer(b"(?=" + re.escape(operand) + b")", data):
            p = match.start() - 2
            if p < offsets[0] or p % 2 or data[p] not in opcodes:
                continue
            off = offsets[bisect_right(offsets, p) - 1]
            pc = (p - off - 16) // 2
            if 0 <= pc and pc + 3 <= word(off + 12) and matches(off, pc):
                sites[label].append(f"{off:x}+{pc:04x}")
    return sites


with (ROOT / "beta14-systematic-audit/methods.tsv").open() as f:
    rows = list(csv.DictReader(f, delimiter="\t"))
for dex in ("classes.dex", "classes2.dex"):
    data = (ROOT / "apk-audit" / dex).read_bytes()
    assert hashlib.sha256(data).hexdigest() == HASHES[dex]
    offsets = sorted(
        {int(r["code_item_offset"], 16) for r in rows if r["dex"] == dex} - {0}
    )
    sites = find(data, offsets)
    print(dex, len(sites), sum(map(len, sites.values())))
    for method, pcs in sorted(sites.items()):
        print(method, *pcs)
    if dex == "classes.dex":
        workflow = json.loads(
            (ROOT / "beta14-systematic-audit/workflow_register.json").read_text()
        )
        expected = {
            a["method"]: sorted(
                f"{int(off, 16):x}+{pc:04x}"
                for _, _, off, pc in a["direct_invoke_sites"]
            )
            for a in workflow["api"]
        }
        assert sites.pop("hasSameTime") == []
        assert {k: sorted(v) for k, v in sites.items()} == expected
        print(
            "Matched saved vendor register",
            len(expected),
            "declarations,",
            sum(bool(v) for v in sites.values()),
            "directly called methods",
        )
    else:
        assert not sites
