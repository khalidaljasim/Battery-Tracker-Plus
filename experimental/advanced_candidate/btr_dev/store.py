"""Bounded local SQLite storage for raw captures, not HA recorder backfill."""
import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from .capture import REQUESTS

class CaptureStore:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute('CREATE TABLE IF NOT EXISTS capture (device TEXT NOT NULL, digest TEXT NOT NULL, received_at TEXT NOT NULL, payload TEXT NOT NULL, PRIMARY KEY(device,digest))')
        self.db.commit()

    def save(self, device: str, capture: dict) -> bool:
        if not device or capture.get('kind') not in REQUESTS:
            raise ValueError('Invalid capture')
        frames = capture.get('frames_hex')
        if not isinstance(frames,list) or not frames:
            raise ValueError('Capture has no raw frames')
        if sum(len(f) for f in frames) > 2097152:
            raise ValueError('Capture exceeds storage limit')
        # Frame boundaries matter for interpreting captures. Hash the ordered
        # sequence and request kind, not inferred timestamps or outcome labels.
        normalized = [bytes.fromhex(frame).hex() for frame in frames]
        identity = json.dumps([capture['kind'], normalized], separators=(',',':'))
        digest = hashlib.sha256(identity.encode()).hexdigest()
        payload = json.dumps(capture, separators=(',',':'))
        if len(payload) > 5000000:
            raise ValueError('Capture metadata exceeds storage limit')
        with self.db:
            result = self.db.execute('INSERT OR IGNORE INTO capture VALUES (?,?,?,?)', (device,digest,datetime.now(timezone.utc).isoformat(),payload))
        return result.rowcount == 1

    def list(self, device: str):
        return [json.loads(row[0]) for row in self.db.execute('SELECT payload FROM capture WHERE device=? ORDER BY received_at', (device,))]

    def close(self):
        self.db.close()
