# DEV-02: verify picture regions before portrait scoring

Refs #31 and #1. Development diagnostic only. Not enabled by default.

## Question and controls

The direct four-axis judge and the same judge given unverified boxes both failed to mention two additional regions in DEV-02 coast photo 2. We now test whether a separate verifier can distinguish real people from an empty proposal **when the pixels are supplied**, not whether it can find every person or improve the grade.

- Source: the same two pinned 1200 × 900 DEV-02 JPEGs as the previous evidence-order and assisted-score tests. Only the scan's four previously confirmed boxes and one visually checked empty sky box were used. The uncertain bright region next to the right-hand figure remained excluded and unresolved, not counted as a person or as a verified negative.
- Each local Qwen3-VL 4B request got one crop only. The same procedure rounded normalized coordinates outward, cropped exactly at the box, and resized 4× with bicubic interpolation. No full image, file name, coordinates, label, other crops, stage-one status, or score was sent. Upscaling did not add detail. This changes visual scale as well as prompt/task; it is not evidence that an evidence-first prompt alone improves detection.
- Same model and requests except the source pixels; temperature 0, context 8192, output cap 2200, no retries, Ollama 0.40.18 verified cloud-disabled on loopback. Reject duplicate keys, invalid schema, missing evidence, wrong key order and non-normal termination. No external requests or paid usage.
- Matched by region and visible cue against pre-existing operator reference anchors. The far-right success means one verified figure in the submitted crop, not a full count in the broad reference cluster. These are operator observations on development images, not independent human ballots.

### System prompt

> Verify one proposed region of a travel photograph. You get only the pixels inside that region. Independently decide whether the crop visibly contains at least one actual human figure. Inspect for recognizable head/torso/limb arrangement, posture, or clothing in human form. Do not assume the proposal is right. Use verified_person when the visible pixels support an actual human, not_person when the visible visual content rules it out, and uncertain when too small, occluded, ambiguous, or a person cannot be distinguished from an object. Do not infer identity, quality, scene coverage, intent, or exact count. First provide one short sentence identifying the visible cue or limitation, then the decision. Return only the specified JSON.

User message: `Verify this single region using only the supplied pixels.` The strict object has only `evidence` (5–250 characters, nonblank) followed by `decision` (`verified_person`, `not_person`, or `uncertain`). Schema and full ordered responses are retained in the local receipt.

## Results (2026-12-01)

5/5 used requests returned valid evidence followed by a decision. Qwen confirmed all four previously proposed people (seated subject in photo 1; walking, water-side and far-right regions in photo 2), and explicitly rejected the deliberately added empty sky. The photo 2 water-side and far-right judgments cite human-shaped visual cues; the result does not validate incidental details such as an accessory. Only one very easy negative was tested.

| Case | Correct decisions / supplied proposals | Recovered / reference person regions | Unproposed references | Proposed reference regions not verified |
|---|---:|---:|---:|---:|
| Photo 1, original confirmed proposals | 1/1 | 1/1 | 0 | 0 |
| Photo 2, original confirmed proposals | 3/3 | 3/3 | 0 | 0 |
| Photo 2, all originals plus empty sky | 4/4 | 3/3 | 0 | 0 |
| Photo 2, omit water-side proposal only (offline replay) | 2/2 | 2/3 | 1 | 0 |

Rows share receipts; they are not independent trials. Adding sky did not remove any real box. Omission removed one box without adding or shifting another; it reused the unaffected independent per-crop outputs offline and made no inference call. Perfect verification of submitted boxes cannot repair a miss by the first-stage scan. For future recall reports, use a frozen independent reference set; break out missing proposals, proposed but rejected, uncertain, invalid/missing decisions, and verified false positives. Never infer exact-one or crowd absence from verification alone.

Receipt SHA-256: `25e0141a4fe83bd12d3802e93307bce031351660c73f6fff3dba321d93ae8920`. Private raw responses, proposal data and image crops were not committed.

## Decision

Promising as an explicit observation gate on these two examples, not an upgrade to the aesthetic judge. Only propagate visually supported **presence**, not a claim that someone distracts or should cause a deduction. The next matched dev test should require the downstream judge to record whether each verified region affects the intended composition (with evidence or an explicit `not_assessable`), and check that it preserves the sightings without automatic penalty. Include harder negatives and ambiguous regions on development data; use independent human ratings and cross-model calibration before enabling this path. No held-out test, Gemini run, deployment, or guided field-retake result in this experiment.
