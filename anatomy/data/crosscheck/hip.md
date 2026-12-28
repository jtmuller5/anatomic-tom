# Cross-check: hip

Written by `tools/crosscheck.py`. Bones and movements are compared, not landmarks, nerves or roles.

| Comparison | Count |
|---|---|
| agree | 62 |
| disagree | 47 |
| unread | 5 |
| no second source | 0 |

## Seen by reading, beyond what the script compares

- gluteus_maximus_muscle parts: The canonical list has no upper and lower parts, so the record holds both the abduction of the upper fibres and the adduction of the lower.
- psoas_major positions: Lumbar bending with the thigh fixed is recorded from Gray's. The pelvic tilt has no joint in our list.
- iliacus_muscle rotation: Sources conflict: OpenStax turns the thigh outward and Loyola inward. Wikipedia says inward but marks that claim as needing a citation, so it breaks no tie and no rotation is recorded.
- piriformis_muscle positions: Gray's, Washington and others have the short rotators abduct only when the hip is flexed. Not recorded.
- superior_gemellus_muscle nerve: Washington allows either of two nerves, Loyola and Gray's the obturator internus nerve. Washington's wording is used.
- inferior_gemellus_muscle nerve: Washington allows either of two nerves, Loyola and Gray's the quadratus femoris nerve. Washington's wording is used.

## gluteus_maximus_muscle

- origin against UW (uw:gluteus-maximus): agree (coccyx, ilium, sacrum)
- origin against Loyola (loyola:glmx): agree (coccyx, ilium, sacrum)
- origin against Wikipedia (Gluteus maximus, infobox, revision 1359877966): disagree; both: ilium, sacrum; only ours: coccyx
  - The coccyx is Gray's and Washington's.
- origin against OpenStax (openstax:m46498:fs-id1290061; openstax:m46482:fs-id2105968; openstax:m46482:fs-id2472929; openstax:m46482:fs-id1546298; openstax:m46482:fs-id2786015): agree (coccyx, ilium, sacrum)
- insertion against UW (uw:gluteus-maximus): agree (femur)
- insertion against Loyola (loyola:glmx): disagree; both: femur; only theirs: tibia
  - Loyola follows the iliotibial tract on to the tibia. The record names the tract, as the other sources do.
- insertion against Wikipedia (Gluteus maximus, infobox, revision 1359877966): agree (femur)
- action against UW (uw:gluteus-maximus): unread
  - Says the upper two thirds of the muscle abduct, which is recorded.
- action against UW (uw:gluteus-maximus): disagree; both: extension, lateral_rotation; only ours: hip abduction, hip adduction, knee stabilization
  - Washington gives abduction to the upper and middle fibres and Gray adduction to the lower ones, so both are kept. Steadying the knee is Gray's.
- action against Loyola (loyola:glmx): unread
  - Holding the knee straight through the iliotibial tract is recorded as steadying the knee.
- action against Loyola (loyola:glmx): disagree; both: extension, lateral_rotation; only ours: hip abduction, hip adduction, knee stabilization
  - Washington gives abduction to the upper and middle fibres and Gray adduction to the lower ones, so both are kept. Steadying the knee is Gray's.
- action against Wikipedia (Gluteus maximus, infobox, revision 1359877966): disagree; both: abduction, extension, lateral_rotation; only ours: hip adduction, knee stabilization
  - Washington gives abduction to the upper and middle fibres and Gray adduction to the lower ones, so both are kept. Steadying the knee is Gray's.
- action against OpenStax (openstax:m46498:fs-id1290061; openstax:m46482:fs-id2105968; openstax:m46482:fs-id2472929; openstax:m46482:fs-id1546298; openstax:m46482:fs-id2786015): disagree; both: abduction, extension; only ours: hip adduction, hip lateral_rotation, knee stabilization
  - Washington gives abduction to the upper and middle fibres and Gray adduction to the lower ones, so both are kept. Steadying the knee is Gray's.

## gluteus_medius_muscle

