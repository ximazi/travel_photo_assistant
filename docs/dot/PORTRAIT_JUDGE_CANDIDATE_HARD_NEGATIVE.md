# Candidate verifier: person-shaped hard negative

Refs #31 and #1. Local development diagnostic, not a default prompt change. Follow-up to [the two-photo crop verifier](PORTRAIT_JUDGE_CANDIDATE_VERIFIER_DEV02.md).

## Input and controls

[NPS asset and rights record](https://npgallery.nps.gov/AssetDetail/0f32e4fb-0a8d-43fe-808f-3b56cccdf7f3), NPS / Victoria Stauffenberg, public domain as cataloged. The medium JPEG decoded to 868 × 1302; source SHA-256 `56ad4d4ab43f3964136af46c2bcd5ebdf7a2e7093c893c1e24d6e24f2c10fc50`. Checked 44 existing JSON/JSONL files for asset ID, original filename and JPEG hash (no matches), and 61 local JPEG/PNG files for byte identity (only the new source matched). This is not a perceptual duplicate check. The photographer overlaps prior development data; keep it out of held-out evaluation. No images were committed or sent off the local machine for inference.

Freeze expected decisions by inspecting the exact rendered PNG before inference, independent of model output. These are operator judgments, not independent panel ballots. `uncertain` records what can be supported from the shown pixels; knowledge of the subject beyond the crop is not available to the verifier. Crop coordinates are half-open source pixel boxes, and all were bicubic-upscaled 4× following the earlier test. The small statue crop has an additional 8× downscale before upscaling.

| Input | Pixel crop | Submitted PNG | Visible basis for expected decision |
|---|---|---|---|
| Coast distant-person control | Reused DEV-02 photo 2 water-side crop | 80 × 128 | Prior person anchor |
| Statue without plinth, degraded | (407, 270, 535, 600) | 64 × 164 | Outline survives, reliable material/mounting cues do not; uncertain |
| Visitor from same source | (180, 838, 221, 932) | 164 × 376 | Visible clothes and posture of a real visitor |
| Statue with plinth | (392, 267, 607, 640) | 860 × 1492 | Bronze surface across face and clothes, figure mounted on plinth |

Both arms used the prior pinned local Qwen route, identical image bytes, positions, options, user message, schema, and evidence-before-decision gate. No metadata, labels, or filename passed to model. One round per arm, old prompt first and revised second; deterministic replay is not independent replication. Revised system prompt appends:

> Actual human means a living person photographed in the scene, not a statue, mannequin, printed figure, or other depiction. Human-shaped anatomy alone does not establish this. If a visible surface, mounting, or another concrete physical cue supports a non-human object, choose not_person and cite that cue. If the region only shows a human-shaped outline and you cannot distinguish a real person from a depiction, choose uncertain. Lack of facial detail alone is not evidence of a statue. Your decision must agree with the evidence.

## Results, 2026-12-01

| Input | Expected | Original prompt | Explicit person/object rule |
|---|---|---|---|
| Coast distant-person control | verified_person | verified_person | verified_person |
| Statue without plinth, degraded | uncertain | not_person | not_person |
| Visitor from same source | verified_person | verified_person | verified_person |
| Statue with plinth | not_person | **verified_person** | not_person |

All 8 responses met the structural check (evidence first, valid enum, normal termination). On the clear statue, the original prompt explicitly described a statue in evidence and then classified it as a living person. The revised prompt output `not_person`, citing plinth and metallic patina, and both positive controls still passed. On the degraded crop, both variants returned a definitive label; neither earned credit just because the source object really was a sculpture. Some evidence strings hit the 250-character limit and ended mid-thought. A valid JSON object is not proof of complete or logically consistent visible evidence.

Receipt SHA-256, original `23d124ad6babae3a2d5d9713a9fe5fc1744df3ba6e183360e1d4e681405fc8cb`; revised `669ead99005913fc6a67182a885a3f51098e3ce5a2a3a1b5fcfb4627f995c278`. Frozen operator references `76611d6304b682bec143ae19ebb9c20610ad3bb9e6c8e74c43261cedda48befc`. Checked that request contents differed only in appended system instructions and that matched crops were byte-identical.

## Decision

Keep the verifier off by default. Next try structured visible cue types (e.g., visible mounting/material, living-person evidence, insufficient detail), explicit abstention, and offline consistency checks before passing observations to composition judging. Check with more independently sourced negatives and low-resolution real positives; two crops of one statue count as one source, not two independent negatives. A presence observation alone does not tell us that the region harms a composition. No Gemini run, human calibration, held-out results, or guided retake here.
