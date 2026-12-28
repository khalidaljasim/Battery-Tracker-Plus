"""Resolve specific event sender operands using the existing DEX boundaries."""

import csv
import re
import struct
import sys
from bisect import bisect_right
from pathlib import Path
from types import SimpleNamespace

from androguard.core.dex import DalvikPacker, LinearSweepAlgorithm

from vendor_dispatch_probe import Code


def references(d, offsets, targets):
    # Restrict decoding to bodies containing one of the requested opcode operands.
    cache = {}
    for (opcodes, index), label in targets.items():
        for m in re.finditer(
            b"(?=" + re.escape(struct.pack("<H", index)) + b")", d.data
        ):
            p = m.start() - 2
            if p < offsets[0] or p % 2 or d.data[p] not in opcodes:
                continue
            off = offsets[bisect_right(offsets, p) - 1]
            pc = (p - off - 16) // 2
            size = d.word(off + 12)
            if not 0 <= pc < size:
                continue
            if off not in cache:
                ctx = SimpleNamespace(
                    packer=DalvikPacker(d.word(40)), get_odex_format=lambda: False
                )
                code = bytearray(d.data[off + 16 : off + 16 + 2 * size])
                pos = 0
                cache[off] = set()
                for ins in LinearSweepAlgorithm.get_instructions(ctx, size, code, 0):
                    cache[off].add(pos)
                    pos += ins.get_length() // 2
                assert pos == size
            if pc in cache[off]:
                yield label, off, pc


def sites(root):
    with (root / "beta14-systematic-audit/methods.tsv").open() as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    for name in ("classes.dex", "classes2.dex"):
        d = Code(root, name)
        offsets = sorted(
            {int(r["code_item_offset"], 16) for r in rows if r["dex"] == name} - {0}
        )
        vl = (0x6E, 0x74)
        st = (0x71, 0x77)
        methods = {
            ("Lrx;", "f"): st,
            ("Lrx;", "g"): vl,
            ("Lnf;", "g"): vl,
            ("Lnf;", "h"): vl,
            ("Landroid/bluetooth/BluetoothGatt;", "writeCharacteristic"): vl,
            ("Lcom/dc/bm7_tracker/mvp/model/VersionBean;", "getVersion"): vl,
        }
        owners = {
            i for i in range(d.word(64)) if d.typename(i) in {o for o, _ in methods}
        }
        targets = {}
        for i in range(d.word(88)):
            if d.read(d.word(92) + 8 * i, "H")[0] not in owners:
                continue
            ref = d.method(i)
            if ref in methods:
                targets[methods[ref], i] = ref[0].split("/")[-1] + "." + ref[1]
        if name == "classes.dex":
            for item, pc, op in (
                (0x19A258, 0x433, 0x59),
                (0x19A258, 0x41E, 0x5C),
                (0x1B9F0C, 0x14F, 0x54),
            ):
                idx = d.ins(item, pc)[1]
                targets[(op,), idx] = d.field(idx)[0] + "." + d.field(idx)[2]
            for pc in (6, 14, 21, 28, 35, 42, 49, 56, 63, 70, 77, 84):
                idx = d.ins(0x4129DC, pc)[1]
                targets[(0x62,), idx] = d.field(idx)[2]
        for label, item, pc in references(d, offsets, targets):
            yield name, label, f"{item:x}+{pc:x}"


