"""Quality assessment and selection (Section 3.2): seven binary items, select papers scoring >= 6.

Run: python -m survey.quality   ->  results/qa_scores.csv
"""
import csv

from .common import data, out, read_csv
from .corpus import ITEMS, THRESHOLD, load


def papers():
    rows = read_csv(data('coding', 'papers.csv'))
    return {r[0]: dict(zip(rows[0], r)) for r in rows[1:]}


def scores():
    meta = papers()
    rows = []
    for r in load():
        q = {k: int(f(r)) for k, f in ITEMS.items()}
        rows.append(dict(id=r['id'], bibkey=meta[r['id']]['bibkey'], short=meta[r['id']]['short_name'],
                         lens=r['lens'], year=r['yr'], own=int(r['own']), score=sum(q.values()),
                         selected=int(sum(q.values()) >= THRESHOLD), **q))
    rows.sort(key=lambda x: (-x['selected'], x['lens'], -x['score'], x['bibkey']))
    return rows


if __name__ == '__main__':
    rows = scores()
    with open(out('qa_scores.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    sel = [x for x in rows if x['selected']]
    print(len(sel), 'of', len(rows), 'papers selected (score >= %d)' % THRESHOLD)
    for x in sel:
        print(' ', x['lens'][:5].ljust(5), x['score'], x['short'][:24].ljust(24), x['bibkey'])
