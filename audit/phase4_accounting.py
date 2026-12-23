"""Join private Phase 4 evidence without extracting or scanning bytecode."""

import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

from native_binding_probe import declarations, gates
from vendor_dispatch_probe import Code


def read(path):
    return json.loads(path.read_text())


def table(path):
    with path.open() as stream:
        yield from csv.DictReader(stream, delimiter="\t")


def verify(root):
    saved = root / "beta14-systematic-audit"
    base = root / "apk-audit"
    master = root / "AG_Master_Audit"
    coverage = read(Path(__file__).with_name("COVERAGE.json"))
    assert (
        hashlib.sha256((base / "resources.arsc").read_bytes()).hexdigest()
        == coverage["expected_hashes"]["resources.arsc"]
    )
    dex = {k: Code(root, k) for k in ("classes.dex", "classes2.dex")}
    d = dex["classes.dex"]
    gates(d)
    index = read(base / "full_dex_index.json")
    classes = {(r["dex"], r["class"]): r for r in index["classes"]}
    assert len(classes) == len(index["classes"]) == 12468 and not index["scan_errors"]
    native = read(saved / "native_and_reference_audit.json")
    extra = {r["class"] for r in native["newly_linked_classes"]} | set(
        read(saved / "remaining_reference_audit.json")["summary"][
            "second_hop_candidates"
        ]
    )
    assert len(extra) == 24
    ids = set()
    definitions = Counter()
    bodies = Counter()
    methods = set()
    expected = {}
    messages = Counter()
    for r in table(saved / "methods.tsv"):
        name, owner = r["dex"], r["class"]
        ident = f"M-{name}-{r['method_index']}"
        assert ident not in ids
        ids.add(ident)
        definitions[name, owner] += 1
        item = int(r["code_item_offset"], 16)
        scope = classes[name, owner]["review_scope"]
        if not item:
            continue
        bodies[name, owner] += 1
        methods.add((name, item, owner, r["method"]))
        if "/MsgEvent;" in r["parameter_types"]:
            messages[r["method"]] += 1
        if scope.endswith("_unattributed"):
            if owner not in extra:
                continue
            scope = "additional_reference_candidate"
        expected[ident] = (name, owner, r["method"], item, scope)
    assert messages == {
        "onMsgEvent": 15,
        "onMsgEvents": 7,
        "onMessageEvent": 1,
        "<init>": 1,
    }, messages
    assert len(ids) == 72835 and sum(bodies.values()) == 68602
    for key, r in classes.items():
        assert (definitions[key], bodies[key]) == (r["methods"], r["code_methods"])
    linked = set()
    scopes = Counter()
    owners = set()
    with (master / "method_evidence.jsonl").open() as stream:
        for r in map(json.loads, stream):
            item = int(r["offset"], 16)
            assert expected.pop(r["id"]) == (
                r["dex"],
                r["class"],
                r["method"],
                item,
                r["scope"],
            )
            linked.add((r["dex"], item))
            owners.add((r["dex"], r["class"]))
            scopes[r["scope"]] += 1
    assert not expected and len(owners) == 490 and sum(scopes.values()) == 6376, (
        len(expected),
        len(owners),
        scopes,
    )
    print("Linked", scopes)
    sites = list(table(master / "platform_call_sites.tsv"))
    assert len(sites) == 2048
    dynamic = Counter()
    for r in sites:
        key = (r["dex"], int(r["code_offset"], 16))
        assert (*key, r["class"], r["method"]) in methods
        if (
            r["target_method"] in ("invoke", "newInstance")
            and "Array;" not in r["target_class"]
        ):
            dynamic[key in linked] += 1
            if key in linked:
                dex[key[0]].call(
                    key[1],
                    int(r["instruction"], 16),
                    r["target_class"][1:-1],
                    r["target_method"],
                )
    assert dynamic == {True: 30, False: 249}
    resources = read(base / "resource_inventory.json")
    ui = read(saved / "ui_disposition.json")
    assert len(resources) == 6093 and len(ui) == 738
    assert {k for k, v in resources.items() if v["type"] in ("string", "layout")} == {
        r["resource_id"] for r in ui
    }
    outside = Counter()
    out_methods = set()
    for r in ui:
        rid = r["resource_id"]
        assert all(resources[rid][f] == r[f] for f in ("type", "name"))
        for name, owner, method, offset, pc in r["direct_const_sites"]:
            key = (name, int(offset, 16))
            assert (*key, owner, method) in methods
            if key in linked:
                continue
            out_methods.add(key)
            outside[r["disposition"]] += 1
            if r["disposition"] == "workflow":
                op, value = dex[name].ins(key[1], int(pc, 16), "HI")
                assert op & 255 == 0x14 and value == int(rid, 16), (
                    offset,
                    pc,
                    hex(op),
                    hex(value),
                    rid,
                )
    assert (
        outside == {"workflow": 7, "generic_ui": 13, "platform_or_sdk_named": 131}
        and len(out_methods) == 80
    )
    print("Outside UI", outside)
    splits = read(saved / "split_inventory.json")
    paths = [m["name"] for s in splits for m in s["members"]]
    assert len(splits) == 9 and sum(p.startswith("assets/") for p in paths) == 9
    assert Counter(p for p in paths if p.endswith(".dex")) == Counter(dex.keys())
    assert sorted(p for p in paths if p.endswith(".so")) == sorted(
        "lib/arm64-v8a/" + r["name"] for r in native["libraries"]
    )
    found = [
        ("classes.dex", "L" + o + ";", m)
        for n in (8752, 6105, 2611, 2612, 2614, 797, 1200, 7524, 6066)
        for o, m, _ in declarations(d, n)
    ]
    assert len(found) == 38 and Counter(found) == Counter(
        map(tuple, native["native_declarations"])
    )
    assert not any(
        "NativeOnCompleteListener" in sym
        for lib in native["libraries"]
        for sym in lib["jni_exports"]
    )
    task = "com/google/android/gms/tasks/"
    d.call(0x4FA56C, 5, task + "Task", "addOnCompleteListener")
    for pc, m in [
        (0, "isSuccessful"),
        (7, "getResult"),
        (14, "isCanceled"),
        (20, "getException"),
        (37, "isSuccessful"),
        (41, "isCanceled"),
    ]:
        d.call(0x4FA590, pc, task + "Task", m)
    d.call(0x4FA590, 26, "java/lang/Throwable", "getMessage")
    d.call(0x4FA590, 46, task + "NativeOnCompleteListener", "nativeOnComplete")
    dex["classes2.dex"].call(0x7D2A0, 10, "java/lang/reflect/Method", "invoke")
    dex["classes2.dex"].call(0x96B50, 0, "java/lang/Object", "<init>")
    print("PASS index, reflection, resources, splits and managed native boundary")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
