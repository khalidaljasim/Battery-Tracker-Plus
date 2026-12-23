"""Offline evidence for the optional Android scanner. No camera, network or BLE."""

import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path

from vendor_dispatch_probe import Code


def constants(dex, ordinal):
    base = dex.word(100) + 32 * ordinal
    pos, data = dex.read(base + 24, "II")
    for _ in range(4):
        pos, _ = dex.leb(pos)
    data, count = dex.leb(data)
    index = 0
    for _ in range(count):
        pos, delta = dex.leb(pos)
        pos, _ = dex.leb(pos)
        index += delta
        tag = dex.data[data]
        size = (tag >> 5) + 1
        data += 1
        value = int.from_bytes(dex.data[data : data + size], "little")
        data += size
        assert tag & 31 in (4, 23)
        yield dex.field(index)[2], dex.string(value) if tag & 31 == 23 else value


def literal(dex, item, pc):
    op, index = dex.ins(item, pc)
    assert op & 255 == 0x1A
    return dex.string(index)


def run(source):
    dex = Code(source, "classes.dex")
    root = source / "apk-audit"
    resources = json.loads((root / "resource_inventory.json").read_text())
    ids = set()
    for item, pc, name in (
        (0x41922C, 0x4, "activity_add_no"),
        (0x41922C, 0xD, "add_battery_icon"),
        (0x41922C, 0x19, "equip_rv"),
        (0x41922C, 0x25, "input_serial_number"),
        (0x41922C, 0x31, "linearLayoutCompat"),
        (0x41922C, 0x3C, "linearLayoutCompat2"),
        (0x41922C, 0x47, "motion"),
        (0x41922C, 0x54, "next"),
        (0x41922C, 0x63, "refresh_iv"),
        (0x41922C, 0x6F, "serial_number_tips"),
        (0x419414, 0x15, "empty_equipment"),
        (0x419414, 0x1F, "empty_equipment_tips"),
        (0x419414, 0x33, "add_device"),
        (0x419414, 0x54, "next"),
        (0x419414, 0x9C, "equipment_item"),
        (0x419628, 0x7, "serial_no"),
        (0x419628, 0xE, "ble_tips_2"),
        (0x419628, 0x19, "install_device"),
        (0x419628, 0x20, "ble_tips_5"),
        (0x419628, 0x2B, "tips_Style"),
        (0x419628, 0x37, "serial_no_tips_layout"),
        (0x419628, 0x3F, "know"),
        (0x419628, 0x4F, "banner_view"),
        (0x419C78, 0x1A, "bluetooth_1"),
        (0x419C78, 0x40, "no_scan_permission"),
        (0x419C78, 0x9F, "scan_fail"),
        (0x419C78, 0xAA, "no_location_permission"),
        (0x419C0C, 0x16, "device_piracy"),
        (0x41986C, 0xA1, "serial_number_tips"),
        (0x41986C, 0xAA, "refresh_iv"),
        (0x41986C, 4, "add_battery_icon"),
        (0x41986C, 0x26, "next"),
        (0x22E24C, 0x13, "no_camera_permission"),
        (0x4197B4, 0x4D, "fail"),
        (0x41986C, 0x47, "serial_number_error"),
        (0x41986C, 0x76, "device_is_add"),
        (0x4287A8, 10, "scan_layout"),
        (0x4287A8, 0x11, "scanBar"),
        (0x4287A8, 0x1C, "back"),
    ):
        op, value = dex.ins(item, pc, "HI")
        ids.add(value)
        assert op & 255 == 0x14 and resources[hex(value)]["name"] == name
    for ordinal, name in ((6779, "ml_barcode_camera_scan"), (6776, "viewfinderView")):
        value = dict(constants(dex, ordinal))[name]
        ids.add(value)
        assert resources[hex(value)]["name"] == name
    assert literal(dex, 0x41986C, 0x13) == "android.permission.CAMERA"
    assert dex.ins(0x22E24C, 0xD)[1] == dex.ins(0x4197B4, 3)[1] == 111
    op, cls = dex.ins(0x22E24C, 8)
    assert op & 255 == 0x1C
    assert (
        dex.typename(cls)
        == "Lcom/dc/bm7_tracker/mvp/view/barcode/BarcodeScanningActivity;"
    )
    dex.call(
        0x22E24C, 15, "androidx/activity/ComponentActivity", "startActivityForResult"
    )
    for key, src, dst in (("result_type", 0x69, 0x10), ("result_string", 0x7F, 0x19)):
        assert literal(dex, 0x416258, src) == literal(dex, 0x4197B4, dst) == key
    dex.call(0x4197B4, 0x2F, "android/widget/TextView", "setText")
    dex.call(0x41986C, 0x70, "com/dc/bm7_tracker/db/dao/BatteryInfoDao", "isExist")
    assert dex.ins(0x2835C8, 0x24, "HHIi") == (256, 1, 0, 0x17 - 4)
    dex.call(0x2835C8, 0x1F, "android/app/Activity", "finish")
    print(
        "PASS enrollment handoff, duplicate gate, back action and",
        len(ids),
        "resource IDs",
    )
    for item, pc, event in (
        (0x419B9C, 9, 39),
        (0x419BD4, 9, 39),
        (0x419C78, 0x82, 41),
        (0x40967C, 0x265, 42),
        (0x194118, 0x3F, 40),
    ):
        assert dex.ins(item, pc)[1] == event
    assert dex.ins(0x419C78, 8)[1] == 6000
    assert dex.ins(0x40967C, 0x252, "HI")[1] == 120000
    assert dex.ins(0x194118, 0x266, "HHIi") == (256, 1, 0, 0x19D - 13)
    dex.call(0x194118, 0x1FB, "yh0", "I")
    dex.call(0x194118, 0x24C, "com/dc/bm7_tracker/bean/Device", "setVolt")
    print("PASS scan dispatch, service cache and setup voltage branch")

    module = dict(constants(dex, 3483))
    assert module["MODULE_VERSION"] == 10000
    assert (
        module["MODULE_ID"] == literal(dex, 0x558BF8, 0) == literal(dex, 0x558AAC, 0x16)
    )
    assert literal(dex, 0x558AAC, 0x18).endswith(
        ".bundled.internal.ThickBarcodeScannerCreator"
    )
    assert literal(dex, 0x556638, 0xB) == "barhopper_v3"
    dex.call(0x565110, 5, "com/google/mlkit/vision/barcode/BarcodeScanner", "process")
    dex.call(0x556638, 13, "java/lang/System", "loadLibrary")
    path = next(root.glob("*.apks"))
    assert (
        hashlib.sha256(path.read_bytes()).hexdigest()
        == "353477dc9286e3e227abf0eb9b5e7cb87befbb3cc839aac4c28d9d5431d05cd2"
    )
    with (
        zipfile.ZipFile(path) as bundle,
        zipfile.ZipFile(io.BytesIO(bundle.read("base.apk"))) as apk,
    ):
        for pc in (0x63, 0x6F, 0x7B):
            name = literal(dex, 0x556638, pc)
            dex.call(0x556638, pc + 2, "android/content/res/AssetManager", "open")
            assert (
                name.endswith(".tflite") and apk.getinfo("assets/" + name).file_size > 0
            )
    for proxy, stub, call, name in (
        (0x4A5C50, 0x4A847C, 0x16, "newBarcodeScanner"),
        (0x4A5B7C, 0x4A8384, 0x6E, "zzd"),
        (0x4A5B7C, 0x4A8384, 0x67, "zzf"),
        (0x4A5B7C, 0x4A8384, 0x5C, "zzb"),
    ):
        assert literal(dex, proxy, 0) == literal(dex, stub, 0)
        creator = name == "newBarcodeScanner"
        dex.call(
            0x4A83D0 if creator else 0x4A8288,
            call,
            "com/google/android/gms/internal/mlkit_vision_barcode_bundled/"
            + ("zzbq" if creator else "zzbn"),
            name,
        )
    for pc, target in ((1, 0x6E), (4, 0x67), (7, 0x49)):
        op, delta = dex.ins(0x4A8288, pc)
        assert op & 255 == 0x32 and pc + delta == target
    wrapper = "com/google/android/libraries/barhopper/BarhopperV3"
    for item, pc, method, body, site, native in (
        (0x556638, 0xB2, "a", 0x4FCB74, 13, "createNativeWithClientOptions"),
        (0x5554A4, 0x1C, "g", 0x4FCAB4, 13, "recognizeBufferNative"),
        (0x5554A4, 0x39, "j", 0x4FCA68, 13, "recognizeNative"),
        (0x555700, 0x5F, "n", 0x4FC9E8, 0x27, "recognizeBitmapNative"),
        (0x5568C8, 4, "close", 0x4FCB48, 8, "closeNative"),
    ):
        dex.call(item, pc, wrapper, method)
        dex.call(body, site, wrapper, native)
    print(
        "PASS module descriptor, three model assets, Binder targets and five JNI calls"
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    run(Path(sys.argv[1]))
