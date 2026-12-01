# Candidate verifier: typed cue diagnostic on statue and scarecrow

Refs #31 and #1. Development-only follow-up to [the hard-negative probe](PORTRAIT_JUDGE_CANDIDATE_HARD_NEGATIVE.md).

## Scope and controls

[Garden image source and CC0 1.0 dedication](https://commons.wikimedia.org/wiki/File:Real_Jard%C3%ADn_Bot%C3%A1nico_de_Madrid,_scarecrow_with_climbing_cucurbita.jpg), Gerda Arendt, original 4000 × 3000, SHA-256 `fd3b4f447e58a6b6cfed41a2bd9b41629c348055e2f1bf28dbc7069c3926503b`. No metadata matches in 48 local JSON/JSONL files; only the new source matched in 66 local JPEG/PNG files by exact bytes. This is not perceptual deduplication. No images committed.

Crop references frozen by an operator before inference. The fourth source-side control is the already-known coast water-side crop; there are two views of one scarecrow, not two independent objects. Wide source-pixel bounds (1520,160,3160,2320), bicubic 410 × 540: exposed twig bundle across an arm, tied wrapping and rigid structure; expect `not_person`. Tight bounds (2012,172,2356,472), bicubic to 21 × 18 then 4× to 84 × 72: blurred hat/head-like shape with the arm construction excluded; expect `uncertain`. Waterside positive unchanged, 80 × 128. Prior statue and visitor crops unchanged.

Pinned local Qwen, no remote inference. Compared the existing explicit person/object prompt on the three Madrid cases with a typed-cue prompt on those same crops, and replayed the typed-cue prompt on the four prior statue probe inputs, for ten new requests. Prompt and schema both change, so this is not an isolated wording comparison. Original typing arm asks for one complete sentence (≤20 words) followed by one cue type. Program derives the decision; model does not independently generate it. Cue mappings: `real_person_detail` → verified person, `fabricated_material_or_support` or `visibly_empty` → not person, `insufficient_detail` → uncertain. Prompt requires tied support or material, visible living-person evidence beyond anatomy alone, clearly empty pixels, or abstention on generic silhouette or conflicting cues.

## Results

| Input | Reference | Explicit person/object rule | Typed cue: decision derived from enum only |
|---|---|---|---|
| Scarecrow wide | not_person | not_person | not_person |
| Scarecrow tight | uncertain | not_person | uncertain |
| Waterside person | verified_person | verified_person | uncertain |
| Statue wide | not_person | not_person (prior) | not_person |
| Statue tight | uncertain | not_person (prior) | uncertain |
| Visitor near statue | verified_person | verified_person (prior) | uncertain |

The waterside control was repeated with identical typed request bytes in both batches, not an independent confirmation. The explicit rule correctly rejected the wide scarecrow, citing the manufactured fabric/straw appearance; it did not explicitly name the strongest twig-arm cue, and the prose hit the length limit. Its tight-crop explanation cited missing details, not evidence that a person was absent. This repeats the prior overconfidence failure on another object.

**All 7 typed responses copied their own cue enum into the evidence field.** All passed the schema and key-order check, but zero contained a localized visual cue. The apparent success on abstention did not pass verification, and both distinct previously confirmed positives were downgraded to uncertain. Do not treat enum-derived answers as findings. Do not enable the typed path or relax the presence requirements to preserve recall.

Next experiment: elicit location and visible description before cue typing, reject placeholders and incomplete evidence, and evaluate groundedness separately from classification. Any later composition test must compare actual visual interference (e.g. overlap with the subject or competing salience), not apply a penalty for mere presence. No human blind calibration, Gemini, or real retake in this round.

Receipt SHA-256: new statue typed `68440d91012da317be39dfb52fdb3118e054055432949d648b12cad90c07e462`; Madrid explicit `c59b57e145fbe18bea729acc83ab2fff6cb52804a8921cdcad58cdc21a7a4aae`; Madrid typed `078b128fd147addaf1bce298d7a8a0e75d3cfcc55148ff92eaa184a3a536c298`; Madrid frozen reference `2586792f23faaf533222c7ee3241fa5278c689d8c0c00bcfd6c955b8539980c6`.
