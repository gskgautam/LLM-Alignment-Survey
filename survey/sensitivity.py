"""Sensitivity checks quoted in Sections 3.2 and 4.4 and in Threats to Validity.

Run: python -m survey.sensitivity   ->  results/sensitivity.json
"""
from .common import LENSES, fisher, pct, write_json
from .corpus import ITEMS, load, other_half
from .quality import scores


def main():
    rows = load()
    T = [r for r in rows if r['FORM'] == 'T']
    C = [r for r in rows if r['FORM'] == 'C']
    t_k = sum(other_half(r) for r in T)
    c_any = sum(other_half(r) for r in C)
    c_over = sum(r['OVERREF'] for r in C)
    res = {'finding3': dict(
        target_tests_constraint=pct(t_k, len(T)),
        constraint_reports_target_utility_or_overrefusal=pct(c_any, len(C)),
        p_target_vs_constraint=fisher(t_k, len(T) - t_k, c_any, len(C) - c_any),
        constraint_reports_overrefusal_only=pct(c_over, len(C)),
        p_target_vs_overrefusal_only=round(fisher(t_k, len(T) - t_k, c_over, len(C) - c_over), 3))}
    q = scores()
    own = [r for r in q if r['own']]
    other = [r for r in q if not r['own']]
    a, b = sum(r['selected'] for r in own), sum(r['selected'] for r in other)
    res['author_overlap'] = dict(screened=len(own), selected=a, other_screened=len(other), other_selected=b,
                                 p=round(fisher(a, len(own) - a, b, len(other) - b), 3))
    form = {r['id']: r['FORM'] for r in rows}
    res['selection_by_form'] = {f: pct(sum(r['selected'] for r in q if form[r['id']] == f),
                                       sum(form[r['id']] == f for r in q)) for f in 'TCB'}
    res['quality_items_by_lens'] = {
        l: {k: round(100 * sum(int(r[k]) for r in q if r['lens'] == l) / sum(r['lens'] == l for r in q))
            for k in ITEMS} for l in LENSES}
    res['selection_by_lens'] = {l: pct(sum(r['selected'] for r in q if r['lens'] == l), sum(r['lens'] == l for r in q))
                                for l in LENSES}
    return res


if __name__ == '__main__':
    res = main()
    print('wrote', write_json('sensitivity.json', res))
    f = res['finding3']
    print(f"  target papers testing the constraint {f['target_tests_constraint']['k']}/{f['target_tests_constraint']['n']};"
          f" constraint papers, any {f['constraint_reports_target_utility_or_overrefusal']['k']}/80"
          f" (p={f['p_target_vs_constraint']:.1e}), over-refusal only {f['constraint_reports_overrefusal_only']['k']}/80"
          f" (p={f['p_target_vs_overrefusal_only']})")
    print('  author overlap', res['author_overlap'])
    print('  selection by form', {k: f"{v['k']}/{v['n']}" for k, v in res['selection_by_form'].items()})
    print('  preferences item pass rates', res['quality_items_by_lens']['Preferences'])
