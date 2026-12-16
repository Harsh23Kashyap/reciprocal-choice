# Reciprocal Choice

[Open the review desk](https://harsh23kashyap.github.io/reciprocal-choice/)

Can two ways of reading a causal question help decide which answers need review? This study combines forward domain-PMI and reversed causal scoring from **Surface Form Competition: Why the Highest Probability Answer Isn’t Always Right**, by Ari Holtzman, Peter West, Vered Shwartz, Yejin Choi and Luke Zettlemoyer ([EMNLP 2021 paper](https://aclanthology.org/2021.emnlp-main.564/)). The extension is a fixed-budget review ranking, compared with ordinary single-view margins while keeping the answer predictor identical.

At the registered 50% coverage on 500 held-out COPA questions, the reciprocal queue accepted **192/250 correct**, compared with **186/250** for the forward-margin queue. The difference is **+2.4 percentage points**, with a 95% question-bootstrap interval of **−2.0 to +8.4 points**. The interval includes zero. The reciprocal queue still accepted 58 wrong answers; agreement is not a correctness certificate.

The interface lets you inspect saved scores in either direction, switch between five scoring functions, compare all four review rankings over ten workloads, load original question text from a pinned source with a checksum, and save or export a review. Nothing runs a language model in the browser. Notes stay in the local browser unless you export them.

## Actual work

The full 14-page paper, including both appendices, all three figures and seven tables, was read. Relevant released code was inspected at `peterwestuw/surface-form-competition@ffc22c6352f41ae1519c370564c9f4cb993fed75`. Other dataset loaders were not fully read or reproduced.

A prospectively frozen run (`64865ce`, private execution history) scored all 500 development and 500 held-out test questions with the cached GPT-2-small checkpoint `607a30d783dfa663caf39e06633721c8d4cfcd7e`. It made 9,984 unique teacher-forced scoring calls. Development accuracies for LM, length-normalized scoring and domain-PMI were 305, 316 and 314 correct out of 500, matching the paper’s GPT-2-small counts. Reversed LM also matched its reported 316/500. This is one model and one dataset, not the paper’s full benchmark.

Development scores, without labels, determine two margin scales. The reciprocal queue ranks agreement first, then the smaller scaled margin. The primary comparison was fixed at 50% held-out coverage before scoring. Three ordinary margin controls remain visible. All primary queue comparisons retain the same forward domain-PMI predictions; they change which questions are accepted.

A separate checker validated all 9,984 saved token sums, all 1,000 derived prediction rows and 80 review-curve points. A fresh aggregation, including the 5,000 bootstrap samples, matched the first analysis. These are arithmetic and aggregation checks, not independently repeated model inference. The frozen analyzer omitted the registered separate reverse-predicting queue and relation-specific descriptive counts. Those endpoints were completed after the primary result was known in `complete_registered_metrics.py`, with their provenance recorded; the first analysis was not rewritten.

## Evidence and limits

- `PROTOCOL.md` and `FREEZE.json`: prospective definitions and original code/input hashes.
- `results/first-scores.json`: numeric saved scores and query identifiers, without full source text or token-identifying logs.
- `results/first-analysis.json`: original predictions, primary result and all four review curves.
- `results/registered-descriptive-completion.json`: separately completed registered descriptive endpoints.
- `results/independent-validation.json` and `results/fresh-aggregation.json`: original local validation receipts, with their scope stated.
- `SCIENCE_SEAL.json`: 19 original public scientific/evidence files, protected independently of presentation edits.

The original USC download failed certificate verification; it was not bypassed. Data came from a secure pinned [COPA mirror](https://github.com/drwiner/COPA/tree/0d59e0efc834004be53ba7569a7793ea8fb13741), whose bytes could not be compared against the unavailable original archive. The mirror has no explicit license grant. Full XML, prepared text, per-token logs, downloaded paper, source clones and execution environment remain outside this repository. Four hash-selected illustrative questions (82 words total), attributed to Roemmele, Bejan and Gordon’s COPA benchmark, are bundled for explanation. Other question text loads on demand from the pinned source and is checked against its recorded hash. This repository does not grant a new license to that benchmark.

The original scoring implementation has no license file in the pinned tree and is not redistributed here. This repository contains an independently written scorer following the documented equations and transformations. Full inference reproduction requires acquiring the pinned model and COPA inputs yourself; model and dataset terms remain separate. `validate.py` is the private-input checker’s source and needs those additional inputs. The public release checker below intentionally works only with the released numeric evidence.

The model uses CPU float32 logits, with float64 log-sum-exp and accumulation, unlike the original GPU float32 cross-entropy. Pretraining overlap with COPA is unknown. A question-bootstrap interval does not capture model-initialization variation, data-mirror uncertainty or deployment safety. Forward/reverse agreement does not mean independent evidence: both views use the same model.

## Check and serve this release

The static release checks need Python 3.12 and Node; no model weights or ML packages are needed:

```sh
python validate_release.py
node --check site/app.js
node --check site/presentation.js
python scripts/build_site.py
python -m http.server 8000 --directory _site
```

Open `http://localhost:8000/`. The runtime is an explicit 11-file allowlist. The Pages workflow checks saved evidence, rebuilds the runtime and refuses tracked output drift. Publication verification separately compares the actual Pages artifact with committed, local and hosted bytes.

Browser QA covers the review selectors, scoring directions/methods, source loading, note persistence, real exports, keyboard skip/focus and responsive layouts. Manual spoken-reader, OS reduced-motion, full SVG contrast, print, toolbar dragging and cross-browser checks are not claimed complete. PageSpeed responses are retained as returned; rate limits do not imply a score.

Independent work by Harsh Kashyap. No affiliation or endorsement is implied.