- origin against UW (uw:gluteus-medius): agree (ilium)
- origin against Loyola (loyola:glmd): agree (ilium)
- origin against Wikipedia (Gluteus medius, infobox, revision 1380890721): agree (ilium)
- origin against OpenStax (openstax:m46498:fs-id1290061; openstax:m46482:fs-id2105968; openstax:m46482:fs-id2472929; openstax:m46482:fs-id1546298; openstax:m46482:fs-id2786015): agree (ilium)
- insertion against UW (uw:gluteus-medius): agree (femur)
- insertion against Loyola (loyola:glmd): agree (femur)
- insertion against Wikipedia (Gluteus medius, infobox, revision 1380890721): agree (femur)
- action against UW (uw:gluteus-medius): disagree; both: abduction, lateral_rotation, medial_rotation; only ours: hip stabilization
  - The front and back fibres turn the hip opposite ways, and steadying it on one leg is Gray's. Kept.
- action against Loyola (loyola:glmd): unread
  - Levelling the pelvis in walking is the steadying already recorded.
- action against Loyola (loyola:glmd): disagree; both: abduction, medial_rotation; only ours: hip lateral_rotation, hip stabilization
  - The front and back fibres turn the hip opposite ways, and steadying it on one leg is Gray's. Kept.
- action against Wikipedia (Gluteus medius, infobox, revision 1380890721): disagree; both: abduction, lateral_rotation, medial_rotation; only ours: hip stabilization; only theirs: adduction, extension, flexion
  - Flexion and extension by the front and back fibres are Wikipedia's alone, and its adduction is the movement the muscle prevents.
- action against OpenStax (openstax:m46498:fs-id1290061; openstax:m46482:fs-id2105968; openstax:m46482:fs-id2472929; openstax:m46482:fs-id1546298; openstax:m46482:fs-id2786015): disagree; both: abduction; only ours: hip lateral_rotation, hip medial_rotation, hip stabilization; only theirs: extension
  - The extension is said of the three gluteal muscles together and no other source gives it to this one.

## gluteus_minimus_muscle

- origin against UW (uw:gluteus-minimus): unread
  - Means the edge of the greater sciatic notch, which is recorded.
- origin against Loyola (loyola:glmn): agree (ilium)
- origin against Wikipedia (Gluteus minimus, infobox, revision 1380879741): agree (ilium)
- origin against OpenStax (openstax:m46498:fs-id1290061; openstax:m46482:fs-id2105968; openstax:m46482:fs-id1546298; openstax:m46482:fs-id2786015): agree (ilium)
- insertion against UW (uw:gluteus-minimus): agree (femur)
- insertion against Loyola (loyola:glmn): agree (femur)
- insertion against Wikipedia (Gluteus minimus, infobox, revision 1380879741): agree (femur)
- action against UW (uw:gluteus-minimus): disagree; both: abduction, medial_rotation; only ours: hip stabilization
  - Steadying the hip on one leg is Gray's. Kept.
- action against Loyola (loyola:glmn): unread
  - Levelling the pelvis in walking is the steadying already recorded.
- action against Loyola (loyola:glmn): disagree; both: abduction, medial_rotation; only ours: hip stabilization
  - Steadying the hip on one leg is Gray's. Kept.
- action against Wikipedia (Gluteus minimus, infobox, revision 1380879741): disagree; both: abduction, medial_rotation; only ours: hip stabilization; only theirs: adduction
  - Its adduction is the movement the muscle prevents.
- action against OpenStax (openstax:m46498:fs-id1290061; openstax:m46482:fs-id2105968; openstax:m46482:fs-id1546298; openstax:m46482:fs-id2786015): disagree; both: abduction; only ours: hip medial_rotation, hip stabilization; only theirs: adduction, extension
  - OpenStax's figure text says it brings the thighs together and another passage that the gluteals extend. Every other source gives abduction, so neither is used.

## iliacus_muscle

- origin against UW (uw:iliacus): agree (ilium, sacrum)
- origin against Loyola (loyola:ilia): disagree; both: ilium; only ours: sacrum
  - The base of the sacrum is Gray's and Washington's.
