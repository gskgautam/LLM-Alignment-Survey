# What Does It Mean for a Large Language Model to Be Aligned? A Systematic Review of 2025–2026 Research

Data and code for the systematic review. Every count, rate, test and table in the paper is rebuilt from the files in `data/` by the scripts in `survey/`, and the tests check the results against the numbers printed in the paper.

## Repository Map

```
survey/                    # All code (run as `python -m survey.<module>`), standard library only
├── common.py              # Paths, lens names, readers, statistics (Wilson, Fisher, Cramér's V, Cohen's kappa)
├── corpus.py              # Loads the 261 coded papers; "other half", Claim Card items, quality items Q1–Q7
├── search.py              # Title query over the ACL Anthology (457 records) and the 1,692-paper gold-set frame
├── screening.py           # PRISMA flow and Stage 3 screener agreement
├── analysis.py            # Findings of Sections 4 and 6 (RQ1, RQ3)
├── quality.py             # Quality assessment and selection of the 43 reviewed papers
├── numbers.py             # The paper's count macros (numbers.tex)
├── agreement.py           # Blind second coding pass: kappa per variable, per quality item, selection decision
├── recall.py              # Gold-set recall, missed papers, ICLR sample, recall-weighted rates
├── datasets.py            # Most used datasets and dataset-name reuse
├── sensitivity.py         # Finding 3 sensitivity, author-overlap test, selection by form and lens
├── human_check.py         # Agreement of a human coder with the shipped codes (templates in data/human_check/)
└── reproduce.py           # Runs every step above in order
tests/                     # Statistics helpers and every number quoted in the paper
data/
├── search/                # ACL Anthology 2025–2026 snapshot (17 Nov 2026), title, abstract and URL
├── screening/             # Search log, venues, all 457 records with Stage 1–3 decisions and reasons
├── coding/                # Codebooks, abstract codes, full-text codes, second-pass codes, paper keys
├── recall/                # Gold set (90 papers), codes of the missed relevant papers and of the ICLR sample
├── human_check/           # Blank workbooks for the human re-scoring
└── prisma_2020_checklist.csv
results/                   # Written by the scripts (git-ignored)
requirements.txt
README.md
```

All outputs are written to `results/` under the repository root. Set `SURVEY_ROOT` to use another directory.

## 1. Prepare the Environment

Python 3.9 or newer. Nothing else is needed: the code uses the standard library only, no GPU and no internet.

```bash
cd <repository>
python3 -m venv env && source env/bin/activate   # optional
pip install -r requirements.txt                   # installs nothing; kept for convention
```

## 2. Run the Tests

```bash
for t in tests/test_*.py; do python "$t" || break; done
```

`tests/test_paper_numbers.py` recomputes the search, the screening flow, the selection, the findings, the agreement, the recall analysis and the dataset counts, and asserts the values printed in the paper. `pytest tests/` works too.

## 3. Reproduce Everything

```bash
python -m survey.reproduce
```

This takes a few seconds and writes every file listed below to `results/`.

## 4. Reproduce Each Part of the Paper

| Paper | Command | Output |
|---|---|---|
| Search: 24,468 eligible Anthology papers, 457 title-query hits (§3.1) | `python -m survey.search` | `search.json`, `search_hits.csv` |
| Screening flow 457 → 401 → 272 → 261, Stage 3 κ = 0.78 (Fig. flow) | `python -m survey.screening` | `prisma_flow.json` |
| Findings 1–5, lens tables, evaluator and setting rates (§4, §6) | `python -m survey.analysis` | `ft_results.json` |
| Quality items Q1–Q7, 43 selected papers (§3.2) | `python -m survey.quality` | `qa_scores.csv` |
| Count macros used in the text | `python -m survey.numbers` | `numbers.tex` |
| Coding agreement (Table kappa), selection κ = 0.59 (§3.3, §8) | `python -m survey.agreement` | `agreement.json` |
| Recall 9 of 48 (19%), missed and ICLR comparison, recall-weighted rates (§3.4, §8) | `python -m survey.recall` | `recall.json` |
| Most used datasets, 929 distinct names (Table datasets, §6.4) | `python -m survey.datasets` | `datasets.csv`, `datasets.json` |
| Finding 3 sensitivity, author overlap, selection by lens (§3.2, §4.4) | `python -m survey.sensitivity` | `sensitivity.json` |

## 5. Search

The title query requires a form of *align* or *misalign* and a concept term in the title, and a mention of LLMs in the title or abstract (terms in `survey/search.py`). It is applied to every 2025–2026 paper of the 15 venues the ACL Anthology indexes. `data/search/` holds the snapshot of the Anthology bibliography used in the paper (downloaded 17 November 2026), so the 457 records are reproduced exactly. To rerun on the current Anthology, which grows over time:

```bash
curl -LO https://aclanthology.org/anthology+abstracts.bib.gz
python -m survey.search --bib anthology+abstracts.bib.gz
```

The five top-20 venues that the Anthology does not index were searched through the Semantic Scholar bulk API. No record passed the query. To repeat it (needs internet):

```bash
python -m survey.search s2 "Computer Speech & Language" 2025-2026
```

## 6. Data

| File | Content |
|---|---|
| `screening/records.csv` | All 457 identified records: bibliographic data, abstract, Stage 1–3 decisions and reasons, lenses, who verified each decision |
| `screening/stage3_fulltext_checks.csv` | The 27 uncertain records with both screeners' full-text decisions |
| `screening/search_log.csv`, `screening/venues.csv` | Search date, sources, query, stage rules, the 20 venues |
| `coding/abstract_codebook.txt`, `coding/fulltext_codebook.txt` | Definitions of every coded variable |
| `coding/abstract_codes.csv` | Definition, form, source of the standard, failure type, coded from the abstract (`\|`-separated) |
| `coding/fulltext_codes.csv` | Evidence variables coded from the full text, with models, judges and datasets |
| `coding/second_pass/` | Blind second coding pass of a random sample (48 papers in scope) |
| `coding/papers.csv` | Paper id, BibTeX key, short name and key idea |
| `coding/author_overlap_ids.txt` | Papers co-authored by authors of the review (flagged with † in the paper) |
| `recall/gold_set.json` | 90 papers sampled with seed 20261215 from the 1,692-paper frame, with relevance and query outcome |
| `recall/missed_codes.csv`, `recall/iclr_codes.csv` | Codes of the missed relevant papers and of the ICLR 2025–2026 sample |
| `human_check/` | Blank workbooks for the human re-scoring (Section 3.3) |

Lens `Reasoning` in the screening sheet was renamed Factuality and later removed from scope; its primary papers leave every analysis (272 eligible → 261 analysed).

Screening and coding were drafted with LLM assistance and verified by human screeners, as described in Section 3. The human re-scoring of the quality items is pending. When the workbooks in `data/human_check/` are filled, run:

```bash
python -m survey.human_check fulltext data/human_check/fulltext_rescoring_template.csv
python -m survey.human_check abstract data/human_check/abstract_check_template.csv
```

## 7. Licence of the Data

Titles and abstracts come from the ACL Anthology, whose metadata and papers are released under CC BY 4.0. ICLR entries list only titles and OpenReview or arXiv identifiers. No full texts are redistributed.
