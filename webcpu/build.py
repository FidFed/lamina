"""Rebuild lamina.wasm from unmodified C++ headers with local Zig, no packages."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess

HERE=Path(__file__).resolve().parent
DEFAULT_HEADERS=next((p for p in (HERE,HERE.parent/'fast',HERE.parent/'bend')
                      if (p/'curved.hpp').is_file() and (p/'rigid.hpp').is_file()),None)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--zig',default='zig')
    parser.add_argument('--headers',type=Path,default=DEFAULT_HEADERS)
    parser.add_argument('--output',type=Path,default=HERE/'lamina.wasm')
    args=parser.parse_args()
    zig=shutil.which(args.zig)
    if not zig:
        parser.error('Supply --zig with the path to Zig 0.15.2')
    zig=str(Path(zig).resolve())
    if not args.headers:
        parser.error('Supply --headers with the folder containing curved.hpp and rigid.hpp')
    headers=args.headers.resolve()
    out=args.output.resolve()
    for name in ('curved.hpp','rigid.hpp'):
        p=headers/name
        print(name,hashlib.sha256(p.read_bytes()).hexdigest())
    cache=HERE/'.build'
    cache.mkdir(exist_ok=True)
    env=dict(os.environ,ZIG_LOCAL_CACHE_DIR=str(cache/'local'),
             ZIG_GLOBAL_CACHE_DIR=str(cache/'global'),TEMP=str(cache),TMP=str(cache))
    print('Zig',subprocess.check_output([zig,'version'],env=env,text=True).strip())
    flags=['cc','-target','wasm32-freestanding','-xc++','-std=c++17',
           '-Wall','-Werror','-O3','-ffreestanding','-ffp-contract=off',
           '-fno-exceptions','-fno-rtti','-fno-math-errno','-fno-stack-protector',
           '-nostdlib','-nostdlib++','-mbulk-memory','-I','freestanding','-I',str(headers),
           '-Wl,--no-entry','-Wl,--export-memory','-Wl,-z,stack-size=524288',
           '-Wl,--strip-all','bridge.cpp','-o',str(out)]
    subprocess.run([zig]+flags,cwd=HERE,env=env,check=True)
    wasm=out.read_bytes()
    print(out.name,len(wasm),'bytes',hashlib.sha256(wasm).hexdigest())

if __name__=='__main__':
    main()
