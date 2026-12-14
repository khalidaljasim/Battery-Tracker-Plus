"""Build an experimental bm7.zip from a real local repository checkout.
Never download, publish or install; refuse overwriting an existing output.
Run the independent offline test suite before use.
"""
import argparse
import compileall
import hashlib
from pathlib import Path
import shutil
import tempfile
import zipfile
from apply_overlay import apply


def build(repo, output):
    source=Path(repo)/'custom_components'/'bm7'
    output=Path(output)
    if output.exists(): raise FileExistsError(output)
    if not source.is_dir(): raise FileNotFoundError(source)
    with tempfile.TemporaryDirectory() as tmp:
        target=Path(tmp)/'custom_components'/'bm7'
        shutil.copytree(source,target,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
        apply(tmp)
        if not compileall.compile_dir(target,quiet=1):
            raise RuntimeError('Integration compilation failed')
        with zipfile.ZipFile(output,'x',compression=zipfile.ZIP_DEFLATED) as z:
            for path in sorted(target.rglob('*')):
                if path.is_file() and '__pycache__' not in path.parts:
                    z.write(path,path.relative_to(target))
        with zipfile.ZipFile(output) as z:
            if z.testzip(): raise RuntimeError('Invalid archive')
        return hashlib.sha256(output.read_bytes()).hexdigest()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('local_repository');p.add_argument('output');a=p.parse_args()
    print('SHA-256:',build(a.local_repository,a.output))
