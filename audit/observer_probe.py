"""Join the Android lifecycle dispatcher to the pinned app-linked class set."""

import json
import sys
from pathlib import Path

from vendor_dispatch_probe import Code


def check(root):
    d = Code(root, "classes.dex")
    assert d.typename(d.ins(0x1D64A8, 0x6F)[1]) == "Lv21;"
    d.call(0x1D64A8, 0x71, "java/lang/reflect/Method", "getAnnotation")
    d.call(0x3A3C7C, 0x17, "kn", "a")
    for pc in [12, 23]:
        d.call(0x3A3CC8, pc, "in", "a")
    assert d.field(d.ins(0x3A3CC8, 15)[1]) == ("Lvo0;", "Lvo0;", "ON_ANY")
    for pc in [32, 40, 45]:
        d.call(0x1D634C, pc, "java/lang/reflect/Method", "invoke")
    with (root / "AG_Master_Audit/method_evidence.jsonl").open() as f:
        linked = {(r["dex"], r["class"]) for r in map(json.loads, f)}
    classes = json.loads((root / "apk-audit/full_dex_index.json").read_text())[
        "classes"
    ]
    seen = set()
    hits = []
    count = 0
    for name in ("classes.dex", "classes2.dex"):
        dex = d if name == "classes.dex" else Code(root, name)
        for i, r in enumerate(c for c in classes if c["dex"] == name):
            key = (name, r["class"])
            if key not in linked:
                continue
            seen.add(key)
            base = dex.word(100) + 32 * i
            assert dex.typename(dex.word(base)) == key[1]
            directory = dex.word(base + 20)
            if not directory:
                continue
            _, fields, methods = dex.read(directory, "III")
            for j in range(methods):
                method, annotations = dex.read(directory + 16 + 8 * (fields + j), "II")
                count += 1
                for k in range(dex.word(annotations)):
                    p = dex.word(annotations + 4 + 4 * k)
                    payload, idx = dex.leb(p + 1)
                    if dex.typename(idx) == "Lv21;" and dex.data[p] == 1:
                        p, n = dex.leb(payload)
                        p, keyindex = dex.leb(p)
                        tag = dex.data[p]
                        assert (
                            n == 1
                            and dex.string(keyindex) == "value"
                            and tag & 31 == 0x1B
                        )
                        enum = dex.field(
                            int.from_bytes(
                                dex.data[p + 1 : p + 2 + (tag >> 5)], "little"
                            )
                        )
                        hits.append((name, method, enum))
    assert seen == linked
    assert (len(seen), count) == (490, 904)
    banner = "com/zhpan/bannerview/BannerViewPager"
    assert len(hits) == 3
    for (name, mid, enum), (expected, event, item, callback, helper) in zip(
        sorted(hits),
        [
            (49509, "ON_DESTROY", 0x5D59AC, "onDestroy", "h"),
            (49512, "ON_PAUSE", 0x5D59F0, "onPause", "h"),
            (49514, "ON_RESUME", 0x5D5A5C, "onResume", "g"),
        ],
        strict=True,
    ):
        assert (
            name == "classes.dex"
            and mid == expected
            and enum == ("Lvo0;", "Lvo0;", event)
        )
        assert d.method(mid) == ("L" + banner + ";", callback)
        d.call(item, 0, banner, helper)
        assert d.ins(item, 3, "H") == (14,)
    d.call(0x5D5ECC, 0x1B, "android/view/View", "isAttachedToWindow")
    d.call(0x5D5ECC, 0x3A, "android/os/Handler", "postDelayed")
    d.call(0x5D5F5C, 8, "android/os/Handler", "removeCallbacks")
    print(
        "490 linked classes, 904 annotated method entries, three banner lifecycle hooks"
    )


if __name__ == "__main__":
    check(Path(sys.argv[1]))
