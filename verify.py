"""Test the command-line entry point and recompute rates from source values."""
import csv
import hashlib
import json
import math
import statistics
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parent
assert hashlib.sha256((root/'original/CODIGO.txt').read_bytes()).hexdigest() == '50e2a83540aec8e16b20bc3aedbf0aa16e018d76bbcb6ba47cda223ee5ff7c50'
with (root/'original/datos.csv').open(encoding='latin1',newline='') as f:
    raw = list(csv.reader(f))
prices = [float(row[1]) for row in raw if len(row)==18 and row[0][-4:].isdigit()]
assert len(prices)==96
with TemporaryDirectory() as tmp:
    out=Path(tmp)
    result=subprocess.check_output([sys.executable,str(root/'analysis.py'),'--out',tmp],cwd=tmp)
    stats=json.loads(result)
    assert stats==json.loads((out/'summary.json').read_text())
    for name in ['inflation.csv','chronological.csv','historical.csv','summary.json']:
        assert (out/name).read_text()==(root/'results'/name).read_text(),name
    assert (out/'inflation.png').read_bytes()[:8]==bytes.fromhex('89504e470d0a1a0a')
    def records(name):
        with (out/name).open(newline='') as f:
            return list(csv.DictReader(f))
    data=records('inflation.csv')
    assert len(data)==96
    for i,row in enumerate(data):
        assert row['month']==f'{2018+i//12}-{1+i%12:02d}-01'
        for col,k in [('mom_pct',1),('yoy_pct',12)]:
            if i<k:
                assert row[col]==''
            else:
                assert math.isclose(float(row[col]),100*(prices[i]-prices[i-k])/prices[i-k],abs_tol=1e-8)
    print('PASS 96 consecutive levels, 95 monthly and 84 annual changes, initial gaps retained')
    for name,correct,baseline in [('historical',22,12),('chronological',24,20)]:
        table=records(name+'.csv')
        assert len(table)==len({r['month'] for r in table})==24
        assert sum(r['actual']==r['logistic'] for r in table)==correct
        assert sum(r['actual']==r['majority'] for r in table)==baseline
        if name=='chronological':
            threshold=statistics.median(float(r['mom_pct']) for r in data[1:72])
            assert abs(threshold-stats[name]['threshold_pct'])<1e-8
            for record,row in zip(table,data[72:]):
                assert record['month']==row['month']
                assert int(record['actual'])==(float(row['mom_pct'])>threshold)
                assert record['majority']=='0'
        print(f'PASS {name} {correct}/24 vs majority {baseline}/24')
    print('PASS regenerated CSV and JSON match saved outputs. PNG created.')
