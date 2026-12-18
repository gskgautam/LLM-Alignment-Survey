# LLM Alignment in 2025-2026: A Systematic Survey of Preferences, Values, Safety, Culture, Pluralism and Helpful, Harmless and Honest Behavior

Data and code for the systematic survey. The coded counts, rates, tests and tables in the paper are rebuilt from the files in `data/` by the scripts in `survey/`, and the tests check them against the numbers printed in the paper. A few descriptive counts are read directly from the released tables (see Section 6).

## Repository Map

```
survey/                    # All Code (Run as `python -m survey.<module>`), Standard Library Only
├── common.py              # Paths, Lens Names, Readers, Statistics (Wilson, Fisher, Cramér's V, Cohen's Kappa)
├── corpus.py              # Loads the 261 Coded Papers; "Other Half", Claim Checklist Items, Quality Items Q1–Q7
├── search.py              # Title Query Over the ACL Anthology (457 Records) and the 1,692-Paper Gold-Set Frame
├── screening.py           # PRISMA Flow and Stage 3 Screener Agreement
├── analysis.py            # Findings of Sections 4 and 6 (RQ1, RQ3)
├── quality.py             # Quality Assessment and Selection of the 43 Reviewed Papers
├── numbers.py             # The Paper's Count Macros (`numbers.tex`)
├── agreement.py           # Blind Second Coding Pass: Kappa per Variable, per Quality Item, Selection Decision
├── recall.py              # Gold-Set Recall, Missed Papers, ICLR Sample, Recall-Weighted Rates
├── datasets.py            # Most Used Datasets and Dataset-Name Reuse
├── sensitivity.py         # Finding 3 Sensitivity, Author Overlap, Findings Without Own Papers, Selection
├── supplement.py          # All 261 Screened Papers by Lens and Technique Group, Tolerance, Mechanistic Evidence
├── human_check.py         # Agreement of a Human With the Shipped Codes (Templates in `data/human_check/`)
└── reproduce.py           # Runs Every Step Above in Order
checklist/                 # Fillable Alignment Claim Checklist and the Worked COMPASS Example
tests/                     # Statistics Helpers and the Coded Numbers Quoted in the Paper
data/
├── search/                # ACL Anthology 2025–2026 Snapshot (17 Nov 2026), Title, Abstract and URL
├── screening/             # Search Log, Venues, All 457 Records With Stage 1–3 Decisions and Reasons
├── coding/                # Codebooks, Abstract Codes, Full-Text Codes, Second-Pass Codes, Paper Keys
├── recall/                # Gold Set (90 Papers), Codes of the Missed Relevant Papers and of the ICLR Sample
├── human_check/           # Blank Templates for an Independent Human Re-Check
├── screened_papers.csv    # All 261 Screened Papers: Title, Venue, Lens, Technique Group, Quality Score, Selected, URL
└── prisma_2020_checklist.csv
results/                   # Written by the Scripts (Git-Ignored)
requirements.txt
README.md
```

All outputs are written to `results/` under the repository root. Set `SURVEY_ROOT` to write the outputs to another directory (the data are always read from the repository).

## 1. Prepare the Environment

Python 3.9 or newer. Nothing else is needed: the code uses the standard library only, no GPU and no internet.

```bash
cd <repository>
python3 -m venv env && source env/bin/activate   # optional
pip install -r requirements.txt                   # installs nothing; kept for convention
```

## 2. Run the Tests

```bash
for t in tests/test_*.py; do python3 "$t" || break; done
```

`tests/test_paper_numbers.py` recomputes the search, the screening flow, the selection, the findings, the agreement, the recall analysis and the dataset counts, and asserts the values printed in the paper. `pytest tests/` works too if pytest is installed.

## 3. Reproduce Everything

```bash
python -m survey.reproduce
```

This takes a few seconds and writes every file listed below to `results/`.

## 4. Reproduce Each Part of the Paper

