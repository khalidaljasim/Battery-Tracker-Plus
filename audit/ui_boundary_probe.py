"""Validate known resource-use sites outside the app method join. No DEX scan."""

import json
import sys
from collections import Counter
from pathlib import Path

from subscriber_probe import registers
from vendor_dispatch_probe import Code

# Offsets to actual consumers for non-adjacent resource operands.
calls = {
    (0x18E3BC, 0x15): 4,
    (0x244B7C, 6): 4,
    (0x1CF35C, 0x208): 5,
    (0x520F7C, 0x2B1): 6,
    (0x520F7C, 0x272): 4,
    (0x3AB94C, 0x4A0): 6,
    (0x26DD8C, 10): 4,
    (0x26D844, 10): 4,
    (0x26DC18, 10): 4,
    (0x51F9B4, 7): 4,
    (0x1B603C, 0x38): 7,
    (0x28DDEC, 0x4D): 7,
    (0x3ACB20, 0x23): 8,
    (0x509B08, 0x53): 7,
    (0x50AD58, 0x2C): 7,
    (0x3AAB70, 0x22): 0x3C - 0x22,
    (0x3AB94C, 0x17): 0x41 - 0x17,
    (0x3AD0D4, 0x7F): 0x9C - 0x7F,
    (0x505EE0, 0x31): 0x4A - 0x31,
    (0x505EE0, 0x3A): 0x51 - 0x3A,
    (0x53795C, 0x42): 15,
    (0x53795C, 0x3E): 19,
    (0x3ACB20, 0x1F): 12,
}
fields = {
    (0x2CD000, 11): "f",
    (0x2CD000, 16): "g",
    (0x233B8C, 0x48): "s",
    (0x235528, 0x3E): "s",
    (0x2A02F0, 0x166): "n",
    (0x1AE2F4, 0x16C): "r",
}
sinks = {
    "Landroid/view/LayoutInflater;": {"inflate"},
    "Landroid/content/Context;": {"getString"},
    "Landroid/content/res/Resources;": {"getString", "getText"},
    "Landroid/content/res/TypedArray;": {"getResourceId"},
    "Landroid/widget/TextView;": {"setText"},
    "Landroid/widget/ArrayAdapter;": {"setDropDownViewResource"},
    "Ldw0;": {"<init>"},
    "Lcom/google/android/material/bottomsheet/BottomSheetBehavior;": {"w"},
}


def sink(d, item, pc, rid):
    op, value = d.ins(item, pc, "HI")
    assert op & 255 == 20 and value == rid
    reg = op >> 8
    key = item, pc
    if key in fields:
        op, idx = d.ins(item, pc + (6 if item == 0x2A02F0 else 3))
        assert (
            op & 255 == 0x59
            and (op >> 8) & 15 == reg
            and d.field(idx)[2] == fields[key]
        )
        return "field"
    if item in (0x503978, 0x2657FC, 0x1D6A68, 0x1FF3D8, 0x26BE58):
        assert d.ins(item, 3, "H") == ((reg << 8) | 15,)
        return "return"
    off = pc + calls.get(key, 3)
    if off == pc + 7:
        assert d.ins(item, pc + 3, "H") == (0x428,)
    owner, method = d.method(d.ins(item, off)[1])
    assert method in sinks[owner]
    assert reg in registers(d, item, off), (hex(item), hex(pc))
    return method


def check(root):
    d = Code(root, "classes.dex")
    linked = {
        (r["dex"], int(r["offset"], 16))
        for r in map(
            json.loads,
            (root / "AG_Master_Audit/method_evidence.jsonl").read_text().splitlines(),
        )
    }
    rows = json.loads(
        (root / "beta14-systematic-audit/ui_disposition.json").read_text()
    )
    counts = Counter()
    classes = Counter()
    methods = set()
    for r in rows:
        for name, _, _, item, pc in r["direct_const_sites"]:
            item = int(item, 16)
            if (name, item) in linked or r["disposition"] == "workflow":
                continue
            assert name == "classes.dex"
            methods.add(item)
            counts[sink(d, item, int(pc, 16), int(r["resource_id"], 16))] += 1
            classes[r["disposition"]] += 1
    assert classes == {"generic_ui": 13, "platform_or_sdk_named": 131}
    for item, pc in ((0x51CBA4, 0x75), (0x5300B4, 0x51), (0x1B5C38, 0x62)):
        d.call(item, pc, "android/os/Bundle", "putCharSequence")
    for item, pc in ((0x233F98, 0x74), (0x3C62B8, 0x1FC), (0x234A94, 0x280)):
        d.call(item, pc, "android/widget/TextView", "setText")
    d.call(0x2031C0, 0x95, "j30", "c")
    d.call(0x2031C0, 0x9F, "android/content/res/Resources", "getText")
    d.call(0x20318C, 8, "android/view/View", "setContentDescription")
    d.call(0x53795C, 0x55, "android/view/View", "setContentDescription")
    d.call(0x2031C0, 0xA3, "i30", "f")
    d.call(0x504CB4, 4, "android/content/res/Resources", "getString")
    d.call(
        0x504CB4,
        0x24,
        "android/view/accessibility/AccessibilityNodeInfo$AccessibilityAction",
        "getLabel",
    )
    d.call(0x504CB4, 0xA1, "java/util/List", "add")
    assert d.ins(0x254178, 12)[1] == d.ins(0x254064, 5)[1]
    d.call(0x254064, 7, "android/view/LayoutInflater", "inflate")
    assert d.ins(0x233B8C, 0x4B)[1] == d.ins(0x235528, 0x41)[1] == d.ins(0x3C62B8, 5)[1]
    d.call(0x3C62B8, 8, "android/view/View", "inflate")
    d.call(0x3C62B8, 14, "androidx/appcompat/app/AppCompatActivity", "setContentView")
    assert len(methods) == 73 and counts == {
        "getString": 71,
        "inflate": 43,
        "getResourceId": 7,
        "field": 6,
        "return": 5,
        "setText": 5,
        "w": 3,
        "<init>": 2,
        "setDropDownViewResource": 1,
        "getText": 1,
    }
    print(len(methods), counts)


if __name__ == "__main__":
    check(Path(sys.argv[1]))
