"""Check replay queue ownership and late-write paths against build 29 offline."""

import sys
from pathlib import Path

from action_path_probe import APP, DAO, packed, string
from subscriber_probe import registers, result
from vendor_dispatch_probe import Code

DB = APP + "db/DbManager"
SERVICE = APP + "ble/BleService"
RX = "io/reactivex/disposables/"


def queue(d, crank):
    if crank:
        dao, method, dest = "CrankDao", "getCrankTestListNotUpload", "i"
        read, query, exits, op, enqueue = 0x40C924, 0x1B, [0x76], 0x1BE, 0x1C8
        owner, ctor, save, tag, args = 0x40A360, 0xCC, 0x40CA88, 3, [1, 8, 2, 9, 3]
    else:
        dao, method, dest = "ChargeDao", "getChargeTestListNotUpload", "h"
        read, query, exits, op, enqueue = 0x40C17C, 0x20, [0x52, 0x72], 0x1AD, 0x1B7
        owner, ctor, save, tag, args = 0x40A1B8, 0xA6, 0x40C2C0, 4, [2, 7, 1, 8, 3]
    alloc, typ = d.ins(read, 0)
    assert alloc & 255 == 0x22 and d.typename(typ) == "Ljava/util/ArrayList;"
    for pc in exits:
        assert d.ins(read, pc, "H") == ((alloc & 0xFF00) | 0x11,)
    assert string(d, read, 5 if crank else 11) == "isupload =?"
    assert string(d, read, 7 if crank else 13) == "0"
    d.call(read, query, "android/database/sqlite/SQLiteDatabase", "query")
    assert d.ins(read, query - (4 if crank else 3), "HHH") == (
        (0x612, 0x712, 0x212) if crank else (0x712, 0x812, 0x612)
    )
    d.call(0x18E5FC, op, DAO + dao, method)
    reg = result(d, 0x18E5FC, op)
    d.call(0x18E5FC, op + 4, "java/util/List", "size")
    assert registers(d, 0x18E5FC, op + 4) == [1]
    assert reg == (2 if crank else 1)
    assert d.ins(0x18E5FC, op + 7, "HHH") == (
        (0x10A, 0x13D, 5) if crank else (0x20A, 0x23D, 5)
    )
    assert d.ins(0x18E5FC, enqueue - 2)[0] & 255 == 0x3D
    d.call(0x18E5FC, enqueue, SERVICE, dest)
    assert registers(d, 0x18E5FC, enqueue) == [0, reg]
    n, ins = d.read(owner, "HH")
    assert [n - ins, n - ins + 1] == [args[1], args[3]]
    assert result(d, owner, 0xF if crank else 0xA) == args[2]
    d.call(owner, ctor, "vf", "<init>")
    assert registers(d, owner, ctor) == args
    assert d.ins(owner, ctor - 1, "H") == ((tag << 12) | 0x312,)
    assert registers(d, owner, ctor + 3) == [0, args[0]]
    callback = packed(d, 0x1C3308, 9, tag)
    assert d.ins(0x1C3308, callback + 6) == (0x538, 0x2E)
    assert d.ins(0x1C3308, callback + 52, "H") == (14,)
    d.call(0x1C3308, callback + 14, DAO + dao, "replace")
    assert registers(d, 0x1C3308, callback + 17) == [4, 3]
    assert registers(d, 0x1C3308, callback + 49) == [1, 4]
    err = packed(d, 0x1C30DC, 4, tag)
    d.call(0x1C30DC, err, "bd", "onError")
    d.call(0x1C30DC, err + 10, "java/util/List", "size")
    d.call(0x1C30DC, err + 25, "sr0", "a")
    assert d.ins(0x1C30DC, err + 28, "H") == (14,)
    d.call(save, 0x65, DB, "getDb")
    d.call(save, 0x6C, "android/database/sqlite/SQLiteDatabase", "replace")
    print(dao, "query list, capture, success continuation and failure stop passed")


def teardown(d):
    for pc, reg, field in [(2, 2, "c"), (4, 3, "d"), (6, 1, "e")]:
        op, idx = d.ins(0x1C30B0, pc)
        assert op == 0x5B + (reg << 8) and d.field(idx)[2] == field
    d.call(0x409154, 0x16, "io/reactivex/Observable", "subscribe")
    assert d.ins(0x409154, 0x19, "H") == (14,)
    assert d.ins(0x1B2DA8, 4) == (0x39, 0x14)
    d.call(0x1B2DA8, 6, RX + "Disposable", "dispose")
    assert d.ins(0x1B2DA8, 0x18, "H") == (14,)
    d.call(0x1B2C08, 9, "bd", "b")
    d.call(0x40946C, 5, "fd", "b")
    d.call(0x1B3058, 2, RX + "CompositeDisposable", "clear")
    d.call(0x40946C, 0x14, SERVICE, "g")
    assert d.ins(0x4090E0, 0x12)[1] == d.ins(0x40A0F8, 0)[1]
    d.call(0x40A0F8, 2, "java/util/ArrayList", "clear")
    d.call(0x40A0F8, 0x11, RX + "Disposable", "dispose")
    d.call(0x40946C, 0x19, RX + "CompositeDisposable", "clear")
    d.call(0x40946C, 0x4C, DB, "closeDb")
    counter = "java/util/concurrent/atomic/AtomicInteger"
    d.call(0x40AF58, 2, counter, "decrementAndGet")
    assert d.ins(0x40AF58, 6) == (0x39, 9)
    d.call(0x40AF58, 12, "android/database/sqlite/SQLiteClosable", "close")
    assert d.ins(0x40AF58, 0x10)[1] == d.ins(0x40AE88, 0)[1] == d.ins(0x40AF90, 0x12)[1]
    d.call(0x40AE88, 0xB, DB, "init")
    d.call(0x40AF90, 2, counter, "incrementAndGet")
    assert d.ins(0x40AF90, 6, "HHH") == (0x1112, 0x1033, 13)
    d.call(
        0x40AF90, 14, "android/database/sqlite/SQLiteOpenHelper", "getWritableDatabase"
    )
    print("Observer disposal, service cleanup and conditional database reopen passed")


