"""Sensitivity checks quoted in Sections 3.2 and 4.4 and in Threats to Validity.

Run: python -m survey.sensitivity   ->  results/sensitivity.json
"""
from .common import LENSES, fisher, pct, write_json
from .analysis import report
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
    # Findings 1-5 without the 9 screened papers co-authored by the review's authors (Section 8 (g))
    rep = report([r for r in rows if not r['own']], 'no_own')
    tab = rep['table']
    res['without_own'] = dict(
        n=rep['n'], lens_form_V=rep['lens_form_V']['V'], target_tests_constraint=rep['other_half_T'],
        complete=rep['complete'], joint_pass_rate_papers=len(rep['joint_all_ids']),
        main_failure_type={l: max((v, k) for k, v in tab[l]['fail'].items() if k != '-')[1] for l in LENSES})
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
          f" constraint papers, any {f['constraint_reports_target_utility_or_overrefusal']['k']}/{f['constraint_reports_target_utility_or_overrefusal']['n']}"
          f" (p={f['p_target_vs_constraint']:.1e}), over-refusal only {f['constraint_reports_overrefusal_only']['k']}/{f['constraint_reports_target_utility_or_overrefusal']['n']}"
          f" (p={f['p_target_vs_overrefusal_only']})")
    print('  author overlap', res['author_overlap'])
    w = res['without_own']
    print(f"  without own papers (n={w['n']}): V={w['lens_form_V']}, target papers testing the constraint "
          f"{w['target_tests_constraint']['k']}/{w['target_tests_constraint']['n']}, complete {w['complete']['k']}/{w['n']}, "
          f"joint pass rate papers {w['joint_pass_rate_papers']}, main failure types {w['main_failure_type']}")
    print('  selection by form', {k: f"{v['k']}/{v['n']}" for k, v in res['selection_by_form'].items()})
    print('  preferences item pass rates', res['quality_items_by_lens']['Preferences'])
