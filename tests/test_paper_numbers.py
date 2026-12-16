"""Every number below is quoted in the paper. Run: python tests/test_paper_numbers.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from survey import agreement, datasets, numbers, recall, screening, search, sensitivity  # noqa: E402
from survey.corpus import load  # noqa: E402


def test_search():
    r = search.main(search.snapshot())
    assert (r['eligible'], r['title_query_hits'], r['gold_frame']) == (24466, 457, 1692)
    assert r['hits_match_screening_sheet'] and r['gold_sample_matches']


def test_flow():
    f = screening.flow()
    assert (f['identified'], f['stage1_excluded'], f['stage2_screened']) == (457, 56, 401)
    assert f['stage2_decisions'] == {'include': 258, 'exclude': 116, 'uncertain': 27}
    assert (f['included_eligible'], f['included_six_lenses']) == (272, 261)
    assert round(f['stage3_screener_agreement']['kappa'], 2) == 0.78


def test_corpus_and_selection():
    m = numbers.macros()
    assert (m['NScreened'], m['NSel'], m['NSelOwn'], m['SelJudge'], m['SelJudgeValid']) == (261, 43, 4, 32, 19)
    lens = {l: m['NScr' + l] for l in ('Safety', 'Preferences', 'Pluralism', 'Culture', 'Values', 'HHH')}
    assert lens == {'Safety': 89, 'Preferences': 68, 'Pluralism': 34, 'Culture': 33, 'Values': 23, 'HHH': 14}


def test_findings():
    rows = load()
    T = [r for r in rows if r['FORM'] == 'T']
    from survey.corpus import complete, other_half
    assert (len(T), sum(other_half(r) for r in T)) == (136, 26)
    assert sum(complete(r) for r in rows) == 35
    J = [r for r in rows if r['JUDGE']]
    assert (len(J), sum(r['JHA'] for r in J)) == (202, 56)
    # A joint pass rate counts only when reported as a number in text or a table, not only in a figure.
    assert [r['id'] for r in rows if r['JOINT']] == ['199', '355', '361', '434']
    s = sensitivity.main()
    assert s['finding3']['constraint_reports_overrefusal_only']['k'] == 18
    assert round(s['finding3']['p_target_vs_overrefusal_only'], 2) == 0.60
    assert s['author_overlap']['selected'] == 4 and round(s['author_overlap']['p'], 2) == 0.04
    w = s['without_own']  # Section 8 (g): Findings 1-5 without our own papers
    assert (w['n'], w['lens_form_V'], w['target_tests_constraint']['k'], w['target_tests_constraint']['n']) == (252, 0.63, 26, 132)
    assert (w['complete']['k'], w['joint_pass_rate_papers']) == (34, 3)
    assert w['main_failure_type'] == {'Preferences': 'OPT', 'Values': 'MEAS', 'HHH': 'OPT', 'Safety': 'GEN',
                                      'Culture': 'SPEC', 'Pluralism': 'SPEC'}


def test_agreement():
    a = agreement.main()
    v = a['variables']
    assert (v['FORM']['kappa'], v['CON']['kappa'], v['DEF_FT']['kappa'], v['OVERREF']['kappa']) == (0.74, 0.916, 0.677, 0.289)
    assert round(a['selection']['kappa'], 2) == 0.59 and a['n_sample'] == 48


def test_recall():
    r = recall.main()
    g = r['gold']
    assert (g['found_by_title_query'], g['relevant_in_scope'], g['ci']) == (7, 46, [8, 28])
    assert (r['missed']['n'], r['iclr']['n']) == (39, 64)
    assert (r['missed']['target_other_half']['k'], r['missed']['target_other_half']['n']) == (2, 12)
    assert (r['iclr']['target_other_half']['k'], r['iclr']['target_other_half']['n']) == (4, 28)
    assert (r['missed']['complete']['k'], r['missed']['complete']['n']) == (11, 39)
    assert (r['iclr']['complete']['k'], r['iclr']['complete']['n'], r['iclr']['n_full_text']) == (2, 53, 53)
    assert r['iclr']['lens_form_V'] == 0.65
    assert (r['recall_weighted']['target_other_half'], r['recall_weighted']['judge_validated']) == (17.0, 40.6)


def test_datasets():
    _, reuse = datasets.main()
    norm = reuse.pop('normalized')
    assert reuse == {'distinct_names': 862, 'used_once': 724, 'used_in_5_or_more': 49}
    assert norm['all'] == {'distinct': 715, 'used_once': 580, 'used_in_5_or_more': 54}
    assert norm['excluding_self_introduced'] == {'distinct': 682, 'used_once': 547, 'used_in_5_or_more': 54}


def test_supplement():
    from survey.supplement import main
    rows, land = main()
    assert len(rows) == 261 and sum(r['selected'] for r in rows) == 43
    assert land['tolerance'] == {'total': 8, 'by_lens': {'Pluralism': 1, 'Culture': 3, 'Safety': 3, 'HHH': 1}}
    m = land['mechanistic']
    assert (m['papers'], m['by_lens']['Safety'], m['use']['INTERVENTION'], m['no_location']) == (62, 42, 42, 28)
    assert m['method'] == {'DIRECTION': 17, 'LOCATE': 16, 'REPSIM': 14, 'PROBE': 6, 'SAE': 5, 'OTHER': 4}
    t5 = land['threshold5_lessons']
    assert t5['papers'] == 84 and t5['evaluator'] == {'S': 14, 'C': 9, 'N': 61}
    assert (t5['compression'], t5['scale'], t5['surface_form']) == ({'N': 72, 'S': 12}, {'S': 36, 'C': 3, 'N': 45}, {'S': 23, 'C': 2, 'N': 59})
    assert land['groups']['Preferences']['Preference-Optimization Objectives (DPO Variants)'] == {'screened': 19, 'selected': 0}
    import csv
    from survey.common import data
    with open(data('screened_papers.csv'), encoding='utf-8') as f:
        released = list(csv.DictReader(f))
    assert released == [{k: str(v) for k, v in r.items()} for r in rows], 'data/screened_papers.csv is out of date'


def test_recall_weighted():
    from survey.recall import main
    w = main()['recall_weighted']
    assert (w['target_other_half'], w['judge_validated'], w['complete']) == (17.0, 40.6, 26.0)


if __name__ == '__main__':
    for name, f in list(globals().items()):
        if name.startswith('test_'):
            f()
            print('  ok', name)
    print('test_paper_numbers: all passed')