| Paper | Command | Output |
|---|---|---|
| Search: 24,466 Eligible Anthology Papers, 457 Title-Query Hits (§3.1) | `python -m survey.search` | `search.json`, `search_hits.csv` |
| Screening Flow 457 → 401 → 272 → 261, Stage 3 κ = 0.78 (Figure 3, §3.1) | `python -m survey.screening` | `prisma_flow.json` |
| Lens Axes (Table 1), RQ1 Profile (Table 8), Findings 1–5, Lens Tables 9–14, Evaluator and Setting Rates (§4, §6), Rates Behind the Challenges (Table 17) | `python -m survey.analysis` | `ft_results.json` |
| Quality Items Q1–Q7, 43 Selected Papers (§3.2) | `python -m survey.quality` | `qa_scores.csv` |
| Count Macros Used in the Text | `python -m survey.numbers` | `numbers.tex` |
| Coding Agreement (Table 6), Selection κ = 0.59 (§3.2, §8) | `python -m survey.agreement` | `agreement.json` |
| Recall 7 of 46 (15%), Missed and ICLR Comparison (Table 7), Recall-Weighted Rates (§3.4, §8) | `python -m survey.recall` | `recall.json` |
| Most Used Datasets (Table 16), 862 Distinct Names, 715 After Merging Variants (§6.4) | `python -m survey.datasets` | `datasets.csv`, `datasets.json` |
| Supplementary Table of All 261 Screened Papers, Technique-Group Landscape (§5), Tolerance (§4.2), Mechanistic Evidence (Table 18), Lessons at Threshold 5 (§3.2) | `python -m survey.supplement` | `screened_papers.csv`, `landscape.json` |
| Finding 3 Sensitivity (§4.4), Plus Author Overlap and Findings 1–5 Without the Authors' Own Papers (Not Reported in the Paper) | `python -m survey.sensitivity` | `sensitivity.json` |

Figures 1, 2 and 5 are conceptual and need no data. Figure 4 (panel a) and Figure 6 count the `year`, `lens`, `technique_group` and `selected` columns of `data/screened_papers.csv`, and Figure 4 (panel b) also uses the `Lens(es)` column of `data/screening/records.csv`, which lists the primary lens first.

## 5. Search

The title query requires a form of *align* or *misalign* and a concept term in the title, and a mention of LLMs in the title or abstract (terms in `survey/search.py`). It is applied to every 2025–2026 paper of the 15 venues the ACL Anthology indexes. `data/search/` holds the snapshot of the Anthology bibliography used in the paper (downloaded 17 November 2026), so the 457 records are reproduced exactly. To rerun on the current Anthology, which grows over time:

```bash
curl -LO https://aclanthology.org/anthology+abstracts.bib.gz
python -m survey.search --bib anthology+abstracts.bib.gz
```

The five top-20 venues that the Anthology does not index were checked through OpenAlex, which lists every paper they published in the window (680 papers). None passes the title query, and the 12 titles containing a form of *align* concern sentence, entity or cross-modal alignment. To repeat it (needs internet):

```bash
python -m survey.search openalex
```

## 6. Data

