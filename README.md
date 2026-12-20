# RankLab: Search Ranking Model

RankLab compares keyword search with a feature-based learned ranker in a small product catalogue. The app runs locally and requires no model downloads, secrets, or cloud services.

## Run it

Extract the ZIP and run this in its folder (Python 3.10+):

```powershell
py run.py
```

It opens http://127.0.0.1:8077. On macOS or Linux, use `python3 run.py`. Try **budget desk** to see a labeled comparison or try your own query.

## Reproduce

- `py run.py --evaluate`: retrain and print metrics, settings, feature weights, and results per query as JSON.
- `py -m unittest -v`: check split hygiene, metric math, reproducibility, candidate identity and the real HTTP entry point.
- `py run.py --port 8090`: use a different port if 8077 is busy.

## How it works

```text
Query → BM25 over catalogue → Top 16 nonzero candidates
                             ├── BM25 order → Top 10
                             └── 9 query/item features → learned score → Top 10
```

BM25 uses Unicode-independent ASCII tokenization on the English demo catalogue. The scorer combines normalized BM25, title and feature coverage, phrase match, family match, and shopping/guide/accessory/budget signals. For each training query, form pairs where one candidate has a higher relevance grade than the other. Learn a shared linear weight vector using pairwise logistic loss, L2 regularization, and a fixed seed. Select the L2 value on validation NDCG@10. Use BM25 then item ID for deterministic tie-breaking. Each result exposes the score contributions. The API is read-only: `/api/search?q=budget+desk` and `/api/evaluation`.

## Data and evaluation

The catalogue and relevance judgments are original **synthetic fixtures**, not clicks, purchases, or production labels. The index has 224 items across 32 families. Query families are split before training: 20 train families (100 queries), 5 validation (25), 7 test (49). The held-out set has 35 controlled query variants and 14 additional free-form queries (including typos and paraphrases). Training produces 1,995 ordered pairs. The catalogue itself is shared because it represents the fixed store inventory; held-out **labels and query families** are not used for fitting or validation.

| Held-out metric | BM25 | BM25 + reranker |
|---|---:|---:|
| NDCG@10 | 0.7314 | 0.9036 |
| MRR@10 | 0.6520 | 0.8861 |
| Recall@10 | 0.9694 | 0.9694 |

NDCG discounts a lower rank and rewards higher grades; MRR uses the first result with positive grade; recall is the fraction of all positively graded items retrieved in ten results. All are macro-averaged over queries. Grade 3 is the best fit; 0 is not relevant. Recall did not improve on this fixture. A reranker cannot rescue a document absent from its candidate set.

For **budget desk**, the ranker puts Classic Desk (grade 3) first instead of Desk Cable Tray (grade 0). It still misses some intent: **cardholder for contactless card protection** puts the relevant RFID wallet second instead of first. These numbers describe this controlled benchmark, not performance on a real retailer. Signals partly encode the dataset’s search intent patterns. Next, test annotated real queries, measure candidate recall separately, and compare typo-tolerant or dense retrieval before scaling.

**Stack:** Python standard library, BM25, pairwise learning-to-rank, HTML/CSS/JavaScript. Local Python service; not a static Vercel page.
