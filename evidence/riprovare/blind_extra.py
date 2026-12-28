"""Run the same frozen methods on a second series of anonymous CT inputs."""
import blind
from pathlib import Path
import sys
EXTRA='124d5d451223d4f57f3ce62d6d0fdbd0800bfba5fba02e4b3e1c1dfee81875a3'
DOCUMENTS={
    'riprovare/PROTOCOLLO-ROTOLI.md':'e83b7cdd30448e6890cdd8e7146d0582b9f7b0f22642e3a6807d0d5202c864dc',
    'riprovare/blind.py':'21224990d1b511d90a0114c6c6619ebdffdeb2b3ce43bb64b9f5e6700dff2bd6',
    'esterni/PIANO.md':'d1a8ce7f5d4cb714b2858147b0c2837817bbcddd37bf1e0989bcdfaee314ae76',
    'esterni/selection.json':EXTRA
}
def confirm():
    for path,expected in DOCUMENTS.items():
        # Only the hash is used, never a material identifier or coordinate.
        if blind.sha((blind.LAB/path).read_bytes())!=expected:raise ValueError(path)
if __name__=='__main__':
    confirm()
    blind.SEL=EXTRA
    if '--check-every' not in sys.argv:sys.argv.append('--check-every')
    blind.run()
