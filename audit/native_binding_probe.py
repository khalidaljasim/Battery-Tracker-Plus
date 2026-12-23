"""Offline evidence gate and targeted ARM64 JNI binding checks. Never load an ELF."""

import hashlib
import io
import json
import re
import struct
import sys
import zipfile
from pathlib import Path

from vendor_contract_probe import API, ROOT, Dex


def gates(dex):
    ledger = json.loads((ROOT / "AUDIT_TASKS.json").read_text())
    groups = json.loads((ROOT / "COVERAGE.json").read_text())["phase3"]["groups"]
    ids = [key for group in groups.values() for key in group]
    contracts = re.findall(
        r"^\| (api-\d+) \| (\d+) \| (\w+) \|",
        (ROOT / "PHASE_3.md").read_text(),
        re.MULTILINE,
    )
    assert len(ids) == len(set(ids)) == len(contracts)
    rows = {row["id"]: row for row in ledger if row["status"] == "partial"}
    assert set(ids) == set(rows) == {key for key, _, _ in contracts}
    for key, index, name in contracts:
        assert rows[key]["apk_reference"] == name
        assert rows[key]["blocked_on_evidence"].strip()
        assert dex.method(int(index)) == (API, name)
    print(
        len(rows), "partial rows with explicit evidence gates in", len(groups), "groups"
    )


def declarations(dex, ordinal):
    base = dex.word(100) + 32 * ordinal
    owner = dex.typename(dex.word(base))
    pos = dex.word(base + 24)
    counts = []
    for _ in range(4):
        pos, number = dex.leb(pos)
        counts.append(number)
    for _ in range(2 * sum(counts[:2])):
        pos, _ = dex.leb(pos)
    for count in counts[2:]:
        index = 0
        for _ in range(count):
            pos, delta = dex.leb(pos)
            pos, flags = dex.leb(pos)
            pos, offset = dex.leb(pos)
            index += delta
            if flags & 0x100:
                cls, name = dex.method(index)
                assert cls == owner and not offset
                yield owner[1:-1], name, index


def signature(dex, index):
    proto = dex.read(dex.word(92) + 8 * index + 2, "H")[0]
    _, result, args = dex.read(dex.word(76) + 12 * proto, "III")
    types = dex.read(args + 4, str(dex.word(args)) + "H") if args else ()
    return "(" + "".join(map(dex.typename, types)) + ")" + dex.typename(result)


def webp(dex, data, methods):
    # Pinned ELF .rela.dyn, R_AARCH64_RELATIVE. The string VAs equal file offsets.
    rel = {
        a: v
        for a, i, v in struct.iter_unpack("<QQq", data[0x7E08:0x114C8])
        if i == 1027
    }
    groups = [("WebpImage", 5), ("WebpFrame", 3), ("WebpBitmapFactory", 2)]
    slot = 0x794B0
    for owner, count in groups:
        expected = {
            (name, signature(dex, index))
            for cls, name, index in methods
            if cls.endswith("/" + owner)
        }
        assert len(expected) == count
        for _ in range(count):
            fields = []
            for pos in [slot, slot + 8]:
                addr = rel[pos]
                assert 0x12620 <= addr < 0x18204
                fields.append(data[addr : data.index(0, addr)].decode("ascii"))
            expected.remove(tuple(fields))
            assert 0x212A0 <= rel[slot + 16] < 0x6CBA0
            slot += 24
        assert not expected


def exports(data):
    assert (
        data[:6] == b"\x7fELF\x02\x01" and struct.unpack_from("<H", data, 18)[0] == 183
    )
    start = struct.unpack_from("<Q", data, 40)[0]
    size, count = struct.unpack_from("<HH", data, 58)
    sections = [
        struct.unpack_from("<IIQQQQIIQQ", data, start + i * size) for i in range(count)
    ]
    for section in sections:
        if section[1] != 11:
            continue
        strings = sections[section[6]][4]
        for pos in range(section[4], section[4] + section[5], section[9]):
            name, info, visibility, index = struct.unpack_from("<IBBH", data, pos)
            if index and info >> 4 and visibility & 3 in (0, 3):
                offset = strings + name
                yield data[offset : data.index(b"\0", offset)].decode("ascii")


def run(source):
    dex = Dex(source, "classes.dex")
    gates(dex)
    targets = {
        "avif_android": (8752,),
        "barhopper_v3": (6105,),
        "glide-webp": (2611, 2612, 2614),
        "image_processing_util_jni": (797,),
        "surface_util_jni": (1200,),
        "umeng-spy": (7524,),
    }
    path = next((source / "apk-audit").glob("*.apks"))
    assert (
        hashlib.sha256(path.read_bytes()).hexdigest()
        == "353477dc9286e3e227abf0eb9b5e7cb87befbb3cc839aac4c28d9d5431d05cd2"
    )
    with zipfile.ZipFile(path) as bundle:
        split = bundle.read("split_config.arm64_v8a.apk")
    with zipfile.ZipFile(io.BytesIO(split)) as apk:
        assert {p for p in apk.namelist() if p.endswith(".so")} == {
            f"lib/arm64-v8a/lib{name}.so" for name in targets
        }
        for lib, ordinals in targets.items():
            data = apk.read(f"lib/arm64-v8a/lib{lib}.so")
            symbols = set(exports(data))
            java = {name for name in symbols if name.startswith("Java_")}
            methods = [row for i in ordinals for row in declarations(dex, i)]
            expected = {
                "Java_" + cls.replace("/", "_") + "_" + name for cls, name, _ in methods
            }
            print(
                lib,
                len(methods),
                "native declarations,",
                len(java),
                "Java exports",
                "JNI_OnLoad" if "JNI_OnLoad" in symbols else "",
            )
            if lib == "glide-webp":
                assert not java and "JNI_OnLoad" in symbols
                webp(dex, data, methods)
                for cls, name, _ in methods:
                    assert (
                        cls.encode() + b"\0" in data and name.encode() + b"\0" in data
                    )
            else:
                extra = set()
                if lib == "barhopper_v3":
                    extra = {
                        "Java_com_google_android_libraries_barhopper_BarhopperV3_"
                        + name
                        for name in (
                            "createNative",
                            "recognizeStridedNative",
                            "recognizeStridedBufferNative",
                        )
                    }
                assert java and java - expected == extra and expected <= java


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    run(Path(sys.argv[1]))
