"""P10 targeted proof for named bodies. Use existing method evidence only."""

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from action_path_probe import identity, identity_reads, packed
import client_dependencies_probe
import event_routes_probe
import event_scope_probe
import event_lifecycle_probe
import address_render_probe
from vendor_contract_probe import ROOT
from vendor_dispatch_probe import Code

QUEUE = ROOT / "NAMED_METHODS.tsv"
GAUGE = {
    0x4269BC,
    0x4269F8,
    0x4268A4,
    0x425BDC,
    0x425C38,
    0x425C94,
    0x425D1C,
    0x425CD8,
    0x426C30,
}

MODEL = {0x412068, 0x411DEC, 0x412570, 0x41268C, 0x4123B8}
DAO = {0x40B96C, 0x40BA64, 0x40B88C, 0x40B324, 0x40B1AC}
TIMES = {
    0x4129A4: "B",
    0x412BAC: "B",
    0x413260: "B",
    0x413280: "E",
    0x413668: "B",
    0x413688: "F",
}
MAC = {0x412984, 0x412B8C, 0x4133C0, 0x414274}
WORK = {
    i: label
    for label, items in [
        ("model", MODEL),
        ("dao", DAO),
        ("time", TIMES),
        ("address", MAC),
        ("gauge", GAUGE),
    ]
    for i in items
}


LAYOUTS = {
    0x4111B0,
    0x4163A4,
    0x4173AC,
    0x41A218,
    0x41A894,
    0x41AF50,
    0x41B208,
    0x41B520,
    0x41C068,
    0x41C4F0,
    0x41CB70,
    0x41CD70,
    0x41D19C,
    0x41DA90,
    0x41EE90,
    0x41F9B4,
}
WORK.update(dict.fromkeys(LAYOUTS, "layout"))
WORK.update(client_dependencies_probe.BODIES)
WORK.update(event_routes_probe.BODIES)
WORK.update(event_scope_probe.BODIES)
WORK.update(event_lifecycle_probe.BODIES)
WORK.update(address_render_probe.BODIES)
WORK[0x4071B0] = "application"
WORK[0x407518] = "application"

WORK.update(dict.fromkeys([0x427238, 0x4271C0, 0x427D10, 0x427DF4, 0x427E0C], "curve"))


def curve(d):
    assert d.string(d.ins(0x4272D8, 0x1FE)[1]) == "HH:mm"
    assert d.ins(0x427E0C, 10, "HI") == (0x214, 60000)
    d.call(0x427E0C, 22, "java/text/Format", "format")
    assert d.ins(0x427D10, 2) == (0x13, 25)
    assert d.ins(0x427D10, 4) == (0x433, 0x53)
    d.call(0x427DF4, 0, "android/view/View", "invalidate")
    assert d.word(0x427DF4 + 12) == 4
    d.call(0x4271C0, 30, "android/util/SparseArray", "clear")
    d.call(0x4271C0, 35, "android/util/SparseArray", "size")
    assert d.ins(0x427238, 1, "H") == (0x4112,)
    d.call(0x427238, 23, "com/dc/bm7_tracker/mvp/model/VoltPoint", "getTime")
    assert d.ins(0x427238, 28) == (0x16, 0)


def application(d):
    for digit, kind in enumerate(
        (
            "Motorcycle",
            "Car",
            "Van",
            "Truck",
            "Ship",
            "EMGLight",
            "StoredEnergy",
            "Others",
        ),
        1,
    ):
        pc = packed(d, 0x407518, 6, 48 + digit)
        assert d.string(d.ins(0x407518, pc)[1]) == str(digit)
        d.call(0x407518, pc + 2, "java/lang/String", "equals")
        assert d.field(d.ins(0x407518, pc + 9)[1])[2] == kind
    assert d.field(d.ins(0x407518, 106)[1])[2] == "Others"
    d.call(0x21FC78, 15, "android/view/ViewGroup", "getChildAt")
    d.call(0x21FC78, 19, "android/view/View", "findViewById")
    d.call(0x263004, 2, "java/lang/NullPointerException", "<init>")
    assert d.ins(0x263004, 5, "H") == (39,)


def layout(d, i, calls):
    assert [name for _, _, name in calls if name not in ("getLayoutInflater", "t")] == [
        "inflate",
        "<init>",
        "getResources",
        "getResourceName",
        "concat",
        "p",
    ]
    assert calls[-1][1] == "Lbz0;"
    count = 0
    for pc, cls, method in calls:
        d.call(i, pc, cls[1:-1], method)
        if method == "t":
            assert cls == "Lne0;"
            assert d.ins(i, pc + 3)[0] & 255 == 12
            reg = d.ins(i, pc + 3)[0] >> 8
            j = pc + 4
            move, b = d.ins(i, j)
            if move & 255 == 7:
                assert move >> 12 == reg
                reg = (move >> 8) & 15
                j += 1
            elif move & 255 == 8:
                assert b == reg
                reg = move >> 8
                j += 2
            if d.ins(i, j)[0] == (reg << 8) + 31:
                j += 2
            branch, delta = d.ins(i, j)
            assert branch == (reg << 8) + 0x38 and j + delta == calls[-4][0], (
                hex(i),
                hex(pc),
                hex(branch),
                hex(j + delta),
                hex(calls[-4][0]),
            )
            count += 1
    assert count
    return count


