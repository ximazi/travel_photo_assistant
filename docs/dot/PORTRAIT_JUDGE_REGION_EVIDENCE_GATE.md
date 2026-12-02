# Region evidence gate and next composition diagnostic

Refs #31, #20 and #1. Offline tool only; no runtime wiring or default change.

## Why gate the receipt

The prior typed-cue run returned seven structurally valid responses whose “evidence” was only a copy of the classification code. It also abstained on both distinct known-positive crops. The explicit rule recognized the wide scarecrow but wrongly rejected the narrow crop whose evidence supported only uncertainty. These are different errors: a missing observation, a false negative, and a failure to abstain. See the [matched experiment](PORTRAIT_JUDGE_CANDIDATE_TYPED_CUE.md).

The offline gate `scripts/audit_region_evidence.py` accepts UTF-8 JSON with ordered fields `evidence`, `location`, `cue_type`. A minimal valid example for **testing the gate**, not for showing to the model:

```json
{"evidence":"A bundle of twigs extends from the tied sleeve.","location":"top_right","cue_type":"fabricated_material_or_support"}
```

Supported locations are a 3×3 grid or `whole_crop`; a decisive person/material cue needs a region. Blank and enum-only evidence, known placeholders, wrong shapes/order, and obvious incomplete English evidence are refused. In particular, ceiling-length text is refused even if it ends with a period. The English 5–20-word envelope is diagnostic, not a generic multilingual policy. A valid record returns **needs_visual_review**, never verified evidence; its proposed decision is mechanically derived from its cue, not from the pixels. Never forward the proposal as a fact or deduce coverage from a list of passing regions.

From a repository checkout:

```
python scripts/audit_region_evidence.py receipt.json
python -m unittest discover -s tests -p test_audit_region_evidence.py -v
```

10 offline tests passed, including enum copies (case/punctuation variants), truncation, invalid location, duplicate JSON, and abstention distinct from absence. This did not run new image inference or validate an aesthetic score.

## Pre-registered next local probe

1. Compare the already tested explicit rule with **observe then classify in separate calls**. Observation sees only the unchanged crop, and asks for one localized concrete visual cue or what is missing; do not include cue names or labels in that call. The second step takes the fixed observation with the same crop, emits a cue type, and must not silently replace the recorded observation. Do not provide operator labels, examples, previous answers or scores to either arm. Log crop and request hashes, response order/stop reasons, model questions, and parse outcomes. Start with the known Madrid, statue, visitor and coast controls. Report per unique origin as well as per crop; repeated coast controls and wide/tight pairs are not independent photos.
2. Separate four results: invalid evidence, unsupported/incorrect evidence on inspection, decision error conditional on grounded evidence, and coverage among known positives and truly ambiguous views. Treat a miss and abstention differently. Proceed to composition only after the observation route supplies verifiable cues **and** retains the known positives; otherwise keep it off and record the failure. A clean pass on these cases authorizes only development testing.
3. On development photos only, freeze a reference for each candidate as **overlap**, **visual competition**, **no material interference**, or **not assessable** before any scoring. If interference is intended (a scene about a crowd, for example), assess fit to the photo brief separately. For each photo compare the same whole frame, same user brief and four-axis rubric under direct scoring vs scoring informed by verified observations. Keep unknowns unknown, reverse arm order across photos, and make each reported impact point to the affected subject or scene anchor and the visible mechanism. No automatic penalty for background people; do not treat an invented absence as evidence.
4. Report observation recovery, unsupported penalties, handling of harmless people and of no-call cases, and four-axis score changes as separate quantities. Independent reviewers must label before looking at model results, and only ratings on independent paired photos can test aesthetic ranking. Different crops of a single original do not establish retake quality. Retakes remain subject to the [separate same-scene field protocol](../EMPTY_SCENE_FIELD_RETAKE.md). No held-out receipt without eligible independent human ratings, no external model or paid quota in this run.
