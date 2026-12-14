"""Local analysis and explicitly enabled standalone hardware capture CLI."""
import argparse
import asyncio
import json
from pathlib import Path
from datetime import datetime
from .capture import REQUESTS, capture_session, capture_request
from .report import replay
from .store import CaptureStore


def dump(path, obj):
    path = Path(path)
    # Never overwrite an existing capture accidentally.
    with path.open('x', encoding='utf-8') as fp:
        json.dump(obj, fp, indent=2, default=str)
        fp.write('\n')


async def collect(args):
    from bleak import BleakClient
    # Use only in an isolated session, not alongside HA polling or mobile app.
    async with BleakClient(args.address, timeout=20) as client:
        report = await capture_session(client, args.kind, explicitly_enabled=args.enable,
                                       allow_active_test=args.allow_active_test,
                                       timeout=args.timeout, history_records=args.history_records)
    dump(args.output, report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    analyze = sub.add_parser('replay')
    analyze.add_argument('input'); analyze.add_argument('output')
    analyze.add_argument('--history-hex'); analyze.add_argument('--anchor')
    analyze.add_argument('--oldest-first', action='store_true')
    collect_parser = sub.add_parser('capture')
    collect_parser.add_argument('address'); collect_parser.add_argument('kind', choices=REQUESTS)
    collect_parser.add_argument('output'); collect_parser.add_argument('--timeout', type=float, default=45)
    collect_parser.add_argument('--history-records', type=int)
    collect_parser.add_argument('--enable', action='store_true'); collect_parser.add_argument('--allow-active-test', action='store_true')
    archive = sub.add_parser('archive'); archive.add_argument('database'); archive.add_argument('device'); archive.add_argument('input')
    args = parser.parse_args()
    if args.action == 'capture':
        if not args.enable or (args.kind.startswith('charging_stage_') and not args.allow_active_test):
            parser.error('Explicit capture opt-in required; charging also requires --allow-active-test')
        try:
            capture_request(args.kind, args.history_records)
        except ValueError as exc:
            parser.error(str(exc))
        if Path(args.output).exists():
            parser.error('Output already exists')
        asyncio.run(collect(args))
    else:
        report = json.loads(Path(args.input).read_text())
        if args.action == 'replay':
            dump(args.output, replay(report, history_payload=bytes.fromhex(args.history_hex) if args.history_hex else None,
                 first_timestamp=datetime.fromisoformat(args.anchor) if args.anchor else None, newest_first=not args.oldest_first))
        else:
            store = CaptureStore(args.database)
            try:
                print('Saved' if store.save(args.device, report) else 'Duplicate capture')
            finally:
                store.close()

if __name__ == '__main__':
    main()