def model(d):
    def field(i, p):
        return d.field(d.ins(i, p)[1])[2]

    def literal(i, p):
        op, index = d.ins(i, p)
        assert op & 255 == 0x1A
        return d.string(index)

    owner = "com/dc/bm7_tracker/mvp/model/BatteryInfo"
    for item, pc in [(0x1AD4B0, 42), (0x1B89FC, 0x18D), (0x1BACEC, 0xDA)]:
        d.call(item, pc, owner, "setRealTimeBean")
    for item, pc in [(0x1BCA1C, 0x65), (0x1BFA24, 0x1F)]:
        d.call(item, pc, owner, "getChartData")
    d.call(0x412068, 24, "com/google/gson/Gson", "fromJson")
    d.call(0x412570, 5, "com/google/gson/Gson", "toJson")
    assert field(0x412570, 9) == "socVoltages"
    assert [field(0x4123B8, p) for p in (4, 7, 9, 11)] == [
        "type",
        "isNewDevice",
        "isScanDevice",
        "mac",
    ]
    assert [field(0x411DEC, p) for p in (0, 11)] == ["firmwareType", "firmwareVersion"]
    assert d.ins(0x411DEC, 8) == (0x113, 65)
    d.call(0x411DEC, 14, "java/lang/String", "charAt")
    i = 0x41268C
    assert [field(i, p) for p in (19, 21, 27, 32, 37, 42, 52, 61)] == [
        "testTime",
        "syncTimestamp",
        "volt",
        "temp",
        "power",
        "status",
        "buPointList",
        "testTime",
    ]
    assert d.ins(i, 23, "HHHH") == (0x31, 0x200, 0x3A, 0x29)
    for pc, attr in zip(
        (29, 34, 39, 44, 58, 63),
        ("Voltage", "Temp", "Soc", "Status", "ChartData", "SyncTimestamp"),
        strict=True,
    ):
        d.call(i, pc, owner, "set" + attr)
    for i in MAC:
        assert field(i, 0) == "mac"
        d.call(i, 2, "lv1", "h")
    assert literal(0x2AFFF4, 6) == ":"
    for i, method in TIMES.items():
        assert field(i, 0) in ("time", "testTimestamp")
        d.call(i, 2, "ne0", method)
    assert literal(0x2200C0, 2) == "yyyy-MM"
    assert literal(0x2201F0, 2) == literal(0x22019C, 18) == "yyyy-MM-dd"
    assert literal(0x22019C, 12) == "MMM dd/yyyy" and literal(0x2AFA70, 22) == "zh"
    for i, p in (
        (0x40B96C, 25),
        (0x40BA64, 25),
        (0x40B88C, 23),
        (0x40B324, 17),
        (0x40B1AC, 17),
    ):
        d.call(
            i,
            p,
            "android/database/sqlite/SQLiteDatabase",
            "delete" if i == 0x40B1AC else "query",
        )
    assert (
        literal(0x40B96C, 16)
        == literal(0x40BA64, 16)
        == literal(0x40B1AC, 11)
        == "mac=?"
    )
    assert literal(0x40B88C, 11) == "seq=?" and literal(0x40B88C, 13) == "1"
    assert d.ins(0x40B96C, 87) == (0x1912, 0x90F)


def simple(d, i):
    size = d.word(i + 12)
    if size not in (1, 3, 4, 6, 10):
        return
    regs, inputs, _, tries = d.read(i, "HHHH")
    if tries:
        return
    raw = d.ins(i, 0, "H" * size)
    if raw == (14,):
        return "empty"
    if size < 3:
        return
    op = raw[0] & 255
    a, b = raw[0] >> 8 & 15, raw[0] >> 12
    if size == 3 and 0x52 <= op <= 0x58 and b == regs - inputs and inputs == 1:
        if raw[2] == (a << 8) + {0x53: 16, 0x54: 17}.get(op, 15):
            return "read"
    if (
        size == 3
        and 0x60 <= op <= 0x66
        and raw[2] == (raw[0] & 0xFF00) + {0x61: 16, 0x62: 17}.get(op, 15)
    ):
        return "static-read"
    if (
        0x59 <= op <= 0x5F
        and b == regs - inputs
        and a == b + 1
        and inputs == (3 if op == 0x5A else 2)
    ):
        if size == 3 and raw[2] == 14:
            return "write"
        if (
            size == 6
            and raw[-1] == 14
            and raw[2] == 0x106E
            and raw[4] == b
            and d.method(raw[3]) == ("Landroid/view/View;", "invalidate")
        ):
            return "redraw"
    if (
        size == 4
        and raw[0] & 0xF0FF == 0x12
        and raw[3] == 14
        and 0x59 <= raw[1] & 255 <= 0x5F
        and (raw[1] >> 8 & 15) == raw[0] >> 8
        and raw[1] >> 12 == regs - inputs
        and regs - inputs != raw[0] >> 8
    ):
        return "clear"
    if (
        size == 4
        and raw[0] == 0x1070
        and raw[2] == regs - inputs
        and raw[3] == 14
        and d.method(raw[1]) == ("Ljava/lang/Object;", "<init>")
    ):
        return "object-init"


