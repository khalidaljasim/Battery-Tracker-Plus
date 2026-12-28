"""Targeted checks for background BLE and version metadata."""

SQL = "android/database/sqlite/SQLiteDatabase"
SERVICE = "android/app/Service"
RX = "io/reactivex/Observable"
DAO = "com/dc/bm7_tracker/db/dao/VersionDao"
CALLS = {
    0x4090E0: (5, "io/reactivex/disposables/CompositeDisposable", "<init>"),
    0x409154: (2, RX, "retry"),
    0x409198: (0xAE, "android/bluetooth/BluetoothDevice", "connectGatt"),
    0x409370: (0x58, "android/content/Context", "registerReceiver"),
    0x40946C: (0x9A, SERVICE, "stopForeground"),
    0x409F3C: (0x16, SERVICE, "startForeground"),
    0x408EC4: (0x4D, "android/os/Handler", "postDelayed"),
    0x40A000: (0x2E, RX, "interval"),
    0x410490: (2, DAO, "<init>"),
    0x4106B0: (0, DAO + "$DaoHolder", "a"),
    0x4104C8: (0x11, SQL, "delete"),
    0x410544: (0xC, SQL, "delete"),
    0x4106CC: (0x1D, SQL, "query"),
    0x4105B4: (0x4D, SQL, "replace"),
}
BODIES = {i: "application" if i < 0x410490 else "dao" for i in CALLS}
BODIES[0x408E34] = "application"


def checks(d):
    assert d.ins(0x408E34, 0) == (0x12, 0x11)
    for item, args in CALLS.items():
        d.call(item, *args)
    d.call(0x408EC4, 0x57, SERVICE, "onStartCommand")
    d.call(0x4106CC, 0x49, "com/dc/bm7_tracker/mvp/model/VersionBean", "setVersion")
    for item, pc, store in [
        (0x19A258, 0x130, 0x433),
        (0x1C1E40, 0x15, 0x49),
        (0x1C5754, 0x1E, 0x158),
        (0x4250D4, 0x3B, 0x3E),
        (0x4252FC, 7, 0xF5),
    ]:
        val = d.ins(item, pc)[0]
        op, idx = d.ins(item, store)
        assert val & 0xF0FF == 0x1012 and op & 0xFFF == 0x59 | (val & 0xF00)
        assert d.field(idx)[2] == "f"
