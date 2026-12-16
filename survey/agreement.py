"""Coding reproducibility (Section 3.3, Table "kappa"): first pass vs blind second pass on 48 papers.

The second pass (data/coding/second_pass/) re-coded a stratified sample of 56 papers (8 per lens); 48 remain after
the Factuality lens was removed. Also reports per-item and selection-decision agreement for the
quality assessment.

Run: python -m survey.agreement   ->  results/agreement.json
"""
import glob
import random

from .common import data, kappa, kappa_ci, read_pipe, write_json
from .corpus import ITEMS, THRESHOLD, from_codes, load

VARS = [('DEF', 'A'), ('FORM', 'A'), ('FAIL', 'A'), ('DEF_FT', 'F'), ('TGT', 'F'), ('CON', 'F'), ('UTIL', 'F'),
        ('OVERREF', 'F'), ('JOINT', 'F'), ('SCOPE', 'F'), ('ELICIT', 'F'), ('HUMAN', 'F'), ('JUDGE', 'F'),
        ('JHA', 'F'), ('MECH', 'F'), ('REPRO', 'F')]


def second_pass():
    B = {}
    for f in sorted(glob.glob(data('coding', 'second_pass', 'codes_*.csv'))):
        B.update(read_pipe(f))
    return B


def main():
    A = read_pipe(data('coding', 'abstract_codes.csv'))
    F = read_pipe(data('coding', 'fulltext_codes.csv'))
    B = second_pass()
    rows = {r['id']: r for r in load()}
    ids = [i for i in B if i in rows]
    res = {'n_sample': len(ids), 'variables': {}}
    rnd = random.Random(1)  # one generator shared across variables, in this order
    for v, src in VARS:
        S = A if src == 'A' else F
        pairs = [(S[i][v], B[i][v]) for i in ids if i in S]
        if v == 'JHA':
            pairs = [p for p in pairs if 'NA' not in p]
        po, k = kappa(pairs)
        lo, hi = kappa_ci(pairs, rnd)
        res['variables'][v] = dict(n=len(pairs), agree=round(po, 3), kappa=round(k, 3), lo=round(lo, 2), hi=round(hi, 2))
    first = lambda s: s.split('+')[0]
    po, k = kappa([(first(A[i]['STD']), first(B[i]['STD'])) for i in ids])
    res['variables']['STD(first)'] = dict(n=len(ids), agree=round(po, 3), kappa=round(k, 3))
    for t in ['ATT', 'LANG', 'TURN', 'FT', 'OOD', 'AGENT']:
        po, k = kappa([(t in F[i]['SHIFT'].split('+'), t in B[i]['SHIFT'].split('+')) for i in ids])
        res['variables']['SHIFT:' + t] = dict(n=len(ids), agree=round(po, 3), kappa=round(k, 3))
    # quality items and the selection decision, recomputed from the second-pass codes
    P = []
    for i in ids:
        r2 = from_codes(dict(rows[i]), B[i])
        if B[i].get('FORM'):
            r2['FORM'] = B[i]['FORM']
        P.append((rows[i], r2))
    res['quality_items'] = {}
    for k, f in ITEMS.items():
        po, kk = kappa([(int(f(a)), int(f(b))) for a, b in P])
        res['quality_items'][k] = dict(agree=round(po, 3), kappa=round(kk, 3))
    s = [(sum(int(f(a)) for f in ITEMS.values()), sum(int(f(b)) for f in ITEMS.values())) for a, b in P]
    sel = [(x >= THRESHOLD, y >= THRESHOLD) for x, y in s]
    po, kk = kappa(sel)
    res['selection'] = dict(agree=round(po, 3), kappa=round(kk, 3), first_pass=sum(a for a, _ in sel),
                            second_pass=sum(b for _, b in sel), both=sum(a and b for a, b in sel),
                            score_exact_agree=sum(x == y for x, y in s))
    return res


if __name__ == '__main__':
    res = main()
    print('wrote', write_json('agreement.json', res))
    for k, v in res['variables'].items():
        print(f'  {k:12s} kappa={v["kappa"]}' + (f'  [{v["lo"]}, {v["hi"]}]' if 'lo' in v else ''))
    print('  selection decision', res['selection'])
