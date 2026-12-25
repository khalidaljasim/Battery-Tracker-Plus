"""Target existing platform-call rows. Requires Androguard 4.1.3 for instruction lengths."""

import csv
import json
import sys
from collections import Counter, defaultdict, deque
from pathlib import Path
from types import SimpleNamespace

from androguard.core.dex import DalvikPacker, LinearSweepAlgorithm
from subscriber_probe import registers
from vendor_dispatch_probe import Code


def control_flow(d, item):
    """Decode selected code items with normal and exceptional successors."""
    n = d.word(item + 12)
    ctx = SimpleNamespace(
        packer=DalvikPacker(d.word(40)), get_odex_format=lambda: False
    )
    start = item + 16
    stream = LinearSweepAlgorithm.get_instructions(
        ctx, n, bytearray(d.data[start : start + 2 * n]), 0
    )
    exceptional = defaultdict(set)
    edges = defaultdict(set)
    tries = d.read(item + 6, "H")[0]
    if tries:
        pos = start + 4 * ((n + 1) // 2) + 8 * tries
        pos, total = d.leb(pos)
        groups = {}
        origin = start + 4 * ((n + 1) // 2) + 8 * tries
        for _ in range(total):
            handlers = set()
            groups[pos - origin] = handlers
            before = pos
            pos, size = d.leb(pos)
            if d.data[pos - 1] & 64:
                size -= 1 << (7 * (pos - before))
            for _ in range(abs(size)):
                pos, _ = d.leb(pos)
                pos, target = d.leb(pos)
                handlers.add(target)
            if size <= 0:
                pos, target = d.leb(pos)
                handlers.add(target)
        for i in range(tries):
            begin, length, index = d.read(origin - 8 * tries + 8 * i, "IHH")
            for pos in range(begin, begin + length):
                exceptional[pos].update(groups[index])
    ops = {}
    pc = 0
    for ins in stream:
        code = ins.get_raw()
        op = code[0]
        ops[pc] = op, code[1]
        if op not in (0xE, 0xF, 0x10, 0x11, 0x27, 0x28, 0x29, 0x2A):
            edges[pc].add(pc + len(code) // 2)
        if op in (0x2B, 0x2C):
            table = pc + d.ins(item, pc + 1, "i")[0]
            size = d.ins(item, table + 1, "H")[0]
            pos = table + (4 if op == 0x2B else 2 + size * 2)
            edges[pc].update(pc + v for v in d.ins(item, pos, "i" * size))
        elif 0x28 <= op <= 0x2A or 0x32 <= op <= 0x3D:
            delta = int.from_bytes(
                code[1:] if op == 0x28 else code[2:], "little", signed=True
            )
            edges[pc].add(pc + delta)
        pc += len(code) // 2
    assert pc == n
    return ops, edges, exceptional


def inspect(d, item, sites):
    ops, edges, exceptional = control_flow(d, item)
    output = {}
    states = {0: {}}
    if item in (0x23EF60, 0x1DBD18):
        method = 59687 if item == 0x23EF60 else 62425
        proto = d.read(d.word(92) + method * 8 + 2, "H")[0]
        args = d.word(d.word(76) + proto * 12 + 8)
        assert (
            d.word(args) == 2
            and d.typename(d.read(args + 4, "H")[0]) == "Landroid/view/View;"
        )
        states[0][d.read(item, "H")[0] - 2] = ("view", None)
    work = deque(states)
    while work:
        pc = work.popleft()
        op, b = ops[pc]
        values = states[pc].copy()
        previous = values.pop(-1, None)
        for target in exceptional.get(pc, ()):
            old = states.get(target)
            merged = (
                values.copy()
                if old is None
                else {k: v for k, v in old.items() if values.get(k) == v}
            )
            if old != merged:
                states[target] = merged
                work.append(target)
        pending = None
        if pc in sites:
            method, receiver, _ = registers(d, item, pc)
            output[pc] = values.get(method), values.get(receiver)
        if 0x6E <= op <= 0x72 or 0x74 <= op <= 0x78:
            owner, name = d.method(d.ins(item, pc)[1])
            if owner == "Ljava/lang/Class;" and name in (
                "getMethod",
                "getDeclaredMethod",
            ):
                reg = registers(d, item, pc)[1]
                literal = values.get(reg)
                if literal and literal[0] == "string":
                    pending = ("lookup", literal[1])
        elif (
            op in (1, 4, 0x20, 0x21, 0x53, 0x55, 0x56, 0x57, 0x58)
            or 0x7B <= op <= 0x8F
            or 0xB0 <= op <= 0xCF
            or 0xD0 <= op <= 0xD7
        ):
            reg = b & 15
            values.pop(reg, None)
            if (
                op in (4, 0x53, 0x7D, 0x7E, 0x80, 0x81, 0x83, 0x86, 0x88, 0x89, 0x8B)
                or 0xBB <= op <= 0xC5
                or 0xCB <= op <= 0xCF
            ):
                values.pop(reg + 1, None)
        elif (
            op in (2, 5, 0xB, 0xD, 0x16, 0x17, 0x18, 0x19)
            or 0x2D <= op <= 0x31
            or 0x44 <= op <= 0x4A
            or op in (0x61, 0x63, 0x64, 0x65, 0x66)
            or 0x90 <= op <= 0xAF
            or 0xD8 <= op <= 0xE2
        ):
            values.pop(b, None)
            if (
                op in (5, 0xB, 0x45, 0x61)
                or 0x16 <= op <= 0x19
                or 0x9B <= op <= 0xA5
                or 0xAB <= op <= 0xAF
            ):
                values.pop(b + 1, None)
        elif op == 0xC:
            values[b] = previous
        elif op == 0x12:
            values[b & 15] = ("null", None) if b < 16 else None
        elif op in (0x1A, 0x1B):
            index = d.ins(item, pc + 1, "H" if op == 0x1A else "I")[0]
            values[b] = ("string", index)
        elif op == 7:
            values[b & 15] = values.get(b >> 4)
        elif op == 8:
            values[b] = values.get(d.ins(item, pc)[1])
        elif op in (0x54, 0x62):
            values[b & 15 if op == 0x54 else b] = ("field", d.ins(item, pc)[1])
        elif op in (0xA, 0x13, 0x14, 0x15, 0x1C, 0x22, 0x60):
            values.pop(b, None)
        elif op in (0x23, 0x52):
            values.pop(b & 15, None)
        elif (
            0x28 <= op <= 0x2C
            or 0x32 <= op <= 0x3D
            or op in (0x1D, 0x1E, 0x1F, 0x24, 0x25, 0x26)
            or 0x4B <= op <= 0x51
            or 0x59 <= op <= 0x5F
            or 0x67 <= op <= 0x6D
        ):
            pass
        else:
            values.clear()
        if pending:
            values[-1] = pending
        values = {k: v for k, v in values.items() if v is not None}
        for target in edges[pc]:
            old = states.get(target)
            merged = (
                values
                if old is None
                else {k: v for k, v in old.items() if values.get(k) == v}
            )
            if old != merged:
                states[target] = merged
                work.append(target)
    assert set(output) == sites
    return output


def main(root):
    linked = {
        (r["dex"], int(r["offset"], 16))
        for r in map(
            json.loads,
            (root / "AG_Master_Audit/method_evidence.jsonl").read_text().splitlines(),
        )
    }
    dex = {k: Code(root, k) for k in ("classes.dex", "classes2.dex")}
    sites = defaultdict(set)
    constructors = 0
    with (root / "AG_Master_Audit/platform_call_sites.tsv").open() as f:
        for row in csv.DictReader(f, delimiter="\t"):
            key = row["dex"], int(row["code_offset"], 16)
            method = row["target_method"]
            if (
                key in linked
                or method not in ("invoke", "newInstance")
                or "Array;" in row["target_class"]
            ):
                continue
            pc = int(row["instruction"], 16)
            owner = "java/lang/reflect/" + (
                "Method" if method == "invoke" else "Constructor"
            )
            dex[key[0]].call(key[1], pc, owner, method)
            if method == "invoke":
                sites[key].add(pc)
            else:
                constructors += 1
    counts = Counter()
    matched = set()
    residual = set()
    fields = set()
    field_sites = Counter()
    operations = {
        r["apk_reference"]
        for r in json.loads(Path(__file__).with_name("AUDIT_TASKS.json").read_text())
        if r["id"].startswith("api-")
    }
    for (name, item), pcs in sites.items():
        d = dex[name]
        for pc, (m, r) in inspect(d, item, pcs).items():
            if m and m[0] == "lookup":
                if d.string(m[1]) in operations:
                    matched.add((name, item, pc, d.string(m[1])))
                    counts["sdk_version"] += 1
                else:
                    counts["other_literal"] += 1
            elif r and r[0] == "null":
                counts["null_receiver"] += 1
            elif r and r[0] == "view":
                counts["view"] += 1
            elif name == "classes2.dex" and item == 0x1766D0:
                assert pc == 8 and d.typename(d.ins(item, 4)[1]) == "Ljava/lang/Object;"
                assert d.ins(item, 6) == (0x1033, 7)
                counts["object"] += 1
            elif m and m[0] == "field":
                counts["field"] += 1
                owner, typ, symbol = d.field(m[1])
                if typ != "Ljava/lang/reflect/Method;":
                    assert item == 0x29907C and (owner, typ, symbol) == (
                        "Lho1;",
                        "Ljava/lang/Object;",
                        "c",
                    )
                    assert (
                        d.typename(d.ins(item, 0x1A)[1]) == "Ljava/lang/reflect/Method;"
                    )
                fields.add((name, owner, symbol))
                field_sites[name, owner, symbol] += 1
                if "--pending" in sys.argv:
                    print(name, hex(item), hex(pc), owner, symbol)
            else:
                counts["unknown"] += 1
                assert name == "classes.dex"
                residual.add((item, pc))

    assert matched == {
        ("classes.dex", 0x5D1618, pc, "getVersion") for pc in (0x237, 0x2B0, 0x2EB)
    }
    app = dex["classes.dex"]
    item = 0x5D1618
    for base, lookup, call, store, component, field in [
        (0x222, 0x231, 0x237, 0x243, "sms.UMSMS", "SMS"),
        (0x29D, 0x2AA, 0x2B0, 0x2BC, "umlink.MobclickLink", "LINK"),
        (0x2D8, 0x2E0, 0x2EB, 0x2F7, "cconfig.UMRemoteConfig", "ABTEST"),
    ]:
        assert app.string(app.ins(item, base)[1]) == "com.umeng." + component
        app.call(item, base + 2, "com/umeng/commonsdk/utils/UMUtils", "getClass")
        assert registers(app, item, lookup) == [1, 7, 12]
        assert registers(app, item, call)[1:] == [1, 12]
        assert app.typename(app.ins(item, call + 4)[1]) == "Ljava/lang/String;"
        assert app.field(app.ins(item, store)[1])[2] == "VALUE_" + field + "_VERSION"
    assert counts == {
        "other_literal": 96,
        "field": 62,
        "unknown": 19,
        "null_receiver": 17,
        "view": 16,
        "sdk_version": 3,
        "object": 1,
    }
    for item in [0x3D72B8, 0x3EFC4C]:
        app.call(item, 6, "android/content/Context", "getSystemService")
        assert app.string(app.ins(item, 10)[1]) == "android.app.StatusBarManager"
    assert app.typename(app.ins(0x1A51E8, 11)[1]) == "Landroid/widget/TextView;"
    app.call(0x1A51E8, 13, "java/lang/Class", "getDeclaredMethod")
    for item, pc in [(0x1A4DDC, 4), (0x1A4D74, 4), (0x1A4F5C, 0x4D), (0x1A5408, 0x39)]:
        app.call(item, pc, "f9", "d")
    for item, pc in [(0x2BA05C, 0x1D), (0x2B8854, 0x1D), (0x2BA858, 0x1F)]:
        assert app.field(app.ins(item, pc)[1]) == (
            "Ljava/lang/Float;",
            "Ljava/lang/Class;",
            "TYPE",
        )
        app.call(item, pc + 6, "java/lang/Class", "getMethod")
    assert app.typename(app.ins(0x1A55D0, 0x18)[1]) == "Landroid/view/View;"
    app.call(0x1A55D0, 0x30, "android/content/ContextWrapper", "getBaseContext")
    for item, pc, label in [
        (0x299238, 0xA6, "setExclusiveCheckable"),
        (0x29C54C, 14, "removeItemAt"),
        (0x453544, 2, "get"),
        (0x1E117C, 0xDC, "getMap"),
    ]:
        assert app.string(app.ins(item, pc)[1]) == label
    if "--pending" in sys.argv:
        for item, pc in sorted(residual):
            print(hex(item), hex(pc))
    assert len(fields) == 49
    print(len(fields), "distinct reflected method fields")
    assert constructors == 35 and len(sites) == 139 and sum(counts.values()) == 214
    print(constructors, len(sites), counts)
    return field_sites


if __name__ == "__main__":
    main(Path(sys.argv[1]))
