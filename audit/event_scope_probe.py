"""Check the event-specific body ledger against private indexed methods and DEX."""

import csv
import json
import sys
from pathlib import Path

from event_routes_probe import literal
from vendor_dispatch_probe import Code

ROOT = Path(__file__).parent
SQL = "android/database/sqlite/SQLiteDatabase"
APP = "com/dc/bm7_tracker/"
GROUPS = {
    "dao": "40be5c 40bf80 40be94 40bf10 40c084 40c17c 40c3fc 40c4dc 40c728 "
    "40c514 40c590 40c82c 40c924 40c600 40cbc4",
    "model": "412b2c 412bcc",
    "gauge": "412848 4128bc 41291c 412b44",
    "application": "41a350 41a378 41a5c0 41a770 41a798 41a854 41a808 41a86c "
    "41a9cc 41a9f4 41ac4c 41ae00 41ae28 41af10 41ae98 41af28",
}
BODIES = {
    int(x, 16): group for group, offsets in GROUPS.items() for x in offsets.split()
}
FRAGMENTS = {"Lsn1;", "Lvn1;", "Lpl1;", "Lql1;", "Lrl1;", "Lsl1;"}
NAMES = {
    "DBHelper$ChargeTestTable",
    "DBHelper$CrankTestTable",
    "CrankVoltBean",
    "CrankVoltBean$1",
    "ChargeBean",
    "ChargeDao",
    "CrankDao",
    "StepActivity",
    "ChargeDao$DaoHolder",
    "CrankDao$DaoHolder",
    "ChargeActivity",
    "CrankActivity",
    "ChargeDesActivity",
    "CrankDesActivity",
}


def checks(d):
    for prefix, holder, get, delete, clear, month, queue, replace, blob in (
        (
            "Charge",
            0x40BE5C,
            0x40BF80,
            0x40BE94,
            0x40BF10,
            0x40C084,
            0x40C17C,
            0x40C3FC,
            "data",
        ),
        (
            "Crank",
            0x40C4DC,
            0x40C728,
            0x40C514,
            0x40C590,
            0x40C82C,
            0x40C924,
            0x40CBC4,
            "databean",
        ),
    ):
        dao = APP + "db/dao/" + prefix + "Dao"
        d.call(holder, 2, dao, "<init>")
        assert d.field(d.ins(holder, 5)[1])[2] == "dao"
        d.call(get, 0, dao + "$DaoHolder", "a")
        assert literal(d, delete, 11) == "mac=?"
        for item, pc in ((delete, 17), (clear, 12)):
            assert literal(d, item, 9) == prefix.lower() + "_test_table"
            d.call(item, pc, SQL, "delete")
        assert literal(d, month, 18) == blob
        assert literal(d, month, 44) == "mac = ? and test_time_cn = ?"
        assert literal(d, month, 46) == "test_time DESC"
        d.call(month, 0x4E, "java/io/ObjectInputStream", "readObject")
        assert literal(d, queue, 11 if prefix == "Charge" else 5) == "isupload =?"
        d.call(
            queue,
            60 if prefix == "Charge" else 57,
            "java/io/ObjectInputStream",
            "readObject",
        )
        for pc, action in (
            (17, "beginTransaction"),
            (48, "setTransactionSuccessful"),
            (59, "endTransaction"),
        ):
            d.call(replace, pc, SQL, action)
        d.call(replace, 36, dao, "replace")
    assert d.ins(0x40C600, 19)[1] == 5
    d.call(0x40C600, 57, SQL, "query")
    d.call(0x412B2C, 0, "com/google/gson/reflect/TypeToken", "<init>")
    d.call(0x412BCC, 16, "com/google/gson/Gson", "fromJson")
    d.call(0x412BCC, 29, "java/util/List", "remove")
    for item, field in (
        (0x412B44, "voltage"),
        (0x41291C, "rippleVolt"),
        (0x412848, "loadVolt"),
        (0x4128BC, "noloadVolt"),
    ):
        assert d.field(d.ins(item, 0)[1])[2] == field
    for item in (0x41A350, 0x41A9CC, 0x41A854, 0x41AF10):
        d.call(item, 0, "androidx/appcompat/app/AppCompatActivity", "<init>")
    for item in (0x41A350, 0x41A9CC):
        d.call(item, 5, "java/util/ArrayList", "<init>")
    for item in (0x41A808, 0x41AE98):
        d.call(item, 9, "android/view/LayoutInflater", "inflate")
    for item in (0x41A86C, 0x41AF28):
        d.call(item, 7, APP + "mvp/base/BaseActivity", "n")
    for item in (0x41A378, 0x41A9F4):
        assert d.field(d.ins(item, 0x33)[1])[2] == "StoredEnergy"
        assert literal(d, item, 0x37) == "6"
        d.call(item, 0x43, "java/util/ArrayList", "add")
    for item, pc in ((0x41A5C0, 0xB4), (0x41AC4C, 0xB5)):
        d.call(item, 9, "android/app/Activity", "finish")
        d.call(item, pc, "android/widget/PopupWindow", "showAsDropDown")
    for item in (0x41A770, 0x41AE00):
        d.call(item, 7, "i40", "k")
    for item in (0x41A798, 0x41AE28):
        assert d.ins(item, 16)[1] == 100
        d.call(item, 31, "java/lang/String", "equalsIgnoreCase")
        d.call(item, 43, "android/widget/ImageView", "setSelected")


def main(root):
    d = Code(root, "classes.dex")
    checks(d)
    with (ROOT / "NAMED_METHODS.tsv").open() as f:
        ledger = {r["ID"]: r["evidence"] for r in csv.DictReader(f, delimiter="\t")}
    named, fragments, callers = set(), set(), set()
    with (root / "AG_Master_Audit/method_evidence.jsonl").open() as f:
        for r in map(json.loads, f):
            c = r["class"]
            item = int(r["offset"], 16)
            if c.split("/")[-1][:-1] in NAMES or c in FRAGMENTS:
                assert r["dex"] == "classes.dex"
                assert d.method(int(r["id"].split("-")[-1])) == (c, r["method"])
                if c in FRAGMENTS:
                    fragments.add(item)
                else:
                    named.add(item)
                    assert not ledger[r["id"]].startswith(("open", "ref:"))
                for pc, owner, name in r["calls"]:
                    d.call(item, pc, owner[1:-1], name)
            if c.split("/")[-1][:-1] not in NAMES:
                for pc, owner, name in r["calls"]:
                    if owner.split("/")[-1][:-1] in NAMES:
                        d.call(item, pc, owner[1:-1], name)
                        callers.add(item)
    assert len(named) == 60 and set(BODIES) <= named
    assert len(fragments) == 57
    assert callers == {
        0x1B2C54,
        0x1C3E68,
        0x1C4080,
        0x40A1B8,
        0x40A360,
        0x1B6D34,
        0x1E7E68,
        0x296C1C,
        0x1C3308,
        0x2978A4,
        0x18E5FC,
        0x262A64,
        0x1C3978,
    }
    print("PASS 60 named bodies, 57 fragment/observer bodies, 13 external callers")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    main(Path(sys.argv[1]))
