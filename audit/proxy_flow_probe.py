"""Track possible register aliases from indexed Retrofit creations and field reads."""

import json
import re
import sys
from collections import defaultdict, deque
from pathlib import Path

from native_binding_probe import ROOT, gates
from reflect_boundary_probe import control_flow
from subscriber_probe import registers
from vendor_dispatch_probe import API, Code


def follow(d, item, starts):
    ops, edges, handlers = control_flow(d, item)
    queue = deque((pc, reg, pc) for pc, reg in starts.items())
    seen = set()
    sinks = set()
    while queue:
        origin, reg, pc = queue.popleft()
        if (origin, reg, pc) in seen:
            continue
        seen.add((origin, reg, pc))
        op, b = ops[pc]
        # A handler can observe the old value before the instruction completes.
        for target in handlers[pc]:
            queue.append((origin, reg, target))
        result = set([reg])
        args = []
        if op in (7, 8, 9):
            dst, src = (
                (b & 15, b >> 4)
                if op == 7
                else (b, d.ins(item, pc)[1])
                if op == 8
                else d.ins(item, pc + 1)
            )
            result.discard(dst)
            if reg == src:
                result.add(dst)
        elif op in (0x24, 0x25) or 0x6E <= op <= 0x72 or 0x74 <= op <= 0x78:
            if op == 0x24:
                _, _, v = d.ins(item, pc, "HHH")
                args = ([(v >> (4 * i)) & 15 for i in range(4)] + [b & 15])[: b >> 4]
            elif op == 0x25:
                v = d.ins(item, pc, "HHH")[2]
                args = list(range(v, v + b))
            else:
                args = registers(d, item, pc)
        elif op in (0x11, 0x27, 0x4D, 0x69):
            args = [b]
        elif 0x59 <= op <= 0x5F:
            args = [b & 15, b >> 4]
        elif (
            op in (1, 4, 0x12, 0x20, 0x21, 0x23)
            or 0x52 <= op <= 0x58
            or 0x7B <= op <= 0x8F
            or 0xB0 <= op <= 0xD7
        ):
            result.discard(b & 15)
        elif (
            op in (2, 5)
            or 0xA <= op <= 0xD
            or 0x13 <= op <= 0x1C
            or op == 0x22
            or 0x44 <= op <= 0x4A
            or 0x60 <= op <= 0x66
            or 0x90 <= op <= 0xAF
            or 0xD8 <= op <= 0xE2
        ):
            result.discard(b)
        elif op in (3, 6):
            result.discard(d.ins(item, pc)[1])
        else:
            assert (
                op in (0, 0xE, 0xF, 0x10, 0x1D, 0x1E, 0x1F, 0x26)
                or 0x28 <= op <= 0x3D
                or 0x4B <= op <= 0x51
                or 0x67 <= op <= 0x6D
            ), hex(op)
        # Wide writes also kill the adjacent register (247838:119 overwrites v3).
        if (
            op in (5, 0xB, 0x45, 0x61)
            or 0x16 <= op <= 0x19
            or 0x9B <= op <= 0xA5
            or 0xAB <= op <= 0xAF
        ):
            result.discard(b + 1)
        if reg in args:
            sinks.add(
                (
                    origin,
                    pc,
                    op,
                    d.ins(item, pc)[1],
                    tuple(i for i, v in enumerate(args) if v == reg),
                )
            )
        for target in edges[pc]:
            for r in result:
                queue.append((origin, r, target))
    return sinks


def check(root):
    d = Code(root, "classes.dex")
    refs = json.loads(
        (root / "beta14-systematic-audit/native_and_reference_audit.json").read_text()
    )["direct_app_type_field_references"]
    types = defaultdict(dict)
    generated = set()
    seeds = defaultdict(dict)
    for name, _, _, addr, pos, kind, target in refs:
        if API not in target:
            continue
        assert name == "classes.dex"
        item, pc = int(addr, 16), int(pos, 16)
        op, index = d.ins(item, pc)
        if op & 255 == 0x1C:
            assert d.typename(index) == API
            types[item][pc + 2] = op >> 8
        if op & 255 == 0x54:
            assert list(d.field(index)) == target
            seeds[item][pc + 2] = (op >> 8) & 15
        elif op & 255 == 0x1F:
            assert d.typename(index) == API
            create = pc - (5 if item == 0x1C3644 else 4)
            d.call(item, create, "retrofit2/Retrofit", "create")
            generated.add((item, create))
            word = d.ins(item, create + 3)[0]
            assert word & 255 == 12
            seeds[item][create + 4] = word >> 8
    creations = []
    for item, starts in types.items():
        flows = follow(d, item, starts)
        assert {s[0] for s in flows} == set(starts)
        for origin, pc, op, index, positions in flows:
            if (
                op == 0x6E
                and d.method(index) == ("Lretrofit2/Retrofit;", "create")
                and positions == (1,)
            ):
                creations.append((item, pc))
            else:
                raise AssertionError("class", hex(item), hex(pc), hex(op), positions)
    assert len(creations) == 18 and sum(map(len, types.values())) == 17
    assert set(creations) == generated
    calls = []
    stores = []
    for item, starts in seeds.items():
        sinks = follow(d, item, starts)
        assert set(starts) == {s[0] for s in sinks}
        for origin, pc, op, index, positions in sinks:
            if op == 0x5B and item == 0x1B2FAC and positions == (0,):
                stores.append(d.field(index))
            elif op in (0x72, 0x78) and d.method(index)[0] == API and positions == (0,):
                calls.append((item, pc, index))
            else:
                raise AssertionError(hex(item), hex(pc), hex(op), positions)
    assert len(seeds) == 32 and sum(map(len, seeds.values())) == 36
    assert sorted(stores) == [("Lfd;", API, f) for f in ("b", "c")]
    assert len(set(calls)) == len(calls) == 35
    gates(d)
    pending = {
        int(mid)
        for mid in re.findall(
            r"^\| api-\d+ \| (\d+) \|", (ROOT / "PHASE_3.md").read_text(), re.M
        )
    }
    methods = {mid for _, _, mid in calls}
    assert len(pending) == 20 and len(methods) == 17 and methods.isdisjoint(pending)
    print("18 creations, 2 field stores, 35 interface calls, 0 pending selections")


if __name__ == "__main__":
    check(Path(sys.argv[1]))
