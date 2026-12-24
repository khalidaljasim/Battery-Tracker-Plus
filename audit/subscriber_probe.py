"""Verify indexed response handoffs and Android's shared error sink offline."""

import json
import sys
from collections import Counter
from pathlib import Path

from action_path_probe import packed
from native_binding_probe import gates
from vendor_dispatch_probe import API, Code

RX = "io/reactivex/"
OBS = RX + "Observable"
PLUGIN = RX + "plugins/RxJavaPlugins"
SERVICE = "Lcom/dc/bm7_tracker/ble/BleService;"


def registers(dex, item, pc):
    op, _, args = dex.ins(item, pc, "HHH")
    if 0x74 <= op & 255 <= 0x78:
        return list(range(args, args + (op >> 8)))
    assert 0x6E <= op & 255 <= 0x72
    words = [args >> (4 * i) & 15 for i in range(4)]
    return (words + [op >> 8 & 15])[: op >> 12]


def result(dex, item, pc):
    (word,) = dex.ins(item, pc + 3, "H")
    assert word & 255 == 0x0C
    return word >> 8


def join(root, app):
    classes = json.loads((root / "apk-audit/full_dex_index.json").read_text())[
        "classes"
    ]
    children = {r["class"] for r in classes if r["super"] == "Lbd;"}
    assert len(children) == 10 and not any(r["super"] in children for r in classes)
    for ordinal, row in enumerate(classes):
        if row["class"] in children:
            base = app.word(100) + 32 * ordinal
            assert row["dex"] == "classes.dex"
            assert app.typename(app.word(base)) == row["class"]
            assert app.word(base + 20) == 0
    used = set()
    observers = set()
    dispatch = Counter()
    operations = Counter()
    other = set()
    with (root / "AG_Master_Audit/method_evidence.jsonl").open() as stream:
        for row in map(json.loads, stream):
            calls = row["calls"]
            item = int(row["offset"], 16)
            ctors = {pc: o for pc, o, m in calls if m == "<init>" and o in children}
            observers.update((item, pc, o) for pc, o in ctors.items())
            for pc, owner, name in calls:
                if owner != API:
                    continue
                assert row["dex"] == "classes.dex"
                app.call(item, pc, API[1:-1], name)
                operations[name] += 1
                if item in (0x1C2734, 0x1BB030):
                    other.add((item, pc, name))
                    continue
                # All helper calls immediately follow construction except the
                # prebuilt checkMac observer and the inline delayed subscription.
                (constructor,) = [c for c in ctors if pc - 9 <= c <= pc + 15]
                cls = ctors[constructor]
                app.call(item, constructor, cls[1:-1], "<init>")
                used.add((item, constructor, cls))
                obj = registers(app, item, constructor)[0]
                obs = result(app, item, pc)
                if item == 0x192C68:
                    assert name == "checkLog" and (obs, obj) == (7, 8)
                    for site, method in [
                        (0xA8, "subscribeOn"),
                        (0xB0, "delay"),
                        (0xB8, "observeOn"),
                        (0xC1, "doOnSubscribe"),
                    ]:
                        app.call(item, site, OBS, method)
                        assert (
                            registers(app, item, site)[0]
                            == result(app, item, site)
                            == obs
                        )
                    app.call(item, 0xC5, OBS, "subscribe")
                    assert registers(app, item, 0xC5) == [obs, obj]
                    dispatch["inline"] += 1
                    continue
                site = max(pc + 4, constructor + 3)
                target, method = app.method(app.ins(item, site)[1])
                assert target in ("Lbg;", "Lfd;", SERVICE) and method == "a"
                assert registers(app, item, site)[-2:] == [obs, obj]
                dispatch[target] += 1
    assert other == {(0x1C2734, 0x51, "uploadSync"), (0x1BB030, 0x4C0, "checkLog")}
    assert observers == used and len(used) == 33 and {o for _, _, o in used} == children
    assert dispatch == {"Lbg;": 8, "Lfd;": 17, SERVICE: 7, "inline": 1}
    assert len(operations) == 17 and sum(operations.values()) == 35
    rows = json.loads(Path(__file__).with_name("AUDIT_TASKS.json").read_text())
    assert set(operations) == {
        r["apk_reference"]
        for r in rows
        if r["id"].startswith("api-") and r["status"] == "verified"
    }
    for item, pc, name in (
        (0x1C4080, 0x167, "uploadCrank"),
        (0x40A360, 0xC5, "uploadCrank"),
        (0x1C3E68, 0xF6, "uploadCharge"),
        (0x40A1B8, 0x9F, "uploadCharge"),
        (0x1C6644, 0x11F, "uploadHistory"),
        (0x40A554, 0x121, "uploadHistory"),
        (0x40A800, 0xAA, "uploadSync"),
    ):
        app.call(item, pc, API[1:-1], name)
    for item, count in [(0x1C3E18, 1), (0x409154, 3)]:
        assert app.ins(item, 0) == (0x16, count)
        app.call(item, 2, OBS, "retry")
        app.call(item, 0x16, OBS, "subscribe")
    app.call(0x1B300C, 0x1A, OBS, "subscribe")
    print("35 indexed calls, 33 observer handoffs, 10 subclasses, two alternate paths")


