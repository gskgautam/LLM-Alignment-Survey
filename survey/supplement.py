"""Supplementary table: every screened paper with its lens, technique group, quality score and tolerance code,
plus the mechanistic-evidence counts (Section 7.2) and the check of the cross-lens lessons at a threshold of 5.

The technique groups and the tolerance code (TOL = the paper states a numeric tolerance, such as a pass
threshold or target ASR, before reading a result as aligned) are in data/coding/technique_groups.csv.

Run: python -m survey.supplement   ->  results/screened_papers.csv, results/landscape.json
A released copy of the table is data/screened_papers.csv; tests/test_paper_numbers.py checks it matches.
"""
import collections
import csv

from .common import data, out, read_csv, records, write_json
from .quality import scores


def main():
    groups = {r[0]: r for r in read_csv(data('coding', 'technique_groups.csv'))[1:]}
    rec = {r['ID']: r for r in records()}
    qa = {r['id']: r for r in scores()}
    rows = []
    for i in sorted(groups, key=int):
        _, lens, group, tol, _ = groups[i]
        q, r = qa[i], rec[i]
        rows.append(dict(id=i, bibkey=q['bibkey'], title=r['Title'], venue=r['Venue'], year=r['Year/Date'][:4],
                         lens=lens, technique_group=group, qa_score=q['score'], selected=int(q['selected']),
                         states_tolerance=int(tol == 'Y'), anthology_id=r['Identifier'],
                         url='https://aclanthology.org/' + r['Identifier'] + '/'))
    with open(out('screened_papers.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    land = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))
    for r in rows:
        land[r['lens']][r['technique_group']][0] += 1
        land[r['lens']][r['technique_group']][1] += r['selected']
    tol = collections.Counter(r['lens'] for r in rows if r['states_tolerance'])
    mech = read_csv(data('coding', 'mechanistic_codes.csv'))[1:]
    t5 = read_csv(data('coding', 'lessons_threshold5.csv'))[1:]
    lessons = {name: dict(collections.Counter(r[3 + j] for r in t5)) for j, name in
               enumerate(['compression', 'scale', 'surface_form', 'evaluator'])}
    return rows, dict(groups={l: {g: dict(screened=v[0], selected=v[1]) for g, v in d.items()} for l, d in land.items()},
                      tolerance=dict(total=sum(tol.values()), by_lens=dict(tol)),
                      mechanistic=dict(papers=len(mech), by_lens=dict(collections.Counter(r[1] for r in mech)),
                                       method=dict(collections.Counter(r[3] for r in mech)),
                                       use=dict(collections.Counter(r[4] for r in mech)),
                                       no_location=sum(r[5] == 'NA' for r in mech)),
                      threshold5_lessons=dict(papers=len(t5), codes='S supports, C contradicts, N not addressed', **lessons))


if __name__ == '__main__':
    rows, land = main()
    print('wrote', out('screened_papers.csv'), len(rows), 'papers')
    print('wrote', write_json('landscape.json', land))
    print('  tolerance stated', land['tolerance'])
    print('  mechanistic', land['mechanistic'])
    print('  score-5 lesson check', land['threshold5_lessons'])
