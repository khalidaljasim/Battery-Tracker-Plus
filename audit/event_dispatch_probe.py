"""Replay the BusUtils binding checks on the pinned DEX without launching Android."""

import json
import sys
from pathlib import Path

from subscriber_probe import registers
from vendor_dispatch_probe import Code

UTIL = "com/blankj/utilcode/util/"
BUS = UTIL + "BusUtils"
REFLECT = UTIL + "ReflectUtils"


def check(root):
    d = Code(root, "classes.dex")
    d.call(0x3D7FC4, 5, "java/util/concurrent/ConcurrentHashMap", "<init>")
    d.call(0x3D7FC4, 0x1F, BUS, "init")
    assert d.word(0x3D81D8 + 12) == 1 and d.ins(0x3D81D8, 0, "H") == (14,)
    assert d.ins(0x3D7FC4, 8)[1] == d.ins(0x3D887C, 0)[1] == d.ins(0x3D8494, 0)[1]
    d.call(0x3D88C8, 13, BUS, "registerBus")
    d.call(0x3D887C, 0x11, "java/util/Map", "put")
    d.call(0x3D887C, 0x19, "java/util/List", "add")
    d.call(0x3D8494, 2, "java/util/Map", "get")
    assert d.ins(0x3D8494, 8) == (0x39, 0x28)
    assert d.ins(0x3D8494, 0x2F, "H") == (14,)
    d.call(0x3D8494, 0x40, BUS, "invokeBus")
    d.call(0x3D8208, 4, BUS, "getMethodByBusInfo")
    for pc in (0x13, 0x2C):
        d.call(0x3D7F0C, pc, "java/lang/Class", "getDeclaredMethod")
    assert d.ins(0x3D8208, 10, "H") == (14,)
    field = d.ins(0x3D8208, 11)[1]
    assert d.field(field)[2] == "method"
    d.call(0x3D8208, 13, BUS, "invokeMethod")
    d.call(0x3D82F0, 0x51, "java/lang/Runnable", "run")
    d.call(0x3D82F0, 0x5D, UTIL + "ThreadUtils", "runOnUiThread")
    d.call(0x3D865C, 0x29, "java/util/Set", "addAll")
    d.call(0x3D865C, 0x51, BUS, "invokeBuses")
    for pc, call in [(0x12, 0x15), (0x27, 0x2D)]:
        assert d.ins(0x3D823C, pc)[1] == field
        d.call(0x3D823C, call, "java/lang/reflect/Method", "invoke")
    assert d.ins(0x3D823C, 0x14, "H") == (0x12,)
    assert d.ins(0x3D823C, 0x29, "H") == (0x1024,)
    for pc in (0x32, 0x37):
        d.call(0x3D823C, pc, "java/lang/Throwable", "printStackTrace")
    for pc, lookup in [(4, "exactMethod"), (15, "similarMethod")]:
        d.call(0x3F30E4, pc, REFLECT, lookup)
        d.call(0x3F30E4, pc + 6, REFLECT, "method")
    for item, pc in [
        (0x3F3154, 11),
        (0x3F3154, 19),
        (0x4B0568, 1),
        (0x58757C, 17),
        (0x5AD114, 4),
    ]:
        d.call(item, pc, "java/lang/reflect/Method", "invoke")
        first = d.read(item, "H")[0] - d.read(item + 2, "H")[0]
        assert min(registers(d, item, pc)) >= first
    wrappers = {
        ("L" + REFLECT + ";", "method"),
        ("Lcom/google/android/gms/internal/mlkit_vision_barcode_bundled/zzeh;", "zzR"),
        ("Lcom/umeng/analytics/pro/ax;", "a"),
        ("Lcom/umeng/commonsdk/UMConfigure;", "invoke"),
    }
    for line in (
        (root / "AG_Master_Audit/method_evidence.jsonl").read_text().splitlines()
    ):
        for _, owner, name in json.loads(line)["calls"]:
            assert owner != "L" + BUS + ";" and (owner, name) not in wrappers
    print(
        "BusInfo registry, two dispatch arms, five forwarding paths and linked caller check passed"
    )


if __name__ == "__main__":
    check(Path(sys.argv[1]))
