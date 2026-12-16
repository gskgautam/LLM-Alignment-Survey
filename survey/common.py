"""Paths, lens names, file readers and the statistics used throughout (standard library only)."""
import collections
import csv
import json
import math
import os
import random

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data')
RESULTS = os.path.join(os.environ.get('SURVEY_ROOT', ROOT), 'results')  # SURVEY_ROOT moves outputs only

LENSES = ['Preferences', 'Values', 'HHH', 'Safety', 'Culture', 'Pluralism']
DROPPED = {'Factuality'}  # recorded as "Reasoning" during screening, later removed from scope
SEED = 20261215


def data(*p):
    return os.path.join(DATA, *p)


def out(*p):
    os.makedirs(RESULTS, exist_ok=True)
    return os.path.join(RESULTS, *p)


def read_pipe(path):
    """Read a '|'-separated file with a header row into {first column: row dict}."""
    lines = [l.rstrip('\n') for l in open(path, encoding='utf-8') if l.strip()]
    head = lines[0].split('|')
    rows = [dict(zip(head, l.split('|'))) for l in lines[1:]]
    return {r[head[0]]: r for r in rows}


def read_csv(path):
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.reader(f))


def records():
    """Screening sheet: one dict per identified record (457)."""
    rows = read_csv(data('screening', 'records.csv'))
    head = rows[0]
    return [dict(zip(head, r)) for r in rows[1:]]


def write_json(name, obj):
    path = out(name)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(obj, f, indent=1, ensure_ascii=False)
    return os.path.relpath(path, ROOT)


# ---------------------------------------------------------------- statistics

def wilson(k, n, z=1.959964):
    """Wilson score interval for k successes in n trials."""
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def pct(k, n):
    lo, hi = wilson(k, n)
    return dict(k=k, n=n, p=round(100 * k / n, 1) if n else 0, lo=round(100 * lo, 1), hi=round(100 * hi, 1))


def _lchoose(n, k):
    return math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)


def fisher(a, b, c, d):
    """Two-sided Fisher exact p for the table [[a, b], [c, d]]."""
    r1, r2, c1 = a + b, c + d, a + c
    n = r1 + r2
    lo, hi = max(0, c1 - r2), min(c1, r1)

    def lp(x):
        return _lchoose(r1, x) + _lchoose(r2, c1 - x) - _lchoose(n, c1)
    p0 = lp(a)
    return min(1.0, sum(math.exp(lp(x)) for x in range(lo, hi + 1) if lp(x) <= p0 + 1e-9))


def cramers_v(pairs):
    rows = sorted({p[0] for p in pairs})
    cols = sorted({p[1] for p in pairs})
    n = len(pairs)
    cnt = collections.Counter(pairs)
    rs = collections.Counter(p[0] for p in pairs)
    cs = collections.Counter(p[1] for p in pairs)
    chi = sum((cnt[(r, c)] - rs[r] * cs[c] / n) ** 2 / (rs[r] * cs[c] / n) for r in rows for c in cols)
    return math.sqrt(chi / (n * (min(len(rows), len(cols)) - 1)))


def perm_p(pairs, iters=5000, seed=SEED):
    """Cramer's V and its permutation p-value."""
    v0 = cramers_v(pairs)
    rnd = random.Random(seed)
    a = [p[0] for p in pairs]
    b = [p[1] for p in pairs]
    hit = 0
    for _ in range(iters):
        rnd.shuffle(b)
        hit += cramers_v(list(zip(a, b))) >= v0 - 1e-12
    return v0, (hit + 1) / (iters + 1)


def kappa(pairs):
    """Observed agreement and Cohen's kappa for a list of (coder 1, coder 2) labels."""
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    ca = collections.Counter(a for a, _ in pairs)
    cb = collections.Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / n / n
    return po, ((po - pe) / (1 - pe) if pe < 1 else float('nan'))


def kappa_ci(pairs, rnd, reps=2000):
    """Percentile bootstrap interval for Cohen's kappa (rnd: a shared random.Random)."""
    ks = []
    for _ in range(reps):
        s = [pairs[rnd.randrange(len(pairs))] for _ in pairs]
        k = kappa(s)[1]
        if k == k:
            ks.append(k)
    ks.sort()
    return ks[int(.025 * len(ks))], ks[int(.975 * len(ks))]
