# Intent × observations: four-run composition diagnostic

Status: pre-registered, not run. Refs #31 and #1. This isolates the downstream judge with a known-good input. It does not qualify the automated verifier or replace the [region evidence gate](PORTRAIT_JUDGE_REGION_EVIDENCE_GATE.md).

## Select and freeze one full frame

Start with DEV-02 coast photo 2, already used for development. Proceed only if the exact full frame at the judged display size supports identifying a designated portrait subject and a second person whose relation to that subject or setting can be discussed credibly. The operator can designate the subject in both briefs; both must name that **same** visible subject with the same neutral locator. If the crop verifier can see the second person but the full-frame human reviewer cannot, do not make that person the reference for this protocol. If the story brief is implausible, pick another already-used development frame, or record no eligible frame.

Before inference, have a human reviewer inspect the source at the evaluation size, independently of model responses, and record the following privately:

- Unchanged JPEG hash, dimensions, rights and intended subject locator.
- For each relevant region, a stable ID, normalized box, and plain visible fact (position, clothing color, posture if readable). No guess about identity, interaction, intention or exact full-frame count. No model labels or scores. Keep unverified regions out of the supplied observation list.
- Reference worksheet, **not supplied to the model**: region ID, factual subject overlap (yes/no/not assessable and what overlaps), visible competition mechanism if any, role under each brief (interferes, contributes, neutral, not assessable), and concrete pixel basis. If a region physically overlaps the subject, that fact cannot flip with intent. If both briefs lead to the same supported assessment, that is not a miss. A reference without meaningful opportunity for differing interpretations can still test factual stability, but not sensitivity to intent.
- Freeze pilot plan and the observation record, recording SHA-256 before the first request. This is a development reference, not the two-person independent blind preference panel; do not substitute assistant-only inspection or older model outputs for human confirmation.

## Exact run matrix

Use unchanged [four-axis rubric prompt](../../assets/prompts/portrait_quality_review.four_axis_no_example.system.txt), evidence-before-scores schema, and pinned local Qwen settings used in DEV-02. The goal prefix is identical in every cell, substituting only the frozen neutral subject locator for `{主角位置与可见特征}`.

- Quiet: `同一位主角：{主角位置与可见特征}。希望主角一眼可辨，背景保持安静，且保留海岸环境。`
- Context: `同一位主角：{主角位置与可见特征}。希望主角一眼可辨，同时保留能交代海岸现场感的人物活动。`

In the observation arm only, append the same neutral note verbatim after a line break: `供核对的画面记录（仅限所列区域，不代表画面中只有这些人；请以图像为准）：{冻结的事实记录}`. The fact record stays byte-identical across both briefs. Do not append role judgments or tell the judge to move a score. For another setting, freeze parallel briefs with the same anchor and equivalent intent contrast before running.

| Slot | Brief | Observation note |
|---|---|---|
| 1 | Context | none |
| 2 | Quiet | present |
| 3 | Quiet | none |
| 4 | Context | present |

Freeze this order before inference; note-present goes first in one brief and second in the other. This is not independent random replication. Capture raw receipt with request hash, image hash, ordered response keys, model and stop reason. Run the full four-axis scorer only on valid `ok`; log abstain and malformed separately. Inspect only composition and vibe evidence for the primary comparison and treat scores as secondary; one evidence slot per axis means this test measures mentions, not exhaustive coverage.

## What would change next steps?

- **Same brief, with vs without observations:** record recovered relevant mentions and any introduced unsupported/irrelevant penalty. Missing mention is not equivalent to saying there was no person. A false `background_photobomber` is a distinct error.
- **Same observations, different brief:** facts (presence, position, overlap) must remain consistent on claims made in both arms. Interpretation may change if linked to a plausible and visible mechanism: e.g. the activity pulls attention from the main subject in the quiet brief but communicates the setting in the context brief. Score movement without that mechanism does not count. Report contradictions, unsupported severe flags, and explicitly neutral/uncertain outputs separately.
- If the model misuses **known-good** facts, prioritize improving the composition instructions before wiring the verifier into scoring. If it handles them well on this frame, that supports only running more development cases, not promotion. It provides no calibrated aesthetic result, no real field-retake result, and no evidence that the automatic evidence path works.

No production dependency, weight change, new external model or paid quota. Retake acceptance still follows the [field protocol](../EMPTY_SCENE_FIELD_RETAKE.md).