EXPECTED = {
    "BluetoothGatt;.writeCharacteristic": "1c19b0+71 1c1b74+32",
    "VersionBean;.getVersion": "19256c+23 1b9f0c+147 1ba8a8+67 1c2924+30c 2ac124+1b 2ac124+3f 40967c+316 40967c+329 4105b4+14 41dbb0+109 41dbb0+13d 41dbb0+16f 41dbb0+1a1 41e028+35 41e028+43 41e028+51 41e028+5f 41e5d8+bd 41e82c+1d",
    "Lnf;.g": "18e5fc+1fb 1c19b0+c5 1f77a8+2d",
    "Lnf;.h": "1c1c98+26 1c1c98+7d 1c24c4+2f 22c3b4+57c",
    "Lrx;.f": "19a258+235 19a258+3b8 19a258+3e9 19a258+4bc 1aa5fc+181 1aa5fc+193 1c2680+48 1c37c4+13 1c3804+16 1c3804+23 1c5b84+ed 1c5d78+a0 1c5ed0+44 1c5f70+1d8 1c6338+e7 1c6338+160 1f76ac+2b 1f79f4+1c",
    "Lrx;.g": "19a258+30c 1c1024+3ad 293664+12 293968+12 293c38+12 40967c+184",
    "Lbg;.f": "19a258+433 1c1e40+49 1c5754+158 4250d4+3e 4252fc+f5",
    "Lbg;.p": "19a258+468 1c2680+3d 1c6338+de 40967c+b1",
    "Lre;.j": "1ba2a8+cc 1ba2a8+1af 1ba2a8+1f5 1ba2a8+206",
    "CMD_VERSION": "1c1024+3aa",
    "CMD_UNLOCK": "19a258+3b3 19a258+3e4 1c37c4+b 1c3804+11",
    "CMD_LOCK": "1c3804+1e",
    "CMD_START_DATA": "1c5f70+1d3",
    "CMD_CHARGE_TEST_FIRST": "293664+f",
    "CMD_CHARGE_TEST_SECOND": "293968+f",
    "CMD_CHARGE_TEST_THREE": "293c38+f",
    "CMD_REAL_DATA": "19a258+230 19a258+4b7",
}


def bundle(root):
    import hashlib
    import io
    import json
    import zipfile

    source = root / "apk-audit"
    service = next(
        x["attributes"]
        for x in json.loads((source / "manifest_inventory.json").read_text())
        if x["tag"] == "service"
        and x["attributes"]["name"] == "com.dc.bm7_tracker.ble.BleService"
    )
    assert (
        service["enabled"]
        and service["stopWithTask"] == 0
        and service["foregroundServiceType"] == 24
    )
    path = next(source.glob("*.apks"))
    assert (
        hashlib.sha256(path.read_bytes()).hexdigest()
        == "353477dc9286e3e227abf0eb9b5e7cb87befbb3cc839aac4c28d9d5431d05cd2"
    )
    n = assets = libs = 0
    with zipfile.ZipFile(path) as z:
        for part in z.namelist():
            if not part.endswith(".apk"):
                continue
            n += 1
            with zipfile.ZipFile(io.BytesIO(z.read(part))) as apk:
                for entry in apk.namelist():
                    if entry == "DebugProbesKt.bin":
                        assert apk.read(entry).startswith(bytes.fromhex("cafebabe"))
                        continue
                    if entry == "assets/RegionJsonData.dat":
                        assert apk.read(entry).startswith(bytes.fromhex("aced0005"))
                    assert not entry.lower().endswith(
                        (".bin", ".hex", ".dfu", ".ota", ".s19")
                    )
                    if entry.startswith(("assets/", "res/raw/")):
                        assets += 1
                    if entry.endswith(".so"):
                        libs += 1
                        data = apk.read(entry)
                        for token in (
                            b"CMD_START_DATA",
                            b"D15503",
                            b"D15504",
                            b"CrankVoltBean",
                            b"ChargeBean",
                            b"BluetoothGatt",
                        ):
                            assert token not in data, (entry, token)
    assert (n, assets, libs) == (9, 11, 6), (n, assets, libs)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    root = Path(sys.argv[1])
    bundle(root)
    expected = [
        ("classes.dex", label, site)
        for label, sites_list in EXPECTED.items()
        for site in sites_list.split()
    ]
    assert sorted(sites(root)) == sorted(expected)
    print("PASS", len(expected), "direct references and bundle checks")
