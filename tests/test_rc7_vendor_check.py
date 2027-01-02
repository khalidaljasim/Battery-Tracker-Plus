"""Offline independent connected-check tests. No Android package or network needed."""

import contextlib
import io
import json
from pathlib import Path
import runpy
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "audit"))
import build_rc7_check
import rc7_vendor_check as probe
sys.path.pop(0)

OP = (urlsplit("https://test.invalid/operation"), "demo")
FIRST = "02000000000a"
SECOND = "02:00:00:00:00:0B"


def reply(raw, status=200, remaining=0):
    return SimpleNamespace(status=status, length=remaining, read=io.BytesIO(raw).read)


class ConnectedTest(unittest.TestCase):
    def setUp(self):
        guard = patch("socket.getaddrinfo", side_effect=AssertionError("No network"))
        guard.start()
        self.addCleanup(guard.stop)
        mock = patch.object(probe.http.client, "HTTPSConnection")
        self.https = mock.start()
        self.addCleanup(mock.stop)
        self.conn = self.https.return_value

    def call(self, args, address=FIRST, operation=OP):
        out = io.StringIO()
        with patch.object(sys, "stdin", io.StringIO(address + "\n")), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            result = probe.main(args, operation=operation)
        self.assertNotIn(address, out.getvalue())
        self.assertNotIn("test.invalid", out.getvalue())
        return result, out.getvalue()

    def test_preview_and_bad_input_cannot_send(self):
        self.assertEqual(self.call([])[0], 0)
        with tempfile.TemporaryDirectory() as d:
            invalid = Path(d) / "bad.apk"
            invalid.write_bytes(b"invalid")
            self.assertEqual(self.call([str(invalid)], operation=None)[0], 2)
        for bad in ("", "000000000000", "FFFFFFFFFFFF", FIRST + "&mac=x", "02:0000000001"):
            with patch.object(sys, "stdin", io.StringIO(bad)), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(probe.main(["--send-once"], operation=OP), 2)
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            probe.main(["--send"], operation=OP)
        self.https.assert_not_called()

    def test_two_independent_devices_and_no_enrollment_decision(self):
        for address, mac, code in ((FIRST, "02:00:00:00:00:0A", 0), (SECOND, SECOND, 7)):
            self.https.reset_mock()
            body = {"code": code, "valid": "0" if not code else "1", "message": "private"}
            self.conn.getresponse.return_value = reply(json.dumps(body).encode())
            rc, output = self.call(["--send-once"], address)
            self.assertEqual(rc, int(code != 0))
            self.assertEqual(json.loads(output), {
                "client": "independent_ha", "http_status": 200, "application_code": code,
                "outcome": "connected_code_nonzero" if code else "connected_code_zero"})
            self.https.assert_called_once()
            self.assertEqual(self.https.call_args.args, ("test.invalid",))
            self.assertTrue(self.https.call_args.kwargs["context"].check_hostname)
            self.conn.request.assert_called_once()
            method, path = self.conn.request.call_args.args
            self.assertEqual((method, urlsplit(path).path), ("POST", "/operation"))
            self.assertEqual(parse_qs(urlsplit(path).query), {
                "mac": [mac], "method": ["checkMac"], "typeCode": ["demo"]})
            options = self.conn.request.call_args.kwargs
            self.assertEqual(options["body"], b"")
            self.assertEqual(set(options["headers"]), {"User-Agent", "Connection", "Accept"})
            self.assertIn("HomeAssistant", options["headers"]["User-Agent"])
            self.conn.close.assert_called_once()

    def test_http_errors_and_redirects_never_advance_or_retry(self):
        for status in (204, 205, 206, 301, 307, 401, 403, 404, 429, 500):
            self.https.reset_mock()
            self.conn.getresponse.return_value = reply(b'{"code":0}', status)
            rc, output = self.call(["--send-once"])
            self.assertEqual(rc, 1)
            expected = "http_access_refused" if status in (401, 403) else "inconclusive"
            self.assertEqual(json.loads(output)["outcome"], expected)
            self.conn.request.assert_called_once()
            self.conn.close.assert_called_once()

    def test_ambiguous_or_incomplete_reply(self):
        for raw in (b"", b"[]", b"\xff", b'{"valid":"1"}', b'{"code":"0"}', b'{"code":false}',
                    b'{"code":0.0}', b'{"code":0,"value":NaN}', b'{"code":2147483648}', b'{"code":1,"code":0}',
                    b'{"code":0}' + b" " * probe.LIMIT):
            self.assertEqual(probe.classify(reply(raw))["outcome"], "inconclusive")
        self.assertEqual(probe.classify(reply(b'{"code":0}', remaining=1))["outcome"], "inconclusive")

    def test_transport_error_is_neither_refusal_nor_retry(self):
        for error in (TimeoutError(FIRST), probe.http.client.BadStatusLine(FIRST)):
            self.https.reset_mock()
            self.conn.getresponse.side_effect = error
            rc, output = self.call(["--send-once"])
            self.assertEqual(rc, 1)
            self.assertEqual(json.loads(output)["outcome"], "transport_inconclusive")
            self.conn.request.assert_called_once()
            self.conn.close.assert_called_once()

    def test_private_build_and_preview(self):
        with tempfile.TemporaryDirectory() as d, patch.object(build_rc7_check, "load_operation", return_value=OP):
            artifact = Path(d) / "check.pyz"
            build_rc7_check.build(None, artifact)
            with ZipFile(artifact) as archive:
                self.assertCountEqual(archive.namelist(), [
                    "__main__.py", "rc7_vendor_check.py", "vendor_contract_probe.py"])
            with patch.object(sys, "argv", [str(artifact)]), contextlib.redirect_stdout(io.StringIO()), \
                    self.assertRaises(SystemExit) as stop:
                runpy.run_path(str(artifact), run_name="__main__")
            self.assertEqual(stop.exception.code, 0)
            self.https.assert_not_called()
