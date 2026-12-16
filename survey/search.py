"""Literature search (Section 3.1): the title query over the ACL Anthology, and the gold-set frame.

  python -m survey.search                 # rerun on the shipped snapshot (17 Nov 2026) -> 457 records
  python -m survey.search --bib FILE      # rerun on a fresh anthology+abstracts.bib.gz download
  python -m survey.search s2 VENUE YEAR   # Semantic Scholar bulk search for the five venues the
                                          # Anthology does not index (no record passed the query)

Writes results/search.json and results/search_hits.csv.
"""
import argparse
import csv
import gzip
import json
import random
import re
import sys
import time
import urllib.parse
import urllib.request

from .common import SEED, data, out, records, write_json

# Query terms. Title query: a form of align/misalign AND a concept term in the title AND an LLM
# mention in the title or abstract. q_title_or_abs applies the same terms to title or abstract.
CONCEPT = r"prefer\w*|value\w*|human\w*|rlhf|rlaif|dpo|reward\w*|constitution\w*|hhh|safe\w*|jailbreak\w*|harm\w*|refus\w*|red-team\w*|toxic\w*|reason\w*|faithful\w*|hallucinat\w*|truthful\w*|honest\w*|calibrat\w*|cultur\w*|norm|norms|normative|fair\w*|bias\w*|pluralis\w*|divers\w*|stakeholder\w*|personaliz\w*|personalis\w*|ethic\w*|benchmark\w*|evaluat\w*|dataset\w*|generaliz\w*"
NARROW = r"prefer\w*|value\w*|rlhf|rlaif|dpo|reward\w*|constitution\w*|hhh|safe\w*|jailbreak\w*|harm\w*|refus\w*|red-team\w*|toxic\w*|reason\w*|faithful\w*|hallucinat\w*|truthful\w*|honest\w*|calibrat\w*|cultur\w*|norm|norms|normative|pluralis\w*|stakeholder\w*|personaliz\w*|personalis\w*|ethic\w*"
BROAD_ONLY = r"human\w*|fair\w*|bias\w*|divers\w*|benchmark\w*|evaluat\w*|dataset\w*|generaliz\w*"
ALIGN = r"\b(mis)?align\w*"
LLM = r"\bllms?\b|large language models?"
VENUES = r"^(acl|emnlp|naacl|tacl|coling|eacl|lrec|aacl|ijcnlp|semeval|wmt|cl|arabicnlp|conll|bionlp|findings-(acl|emnlp|naacl|eacl|aacl|ijcnlp))\b"


def clean(s): return re.sub(r'[{}\\]','',s)
def vol(a):
    ident=a['url'].rstrip('/').split('/')[-1]; return ident, re.sub(r'\.\d+$','',ident)
def eligible(a):
    ident,v=vol(a); vv=v.split('.',1)[1] if '.' in v else v
    if not re.match(VENUES,vv): return False
    if vv.startswith('emnlp-demos'): return True
    if ident.endswith('.0'): return False
    return True
def q_title(a,concept=CONCEPT):
    t=clean(a['title']).lower(); ab=clean(a['abstract']).lower()
    return bool(re.search(ALIGN,t)) and bool(re.search(r'\b('+concept+r')\b',t)) and bool(re.search(LLM,t+' '+ab))
def q_title_or_abs(a):
    t=clean(a['title']).lower(); ab=clean(a['abstract']).lower()
    return bool(re.search(ALIGN,t+' '+ab)) and bool(re.search(r'\b('+CONCEPT+r')\b',t+' '+ab)) and bool(re.search(LLM,t+' '+ab))


# Gold-set frame: eligible papers matching an alignment-topic pattern in title or abstract,
# whether or not they use the word "alignment". 90 are sampled with SEED for the recall check.
TOPIC = (r"rlhf|direct preference optimi[sz]ation|\bdpo\b|preference optimi[sz]ation|reward model|reward hacking|"
         r"jailbreak|red[- ]teaming|sycophan|over-?refusal|refusal|harmless|helpful(ness)? and harmless|"
         r"safety alignment|safety fine-?tun|constitutional|pluralistic|cultural (values|alignment|bias)|"
         r"moral (judg|values|reason)|human values|chain-of-thought faithful|faithfulness of (chain|reason)|"
         r"hallucination mitigation|truthfulness|honesty")


