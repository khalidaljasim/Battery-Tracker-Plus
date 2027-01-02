"""Offline startup and client dependency checks. Never export settings or contact a service."""

import hashlib
from io import BytesIO
from zipfile import ZipFile

from action_path_probe import APP, string

BODIES = {0x407024: "application", 0x406F7C: "application"}
BEACON = "org/altbeacon/beacon/BeaconManager"


def startup(d):
    create, enter = BODIES
    d.call(create, 0, "android/app/Application", "onCreate")
    assert d.ins(create, 3)[1] == d.ins(create, 0x66)[1]
    for pc, folder in ((5, "DOCUMENTS"), (0xB, "PICTURES"), (0x11, "DOWNLOADS")):
        assert d.field(d.ins(create, pc)[1])[2] == "DIRECTORY_" + folder
        d.call(create, pc + 2, "android/content/Context", "getExternalFilesDir")
    # Missing directories converge before client configuration.
    for pc, target in ((0x17, 0x4D), (0x1D, 0x4D), (0x4D, 0x58),
                       (0x53, 0x58), (0x58, 0x66), (0x5E, 0x66)):
        op, delta = d.ins(create, pc)
        assert op & 255 == 0x38 and pc + delta == target
    for pc in (0x19, 0x4F, 0x5A):
        d.call(create, pc, "java/io/File", "exists")
    for pc in (0x24, 0x3B, 0x55, 0x60):
        d.call(create, pc, "java/io/File", "getPath")
    d.call(create, 0x68, "com/blankj/utilcode/util/Utils", "init")
    d.call(create, 0x6B, "lz0", "l")
    assert d.ins(create, 0x74)[0] == 0x212  # worker selector zero
    d.call(create, 0x75, "iz0", "<init>")
    d.call(create, 0x78, "nq1", "z")
    assert string(d, 0x263734, 0x218) == "first_tip_privacy_20240425"
    d.call(0x263734, 0x21A, "com/blankj/utilcode/util/SPUtils", "getBoolean")
    assert d.ins(0x263734, 0x21E) == (0x38, 0x16)
    d.call(0x263734, 0x220, APP + "app/MyApp", "a")
    d.call(create, 0x83, "java/util/List", "clear")
    d.call(create, 0x8D, "org/altbeacon/beacon/BeaconParser", "setBeaconLayout")
    d.call(create, 0x95, "java/util/List", "add")
    assert d.ins(create, 0x9B) == (0x116, 15000)
    for pc, name in ((0x7B, "getInstanceForApplication"), (0x98, "setEnableScheduledScanJobs"),
                     (0x9D, "setBackgroundScanPeriod"), (0xAE, "startMonitoring"),
                     (0xB1, "startRangingBeacons"), (0xB4, "addMonitorNotifier")):
        d.call(create, pc, BEACON, name)
    d.call(create, 0xB9, "android/app/Application", "registerActivityLifecycleCallbacks")
    assert d.ins(create, 0xBC, "H") == (14,)

    assert string(d, enter, 0xD) == "user_ssid"
    d.call(enter, 0xF, "com/blankj/utilcode/util/SPUtils", "getString")
    d.call(enter, 0x13, "android/text/TextUtils", "isEmpty")
    assert d.ins(enter, 0x16, "4H") == (0xA, 0x38, 3, 14)
    d.call(enter, 0x1A, "lv1", "v")
    d.call(enter, 0x21, BEACON, "stopMonitoring")
    assert d.ins(enter, 0x24, "H") == (14,)
    assert d.typename(d.ins(0x2B03D8, 0)[1]) == "L" + APP + "ble/BleService;"
    assert d.ins(0x2B03D8, 0x42)[1] == 35
    d.call(0x2B03D8, 0x47, "i40", "e")
    assert d.ins(0x2B03D8, 0x52, "4H") == (0x213, 26, 0x2034, 6)
    d.call(0x2B03D8, 0x56, "p11", "n")
    d.call(0x2675FC, 0, "android/content/Context", "startForegroundService")
    d.call(0x2B03D8, 0x5A, "android/content/Context", "startService")
    print("PASS configuration load, privacy worker, beacon entry and service branches")


def calls(d, item, start, end):
    """Check all direct call sites in the two short windows. Reject unknown opcodes."""
    pc = start
    sites = []
    while pc < end:
        word, arg = d.ins(item, pc)
        op = word & 255
        if op in (0x6E, 0x70, 0x71, 0x72):
            sites.append((pc, *d.method(arg)))
            pc += 3
        elif op in (0xA, 0xC, 0x12):
            pc += 1
        elif op == 0x38:
            assert item == 0x19A258 and pc == 0x3BF and pc + arg == 0x3DE
            pc += 2
        else:
            assert op in (0x16, 0x1A, 0x1C, 0x1F, 0x22, 0x54, 0x62, 0x69)
            pc += 2
    assert pc == end
    return sites


def client(d, lib, root):
    request, factory, config = 0x19A258, 0x8DBC0, 0x263E34
    assert [(owner, method) for _, owner, method in calls(d, request, 0x3BB, 0x3D9)] == [
        ("Lcom/blankj/utilcode/util/NetworkUtils;", "isConnected"), ("Led1;", "b"),
        ("Lretrofit2/Retrofit;", "create"), ("Lxf;", "<init>"),
        ("L" + APP + "retrifit/ApiStores;", "checkMac"),
    ]
    assert lib.ins(factory, 2) == (0x39, 0x7E) and lib.ins(factory, 0x80, "H") == (0x11,)
    assert lib.ins(factory, 0)[1] == lib.ins(factory, 7)[1] == lib.ins(factory, 0x77)[1]
    sites = calls(lib, factory, 0xB, 0x79)
    assert [name for _, owner, name in sites if owner == "Lokhttp3/OkHttpClient$Builder;"] == [
        "<init>", "addInterceptor", "proxy", "sslSocketFactory", "hostnameVerifier",
        "connectTimeout", "readTimeout", "writeTimeout", "build",
    ]
    assert lib.typename(lib.ins(factory, 0x10)[1]) == "Ldd1;"
    lib.call(factory, 0x47, "lz0", "l")
    assert lib.field(lib.ins(factory, 0x4B)[1]) == d.field(d.ins(config, 0x16)[1])
    lib.call(factory, 0x51, "java/util/Properties", "getProperty")
    lib.call(factory, 0x55, "retrofit2/Retrofit$Builder", "baseUrl")
    lib.call(factory, 0x6F, "retrofit2/Retrofit$Builder", "client")
    d.call(config, 0x1A, "android/content/Context", "getAssets")
    d.call(config, 0x20, "android/content/res/AssetManager", "open")
    d.call(config, 0x24, "java/util/Properties", "load")
    path = next((root / "apk-audit").glob("*.apks"))
    assert hashlib.sha256(path.read_bytes()).hexdigest() == (
        "353477dc9286e3e227abf0eb9b5e7cb87befbb3cc839aac4c28d9d5431d05cd2"
    )
    with ZipFile(path) as bundle, ZipFile(BytesIO(bundle.read("base.apk"))) as apk:
        data = apk.read("assets/" + string(d, config, 0x1E))
    key = string(lib, factory, 0x4F).encode()
    assert sum(k.strip() == key and bool(v.strip()) for k, _, v in
               (line.partition(b"=") for line in data.splitlines())) == 1
    print("PASS connected caller, retained client, interceptor registration and bundled configuration")
