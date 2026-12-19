"""Targeted shared adapter, model and data provenance checks for Phase 3."""

import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from vendor_contract_probe import API, MODEL, SIG, Dex


class Code(Dex):
    def ins(self, item, pc, fmt="HH"):
        assert pc < self.word(item + 12)
        return self.read(item + 16 + pc * 2, fmt)

    def call(self, item, pc, owner, name):
        op, index = self.ins(item, pc)
        assert (op & 255) in (*range(0x6E, 0x73), *range(0x74, 0x79))
        assert self.method(index) == ("L" + owner + ";", name), (hex(item), hex(pc))

    def check_cast(self, item, pc, model):
        op, index = self.ins(item, pc)
        assert op & 255 == 0x1F and self.typename(index) == MODEL + model + ";"

    def model(self, ordinal, name):
        # Ordinals from the saved full_dex_index.json, verified against the class.
        base = self.word(100) + 32 * ordinal
        assert self.typename(self.word(base)) == MODEL + name + ";"
        return self.word(base + 20), self.word(base + 24)

    def field(self, index):
        owner, typ, symbol = self.read(self.word(84) + 8 * index, "HHI")
        return self.typename(owner), self.typename(typ), self.string(symbol)

    def check_map(self):
        assert self.data[:8] == b"dex\n037\x00"
        base = self.word(52)
        types = {self.read(base + 4 + i * 12, "H")[0] for i in range(self.word(base))}
        assert {0x0007, 0x0008}.isdisjoint(types)


def reflection(app, source, refs):
    response = MODEL + "HttpResponse;"
    scope = {
        row[3]
        for row in refs
        if row[1] != response and (API in row[-1] or response in row[-1])
    }
    with (source / "AG_Master_Audit/method_evidence.jsonl").open() as handle:
        for line in handle:
            row = json.loads(line)
            if any(
                owner == response and name == "getData"
                for _, owner, name in row["calls"]
            ):
                scope.add(row["offset"])
    assert len(scope) == 41
    with (source / "AG_Master_Audit/platform_call_sites.tsv").open() as handle:
        found = {
            (row["code_offset"], row["instruction"])
            for row in csv.DictReader(handle, delimiter="\t")
            if row["dex"] == "classes.dex"
            and row["code_offset"] in scope
            and row["target_class"] == "Ljava/lang/reflect/Method;"
            and row["target_method"] == "invoke"
        }
    assert found == {("0x18c34c", "0x518"), ("0x18c34c", "0x524")}
    item = 0x18C34C
    assert app.ins(item, 10, "Hi") == (0x2B, 0x590)
    tag, size, first, *targets = app.ins(item, 0x59A, "HH8i")
    assert (tag, size, first) == (0x100, 18, 0)
    assert (10 + targets[3], 10 + targets[6]) == (0x508, 0x498)
    for pc, literal in [
        (0xE, "android.app.ActivityThread"),
        (0x39, "performStopActivity"),
    ]:
        op, index = app.ins(0x18F2D0, pc)
        assert op & 255 == 26 and app.string(index) == literal
    for put, get, invoke in ((0x4C, 0x50C, 0x518), (0x5F, 0x51C, 0x524)):
        write, index = app.ins(0x18F2D0, put)
        assert write & 255 == 0x69 and app.ins(item, get) == (0x262, index)
        app.call(item, invoke, "java/lang/reflect/Method", "invoke")
    app.call(item, 0x4D1, API[1:-1], "uploadTrip")
    print(
        "Two indexed reflective calls share a class with a vendor path but select a separate activity branch."
    )