def builders(lib):
    builder = "retrofit2/Retrofit$Builder"
    for item in (0x8DAA0, 0x8DBC0):
        for pc, method in [
            (0x44, "<init>"),
            (0x55, "baseUrl"),
            (0x62, "addConverterFactory"),
            (0x6B, "addCallAdapterFactory"),
            (0x6F, "client"),
            (0x73, "build"),
        ]:
            lib.call(item, pc, builder, method)
        assert lib.ins(item, 0x44)[1] == 17836
    assert lib.ins(0x176A14, 0x11, "H") == (14,)
    assert lib.field(lib.ins(0x176798, 0x5D)[1]) == (
        "L" + builder + ";",
        "Z",
        "validateEagerly",
    )
    assert registers(lib, 0x176798, 0x60)[-1] == 9
    assert lib.ins(0x177118, 0x18)[1] == lib.ins(0x177160, 0x50)[1]
    assert lib.ins(0x177160, 0x52, "Hh") == (0x38, 42)
    lib.call(0x177160, 0x56, "java/lang/Class", "getDeclaredMethods")
    print("Both builder paths use the default eager-validation setting")


def trace(app, lib):
    builders(lib)
    assert app.ins(0x1C2734, 0x39) == (0x313, 200)
    assert app.ins(0x1C2734, 0x41) == (0x112, 0x111)
    method = app.ins(0x1BB030, 0x4CD)[1]
    proto = app.read(app.word(92) + 8 * method + 2, "H")[0]
    params = app.word(app.word(76) + 12 * proto + 8)
    assert app.word(params) == 2
    assert [app.typename(x) for x in app.read(params + 4, "HH")] == [
        "Ljava/lang/Iterable;",
        "Lio/reactivex/functions/Function;",
    ]
    zip_class = RX + "internal/operators/observable/ObservableZip"
    lib.call(0xA7050, 0x14, zip_class, "<init>")
    lib.call(0xFB590, 0x40, zip_class + "$ZipCoordinator", "subscribe")
    drain = 0xFB054
    lib.call(drain, 0x64, RX + "functions/Function", "apply")
    lib.call(drain, 0x6A, RX + "internal/functions/ObjectHelper", "requireNonNull")
    assert lib.ins(0xAB9D4, 0) == (0x38, 3)
    lib.call(0xAB9D4, 3, "bz0", "p")
    app.call(0x263004, 2, "java/lang/NullPointerException", "<init>")
    assert app.ins(0x263004, 5, "H") == (0x27,)
    # One padded try item, handler offset 1, catch-all at 0x76.
    assert lib.read(drain + 6, "H") == (1,) and lib.word(drain + 12) == 129
    assert lib.read(drain + 16 + 130 * 2, "IHH3B") == (0x5E, 16, 1, 1, 0, 0x76)
    lib.call(drain, 0x6E, RX + "Observer", "onNext")
    lib.call(drain, 0x7A, zip_class + "$ZipCoordinator", "cancel")
    lib.call(0xFAF98, 3, zip_class + "$ZipCoordinator", "cancelSources")
    lib.call(drain, 0x7D, RX + "Observer", "onError")
    print("Diagnostic zip null rejection and cancellation verified")
    assert packed(app, 0x1C2734, 4, 0) == 0x43
    assert packed(app, 0x1C2734, 4, 1) == 0x2B
    assert packed(app, 0x1BB030, 12, 4) == 0x5FF
    for pc, method in [
        (9, "create"),
        (0x13, "flatMap"),
        (0x1B, "subscribeOn"),
        (0x23, "observeOn"),
        (0x2D, "subscribe"),
    ]:
        app.call(0x1C68EC, pc, OBS, method)
    assert app.ins(0x1C68EC, 0xF, "H") == (0x212,)
    assert app.ins(0x1C68EC, 0x29, "H") == (0x4212,)
    app.call(0x1BB030, 0x618, "com/dc/bm7_tracker/db/dao/RealDao", "replace")
    app.call(0x1BB030, 0x4CD, OBS, "zip")
    app.call(0x1BB030, 0x4EB, OBS, "subscribe")
    assert registers(app, 0x1BB030, 0x4EB) == [1, 2, 3]
    assert packed(app, 0x24A11C, 4, 1) == 0x28
    app.call(0x24A11C, 0x2E, "com/blankj/utilcode/util/SPUtils", "remove")
    assert (
        app.field(app.ins(0x5D8CF0, 0x28)[1])[2]
        == lib.field(lib.ins(0xA795C, 0)[1])[2]
        == "ON_ERROR_MISSING"
    )
    lib.call(0xA795C, 8, OBS, "subscribe")
    lib.call(0xA79D4, 0x16, RX + "internal/observers/LambdaObserver", "<init>")
    lib.call(0xAD610, 0xD, RX + "functions/Consumer", "accept")
    app.call(
        0x5D872C,
        2,
        RX + "internal/functions/Functions$OnErrorMissingConsumer",
        "accept",
    )
    app.call(0x5D8748, 2, RX + "exceptions/OnErrorNotImplementedException", "<init>")
    app.call(0x5D8748, 5, PLUGIN, "onError")
    lib.call(0x110D8C, 0x1A, RX + "functions/Consumer", "accept")
    lib.call(0x110D8C, 0x28, PLUGIN, "uncaught")
    assert lib.ins(0x110ED8, 4)[1] == lib.ins(0x110D8C, 0)[1]
    assert packed(app, 0x263734, 7, 0) == 0x162
    assert app.ins(0x263734, 2, "H") == (0x2112,)
    app.call(0x263734, 0x203, "ss0", "<init>")
    assert registers(app, 0x263734, 0x203) == [0, 1]
    app.call(0x263734, 0x206, PLUGIN, "setErrorHandler")
    assert app.ins(0x24A11C, 0x76, "HHi") == (256, 2, 0)
    app.call(0x24A11C, 0xB, "java/lang/Throwable", "printStackTrace")
    app.call(0x24A11C, 0x24, "sr0", "a")
    app.call(0x247ED0, 0, "com/blankj/utilcode/util/AppUtils", "isAppDebug")
    app.call(0x247EFC, 8, "sr0", "i")
    app.call(0x248038, 4, "sr0", "h")
    app.call(0x248038, 0xE, "rx", "b")
    app.call(0x1C1E40, 0x24, "android/bluetooth/BluetoothDevice", "getAddress")
    assert app.ins(0x1C1E40, 0x28)[1] == app.ins(0x1F78B8, 0x2D)[1]
    assert app.field(app.ins(0x1F78B8, 0x29)[1]) == ("Lnf;", "Z", "d")
    assert app.ins(0x1F78B8, 0x2B, "Hh") == (0x338, -22)
    app.call(0x1F78B8, 0x2F, "java/util/ArrayList", "add")
    assert app.ins(0x248038, 0x2A, "H") == (0x7312,)
    app.call(0x248038, 0x2B, "fl0", "<init>")
    app.call(0x248038, 0x30, "java/util/concurrent/Executor", "execute")
    assert packed(app, 0x23825C, 0x17, 7) == 0x1AA
    app.call(0x23825C, 0x204, "java/lang/String", "replaceAll")
    app.call(0x23825C, 0x261, "java/io/FileOutputStream", "write")
    app.call(0x23825C, 0x264, "java/io/FileOutputStream", "close")
    print(
        "Sync error routing, distinct zip failure and ready-address log fan-out verified"
    )


if __name__ == "__main__":
    root = Path(sys.argv[1])
    app = Code(root, "classes.dex")
    gates(app)
    join(root, app)
    trace(app, Code(root, "classes2.dex"))
