"""Check the Phase 3 table against private Retrofit metadata and the saved index.

Reads only the known annotation directory and referenced metadata in the DEX.
No URL output, argument values, vendor traffic, class traversal or bytecode scan.
"""

import hashlib
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).parent
API_DIR = 8536920
MODEL = "Lcom/dc/bm7_tracker/mvp/model/"
API = "Lcom/dc/bm7_tracker/retrifit/ApiStores;"
SIG = "Ldalvik/annotation/Signature;"
HTTP = "Lretrofit2/http/"


class Dex:
    def __init__(self, source, name):
        self.data = (source / "apk-audit" / name).read_bytes()
        expected = json.loads((ROOT / "COVERAGE.json").read_text())["expected_hashes"]
        assert hashlib.sha256(self.data).hexdigest() == expected[name]

    def read(self, pos, fmt):
        return struct.unpack_from("<" + fmt, self.data, pos)

    def word(self, pos):
        return self.read(pos, "I")[0]

    def leb(self, pos):
        value = 0
        for shift in range(0, 35, 7):
            byte = self.data[pos]
            pos += 1
            value |= (byte & 127) << shift
            if byte < 128:
                return pos, value
        raise ValueError("Invalid reference")

    def string(self, index):
        start, _ = self.leb(self.word(self.word(60) + 4 * index))
        return self.data[start : self.data.index(0, start)].decode("ascii")

    def typename(self, index):
        return self.string(self.word(self.word(68) + 4 * index))

    def method(self, index):
        owner, _, name = self.read(self.word(92) + 8 * index, "HHI")
        return self.typename(owner), self.string(name)

    def value(self, pos):
        tag = self.data[pos]
        pos += 1
        if tag == 0x1C:
            pos, count = self.leb(pos)
            parts = []
            for _ in range(count):
                pos, value = self.value(pos)
                parts.append(value)
            return pos, "".join(parts)
        assert tag & 31 == 0x17
        end = pos + 1 + (tag >> 5)
        return end, self.string(int.from_bytes(self.data[pos:end], "little"))

    def annotations(self, offset, only=None):
        out = {}
        for i in range(self.word(offset)):
            pos, index = self.leb(self.word(offset + 4 + i * 4) + 1)
            name = self.typename(index)
            if only and name != only:
                continue
            pos, count = self.leb(pos)
            assert count in (0, 1) and name not in out
            if count:
                pos, key = self.leb(pos)
                assert self.string(key) == "value"
                _, out[name] = self.value(pos)
            else:
                out[name] = ""
        return out


def describe(signature, params):
    args, result = signature[1:].split(")")
    envelope = "Lio/reactivex/Observable<" + MODEL + "HttpResponse"
    assert result.startswith(envelope) and result.endswith(";>;")
    payload = result[len(envelope) : -3]
    if payload:
        assert payload[0] == "<" and payload[-1] == ">"
        payload = (
            payload[1:-1]
            .replace(MODEL, "")
            .replace("Ljava/util/", "")
            .replace("Ljava/lang/", "")
        )
        payload = payload.replace("String;List", "String,List").replace(";", "")
    else:
        payload = "raw"
    items = []
    for parameter in params:
        ((kind, name),) = parameter.items()
        assert kind.startswith(HTTP)
        if args.startswith("L"):
            path, args = args.split(";", 1)
            datatype = path.rsplit("/", 1)[1]
        else:
            datatype = {"I": "int", "J": "long", "D": "double"}[args[0]]
            args = args[1:]
        kind = kind[len(HTTP) : -1]
        if kind == "Query":
            assert name
            label = name
        else:
            assert kind in ("Part", "Body")
            label = kind + (" " + name if name else "")
        items.append(label + " " + datatype)
    assert not args
    return ", ".join(items) or "none", payload


def contracts(dex, wanted, evidence):
    _, fields, methods, parameters = dex.read(API_DIR, "IIII")
    start = API_DIR + 16 + 8 * fields
    param = dict(
        dex.read(start + 8 * i, "II") for i in range(methods, methods + parameters)
    )
    by_path = {}
    for i in range(methods):
        mid, offset = dex.read(start + 8 * i, "II")
        owner, name = dex.method(mid)
        assert owner == API
        metadata = dex.annotations(offset)
        (verb,) = (v for v in ("GET", "POST") if HTTP + v + ";" in metadata)
        path = metadata[HTTP + verb + ";"]
        assert path
        by_path.setdefault((verb, path), []).append(name)
        if name not in wanted:
            continue
        params = []
        if mid in param:
            base = param[mid]
            params = [
                dex.annotations(dex.word(base + 4 + j * 4))
                for j in range(dex.word(base))
            ]
        inputs, payload = describe(metadata[SIG], params)
        if HTTP + "Multipart;" in metadata:
            verb += " multipart"
        yield f"| {wanted[name]} | {mid} | {name} | {verb} | {inputs} | `{payload}` |"
    for (_, path), names in by_path.items():
        if wanted.keys() & set(names):
            assert len(names) == 1, names
            assert not any(
                path in literal for row in evidence for _, literal in row["strings"]
            ), names


def run(source):
    tasks = json.loads((ROOT / "AUDIT_TASKS.json").read_text())
    wanted = {t["apk_reference"]: t["id"] for t in tasks if t.get("phase3_group")}
    assert len(wanted) == 20
    dex = Dex(source, "classes.dex")
    with (source / "AG_Master_Audit/method_evidence.jsonl").open() as f:
        evidence = [json.loads(line) for line in f]
    assert len(evidence) == 6376
    table = list(contracts(dex, wanted, evidence))
    assert len(table) == len(wanted)
    document = (ROOT / "PHASE_3.md").read_text()
    assert sorted(table) == sorted(re.findall(r"^\| api-.*$", document, re.MULTILINE))
    consumers = {
        (int(r["offset"], 16), pc)
        for r in evidence
        for pc, owner, name in r["calls"]
        if owner == MODEL + "HttpResponse;" and name == "getData"
    }
    expected = {
        (int(item, 16), int(pc, 16))
        for item, pc in re.findall(
            r"`([0-9a-f]{6}):([0-9a-f]{4})`",
            document.split("## Payload readers")[1].split("\n## ")[0],
        )
    }
    assert consumers == expected and len(consumers) == 10, consumers ^ expected
    print(
        "20 request and response contracts, route checks and 10 payload reads in 7 saved methods passed."
    )


if __name__ == "__main__":
    run(Path(sys.argv[1]))
