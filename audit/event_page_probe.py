"""Pin the test screens to their bundled pager and lifecycle callbacks."""

import sys
from pathlib import Path

from action_path_probe import packed, string
from vendor_dispatch_probe import Code

VP = "androidx/viewpager2/widget/ViewPager2"
ADAPTER = "androidx/viewpager2/adapter/a"
LIST = "java/util/ArrayList"


def pages(d):
    for item, base in ((0x41A9F4, 0xC8), (0x41A378, 0xBF)):
        d.call(item, base, "kz0", "<init>")
        d.call(item, base + 9, VP, "setAdapter")
        d.call(item, base + 18, LIST, "size")
        d.call(item, base + 22, VP, "setOffscreenPageLimit")
        d.call(item, base + 59, LIST, "indexOf")
        d.call(item, base + 63, VP, "d")
    assert d.ins(0x3C46E4, 0) == (0x1012, 0x235)
    assert d.ins(0x3C46E4, 3) == (0xF012, 0x233)
    d.call(0x3C46E4, 9, "zb", "m")
    d.call(0x1AD2A0, 2, "java/lang/IllegalArgumentException", "<init>")
    assert d.ins(0x1AD2A0, 5, "H")[0] == 0x27
    d.call(0x3C4520, 4, VP, "e")
    assert d.ins(0x3C4540, 4, "H")[0] == 0x112
    d.call(0x3C4540, 0x1B, "java/lang/Math", "max")
    d.call(0x3C4540, 0x25, "java/lang/Math", "min")
    print("PASS missing index clamp and zero eligible page rejection")


def restoration(d):
    assert d.ins(0x263DC4, 0, "H")[0] == 0x12
    assert packed(d, 0x263CCC, 2, 0) == 0x10
    d.call(0x263CCC, 0x12, "java/util/List", "get")
    assert d.ins(0x3C31E4, 0x31, "H")[0] == 0xA081
    d.call(0x3C31E4, 0x34, "bs0", "c")
    assert d.ins(0x3C31E4, 0x38) == (0x43A, 3)
    d.call(0x3C31E4, 0x3B, ADAPTER, "o")
    d.call(0x3C31E4, 0x47, "androidx/fragment/app/Fragment", "setInitialSavedState")
    d.call(0x3C3E18, 0x27, VP, "c")
    d.call(0x3C446C, 0x28, VP, "c")
    d.call(0x3C43E0, 0x18, ADAPTER, "t")
    for write, read, key in ((0x5C, 0x37, "f#"), (0x7A, 0x58, "s#")):
        assert string(d, 0x3C39A0, write) == string(d, 0x3C3700, read) == key
    d.call(0x3C3700, 0x50, "androidx/fragment/app/r", "D")
    d.call(0x3C3700, 0x74, ADAPTER, "n")
    for item in (0x1E9794, 0x1D1238):
        d.call(item, 4, LIST, "get")
        d.call(item, 0x7F, "rx", "d")
    print("PASS position-based fragment binding, saved keys and current list callbacks")


def callbacks(d):
    for (
        cls,
        setup,
        resume,
        guard,
        add,
        event,
        compare,
        render,
        callback,
        success,
        destroy,
    ) in (
        (
            "vn1",
            0x297D44,
            0x297E8C,
            5,
            0x3A,
            0x297E48,
            0xF,
            0x15,
            0x297F38,
            0x1D,
            0x297E20,
        ),
        (
            "sn1",
            0x2973E0,
            0x2975E8,
            8,
            0x3C,
            0x29756C,
            0x12,
            0x2E,
            0x2976FC,
            0x1E,
            0x297544,
        ),
    ):
        assert string(d, setup, 0xA) == "param1"
        op, jump = d.ins(resume, guard)
        assert op == 0x39 and d.ins(resume, guard + jump, "H")[0] == 0xE
        d.call(resume, add, "io/reactivex/disposables/CompositeDisposable", "add")
        d.call(event, compare, "java/lang/String", "equalsIgnoreCase")
        d.call(event, render, cls, "r")
        assert packed(d, callback, 2, 0) == success - 10
        d.call(callback, success, cls, "r")
        d.call(destroy, 7, "i40", "k")
    d.call(0x2636C0, 7, "fd", "b")
    d.call(0x1B3058, 2, "io/reactivex/disposables/CompositeDisposable", "clear")
    print("PASS loaded result skips, address guards, local delivery and cleanup")


if __name__ == "__main__":
    code = Code(Path(sys.argv[1]), "classes.dex")
    pages(code)
    restoration(code)
    callbacks(code)
