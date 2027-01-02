"""Build a local one-file checker from the verified package, outside the repo."""

import argparse
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from rc7_vendor_check import load_operation

HERE = Path(__file__).resolve().parent


def build(package, destination):
    if not __debug__ or HERE.parent in destination.resolve().parents:
        raise ValueError("Use ordinary Python and a new output path outside the repository")
    target, product = load_operation(package)
    launcher = (
        "from urllib.parse import urlsplit\n"
        "from rc7_vendor_check import main\n"
        f"raise SystemExit(main(operation=(urlsplit({target.geturl()!r}), {product!r})))\n"
    )
    with ZipFile(destination, "x") as archive:
        archive.writestr(ZipInfo("__main__.py"), launcher, ZIP_DEFLATED)
        for module in ("rc7_vendor_check.py", "vendor_contract_probe.py"):
            archive.writestr(ZipInfo(module), (HERE / module).read_bytes(), ZIP_DEFLATED)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    build(args.package, args.destination)