- origin against Wikipedia (Iliacus muscle, infobox, revision 1387369446): disagree; both: ilium; only ours: sacrum
  - The base of the sacrum is Gray's and Washington's.
- origin against OpenStax (openstax:m46482:fs-id2105968; openstax:m46485:fs-id2738851; openstax:m46482:fs-id1546298; openstax:m46482:fs-id2786015): agree (ilium, sacrum)
- insertion against UW (uw:iliacus): agree (femur)
- insertion against Wikipedia (Iliacus muscle, infobox, revision 1387369446): agree (femur)
- action against UW (uw:iliacus): agree (flexion)
- action against Loyola (loyola:ilia): disagree; both: flexion; only theirs: medial_rotation
  - Sources conflict: Loyola turns the thigh inward, OpenStax outward. No rotation is recorded.
- action against Wikipedia (Iliacus muscle, infobox, revision 1387369446): agree (flexion)
- action against OpenStax (openstax:m46482:fs-id2105968; openstax:m46485:fs-id2738851; openstax:m46482:fs-id1546298; openstax:m46482:fs-id2786015): disagree; both: flexion; only theirs: lateral_rotation, stabilization
  - Sources conflict on rotation, so none is recorded. The steadying is said of the abdominal wall as a whole.

## inferior_gemellus_muscle

- origin against UW (uw:inferior-gemellus): agree (ischium)
- origin against Loyola (loyola:gemi): agree (ischium)
- origin against Wikipedia (Gemelli muscles, infobox, revision 1380894806): disagree; both: ischium; only theirs: pubis
  - The infobox covers both gemelli and gives the obturator area, which Gray's and Loyola give to obturator internus. Not used.
- origin against OpenStax (openstax:m46482:fs-id2472929; openstax:m46482:fs-id1546298; openstax:m46482:fs-id2786015): agree (ischium)
- insertion against Loyola (loyola:gemi): agree (femur)
- action against UW (uw:inferior-gemellus): disagree; both: lateral_rotation; only ours: hip stabilization; only theirs: abduction
  - Its abduction holds only with the thigh flexed, so it is left out.
- action against Loyola (loyola:gemi): agree (lateral_rotation, stabilization)
- action against OpenStax (openstax:m46482:fs-id2472929; openstax:m46482:fs-id1546298; openstax:m46482:fs-id2786015): agree (lateral_rotation, stabilization)

## obturator_internus

- origin against UW (uw:obturator-internus): disagree; only ours: ischium, pubis
  - Washington says the bone round the back of the obturator foramen without naming which. Gray's names both.
- origin against Loyola (loyola:obi): agree (ischium, pubis)
- origin against Wikipedia (Internal obturator muscle, infobox, revision 1380879176): agree (ischium, pubis)
- insertion against Loyola (loyola:obi): agree (femur)
- insertion against Wikipedia (Internal obturator muscle, infobox, revision 1380879176): agree (femur)
- action against UW (uw:obturator-internus): disagree; both: lateral_rotation; only ours: hip stabilization; only theirs: abduction
  - Its abduction holds only with the thigh flexed, so it is left out.
- action against Loyola (loyola:obi): agree (lateral_rotation, stabilization)
- action against Wikipedia (Internal obturator muscle, infobox, revision 1380879176): disagree; both: lateral_rotation, stabilization; only theirs: abduction
  - Wikipedia's abduction of the flexed or extended hip is not given without a position by any other source, so it is left out.
- action against OpenStax (openstax:m46482:fs-id2472929; openstax:m46482:fs-id1546298; openstax:m46482:fs-id2786015): agree (lateral_rotation, stabilization)

## piriformis_muscle

- origin against UW (uw:piriformis): agree (ilium, sacrum)
- origin against Loyola (loyola:pirf): disagree; both: sacrum; only ours: ilium
  - The ilium, at the edge of the greater sciatic notch, is Gray's and Washington's.
- origin against Wikipedia (Piriformis muscle, infobox, revision 1380879535): disagree; both: sacrum; only ours: ilium
  - The ilium, at the edge of the greater sciatic notch, is Gray's and Washington's.
