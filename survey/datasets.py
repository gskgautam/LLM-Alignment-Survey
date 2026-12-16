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
    return [d.strip() for d in f['DATASETS'].split(';') if d.strip()]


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
