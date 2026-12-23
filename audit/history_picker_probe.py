"""Targeted offline checks for HistoryActivity calendar and date selection."""

import sys
from pathlib import Path

from action_path_probe import APP, DAO, packed, string, target
from vendor_dispatch_probe import Code

CHART = APP + "util/chart/SingleSelectChart"
CAL = "java/util/Calendar"
DAY = APP + "mvp/model/DayItem"


def verify(d):
    target(d, 0x1B989C, 0x2F3, "HistoryActivity")
    d.call(0x41B07C, 0xB, CHART, "setBatteryInfo")
    for tag, start, field_pc, name, call_pc, operands in (
        (1, 0xFB, 0x100, "x", 0x105, 0x1A9),
        (2, 0xED, 0xF2, "w", 0xF7, 0xA9),
    ):
        assert packed(d, 0x28CCA4, 6, tag) == start
        assert d.field(d.ins(0x28CCA4, field_pc)[1])[2] == name
        d.call(0x28CCA4, call_pc, CHART, "q")
        assert d.ins(0x28CCA4, call_pc + 2, "H")[0] == operands
    assert d.ins(0x28CCA4, 2) == (0x12, 0x1112)
    d.call(0x424F4C, 0x21, CAL, "setTimeInMillis")
    d.call(0x424F4C, 0x26, "nu", "b")
    for pc in (0x16, 0x38):
        d.call(0x1EC1D0, pc, CAL, "set")
    d.call(0x1EC1D0, 0x32, CAL, "getActualMaximum")
    assert d.ins(0x1EC1D0, 0x27) == (0x716, 0)
    d.call(0x1EC1D0, 0x45, DAY, "<init>")
    d.call(0x194CEC, 0x3CB, DAY, "isEnable")
    d.call(0x412E70, 6, CAL, "getTimeInMillis")
    assert d.ins(0x412E70, 0xC) == (0x43C, 4)
    assert d.ins(0x1EC0E0, 0x62) == (0x113, 13)
    assert packed(d, 0x190E3C, 4, 13) == 0x26
    d.call(0x190E3C, 0x32, DAY, "getTime")
    assert d.ins(0x190E3C, 0x3A) == (0x639, 3)
    d.call(0x190E3C, 0x3D, "android/app/Dialog", "dismiss")
    d.call(0x190E3C, 0x54, CHART, "s")
    print(
        "PASS selected battery, start/end picker, grid, future label and zero placeholder"
    )
    for pc in (6, 11):
        d.call(0x42517C, pc, CAL, "setTimeInMillis")
    assert d.ins(0x42517C, 2) == (0xDA, 0x200)
    assert d.ins(0x42517C, 0x13) == (0x638, 0x28)
    assert d.ins(0x42517C, 0x4C, "H")[0] == 0x57B
    for pc in (0x26, 0x4D):
        d.call(0x42517C, pc, CAL, "add")
    d.call(0x42517C, 0x94, "android/view/View", "setEnabled")
    for item, pc in (
        (0x42517C, 0xB4),
        (0x4242F0, 0x88),
        (0x424418, 0x87),
        (0x425930, 0xBF),
    ):
        d.call(item, pc, CHART, "getHistory")
    print("PASS start/end arithmetic, forward control and local range dispatch")
    d.call(0x424F4C, 0x3E, "ah0", "c")
    for pc in (0x10, 0x4D):
        d.call(0x1EC004, pc, "nu", "b")
    for pc in (0x25, 0x62):
        d.call(0x1EC004, pc, "ah0", "c")
    assert d.ins(0x1EC004, 0x46) == (0x638, 3)
    assert d.ins(0x22D418, 5, "H")[0] == 0x212
    assert packed(d, 0x22D378, 6, 0) == 0x17
    d.call(0x22D378, 0x1D, DAO + "RecordDao", "getDay")
    assert string(d, 0x40E454, 0x48) == "select * from Record_Table where yyyyMMdd=?"
    d.call(0x40E454, 0x62, "java/util/List", "contains")
    assert d.ins(0x22D418, 0x1F) == (0x613, 8)
    assert packed(d, 0x1BB030, 0xC, 8) == 0x55A
    d.call(0x1BB030, 0x568, "android/app/Dialog", "isShowing")
    assert d.ins(0x1BB030, 0x56C) == (0x38, 14)
    assert d.field(d.ins(0x1BB030, 0x573)[1])[2] == "h"
    d.call(0x1BB030, 0x577, "p91", "d")
    print(
        "PASS month navigation, local daily query, address filter and visible dialog delivery"
    )

    # Only these four direct preflight callers appear in the application index.
    for item, constant, store, reg in (
        (0x4250D4, 0x3B, 0x3E, 2),
        (0x4252FC, 7, 0xF5, 3),
        (0x1C5754, 0x1E, 0x158, 7),
        (0x19A258, 0x130, 0x433, 10),
    ):
        assert d.ins(item, constant, "H")[0] == 0x1012 + (reg << 8)
        op, field = d.ins(item, store)
        assert op & 0xFFF == 0x59 + (reg << 8)
        assert d.field(field) == ("Lbg;", "I", "f")
        d.call(item, store + 2, "bg", "j")
    assert d.ins(0x19A258, 2) == (0x2112, 0x212)
    assert d.ins(0x19A258, 0x1CC) == (0x1F32, 4)
    assert d.ins(0x19A258, 0x1D0) == (0x16, 0)
    d.call(0x19A258, 0x1D2, "bg", "h")
    assert d.ins(0x19A258, 0x1D4, "H")[0] == 0x1024
    assert d.ins(0x1C5B84, 0xE2, "H")[0] == 0xC05C
    d.call(0x1C5B84, 0xED, "rx", "f")
    print("PASS four preflight mode assignments and separate mode 2 branch operands")


if __name__ == "__main__":
    verify(Code(Path(sys.argv[1]), "classes.dex"))