- origin against OpenStax (openstax:m46482:fs-id2472929; openstax:m46482:fs-id1546298; openstax:m46482:fs-id2786015): disagree; both: sacrum; only ours: ilium
  - The ilium, at the edge of the greater sciatic notch, is Gray's and Washington's.
- insertion against Loyola (loyola:pirf): agree (femur)
- insertion against Wikipedia (Piriformis muscle, infobox, revision 1380879535): agree (femur)
- action against UW (uw:piriformis): disagree; both: lateral_rotation; only ours: hip stabilization; only theirs: abduction
  - Its abduction holds only with the thigh flexed, so it is left out.
- action against Loyola (loyola:pirf): agree (lateral_rotation, stabilization)
- action against Wikipedia (Piriformis muscle, infobox, revision 1380879535): disagree; both: lateral_rotation; only ours: hip stabilization
  - Steadying the hip is Loyola's and OpenStax's. Washington's abduction holds only with the hip flexed, so it is left out.
- action against OpenStax (openstax:m46482:fs-id2472929; openstax:m46482:fs-id1546298; openstax:m46482:fs-id2786015): agree (lateral_rotation, stabilization)

## psoas_major

- origin against UW (uw:psoas): disagree; both: vertebrae; only ours: intervertebral_disc
  - The discs are Loyola's and Gray's. Sources that stop at the vertebrae add nothing.
- origin against Loyola (loyola:psmj): agree (intervertebral_disc, vertebrae)
- origin against Wikipedia (Psoas major muscle, infobox, revision 1373821279): disagree; both: vertebrae; only ours: intervertebral_disc
  - The discs are Loyola's and Gray's. Sources that stop at the vertebrae add nothing.
- origin against OpenStax (openstax:m46482:fs-id2105968; openstax:m46485:fs-id2738851; openstax:m46482:fs-id1546298; openstax:m46482:fs-id2786015): disagree; both: vertebrae; only ours: intervertebral_disc
  - The discs are Loyola's and Gray's. Sources that stop at the vertebrae add nothing.
- insertion against UW (uw:psoas): agree (femur)
- insertion against Loyola (loyola:psmj): agree (femur)
- insertion against Wikipedia (Psoas major muscle, infobox, revision 1373821279): agree (femur)
- action against UW (uw:psoas): disagree; both: flexion; only ours: hip lateral_rotation, lumbar_spine lateral_flexion
  - Outward rotation is Loyola's and OpenStax's. Kept.
- action against Loyola (loyola:psmj): disagree; both: flexion, lateral_rotation; only ours: lumbar_spine lateral_flexion
  - Outward rotation is Loyola's and OpenStax's. Kept.
- action against Wikipedia (Psoas major muscle, infobox, revision 1373821279): disagree; both: flexion; only ours: hip lateral_rotation, lumbar_spine lateral_flexion
  - Outward rotation is Loyola's and OpenStax's. Kept.
- action against OpenStax (openstax:m46482:fs-id2105968; openstax:m46485:fs-id2738851; openstax:m46482:fs-id1546298; openstax:m46482:fs-id2786015): disagree; both: flexion, lateral_rotation; only ours: lumbar_spine lateral_flexion; only theirs: stabilization
  - The steadying is said of the back wall of the abdomen as a whole, not of this muscle's joint.

## quadratus_femoris_muscle

- origin against UW (uw:quadratus-femoris): agree (ischium)
- origin against Loyola (loyola:qf): agree (ischium)
- origin against Wikipedia (Quadratus femoris muscle, infobox, revision 1380879690): agree (ischium)
- origin against OpenStax (openstax:m46482:fs-id2472929; openstax:m46482:fs-id1546298; openstax:m46482:fs-id2786015): agree (ischium)
- insertion against Loyola (loyola:qf): agree (femur)
- insertion against Wikipedia (Quadratus femoris muscle, infobox, revision 1380879690): agree (femur)
- action against UW (uw:quadratus-femoris): disagree; both: adduction, lateral_rotation; only ours: hip stabilization
  - Adduction is Washington's and Wikipedia's, turning out and steadying come from Gray's and Loyola's. Kept.
