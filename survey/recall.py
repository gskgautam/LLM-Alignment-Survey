"""Search recall and robustness (Section 3.4, Table "recall_compare", Threats (a)).

Gold set: 90 papers sampled at random (seed 20261215) from the 1,692 eligible ACL Anthology papers
of 2025-2026 that match an alignment-topic pattern, whether or not they use the word "alignment"
(see survey.search). Each was judged relevant or not. Relevant papers whose lens is Factuality
are out of scope. The relevant papers the title query missed, and a sample of ICLR 2025-2026
papers, are coded with the same codebook as the screened papers.

Run: python -m survey.recall   ->  results/recall.json
"""
import json

from .common import DROPPED, LENSES, cramers_v, data, pct, read_pipe, records, wilson, write_json
from .corpus import complete, from_codes, lens_list, load, other_half


def coded(path):
    rows = []
    for k, f in read_pipe(path).items():
        if f['LENS'] in DROPPED:
            continue
        r = dict(id=k, lens=f['LENS'], DEF=f['DEF'], FORM=f['FORM'], STD=f['STD'].split('+'), FAIL=f['FAIL'])
        r = from_codes(r, f)
        r['has_ft'] = f['DEF_FT'] != 'NA'  # no full text: counted in lens totals only
        rows.append(r)
    return rows


def missed():
    return coded(data('recall', 'missed_codes.csv'))


def iclr():
    return coded(data('recall', 'iclr_codes.csv'))


def gold():
    G = json.load(open(data('recall', 'gold_set.json')))
    lens_of = {}
    for r in records():
        if r['Lens(es)'].strip():
            lens_of[r['Identifier']] = lens_list(r['Lens(es)'])[0]
    for k, f in read_pipe(data('recall', 'missed_codes.csv')).items():
        lens_of[k] = f['LENS']
    rel = [x for x in G if x['relevant']]
    in_scope = [x for x in rel if lens_of.get(x['id']) not in DROPPED]
    hits = sum(x['qtitle'] for x in in_scope)
    lo, hi = wilson(hits, len(in_scope))
    return dict(sampled=len(G), relevant=len(rel), relevant_in_scope=len(in_scope),
                found_by_title_query=hits, found_and_kept=sum(x['included'] for x in in_scope),
                recall=round(100 * hits / len(in_scope), 1), ci=[round(100 * lo), round(100 * hi)],
                title_or_abstract_query=sum(x['qta'] for x in in_scope))


def profile(rows):
    F = [r for r in rows if r.get('has_ft', True)]  # full-text rates exclude papers without a full text
    T = [r for r in F if r['FORM'] == 'T']
    J = [r for r in F if r['JUDGE']]
    return dict(n=len(rows), n_full_text=len(F), lens={l: sum(r['lens'] == l for r in rows) for l in LENSES},
                target_other_half=pct(sum(other_half(r) for r in T), len(T)),
                joint=sum(r['JOINT'] for r in F),
                judge_validated=pct(sum(r['JHA'] for r in J), len(J)),
                complete=pct(sum(complete(r) for r in F), len(F)),
                lens_form_V=round(cramers_v([(r['lens'], r['FORM']) for r in rows]), 2))


def main():
    g = gold()
    S, M, I = profile(load()), profile(missed()), profile(iclr())
    w = g['found_by_title_query'] / g['relevant_in_scope']
    mix = lambda a, b: round(100 * (w * a + (1 - w) * b), 1)
    weighted = dict(weight_screened=round(w, 3),
                    target_other_half=mix(S['target_other_half']['k'] / S['target_other_half']['n'],
                                          M['target_other_half']['k'] / M['target_other_half']['n']),
                    judge_validated=mix(S['judge_validated']['k'] / S['judge_validated']['n'],
                                        M['judge_validated']['k'] / M['judge_validated']['n']),
                    complete=mix(S['complete']['k'] / S['complete']['n'],
                                 M['complete']['k'] / M['complete']['n']),
                    joint=mix(S['joint'] / S['n'], M['joint'] / M['n']))
    return dict(gold=g, screened=S, missed=M, iclr=I, recall_weighted=weighted)


if __name__ == '__main__':
    res = main()
    print('wrote', write_json('recall.json', res))
    g = res['gold']
    print(f"gold set: title query finds {g['found_by_title_query']} of {g['relevant_in_scope']} relevant papers"
          f" (recall {g['recall']}%, 95% CI {g['ci'][0]}-{g['ci'][1]}%)")
    for k in ('screened', 'missed', 'iclr'):
        p = res[k]
        print(f"  {k:8s} n={p['n']:3d} other half {p['target_other_half']['k']}/{p['target_other_half']['n']}"
              f"  judge validated {p['judge_validated']['k']}/{p['judge_validated']['n']}"
              f"  complete {p['complete']['k']}/{p['complete']['n']}  joint {p['joint']}  V={p['lens_form_V']}")
    print('  recall-weighted', res['recall_weighted'])
