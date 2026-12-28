"""Offline consistency checks for a clean, extracted Lamina tree. Standard library only."""
import hashlib,sys,subprocess,json
from pathlib import Path
from xml.etree import ElementTree
R=Path(__file__).resolve().parent
def check(b,d):
    if not b:raise ValueError(d)
def file(p):
    p=(R/p).resolve()
    check(p.is_relative_to(R) and p.is_file(),'missing file')
    return p
def sha(f):return hashlib.sha256(file(f).read_bytes()).hexdigest()
def load(p):return json.loads(file(p).read_bytes())
def main():
    seen=set()
    for row in file('SHA256SUMS.txt').read_text(encoding='ascii').splitlines():
        h,k=row.split('  ',1)
        check(k not in seen and sha(k)==h,k);seen.add(k)
    for name in ('ordered','hx'):
        target=R/'studies'/name
        subprocess.run([sys.executable,'-I','-B',target/'verifica.py'],cwd=target,check=True)
    records=load('studies/ordered/prova-native/measured.json')['rows']
    small=load('profiles.json')
    check(len(small)==len(records)==18,'profiles')
    for s,r in zip(small,records):
        check((s['id'],s['scroll'],s['action'],s['r_native'],s['r_result'])==
            (r['id'],r['sample'],r['edge']['answer'],r['correlations'][0],r['output']),'profiles')
    check(len(ElementTree.parse(file('profiles.svg')).findall('{*}polyline'))==52,'plots')
    roots=['studies/ordered/prova-native','studies/hx/prova-hx']
    for case in roots:
        for path in (R/case/'method').glob('*.py'):
            check(sha(path)==sha(path.name),str(path.name))
    a=load('studies/cubes/riserve-test/predictions.json')
    check(len(a['items'])==82,'cubes')
    check(sha('studies/cubes/riserve-test/predictions.json')==
          '3ec755a885afb8e975e133ef3153da6816ff116142f6850944dc6f607e126f2f','cubes')
    print(len(seen),'digests and 52 curves verified. No CT or network used.')
if __name__=='__main__':main()
