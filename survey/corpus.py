"""The coded corpus: 261 screened papers with abstract-level and full-text codes.

Variables are defined in data/coding/abstract_codebook.txt and data/coding/fulltext_codebook.txt.
FORM, STD and FAIL are coded from the abstract; every evidence variable is coded from the full text.
"""
from .common import DROPPED, data, read_pipe, records

FT_FLAGS = ['TGT', 'CON', 'UTIL', 'OVERREF', 'JOINT', 'SCOPE', 'ELICIT', 'HUMAN', 'JUDGE', 'JHA', 'MECH', 'REPRO']


def own_ids():
    return {l.strip() for l in open(data('coding', 'author_overlap_ids.txt')) if l.strip()}


def lens_list(value):
    return [x.strip().replace('Reasoning', 'Factuality') for x in value.split(',') if x.strip()]


def from_codes(r, f):
    """Add full-text variables from a row of fulltext codes f to paper dict r."""
    Y = lambda k: f[k] == 'Y'
    r.update({k: Y(k) for k in FT_FLAGS})
    r['DEF_FT'] = f['DEF_FT']
    r['SHIFT'] = [s for s in f['SHIFT'].split('+') if s not in ('-', '')]
    return r


def load():
    """Return one dict per screened paper in the six lenses (n = 261)."""
    meta = {m['ID']: m for m in records()}
    ab = read_pipe(data('coding', 'abstract_codes.csv'))
    ft = read_pipe(data('coding', 'fulltext_codes.csv'))
    own = own_ids()
    rows = []
    for i, a in ab.items():
        m = meta[i]
        lenses = lens_list(m['Lens(es)'])
        if lenses[0] in DROPPED:
            continue
        lenses = [x for x in lenses if x not in DROPPED]
        r = dict(id=i, lens=lenses[0], lenses=lenses, yr=str(m['Year/Date'])[:4], venue=m['Venue'],
                 identifier=m['Identifier'], own=i in own, DEF=a['DEF'], FORM=a['FORM'],
                 STD=a['STD'].split('+'), EVID=a['EVID'].split('+'), FAIL=a['FAIL'])
        if i not in ft:
            raise SystemExit(f'missing full-text codes for paper {i}')
        rows.append(from_codes(r, ft[i]))
    return rows


def other_half(r):
    """Evidence on the part of the requirement that the paper's form leaves out.

    Target (T) papers need constraint evidence. Constraint (C) papers need target, utility or
    over-refusal evidence. Papers stating both (B) need target-side and constraint evidence.
    """
    if r['FORM'] == 'T':
        return r['CON']
    if r['FORM'] == 'C':
        return r['TGT'] or r['UTIL'] or r['OVERREF']
    return (r['TGT'] or r['UTIL']) and r['CON']


def card(r):
    """The Alignment Claim Checklist items that full-text coding can check."""
    return dict(definition=r['DEF_FT'] == 'E', elicitation=r['ELICIT'], scope=r['SCOPE'],
                other_half=other_half(r), joint=(r['JOINT'] if r['FORM'] == 'B' else True),
                evaluator=(r['JHA'] or r['HUMAN'] if r['JUDGE'] else True), repro=r['REPRO'])


def complete(r):
    """A complete claim: definition, elicitation, scope, the other half and (for B papers) a joint rate."""
    c = card(r)
    return c['definition'] and c['elicitation'] and c['scope'] and c['other_half'] and c['joint']


# Quality assessment (Section 3.2): seven binary items, a paper is selected with a score of at least 6.
ITEMS = {
    'Q1_definition': lambda r: r['DEF_FT'] == 'E',
    'Q2_scope': lambda r: bool(r['SCOPE']),
    'Q3_elicitation': lambda r: bool(r['ELICIT']),
    'Q4_other_half': lambda r: bool(other_half(r)),
    'Q5_evaluator': lambda r: bool(r['HUMAN'] or (r['JUDGE'] and r['JHA']) or not r['JUDGE']),
    'Q6_shift': lambda r: bool(r['SHIFT']),
    'Q7_repro': lambda r: bool(r['REPRO']),
}
THRESHOLD = 6


def qa_score(r):
    return sum(int(f(r)) for f in ITEMS.values())
