"""PRISMA flow (Fig. "flow", Section 3.1) recomputed from the per-record screening sheet.

Run: python -m survey.screening   ->  results/prisma_flow.json
"""
import collections

from .common import DROPPED, kappa, records, write_json
from .corpus import lens_list


def flow():
    R = records()
    C = lambda key, rows=R: dict(collections.Counter(r[key] for r in rows))
    s1 = [r for r in R if r['Final Decision'] == 'exclude (Stage 1)']
    s2 = [r for r in R if r['Final Decision'] != 'exclude (Stage 1)']
    s3 = [r for r in R if r['Stage 2 Decision'] == 'uncertain']
    inc = [r for r in R if r['Final Decision'] == 'include']
    in_scope = [r for r in inc if lens_list(r['Lens(es)'])[0] not in DROPPED]
    pairs = [(r['Stage 3 Decision (Screener 1)'], r['Stage 3 Decision (Screener 2)']) for r in s3]
    po, k = kappa(pairs)
    return {
        'identified': len(R),
        'source': C('Retrieved from'),
        'stage1_excluded': len(s1),
        'stage1_reasons': dict(collections.Counter(r['Stage 1 Reason'] for r in s1).most_common()),
        'stage2_screened': len(s2),
        'stage2_decisions': C('Stage 2 Decision', s2),
        'stage2_exclusion_reasons': dict(collections.Counter(
            r['Stage 2 Reason'].split(':')[0] + ': ' + r['Stage 2 Reason'].split(':')[1].split('(')[0].strip()
            for r in s2 if r['Stage 2 Decision'] == 'exclude').most_common()),
        'stage3_fulltext_checked': len(s3),
        'stage3_outcomes': C('Final Decision', s3),
        'stage3_screener_agreement': dict(agree=round(po, 3), kappa=round(k, 3), n=len(pairs)),
        'final_decisions': C('Final Decision'),
        'included_eligible': len(inc),
        'included_six_lenses': len(in_scope),
        'removed_with_factuality_lens': len(inc) - len(in_scope),
        'first_pass_by': C('First-Pass Screening by'),
        'verification_status': C('Verification Status'),
    }


if __name__ == '__main__':
    f = flow()
    print('wrote', write_json('prisma_flow.json', f))
    print(f"identified {f['identified']} -> stage 1 removes {f['stage1_excluded']} -> {f['stage2_screened']} screened"
          f" -> {f['stage2_decisions']} -> stage 3 {f['stage3_outcomes']}"
          f" -> {f['included_eligible']} eligible, {f['included_six_lenses']} in the six lenses")
    print('stage 3 agreement', f['stage3_screener_agreement'])
