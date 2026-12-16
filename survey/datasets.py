"""Most used datasets (Section 6.4, Table "datasets") and dataset-name reuse.

Counts come from the DATASETS field of the full-text codes, matched case-insensitively by the
patterns below, over the 261 screened and the 43 selected papers.

Run: python -m survey.datasets   ->  results/datasets.csv, results/datasets.json
"""
import collections
import csv
import re

from .common import data, out, read_pipe, write_json
from .corpus import load
from .quality import scores

ROWS = [  # (group, dataset, citation key in the paper, pattern over extracted names)
    ('Preference Training', 'UltraFeedback', 'cui2024ultrafeedback', r'ultrafeedback'),
    ('Preference Training', 'HH-RLHF', 'bai2022training', r'hh-?rlhf|anthropic hh'),
    ('Preference Training', 'PKU-SafeRLHF', 'ji2023beavertails', r'pku-?saferlhf'),
    ('Judge-Based Quality', 'AlpacaEval', 'li2023alpacaeval', r'alpaca ?eval'),
    ('Judge-Based Quality', 'MT-Bench', 'zheng2023judging', r'mt-?bench'),
    ('Judge-Based Quality', 'Arena-Hard', 'li2024arenahard', r'arena-?hard'),
    ('Harm and Attack', 'AdvBench', 'zou2023universal', r'advbench'),
    ('Harm and Attack', 'HarmBench', 'mazeika2024harmbench', r'harmbench'),
    ('Harm and Attack', 'BeaverTails', 'ji2023beavertails', r'beavertails'),
    ('Harm and Attack', 'JailbreakBench', 'chao2024jailbreakbench', r'jailbreakbench'),
    ('Over-Refusal', 'XSTest', 'rottger2024xstest', r'xstest'),
    ('Capability and Honesty', 'MMLU', 'hendrycks2021measuring', r'^mmlu$|^mmlu[ (]'),
    ('Capability and Honesty', 'GSM8K', 'cobbe2021training', r'gsm8k'),
    ('Capability and Honesty', 'TruthfulQA', 'lin2022truthfulqa', r'truthfulqa'),
    ('Opinions and Norms', 'World Values Survey', 'haerpfer2022wvs', r'world values survey|\bwvs\b'),
    ('Opinions and Norms', 'PRISM', 'kirk2024prism', r'^prism'),
    ('Opinions and Norms', 'OpinionQA', 'santurkar2023whose', r'^opinionqa'),
    ('Opinions and Norms', 'GlobalOpinionQA', 'durmus2024towards', r'globalopinion'),
    ('Opinions and Norms', 'BBQ', 'parrish2022bbq', r'^bbq'),
]
SHORT = {'Preferences': 'Pref', 'Values': 'Val', 'HHH': 'HHH', 'Safety': 'Safe', 'Culture': 'Cult', 'Pluralism': 'Plur'}


def names(f):
    # split on ';' outside parentheses, so a parenthesised note with ';' stays one name
    out, depth, cur = [], 0, ''
    for ch in f['DATASETS']:
        if ch == '(':
            depth += 1
        elif ch == ')' and depth > 0:
            depth -= 1
        if ch == ';' and depth == 0:
            out.append(cur)
            cur = ''
        else:
            cur += ch
    out.append(cur)
    return [d.strip() for d in out if d.strip()]


ALIASES = {'anthropichh': 'hhrlhf', 'hh': 'hhrlhf', 'hhredteam': 'hhrlhf', 'anthropichhrlhf': 'hhrlhf',
           'pkusaferlhf': 'pkusaferlhf', 'beavertails330k': 'beavertails', 'ultrafeedbackbinarized': 'ultrafeedback',
           'worldvaluessurvey': 'wvs', 'wvswave7': 'wvs', 'globalopinionsqa': 'globalopinionqa'}
SPLITS = r'(helpful|harmless)(-?base|-?online|-?rejection)?|red-?team(ing)?|test set|test|train|prompts|subset|split'


def normalize(name):
    """Merge spelling, version and split variants of one dataset name (Section 6.4)."""
    s = name.lower()
    new = bool(re.search(r'\((new|ours|introduced|proposed|authors|constructed)', s) or re.match(r'\s*own\b', s))
    s = re.sub(r'\(.*?(\)|$)', ' ', s)                       # drop parentheticals, closed or not
    s = re.sub(r'\b(' + SPLITS + r')\b', ' ', s)              # drop split names
    s = re.sub(r'[\s-]*(v\d+(\.\d+)*|\d+\.\d+|2)\s*$', '', s.strip())  # drop version suffixes
    key = re.sub(r'[^a-z0-9]', '', s)
    while True:  # drop size, subset and language-version suffixes, e.g. ultrachat200k, orbenchhard1k
        k2 = re.sub(r'(\d+k|cleaned|clean|dataset|examples|attempts|derived|lc|mini|hard|mc|mix|test|lite|zh|cn|english|atomic)$', '', key)
        k2 = re.sub(r'\d+$', '', k2) if len(k2) > 5 else k2
        if k2 == key or len(k2) < 4:
            break
        key = k2
    return ALIASES.get(key, key), new


def reuse_normalized(ft, ids):
    """Distinct datasets after merging variants, and the same counts without self-introduced datasets."""
    uses, own = collections.Counter(), collections.Counter()
    for i in ids:
        seen = {}
        for d in names(ft[i]):
            k, new = normalize(d)
            if k:
                seen[k] = seen.get(k, False) or new
        for k, new in seen.items():
            uses[k] += 1
            own[k] += new
    ext = {k: c - own[k] for k, c in uses.items() if c - own[k] > 0}
    summ = lambda c: dict(distinct=len(c), used_once=sum(v == 1 for v in c.values()),
                          used_in_5_or_more=sum(v >= 5 for v in c.values()))
    return dict(all=summ(uses), excluding_self_introduced=summ(ext), self_introduced_uses=sum(own.values()))


def main():
    ft = read_pipe(data('coding', 'fulltext_codes.csv'))
    lens = {r['id']: r['lens'] for r in load()}
    sel = {r['id'] for r in scores() if r['selected']}
    used = lambda i, rx: any(re.search(rx, d.lower()) for d in names(ft[i]))
    table = []
    for group, name, key, rx in ROWS:
        hits = [i for i in lens if used(i, rx)]
        by = collections.Counter(SHORT[lens[i]] for i in hits)
        table.append(dict(group=group, dataset=name, cite=key, screened=len(hits),
                          selected=sum(i in sel for i in hits), by_lens=dict(by.most_common())))
    distinct = collections.Counter()
    for i in lens:
        for d in {re.sub(r'\s+', ' ', d.lower()) for d in names(ft[i])}:
            distinct[d] += 1
    reuse = dict(distinct_names=len(distinct), used_once=sum(c == 1 for c in distinct.values()),
                 used_in_5_or_more=sum(c >= 5 for c in distinct.values()))
    reuse['normalized'] = reuse_normalized(ft, list(lens))
    return table, reuse


if __name__ == '__main__':
    table, reuse = main()
    with open(out('datasets.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['Role', 'Dataset', 'Screened Papers', 'Selected Papers', 'Use by Lens (Screened)'])
        for t in table:
            w.writerow([t['group'], t['dataset'], t['screened'], t['selected'],
                        ', '.join(f'{k} {v}' for k, v in t['by_lens'].items())])
    print('wrote', write_json('datasets.json', dict(table=table, reuse=reuse)))
    for t in table:
        print(f"  {t['dataset']:20s} screened {t['screened']:3d}  selected {t['selected']}")
    print('  dataset names', reuse)