- action against Loyola (loyola:qf): disagree; both: lateral_rotation, stabilization; only ours: hip adduction
  - Adduction is Washington's and Wikipedia's, turning out and steadying come from Gray's and Loyola's. Kept.
- action against Wikipedia (Quadratus femoris muscle, infobox, revision 1380879690): disagree; both: adduction, lateral_rotation; only ours: hip stabilization
  - Adduction is Washington's and Wikipedia's, turning out and steadying come from Gray's and Loyola's. Kept.
- action against OpenStax (openstax:m46482:fs-id2472929; openstax:m46482:fs-id1546298; openstax:m46482:fs-id2786015): disagree; both: lateral_rotation, stabilization; only ours: hip adduction
  - Adduction is Washington's and Wikipedia's, turning out and steadying come from Gray's and Loyola's. Kept.

## superior_gemellus_muscle

- origin against UW (uw:superior-gemellus): agree (ischium)
- origin against Loyola (loyola:gems): agree (ischium)
- origin against Wikipedia (Gemelli muscles, infobox, revision 1380894806): disagree; both: ischium; only theirs: pubis
  - The infobox covers both gemelli and gives the obturator area, which Gray's and Loyola give to obturator internus. Not used.
- origin against OpenStax (openstax:m46482:fs-id2472929; openstax:m46482:fs-id1546298; openstax:m46482:fs-id2786015): agree (ischium)
- insertion against Loyola (loyola:gems): agree (femur)
- action against UW (uw:superior-gemellus): disagree; both: lateral_rotation; only ours: hip stabilization; only theirs: abduction
  - Its abduction holds only with the thigh flexed, so it is left out.
- action against Loyola (loyola:gems): agree (lateral_rotation, stabilization)
- action against OpenStax (openstax:m46482:fs-id2472929; openstax:m46482:fs-id1546298; openstax:m46482:fs-id2786015): agree (lateral_rotation, stabilization)

## tensor_fasciae_latae

- origin against UW (uw:tensor-fascia-lata): agree (ilium)
- origin against Loyola (loyola:tfl): agree (ilium)
- origin against Wikipedia (Tensor fasciae latae muscle, infobox, revision 1347097167): agree (ilium)
- origin against OpenStax (openstax:m46482:fs-id2472929; openstax:m46482:fs-id1546298; openstax:m46482:fs-id2786015): agree (ilium)
- insertion against UW (uw:tensor-fascia-lata): agree (fascia)
- insertion against Loyola (loyola:tfl): disagree; only theirs: tibia
  - Loyola follows the iliotibial tract on to the tibia. The record stops at the band, as Gray's and Washington do.
- insertion against Wikipedia (Tensor fasciae latae muscle, infobox, revision 1347097167): disagree; only theirs: femur
  - Wikipedia says the tract is reached by way of the trochanter, which names no bony insertion.
- action against UW (uw:tensor-fascia-lata): disagree; both: stabilization; only ours: hip abduction, hip flexion, hip medial_rotation
  - Flexion is OpenStax's, inward rotation Gray's, steadying Washington's. Each source lists only some.
- action against Loyola (loyola:tfl): disagree; both: abduction; only ours: hip flexion, hip medial_rotation, hip stabilization, knee stabilization
  - Flexion is OpenStax's, inward rotation Gray's, steadying Washington's. Each source lists only some.
- action against Wikipedia (Tensor fasciae latae muscle, infobox, revision 1347097167): disagree; both: abduction, flexion, medial_rotation, stabilization; only theirs: lateral_rotation
  - Lateral rotation at the knee is Wikipedia's alone, so it is left out.
- action against OpenStax (openstax:m46482:fs-id2472929; openstax:m46482:fs-id1546298; openstax:m46482:fs-id2786015): disagree; both: abduction, flexion, stabilization; only ours: hip medial_rotation
  - Flexion is OpenStax's, inward rotation Gray's, steadying Washington's. Each source lists only some.