| File | Content |
|---|---|
| `screened_papers.csv` | All 261 Screened Papers: ID, BibTeX Key, Title, Venue, Year, Lens, Technique Group, Quality Score (Q1–Q7), Selected, States a Tolerance, Anthology ID and URL. Rebuilt by `python -m survey.supplement`, and the tests check it matches |
| `screening/records.csv` | All 457 Identified Records: Bibliographic Data, Abstract, Stage 1–3 Decisions and Reasons, Lenses, Verifier of Each Decision |
| `screening/stage3_fulltext_checks.csv` | The 27 Uncertain Records With Both Screeners' Full-Text Decisions |
| `screening/search_log.csv`, `screening/venues.csv` | Search Date, Sources, Query, Stage Rules, the 20 Venues |
| `coding/abstract_codebook.txt`, `coding/fulltext_codebook.txt` | Definitions of Every Coded Variable |
| `coding/abstract_codes.csv` | Definition, Form, Source of the Standard and Failure Type, Coded From the Abstract (`\|`-Separated) |
| `coding/fulltext_codes.csv` | Evidence Variables Coded From the Full Text, With Models, Judges and Datasets |
| `coding/second_pass/` | Blind Second Coding Pass of a Stratified Sample, 8 Papers per Lens (48 in Scope) |
| `coding/papers.csv` | Paper ID, BibTeX Key, Short Name and Key Idea |
| `coding/technique_groups.csv` | Technique Group of Every Screened Paper and Whether It States a Numeric Tolerance (TOL) |
| `coding/mechanistic_codes.csv` | Method, Use and Location of the 62 Papers With Mechanistic Evidence |
| `coding/lessons_threshold5.csv` | Whether Each of the 84 Papers Scoring 5 Supports (S), Contradicts (C) or Does Not Address (N) Each of the Four Cross-Lens Lessons of Section 5 (Compression, Scale, Surface Form, Evaluator, Where the Paper Calls Surface Form Wording), With the Evidence for Each Code |
| `coding/number_check.csv` | Independent Check of the 278 Numbers and Facts Section 5 Attributes to 54 Papers, Against Their Anthology PDFs, With the Correction Made for Each (Section 3.3) |
| `coding/author_overlap_ids.txt` | Papers Co-Authored by Authors of the Survey (Not Flagged in the Paper) |
| `recall/gold_set.json` | 90 Papers Sampled With Seed 20261215 From the 1,692-Paper Frame, With Relevance and Query Outcome |
| `recall/missed_codes.csv`, `recall/iclr_codes.csv` | Codes of the Missed Relevant Papers and of the ICLR 2025–2026 Sample |
| `human_check/` | Blank Templates for an Independent Human Re-Check (Section 3.3) |

Lens `Reasoning` in the screening sheet was renamed Factuality and later removed from scope; its primary papers leave every analysis (272 eligible → 261 analysed).

### What Is and Is Not Released

Everything used to compute the paper's numbers is released: the search snapshot, every screening decision and reason, every abstract and full-text code, the second LLM coding pass, the quality scores, the recall gold set and the scripts. The tests check the coded statistics quoted in the paper against them. A few descriptive counts (for example venue and model-family counts) are read directly from the released tables.

The only exception is the human checking records. Screening and coding were drafted with LLM assistance and verified by human screeners, as described in Section 3. Every LLM step (screening, abstract and full-text coding, the second coding pass, the recall relevance labels and the number check) used Claude Opus 5.5 in November 2026. The human screener overrode 3 of the 428 LLM-drafted screening decisions, and the released screening sheet holds the final, verified decision for every paper. Two humans independently re-scored Q1–Q7 for the 43 selected papers and 30 random papers scoring 5 (κ = 0.71) and resolved disagreements by discussion. We report these results in the paper but do not release the individual screener and coder records, because they are personal judgments made by named volunteers from the authors' lab, none of whom is an author of the survey, kept as working notes rather than as a curated dataset. They are available from the authors on request. The paper reports only summary figures from them: the override count of 3, the re-scoring κ of 0.71, 3 of 90 disagreements on the recall gold set, 57 of 60 matching blind re-screens, the human form and failure-type κ of 0.84 and 0.79, and over-refusal found in 9 of 48 papers.

The workbooks in `data/human_check/` are blank templates. Anyone can use them to re-score the papers independently and measure their own agreement with the released codes:

```bash
python -m survey.human_check fulltext data/human_check/fulltext_rescoring_template.csv
python -m survey.human_check abstract data/human_check/abstract_check_template.csv
```

## 7. The Alignment Claim Checklist

`checklist/alignment_claim_checklist.csv` is a fillable version of the Checklist (Table 19). Fill one row per item and say where in your paper the answer is. `checklist/example_compass.csv` fills it for COMPASS, one of the 5 screened papers that meet all seven items.

## 8. Licence of the Data

Titles and abstracts come from the ACL Anthology, whose metadata and papers are released under CC BY 4.0. ICLR entries list only titles and OpenReview or arXiv identifiers. No full texts are redistributed.
