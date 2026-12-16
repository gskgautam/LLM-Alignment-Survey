"""Human check of the LLM-assisted coding (Section 3.3).

data/human_check/ holds two blank workbooks:
  abstract_check_template.csv     30 random papers, abstract-level DEF, FORM, STD, EVID, FAIL
  fulltext_rescoring_template.csv 56 papers, every full-text variable ('|'-separated)
A human coder fills the empty code columns without looking at data/coding/. Then:

  python -m survey.human_check abstract FILLED.csv
  python -m survey.human_check fulltext FILLED.csv

reports agreement and Cohen's kappa with the shipped codes, and for the full-text sheet also the
agreement on each quality item and on the selection decision.
"""
import csv
import sys

from .common import data, kappa, read_pipe
from .corpus import ITEMS, THRESHOLD, from_codes, load


def report(name, pairs):
    pairs = [(a, b) for a, b in pairs if a != '' and b != '']
    if not pairs:
        print(f'  {name:14s} no human codes yet')
        return
    po, k = kappa(pairs)
    print(f'  {name:14s} n={len(pairs):3d} agreement={po:.2f} kappa={k:.2f}')


def abstract(path):
    codes = read_pipe(data('coding', 'abstract_codes.csv'))
    rows = list(csv.reader(open(path, newline='', encoding='utf-8')))
    col = {h.split(' ')[0]: j for j, h in enumerate(rows[0])}
    for v in ('DEF', 'FORM', 'FAIL'):
        report(v, [(r[col[v]].strip().upper(), codes[r[0]][v]) for r in rows[1:] if r[0] in codes])
    report('STD (first)', [(r[col['STD']].strip().upper().split('+')[0], codes[r[0]]['STD'].split('+')[0])
                           for r in rows[1:] if r[0] in codes and r[col['STD']].strip()])


def fulltext(path):
    H = read_pipe(path)
    corpus = {r['id']: r for r in load()}
    F = read_pipe(data('coding', 'fulltext_codes.csv'))
    ids = [i for i in H if i in corpus and H[i]['DEF_FT'].strip()]
    for v in ('DEF_FT', 'TGT', 'CON', 'UTIL', 'OVERREF', 'JOINT', 'SCOPE', 'ELICIT', 'HUMAN', 'JUDGE', 'JHA',
              'MECH', 'REPRO'):
        report(v, [(H[i][v].strip().upper(), F[i][v]) for i in ids])
    if not ids:
        return
    P = []
    for i in ids:
        r2 = from_codes(dict(corpus[i]), {k: v.strip().upper() for k, v in H[i].items()})
        if H[i].get('FORM', '').strip():
            r2['FORM'] = H[i]['FORM'].strip().upper()  # the human FORM drives Q4, as in survey.agreement
        P.append((corpus[i], r2))
    for k, f in ITEMS.items():
        report(k, [(int(f(a)), int(f(b))) for a, b in P])
    report('selection', [(sum(f(a) for f in ITEMS.values()) >= THRESHOLD,
                          sum(f(b) for f in ITEMS.values()) >= THRESHOLD) for a, b in P])


if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] not in ('abstract', 'fulltext'):
        raise SystemExit(__doc__)
    (abstract if sys.argv[1] == 'abstract' else fulltext)(sys.argv[2])
