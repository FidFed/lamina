"""Verify an existing upstream checkout offline, without importing or executing it."""
import argparse
import hashlib
from pathlib import Path

REVISION = "9adb258d71716921549a73e20a0c6a15cc195cf9"
FILES = {
    "vc_reader/src/cpp/sheet_normal/normal.hpp":
        "3b41b8758f7b0d682e92ee60113e39786036cd9674621c21474733f03d4fc260",
    "vc_reader/src/cpp/symmetric_eigen.hpp":
        "c5799863940caf461386461a3d9765a61abac641c153a649beec77bd89db887f",
    "LICENSE":
        "87070eec603117b5365e2172999e81b08890aef91c1673383cf9779ee9c89976",
}


def verify(root):
    for relative, expected in FILES.items():
        data = (Path(root)/relative).read_bytes()
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError(f"{relative} differs from {REVISION}. Check revision and line endings.")
        print("OK", relative)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("villa", type=Path)
    verify(cli.parse_args().villa)
