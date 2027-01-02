"""One consented, independent HTTPS check for an owned tracker. Offline by default."""

import argparse
import hashlib
import http.client
import json
import re
import ssl
import sys
from getpass import getpass
from io import BytesIO
from pathlib import Path
from urllib.parse import urlencode, urljoin, urlsplit
from zipfile import ZipFile

from vendor_contract_probe import API_DIR, HTTP, Dex

BUNDLE = "353477dc9286e3e227abf0eb9b5e7cb87befbb3cc839aac4c28d9d5431d05cd2"
BASE = "97893defd2ad8ffa423cb05fb6331423482de29c16c60166f1bf27e1067d8cd6"
LIMIT = 65536


class PackageDex(Dex):
    """Read only fixed metadata sites after the entire base APK is verified."""

    def __init__(self, data):
        self.data = data

    def literal(self, body, pc):
        word, index = self.read(body + 16 + pc * 2, "HH")
        if word & 255 != 0x1A:
            raise ValueError
        return self.string(index)


def load_operation(package):
    """Resolve the connected route in memory. Never accept a user-supplied URL."""
    if package.stat().st_size > 64 * 1024 * 1024:
        raise ValueError
    data = package.read_bytes()
    if hashlib.sha256(data).hexdigest() == BUNDLE:
        with ZipFile(BytesIO(data)) as bundle:
            data = bundle.read("base.apk")
    if hashlib.sha256(data).hexdigest() != BASE:
        raise ValueError

    with ZipFile(BytesIO(data)) as apk:
        app = PackageDex(apk.read("classes.dex"))
        lib = PackageDex(apk.read("classes2.dex"))
        asset = app.literal(0x263E34, 0x1E)
        key = lib.literal(0x8DBC0, 0x4F)
        properties = apk.read("assets/" + asset).decode("latin1").splitlines()
        base, = (v.strip() for k, _, v in (line.partition("=") for line in properties)
                 if k.strip() == key)
        _, fields, methods, _ = app.read(API_DIR, "IIII")
        start = API_DIR + 16 + fields * 8
        entries = dict(app.read(start + n * 8, "II") for n in range(methods))
        method = app.literal(0x19A258, 0x3D2)
        if method != "checkMac" or app.method(25124)[1] != method:
            raise ValueError
        route = app.annotations(entries[25124])[HTTP + "POST;"]
        code = app.literal(0x19A258, 0x3D4)
    target = urlsplit(urljoin(base, route))
    if (target.scheme != "https" or not target.hostname or target.hostname != urlsplit(base).hostname
            or target.username is not None or target.port is not None or target.fragment
            or target.query or not target.path.startswith("/") or not code):
        raise ValueError
    return target, code


def normalize(value):
    if not re.fullmatch(r"(?:[0-9a-fA-F]{12}|(?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2})", value):
        raise ValueError
    raw = value.upper().replace(":", "")
    if raw in {"0" * 12, "F" * 12}:
        raise ValueError
    return ":".join(raw[i:i+2] for i in range(0, 12, 2))


def invalid_constant(_):
    raise ValueError


def unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError
    return fields


def classify(response):
    """Observe the connected check only. No raw response data leaves this function."""
    status = response.status
    result = {"http_status": status, "outcome": "inconclusive"}
    if not 200 <= status < 300:
        if status in (401, 403):
            result["outcome"] = "http_access_refused"
        return result
    if status in (204, 205, 206):
        return result
    raw = response.read(LIMIT + 1)
    if len(raw) > LIMIT or response.length:
        # A sized HTTPResponse.read may return partial data without raising.
        return result
    try:
        body = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_fields,
                          parse_constant=invalid_constant)
    except (ValueError, RecursionError):
        return result
    code = body.get("code") if isinstance(body, dict) else None
    if type(code) is int and -(2**31) <= code < 2**31:
        result["application_code"] = code
        result["outcome"] = "connected_code_zero" if code == 0 else "connected_code_nonzero"
    return result


def check(operation, address):
    target, type_code = operation
    params = {"mac": normalize(address), "method": "checkMac", "typeCode": type_code}
    # Independent client. No Android signature, cookies, redirects, retries or BLE.
    connection = http.client.HTTPSConnection(target.hostname, timeout=10,
                                            context=ssl.create_default_context())
    try:
        connection.set_debuglevel(0)
        connection.request("POST", target.path + "?" + urlencode(params), body=b"", headers={
            "User-Agent": "HomeAssistant-BM7-CompatibilityCheck/1.0",
            "Accept": "application/json",
            "Connection": "close",
        })
        return classify(connection.getresponse())
    finally:
        connection.close()


def main(argv=None, *, operation=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    if operation is None:
        parser.add_argument("package", type=Path, help="Audited Android 1.4.4 APKS or base APK")
    parser.add_argument("--send-once", action="store_true",
                        help="Send one owned tracker address to the manufacturer over HTTPS")
    opts = parser.parse_args(argv)
    if not __debug__:
        parser.error("Run Python without optimization")
    if operation is None:
        try:
            operation = load_operation(opts.package)
        except Exception:
            print("Package missing, unsupported or invalid. No request sent.", file=sys.stderr)
            return 2
    if not opts.send_once:
        print("Android 1.4.4 connected operation loaded. Offline preview only.")
        return 0
    try:
        if sys.stdin.isatty():
            address = getpass("Owned tracker serial or Bluetooth address to send to vendor: ")
        else:
            address = sys.stdin.readline(64).strip()
        address = normalize(address)
    except (EOFError, ValueError):
        print("One valid tracker address is required. No request sent.", file=sys.stderr)
        return 2
    try:
        result = check(operation, address)
    except (OSError, http.client.HTTPException, ValueError):
        result = {"outcome": "transport_inconclusive"}
    print(json.dumps({"client": "independent_ha", **result}))
    return 0 if result["outcome"] == "connected_code_zero" else 1


if __name__ == "__main__":
    sys.exit(main())