def topic_pool(E):
    txt = lambda a: (clean(a['title']) + ' ' + clean(a['abstract'])).lower()
    return [a for a in E if re.search(TOPIC, txt(a)) and re.search(LLM, txt(a))]


def parse_bib(path):
    """Parse anthology+abstracts.bib.gz into entries from 2025 and 2026."""
    txt = gzip.open(path, 'rt', encoding='utf-8').read()
    field = re.compile(r'^\s*(\w+)\s*=\s*(?:"((?:[^"\\]|\\.)*)"|\{((?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*)\}|(\d+))\s*,?\s*$', re.M | re.S)
    entries = []
    for m in re.finditer(r'@(\w+)\{([^,]+),\n(.*?)\n\}\n', txt, re.S):
        typ, key, body = m.groups()
        f = {}
        for fm in field.finditer(body):
            f[fm.group(1).lower()] = fm.group(2) or fm.group(3) or fm.group(4) or ''
        if f.get('year', '') in ('2025', '2026'):
            entries.append(dict(key=key, type=typ, title=f.get('title', ''), abstract=f.get('abstract', ''),
                                url=f.get('url', ''), booktitle=f.get('booktitle', ''),
                                journal=f.get('journal', ''), year=f.get('year', '')))
    return entries


def snapshot():
    with gzip.open(data('search', 'anthology_2025_2026.json.gz'), 'rt', encoding='utf-8') as f:
        return json.load(f)


def s2_bulk(venue, year, query='alignment | aligning | misalignment | misaligned'):
    """Semantic Scholar bulk search with a venue filter (needs internet)."""
    hits, token = [], None
    while True:
        p = dict(query=query, venue=venue, year=year, fields='title,abstract,venue,year,externalIds')
        if token:
            p['token'] = token
        url = 'https://api.semanticscholar.org/graph/v1/paper/search/bulk?' + urllib.parse.urlencode(p)
        for t in range(40):
            try:
                req = urllib.request.Request(url, headers={'User-Agent': 'academic-survey-script'})
                d = json.load(urllib.request.urlopen(req, timeout=60))
                break
            except Exception:
                time.sleep(min(60, 10 * (t + 1)))
        else:
            raise SystemExit('failed: ' + url)
        hits += d.get('data', [])
        token = d.get('token')
        if not token:
            return hits
        time.sleep(2)


def main(entries):
    E = [a for a in entries if eligible(a)]
    hits = [a for a in E if q_title(a)]
    ids = {vol(a)[0] for a in hits}
    sheet = {r['Identifier'] for r in records()}
    pool = topic_pool(E)
    random.seed(SEED)
    sample = random.sample(pool, 90)
    gold = [x['id'] for x in json.load(open(data('recall', 'gold_set.json')))]
    res = dict(anthology_entries_2025_2026=len(entries), eligible=len(E), title_query_hits=len(hits),
               hits_match_screening_sheet=ids == sheet, only_in_query=sorted(ids - sheet),
               only_in_sheet=sorted(sheet - ids), title_or_abstract_hits=sum(q_title_or_abs(a) for a in E),
               gold_frame=len(pool), gold_sample_matches=[vol(a)[0] for a in sample] == gold)
    with open(out('search_hits.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['identifier', 'title', 'url'])
        for a in hits:
            w.writerow([vol(a)[0], clean(a['title']), a['url']])
    return res


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 's2':
        venue, year = sys.argv[2], sys.argv[3]
        H = s2_bulk(venue, year)
        keep = [h for h in H if q_title(dict(title=h.get('title') or '', abstract=h.get('abstract') or ''))]
        print(f'{venue} {year}: {len(H)} results, {len(keep)} pass the title query')
        for h in keep:
            print('  ', h.get('title'))
        sys.exit()
    ap = argparse.ArgumentParser()
    ap.add_argument('--bib', help='path to anthology+abstracts.bib.gz (default: shipped snapshot)')
    a = ap.parse_args()
    res = main(parse_bib(a.bib) if a.bib else snapshot())
    print('wrote', write_json('search.json', res))
    for k, v in res.items():
        if not isinstance(v, list) or v:
            print(f'  {k}: {v}')