def gauge(d):
    owner = "com/dc/bm7_tracker/util/chart/StripeProgress"
    d.call(0x426A2C, 18, owner, "d")
    d.call(0x4269F8, 14, "android/view/View", "invalidate")
    d.call(0x4268A4, 3, "android/os/Handler", "removeMessages")
    assert d.ins(0x4268A4, 12) == (0x02D8, 0x0302)
    assert d.ins(0x4268A4, 20) == (0x216, 25)
    d.call(0x4268A4, 22, "android/os/Handler", "sendEmptyMessageDelayed")
    d.call(0x425BDC, 5, owner, "d")
    d.call(0x425BDC, 8, "android/view/View", "invalidate")
    for i in (0x425C38, 0x425C94, 0x425D1C, 0x425CD8):
        assert d.field(d.ins(i, 0)[1])[2] == "J"
        d.call(i, 2, "java/lang/Enum", "ordinal")
    assert [d.field(d.ins(0x4269BC, p)[1])[2] for p in (6, 16, 11)] == ["a", "b", "c"]
    assert d.ins(0x426C30, 0) == (0x139, 4)
    assert d.ins(0x426C30, 2)[1] == d.ins(0x426C30, 4)[1]
    d.call(0x426C30, 6, "android/view/View", "invalidate")
    for p in (0x199, 0x1A7):
        d.call(0x4263C8, p, "android/graphics/Canvas", "drawLine")
    d.call(0x4263C8, 0x1C2, "android/graphics/Canvas", "drawText")


def check(root):
    with (root / "AG_Master_Audit/method_evidence.jsonl").open() as f:
        named = [r for r in map(json.loads, f) if r["scope"] == "named_application"]
    assert len(named) == len({r["id"] for r in named}) == 1394
    dex = {n: Code(root, n) for n in ("classes.dex", "classes2.dex")}
    event_scope_probe.checks(dex["classes.dex"])
    event_lifecycle_probe.checks(dex["classes.dex"])
    address_render_probe.checks(dex["classes.dex"])
    event_routes_probe.bodies(dex["classes.dex"])
    gauge(dex["classes.dex"])
    model(dex["classes.dex"])
    curve(dex["classes.dex"])
    application(dex["classes.dex"])
    client_dependencies_probe.startup(dex["classes.dex"])
    client_dependencies_probe.client(dex["classes.dex"], dex["classes2.dex"], root)
    identity(dex["classes.dex"])
    identity_reads(dex["classes.dex"], dex["classes2.dex"])
    lookups = 0
    documents = {}
    rows = {}
    if QUEUE.exists():
        for line in QUEUE.read_text().splitlines()[1:]:
            key, offset, kind = line.split("\t")
            assert key not in rows
            rows[key] = (offset, kind)
        assert len(rows) == 1394
    else:
        assert "--initialize" in sys.argv
        refs = defaultdict(list)
        for path in sorted(ROOT.glob("*.md")) + [ROOT / "AUDIT_TASKS.json"]:
            for token in set(
                re.findall(r"(?i)\b(?:0x)?([a-f0-9]{5,6})\b", path.read_text())
            ):
                refs[int(token, 16)].append(path.name)
    output = ["ID\titem\tevidence"]
    counts = Counter()
    for r in named:
        d = dex[r["dex"]]
        key = r["id"]
        i = int(r["offset"], 16)
        assert d.method(int(key.rsplit("-", 1)[1])) == (r["class"], r["method"])
        if i in LAYOUTS:
            lookups += layout(d, i, r["calls"])
        if rows:
            offset, prior = rows[key]
            assert offset == r["offset"]
        else:
            prior = "ref:" + refs[i][0] if refs[i] else "open"
        if prior.startswith("ref:"):
            if prior not in documents:
                documents[prior] = {
                    int(t, 16)
                    for t in re.findall(
                        r"(?i)\b(?:0x)?([a-f0-9]{5,6})\b",
                        (ROOT / prior[4:]).read_text(),
                    )
                }
            assert i in documents[prior]
            kind = prior
        else:
            kind = WORK.get(i) or simple(d, i) or "open"
        counts[kind.split(":")[0]] += 1
        output.append("\t".join((key, r["offset"], kind)))
    data = "\n".join(output) + "\n"
    assert lookups == 147
    if rows:
        assert data == QUEUE.read_text()
    else:
        QUEUE.write_text(data)
    print(counts, lookups)


if __name__ == "__main__":
    check(Path(sys.argv[1]))
