"""Check preserved indexes and targeted DEX invariants without rescanning methods."""

import ast
import csv
import hashlib
import json
import struct
import sys
from pathlib import Path
from zipfile import ZipFile

root = Path(sys.argv[1])
audit = Path(__file__).parent
source = root / "apk-audit"
index = root / "beta14-systematic-audit"
master = root / "AG_Master_Audit"
coverage = json.loads((audit / "COVERAGE.json").read_text())
for name, digest in coverage["expected_hashes"].items():
    assert hashlib.sha256((source / name).read_bytes()).hexdigest() == digest, name
with ZipFile(next(source.glob("*.apks"))) as z:
    for item in json.loads((index / "split_inventory.json").read_text()):
        assert hashlib.sha256(z.read(item["name"])).hexdigest() == item["sha256"]
with (index / "methods.tsv").open() as f:
    rows = {(r["dex"], r["method_index"]): r for r in csv.DictReader(f, delimiter="\t")}
codes = {
    (r["dex"], r["class"], r["method"], int(r["code_item_offset"], 16))
    for r in rows.values()
    if int(r["code_item_offset"], 16)
}
seen = set()
with (master / "method_evidence.jsonl").open() as f:
    for line in f:
        r = json.loads(line)
        assert r["id"] not in seen
        seen.add(r["id"])
        assert (r["dex"], r["class"], r["method"], int(r["offset"], 16)) in codes
with (master / "platform_call_sites.tsv").open() as f:
    sites = list(csv.DictReader(f, delimiter="\t"))
    for r in sites:
        assert (r["dex"], r["class"], r["method"], int(r["code_offset"], 16)) in codes
counts = len(rows), len(codes), len(seen), len(sites)
print("Index, executable, linked, sites", counts)
assert counts == (72835, 68602, 6376, 2048)
dex = (source / "classes.dex").read_bytes()
assert rows["classes.dex", "24085"]["code_item_offset"] == "0x407024"
assert struct.unpack_from("<BBh", dex, 0x1C4378 + 16 + 2 * 0x206) == (0x3A, 11, 23)
payload = 0x220378 + 16 + 2 * 0x46
assert struct.unpack_from("<HHI", dex, payload) == (0x300, 1, 16)
tree = ast.parse((audit.parent / "custom_components/bm7/const.py").read_text())
key = next(
    n for n in tree.body if isinstance(n, ast.Assign) and n.targets[0].id == "CRYPT_KEY"
)
assert bytes(ast.literal_eval(key.value.args[0])) == dex[payload + 8 : payload + 24]
print("Source hashes, owner links, voltage branch and HA key verified")
