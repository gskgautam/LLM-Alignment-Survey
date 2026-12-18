"""Statistics of Sections 4 and 6 (RQ1, RQ3) over the 261 screened papers.

Run: python -m survey.analysis   ->  results/ft_results.json
"""
import collections as C

from .common import LENSES, fisher, perm_p, pct, write_json
from .corpus import card, complete, load, other_half


def report(rows, tag):
    out = {}
    n = len(rows)
    out['n'] = n
    out['lens_n'] = {l: sum(r['lens'] == l for r in rows) for l in LENSES}
    # Finding 1 and table
    tab = {}
    for l in LENSES + ['All']:
        s = [r for r in rows if l == 'All' or r['lens'] == l]
        k = len(s)
        if not k:
            continue
        tab[l] = dict(n=k,
                      form={f: round(100 * sum(r['FORM'] == f for r in s) / k) for f in 'TCB'},
                      explicit_abs=pct(sum(r['DEF'] == 'E' for r in s), k),
                      explicit_ft=pct(sum(r['DEF_FT'] == 'E' for r in s), k),
                      other_half=pct(sum(other_half(r) for r in s), k),
                      fail={f: round(100 * sum(r['FAIL'] == f for r in s) / k) for f in ['SPEC', 'OPT', 'GEN', 'MEAS', '-']},
                      shift_any=pct(sum(bool(r['SHIFT']) for r in s), k),
                      complete=pct(sum(complete(r) for r in s), k),
                      judge=pct(sum(r['JUDGE'] for r in s), k),
                      jha=pct(sum(r['JHA'] for r in s if r['JUDGE']), sum(r['JUDGE'] for r in s)),
                      human=pct(sum(r['HUMAN'] for r in s), k),
                      repro=pct(sum(r['REPRO'] for r in s), k),
                      mech=pct(sum(r['MECH'] for r in s), k))
    out['table'] = tab
    # lens-form association and circularity check (C42)
    v, p = perm_p([(r['lens'], r['FORM']) for r in rows])
    out['lens_form_V'] = dict(V=round(v, 2), p_perm=p)
    multi = [r for r in rows if len(r['lenses']) > 1]
    out['multi_lens_n'] = len(multi)
    # within multi-lens papers, does form follow the primary lens's modal form?
    modal = {l: C.Counter(r['FORM'] for r in rows if r['lens'] == l).most_common(1)[0][0] for l in LENSES if out['lens_n'][l]}
    def follows(r, which):
        return r['FORM'] == modal.get(which)
    out['multi_follow_primary'] = pct(sum(follows(r, r['lens']) for r in multi), len(multi))
    sec = [r for r in multi if modal.get(r['lenses'][1]) != modal.get(r['lens'])]
    out['multi_conflict_n'] = len(sec)
    out['multi_conflict_follow_primary'] = pct(sum(follows(r, r['lens']) for r in sec), len(sec))
    out['multi_conflict_follow_secondary'] = pct(sum(follows(r, r['lenses'][1]) for r in sec), len(sec))
    v2, p2 = perm_p([(r['lens'], r['FORM']) for r in rows if len(r['lenses']) == 1])
    out['lens_form_V_single_lens'] = dict(V=round(v2, 2), p_perm=p2, n=sum(len(r['lenses']) == 1 for r in rows))
    # Finding 2 by form
    for f in 'TCB':
        s = [r for r in rows if r['FORM'] == f]
        out[f'other_half_{f}'] = pct(sum(other_half(r) for r in s), len(s))
    saf = [r for r in rows if r['lens'] == 'Safety']
    out['safety_util'] = pct(sum(r['UTIL'] or r['TGT'] for r in saf), len(saf))
    out['safety_overref'] = pct(sum(r['OVERREF'] for r in saf), len(saf))
    out['safety_both'] = pct(sum((r['UTIL'] or r['TGT']) and r['OVERREF'] for r in saf), len(saf))
    out['other_half_all'] = pct(sum(other_half(r) for r in rows), n)
    out['other_half_abs'] = None
    # Year comparison
    yrs = {}
    for y in ('2025', '2026'):
        s = [r for r in rows if r['yr'] == y]
        yrs[y] = dict(n=len(s), other_half=pct(sum(other_half(r) for r in s), len(s)),
                      explicit_ft=pct(sum(r['DEF_FT'] == 'E' for r in s), len(s)),
                      joint_form=pct(sum(r['FORM'] == 'B' for r in s), len(s)),
                      complete=pct(sum(complete(r) for r in s), len(s)))
    out['years'] = yrs
    a = yrs['2025']['other_half']; b = yrs['2026']['other_half']
    out['year_other_half_fisher'] = round(fisher(a['k'], a['n'] - a['k'], b['k'], b['n'] - b['k']), 3)
    a = yrs['2025']['explicit_ft']; b = yrs['2026']['explicit_ft']
    out['year_explicit_fisher'] = round(fisher(a['k'], a['n'] - a['k'], b['k'], b['n'] - b['k']), 3)
    a = yrs['2025']['joint_form']; b = yrs['2026']['joint_form']
    out['year_joint_fisher'] = round(fisher(a['k'], a['n'] - a['k'], b['k'], b['n'] - b['k']), 3)
    # year effect within safety vs non-safety (composition)
    for grp, f in (('safety', lambda r: r['lens'] == 'Safety'), ('nonsafety', lambda r: r['lens'] != 'Safety')):
        cell = {}
        for y in ('2025', '2026'):
            s = [r for r in rows if r['yr'] == y and f(r)]
            cell[y] = pct(sum(other_half(r) for r in s), len(s))
        cell['fisher'] = round(fisher(cell['2025']['k'], cell['2025']['n'] - cell['2025']['k'],
                                      cell['2026']['k'], cell['2026']['n'] - cell['2026']['k']), 3)
        out[f'year_other_half_{grp}'] = cell
    # Finding 3
    B = [r for r in rows if r['FORM'] == 'B']
    out['joint_B'] = pct(sum(r['JOINT'] for r in B), len(B))
    out['joint_all_ids'] = [r['id'] for r in rows if r['JOINT']]
    hhh = [r for r in rows if r['lens'] == 'HHH']
    out['joint_hhh'] = pct(sum(r['JOINT'] for r in hhh), len(hhh))
    # Finding 4: shift testing by lens
    out['shift_by_lens'] = {l: dict(C.Counter(s for r in rows if r['lens'] == l for s in r['SHIFT'])) for l in LENSES}
    # Finding 5 and claim checklist
    items = ['definition', 'elicitation', 'scope', 'other_half', 'joint', 'evaluator', 'repro']
    out['card_item_rates'] = {it: pct(sum(card(r)[it] for r in rows), n) for it in items}
    out['card_score_dist'] = dict(sorted(C.Counter(sum(card(r).values()) for r in rows).items()))
    out['complete'] = pct(sum(complete(r) for r in rows), n)
    out['complete_ids'] = [r['id'] for r in rows if complete(r)]
    out['complete_plus_evaluator_repro'] = pct(sum(all(card(r).values()) for r in rows), n)
    out['all7_ids'] = [r['id'] for r in rows if all(card(r).values())]
    # RQ3 evaluator evidence (C68)
    J = [r for r in rows if r['JUDGE']]
    out['judge'] = pct(len(J), n)
    out['judge_jha'] = pct(sum(r['JHA'] for r in J), len(J))
    out['judge_only_no_human_no_jha'] = pct(sum((not r['JHA']) and (not r['HUMAN']) for r in J), len(J))
    out['human'] = pct(sum(r['HUMAN'] for r in rows), n)
    out['repro'] = pct(sum(r['REPRO'] for r in rows), n)
    return out


if __name__ == '__main__':
    rows = load()
    res = dict(all=report(rows, 'all'), no_own=report([r for r in rows if not r['own']], 'no_own'),
               own_ids=[r['id'] for r in rows if r['own']])
    # abstract vs full-text agreement on the other half (what the abstract shows vs the body)
    def oh_abs(r):
        ev = set(r['EVID'])
        viol = 'V' in ev; qual = bool(ev & {'A', 'K', 'M'})
        return viol if r['FORM'] == 'T' else (qual if r['FORM'] == 'C' else (viol and qual))
    res['abs_vs_ft_other_half'] = dict(abs=sum(oh_abs(r) for r in rows), ft=sum(other_half(r) for r in rows),
                                       both=sum(oh_abs(r) and other_half(r) for r in rows), n=len(rows))
    print('wrote', write_json('ft_results.json', res))
    t = res['all']
    print('papers', t['n'], '| lens-form V', t['lens_form_V'], '| target papers with the other half', t['other_half_T'])