def receivers(app, source):
    """Pair only the saved ApiStores references and the saved consumer sites."""
    report = json.loads(
        (source / "beta14-systematic-audit/native_and_reference_audit.json").read_text()
    )
    refs = report["direct_app_type_field_references"]
    assert not report["scan_errors"] and len(refs) == 5895
    reflection(app, source, refs)
    sources = defaultdict(dict)
    sites = Counter()
    for dex, owner, _, addr, pos, kind, target in refs:
        if API not in target:
            continue
        assert dex == "classes.dex"
        item, pc = int(addr, 16), int(pos, 16)
        op, index = app.ins(item, pc)
        opcode = op & 255
        sites[opcode] += 1
        if kind == "field":
            assert list(app.field(index)) == target and target[0] == "Lfd;"
            assert target[2] in ("b", "c")
            if opcode == 0x54:
                sources[item][pc] = (op >> 8) & 15
            else:
                assert opcode == 0x5B and item == 0x1B2FAC
        else:
            assert app.typename(index) == API
            if opcode == 0x1C:
                continue
            assert opcode == 0x1F
            if item == 0x1B2FAC:
                continue
            step = 5 if item == 0x1C3644 else 4
            app.call(item, pc - step, "retrofit2/Retrofit", "create")
            if step == 5:
                assert app.ins(item, pc - 2) == (0xF0C, 0xF107)
            else:
                assert app.ins(item, pc - 1, "H") == ((op & 0xFF00) | 0xC,)
            sources[item][pc] = op >> 8
    assert sites == {0x54: 18, 0x5B: 2, 0x1C: 17, 0x1F: 18}
    usage = Counter()
    with (source / "AG_Master_Audit/method_evidence.jsonl").open() as handle:
        for line in handle:
            row = json.loads(line)
            for pc, owner, name in row["calls"]:
                if owner != API:
                    continue
                item = int(row["offset"], 16)
                start = max(p for p in sources[item] if p < pc)
                reg = sources[item][start]
                op, idx, regs = app.ins(item, pc, "HHH")
                assert app.method(idx) == (API, name) and op & 255 in (0x72, 0x78)
                if (item, pc) == (0x40967C, 0x35D):
                    assert reg == 1 and app.ins(item, 0x35C, "H") == (0x1307,)
                    reg = 3
                if (item, pc) == (0x247838, 0x14D):
                    assert app.ins(item, 0x114) == (0x1108, 3)
                    assert app.ins(item, 0x14A) == (0x308, 17)
                assert reg == (regs if op & 255 == 0x78 else regs & 15)
                usage[item, start] += 1
    assert len(sources) == 31
    assert set(usage) == {(item, p) for item, v in sources.items() for p in v}
    assert (
        len(usage) == 34 and sum(usage.values()) == 35 and usage[0x41F544, 0x113] == 2
    )
    for model in (
        "UserInfo",
        "ShareData",
        "HistorySyncTime",
        "HistoryBeanNet",
        "VersionNet",
    ):
        typ = MODEL + model + ";"
        assert not any(row[1] != typ and typ in row[-1] for row in refs)
    response = MODEL + "HttpResponse;"
    assert not any(
        row[1] != response and row[-1] == [response, "Ljava/lang/Object;", "data"]
        for row in refs
    )
    assert {
        int(row[3], 16)
        for row in refs
        if row[1] != MODEL + "TripPageBean;" and MODEL + "TripPageBean;" in row[-1]
    } == {0x415208, 0x4151C0}
    for item, pc in ((0x411B64, 0xB), (0x1BA8A8, 0xE9)):
        op, idx = app.ins(item, pc)
        assert op & 255 == 0x22 and app.typename(idx) == MODEL + "ShowBean;"
    print(
        "55 saved service references, 34 receiver sources and 35 register matches passed."
    )


def adapter(app, lib):
    for item in (0x8DAA0, 0x8DBC0):
        lib.call(item, 0x5E, "retrofit2/converter/gson/GsonConverterFactory", "create")
        lib.call(item, 0x6B, "retrofit2/Retrofit$Builder", "addCallAdapterFactory")
    assert lib.ins(0x8DDF0, 0xA7, "HHH") == (0x9207, 0xC401, 0x0301)
    assert lib.ins(0x8DF64, 2, "H") == (0x2112,)
    assert lib.ins(0x8DF64, 0x18, "H") == (0x0112,)
    assert app.ins(0x1C7B08, 4, "Hi") == (0x2B, 0x68)
    assert app.ins(0x1C7B08, 0x6C, "HHiii") == (0x100, 2, 0, 0x61 - 4, 0x56 - 4)
    app.call(0x1C7B08, 0x16, "retrofit2/Call", "execute")
    app.call(0x1C7B08, 0x65, "mg", "<init>")
    for pc, status in [(0x21, 200), (0x25, 300), (0x2A, 204), (0x2E, 205)]:
        assert lib.ins(0x173430, pc) == (0x213, status)
    lib.call(0x173430, 0x3A, "retrofit2/Converter", "convert")
    lib.call(0x173430, 0x4C, "retrofit2/Response", "success")
    lib.call(0x173430, 0x55, "retrofit2/Response", "error")
    app.call(0x5DAFD0, 0xC, "com/google/gson/TypeAdapter", "read")
    app.call(0x1C7A48, 2, "retrofit2/Response", "isSuccessful")
    app.call(0x1C7A48, 0xE, "io/reactivex/Observer", "onNext")
    app.call(0x1C7A48, 0x1A, "io/reactivex/Observer", "onError")
    assert app.ins(0x4137AC, 2, "HHHH") == (0x13, 200, 0x133, 4)
    assert app.ins(0x1B2C54, 7) == (0x213, 401)
    lib.call(0x17382C, 0xB, "retrofit2/RequestBuilder", "setBody")
    lib.call(0x17382C, 0x36, "retrofit2/Utils", "parameterError")
    for item, pc in [(0x173E18, 0xD), (0x1741DC, 2)]:
        lib.call(item, pc, "retrofit2/RequestBuilder", "addPart")