def empty_body(d, lib):
    """Trace non-fused observer delivery including synchronous queue rejection."""
    obs = "io/reactivex/Observer"
    operators = "io/reactivex/internal/operators/observable/"
    assert lib.ins(0x173430, 0x2A) == (0x213, 204)
    assert lib.ins(0x173430, 0x2E) == (0x213, 205)
    lib.call(0x173430, 0x48, "okhttp3/ResponseBody", "close")
    assert lib.ins(0x173430, 0x4B, "H") == (0x512,)
    lib.call(0x173430, 0x4C, "retrofit2/Response", "success")
    assert registers(lib, 0x173430, 0x4C)[0] == 5
    d.call(0x1C7A48, 10, "retrofit2/Response", "body")
    d.call(0x1C7A48, 14, obs, "onNext")
    for item in (0xF2924, 0xF507C):
        lib.call(item, 2, obs, "onNext")
    # The subscribeOn wrapper cannot negotiate QueueDisposable fusion.
    entry = lib.word(100) + 32 * 1375
    assert (
        lib.typename(lib.word(entry))
        == "L" + operators + "ObservableSubscribeOn$SubscribeOnObserver;"
    )
    assert (
        lib.typename(lib.word(entry + 8))
        == "Ljava/util/concurrent/atomic/AtomicReference;"
    )
    interfaces = lib.word(entry + 12)
    assert lib.word(interfaces) == 2
    assert {lib.typename(x) for x in lib.read(interfaces + 4, "HH")} == {
        "L" + obs + ";",
        "L" + RX + "Disposable;",
    }
    assert lib.ins(0xEF144, 12) == (0x38, 0x28)
    lib.call(
        0xEF144, 0x38, "io/reactivex/internal/queue/SpscLinkedArrayQueue", "<init>"
    )
    lib.call(0xEF10C, 12, "io/reactivex/internal/fuseable/SimpleQueue", "offer")
    assert lib.ins(0x1048DC, 0) == (0xC38, 0x50)
    lib.call(0x1048DC, 0x52, "bz0", "p")
    d.call(0x263004, 2, "java/lang/NullPointerException", "<init>")
    assert d.ins(0x263004, 5, "H") == (0x27,)
    # Check actual catch-all coverage rather than assuming onNext is protected.
    for item, pc, expected in [(0x1C7A48, 14, None), (0x1C7B08, 0x20, 0x24)]:
        count = d.read(item + 6, "H")[0]
        base = item + 16 + 4 * ((d.word(item + 12) + 1) // 2)
        handlers = []
        for i in range(count):
            start, size, offset = d.read(base + 8 * i, "IHH")
            if start <= pc < start + size:
                kind, target = d.read(base + 8 * count + offset, "BB")
                assert kind == 0 and target < 128
                handlers.append(target)
        assert handlers == ([] if expected is None else [expected])
    d.call(0x1C7B08, 9, "retrofit2/Call", "clone")
    assert d.ins(0x1C7B08, 0x15, "H") == (0x12,)
    assert d.ins(0x1C7B08, 0x24) == (0x10D, 0xD28)
    d.call(0x1C7B08, 0x3B, "retrofit2/Call", "isCanceled")
    d.call(0x1C7B08, 0x41, obs, "onError")
    d.call(0x1C7A08, 6, obs, "onError")
    lib.call(0xA5200, 0, "io/reactivex/internal/functions/Functions", "alwaysTrue")
    lib.call(0xA5224, 13, operators + "ObservableRetryPredicate", "<init>")
    lib.call(0xF2884, 0x19, obs, "onError")
    lib.call(
        0xF2884,
        0x2B,
        operators + "ObservableRetryPredicate$RepeatObserver",
        "subscribeNext",
    )
    lib.call(
        0xF295C,
        9,
        "io/reactivex/internal/disposables/SequentialDisposable",
        "isDisposed",
    )
    lib.call(0xF295C, 0x12, "io/reactivex/ObservableSource", "subscribe")
    print("Empty HTTP body, queue rejection, catch-all and retry paths passed")


if __name__ == "__main__":
    dex = Code(Path(sys.argv[1]), "classes.dex")
    for kind in (True, False):
        queue(dex, kind)
    teardown(dex)
    empty_body(dex, Code(Path(sys.argv[1]), "classes2.dex"))