def readers(app):
    for model, reads in {
        "FtpBean": [
            (0x192FC4, 0xF),
            (0x192FC4, 0x40),
            (0x23825C, 0x271),
            (0x24A11C, 0x3A),
        ],
        "UpgradeBean": [(0x1948E4, 9), (0x2AC0B4, 9), (0x2AC0B4, 0x19)],
        "TripResult": [(0x1C3308, 0x14), (0x1C3308, 0x135), (0x1C3978, 0x6A)],
    }.items():
        for item, pc in reads:
            app.call(item, pc, MODEL[1:] + "HttpResponse", "getData")
            app.check_cast(item, 0x54 if item == 0x24A11C else pc + 4, model)
    app.call(0x24A11C, 0x50, "com/blankj/utilcode/util/GsonUtils", "fromJson")
    for item, pc, zero, args in [
        (0x298CC4, 0x20, 0x212, 0x0291),
        (0x298C00, 0xF, 0x312, 0x2310),
    ]:
        # Third register in invoke-direct is the nullable TripPageBean.
        assert app.ins(item, pc, "HHHH")[::3] == (zero, args)
        app.call(item, pc + 1, MODEL[1:] + "TripListAllBean", "<init>")
    op, idx = app.ins(0x415208, 5)
    assert op == 0x25B and app.field(idx)[2] == "tripPageBean"
    assert app.ins(0x2984C8, 0x193) == (0xE38, 0x2B)


def models(app):
    ann, _ = app.model(2699, "HistoryBeanNet$1")
    sig = app.annotations(app.word(ann), only=SIG)[SIG]
    assert (
        sig
        == f"Lcom/google/gson/reflect/TypeToken<Ljava/util/List<{MODEL}HistoryBean;>;>;"
    )
    assert app.ins(0x413410, 8) == (0x39, 0x1B)
    app.call(0x413410, 0x1C, "com/google/gson/Gson", "fromJson")
    app.call(0x415A6C, 0xC, "java/lang/Float", "parseFloat")
    assert app.ins(0x415A6C, 6) == (0x38, 4)
    for item in (0x413410, 0x415A6C):
        assert app.read(item + 6, "H") == (0,)
    _, data = app.model(2701, "HistorySyncTime")
    assert app.read(data, "BBBB")[:2] == (0, 2)
    pos, first = app.leb(data + 4)
    pos, _ = app.leb(pos)
    _, delta = app.leb(pos)
    assert [app.field(i)[1:] for i in (first, first + delta)] == [
        ("Ljava/lang/String;", "mac"),
        ("J", "syncTimestamp"),
    ]
    ann, _ = app.model(2711, "ShareData")
    fields = {}
    for i in range(app.word(ann + 4)):
        idx, offset = app.read(ann + 16 + i * 8, "II")
        fields[app.field(idx)[2]] = app.annotations(offset, only=SIG)[SIG]
    assert fields == {
        k: f"Ljava/util/List<{MODEL}{v};>;"
        for k, v in {
            "charging": "ChargeBean",
            "cranking": "CrankVoltBean",
            "history": "HistoryBeanNet",
            "trip": "TravelBean",
        }.items()
    }


if __name__ == "__main__":
    source = Path(sys.argv[1])
    app, lib = (Code(source, name) for name in ("classes.dex", "classes2.dex"))
    app.check_map()
    lib.check_map()
    receivers(app, source)
    adapter(app, lib)
    readers(app)
    models(app)
    print(
        "Both DEX maps, adapter branches, ten payload consumers, trip origins and response models passed."
    )
