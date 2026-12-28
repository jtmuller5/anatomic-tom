# Cross-check: shoulder

Written by `tools/crosscheck.py`. Bones and movements are compared, not landmarks, nerves or roles.

| Comparison | Count |
|---|---|
| agree | 75 |
| disagree | 19 |
| unread | 0 |
| no second source | 0 |

## Seen by reading, beyond what the script compares

- clavicular_part_of_deltoid_muscle abduction: Washington gives abduction to the middle part. OpenStax says stimulating the front part alone abducts and flexes the arm, so the front part keeps it, with the whole muscle's role.
- subscapularis_muscle positions: Gray's has it draw the humerus forward and down when the arm is raised. That holds only in that position, so it is not recorded. No other source gives flexion.
- teres_major_muscle positions: Gray's has it help draw the raised arm down and back. The plain actions are recorded from OpenStax.
- teres_major_muscle nerve: Gray's gives C5 and C6, Washington C6 and C7, Loyola C5 and C6. We take Washington's.
- teres_minor_muscle nerve: Gray's gives C5. Washington and Loyola give C5 and C6.
- supraspinatus_muscle nerve: Washington gives C4 to C6, Loyola and Gray's C5 and C6. We take Washington's.
- subscapularis_muscle nerve: Washington gives C5 to C7, Loyola and Gray's C5 and C6. We take Washington's.
- supraspinatus_muscle origin: Gray's gives the inner two thirds of the fossa, Loyola three quarters. Washington gives no fraction. We keep Gray's, and the same for infraspinatus.

## acromial_part_of_deltoid_muscle

- origin against UW (uw:deltoid): agree (scapula)
- origin against Loyola (loyola:delt): agree (scapula)
- origin against Wikipedia (Deltoid muscle, infobox, revision 1386934281): agree (scapula)
- insertion against UW (uw:deltoid): agree (humerus)
- insertion against Loyola (loyola:delt): agree (humerus)
- insertion against Wikipedia (Deltoid muscle, infobox, revision 1386934281): agree (humerus)
- action against Loyola (loyola:delt): agree (abduction)
- action against Wikipedia (Deltoid muscle, infobox, revision 1386934281): agree (abduction)

## clavicular_part_of_deltoid_muscle

- origin against UW (uw:deltoid): agree (clavicle)
- origin against Loyola (loyola:delt): agree (clavicle)
- origin against Wikipedia (Deltoid muscle, infobox, revision 1386934281): agree (clavicle)
- insertion against UW (uw:deltoid): agree (humerus)
- insertion against Loyola (loyola:delt): agree (humerus)
- insertion against Wikipedia (Deltoid muscle, infobox, revision 1386934281): agree (humerus)
- action against UW (uw:deltoid): disagree; both: flexion, medial_rotation; only ours: glenohumeral abduction
  - Abduction by the front fibres is OpenStax's. Medial rotation is Washington's and Loyola's. Each source lists only some of these. Kept.
- action against Loyola (loyola:delt): agree (abduction, flexion, medial_rotation)
- action against Wikipedia (Deltoid muscle, infobox, revision 1386934281): disagree; both: abduction, flexion; only ours: glenohumeral medial_rotation
  - Abduction by the front fibres is OpenStax's. Medial rotation is Washington's and Loyola's. Each source lists only some of these. Kept.
- action against OpenStax (openstax:m46487:fs-id2360657): disagree; both: glenohumeral abduction, glenohumeral flexion; only ours: glenohumeral medial_rotation
  - Abduction by the front fibres is OpenStax's. Medial rotation is Washington's and Loyola's. Each source lists only some of these. Kept.

## deltoid_muscle

- origin against UW (uw:deltoid): agree (clavicle, scapula)
- origin against Loyola (loyola:delt): agree (clavicle, scapula)
- origin against Wikipedia (Deltoid muscle, infobox, revision 1386934281): agree (clavicle, scapula)
- origin against OpenStax (openstax:m46495:fs-id2501482; openstax:m46495:fs-id1234943; openstax:m46487:fs-id2434368; openstax:m46487:fs-id2360657; openstax:m46495:fs-id1389703): agree (clavicle, scapula)
- insertion against UW (uw:deltoid): agree (humerus)
- insertion against Loyola (loyola:delt): agree (humerus)
- insertion against Wikipedia (Deltoid muscle, infobox, revision 1386934281): agree (humerus)
- insertion against OpenStax (openstax:m46495:fs-id2501482; openstax:m46495:fs-id1234943; openstax:m46487:fs-id2434368; openstax:m46487:fs-id2360657; openstax:m46495:fs-id1389703): agree (humerus)
- action against UW (uw:deltoid): agree (abduction, extension, flexion, lateral_rotation, medial_rotation)
- action against Loyola (loyola:delt): agree (abduction, extension, flexion, lateral_rotation, medial_rotation)
- action against Wikipedia (Deltoid muscle, infobox, revision 1386934281): disagree; both: abduction, extension, flexion; only ours: glenohumeral lateral_rotation, glenohumeral medial_rotation
  - Wikipedia's infobox gives only the three main movements. Rotation in both directions is from OpenStax, Washington and Loyola. Kept.
- action against OpenStax (openstax:m46495:fs-id2501482; openstax:m46495:fs-id1234943; openstax:m46487:fs-id2434368; openstax:m46487:fs-id2360657; openstax:m46495:fs-id1389703): agree (glenohumeral abduction, glenohumeral extension, glenohumeral flexion, glenohumeral lateral_rotation, glenohumeral medial_rotation)

## infraspinatus_muscle

- origin against UW (uw:infraspinatus): agree (scapula)
- origin against Loyola (loyola:infs): agree (scapula)
- origin against Wikipedia (Infraspinatus muscle, infobox, revision 1387368698): agree (scapula)
- origin against OpenStax (openstax:m46495:fs-id2501482; openstax:m46495:fs-id1234943; openstax:m46495:fs-id2059721; openstax:m46495:fs-id1389703): agree (scapula)
- insertion against UW (uw:infraspinatus): agree (humerus)
- insertion against Loyola (loyola:infs): agree (humerus)
- insertion against Wikipedia (Infraspinatus muscle, infobox, revision 1387368698): agree (humerus)
- action against UW (uw:infraspinatus): disagree; both: lateral_rotation, stabilization; only ours: glenohumeral extension
  - Gray's also has it help carry the arm backward (extension). The others are silent. Kept.
- action against Loyola (loyola:infs): disagree; both: lateral_rotation, stabilization; only ours: glenohumeral extension
  - Gray's also has it help carry the arm backward (extension). The others are silent. Kept.
- action against Wikipedia (Infraspinatus muscle, infobox, revision 1387368698): disagree; both: lateral_rotation, stabilization; only ours: glenohumeral extension
  - Gray's also has it help carry the arm backward (extension). The others are silent. Kept.
- action against OpenStax (openstax:m46495:fs-id2501482; openstax:m46495:fs-id1234943; openstax:m46495:fs-id2059721; openstax:m46495:fs-id1389703): disagree; both: glenohumeral lateral_rotation, glenohumeral stabilization; only ours: glenohumeral extension
  - Gray's also has it help carry the arm backward (extension). The others are silent. Kept.

## scapular_spinal_part_of_deltoid_muscle

- origin against UW (uw:deltoid): agree (scapula)
- origin against Loyola (loyola:delt): agree (scapula)
- origin against Wikipedia (Deltoid muscle, infobox, revision 1386934281): agree (scapula)
- insertion against UW (uw:deltoid): agree (humerus)
- insertion against Loyola (loyola:delt): agree (humerus)
- insertion against Wikipedia (Deltoid muscle, infobox, revision 1386934281): agree (humerus)
- action against UW (uw:deltoid): agree (extension, lateral_rotation)
- action against Loyola (loyola:delt): agree (extension, lateral_rotation)
- action against Wikipedia (Deltoid muscle, infobox, revision 1386934281): disagree; both: extension; only ours: glenohumeral lateral_rotation
  - Lateral rotation is Washington's and Loyola's. Wikipedia's infobox is silent. Kept.

## subscapularis_muscle

- origin against UW (uw:subscapularis): agree (scapula)
- origin against Loyola (loyola:subs): agree (scapula)
- origin against Wikipedia (Subscapularis muscle, infobox, revision 1378347173): agree (scapula)
- origin against OpenStax (openstax:m46495:fs-id2501482; openstax:m46495:fs-id1234943; openstax:m46495:fs-id2059721; openstax:m46495:fs-id1389703): agree (scapula)
- insertion against UW (uw:subscapularis): agree (humerus)
- insertion against Loyola (loyola:subs): agree (humerus)
- insertion against Wikipedia (Subscapularis muscle, infobox, revision 1378347173): agree (humerus)
- action against UW (uw:subscapularis): agree (adduction, medial_rotation, stabilization)
- action against Loyola (loyola:subs): disagree; both: medial_rotation, stabilization; only ours: glenohumeral adduction
  - Adduction is Washington's and Wikipedia's. Loyola is silent on it. Kept.
- action against Wikipedia (Subscapularis muscle, infobox, revision 1378347173): agree (adduction, medial_rotation, stabilization)
- action against OpenStax (openstax:m46495:fs-id2501482; openstax:m46495:fs-id1234943; openstax:m46495:fs-id2059721; openstax:m46495:fs-id1389703): agree (glenohumeral adduction, glenohumeral medial_rotation, glenohumeral stabilization)

## supraspinatus_muscle

- origin against UW (uw:supraspinatus): agree (scapula)
- origin against Loyola (loyola:sups): agree (scapula)
- origin against Wikipedia (Supraspinatus muscle, infobox, revision 1379905252): agree (scapula)
- origin against OpenStax (openstax:m46495:fs-id2501482; openstax:m46495:fs-id1234943; openstax:m46495:fs-id2059721; openstax:m46495:fs-id1389703): agree (scapula)
- insertion against UW (uw:supraspinatus): agree (humerus)
- insertion against Loyola (loyola:sups): agree (humerus)
- insertion against Wikipedia (Supraspinatus muscle, infobox, revision 1379905252): agree (humerus)
- action against UW (uw:supraspinatus): disagree; both: abduction; only ours: glenohumeral stabilization
  - Stabilisation is Gray's and Loyola's. Washington says it acts with the other cuff muscles without naming the movement. Kept.
- action against Loyola (loyola:sups): agree (abduction, stabilization)
- action against Wikipedia (Supraspinatus muscle, infobox, revision 1379905252): agree (abduction, stabilization)
- action against OpenStax (openstax:m46495:fs-id2501482; openstax:m46495:fs-id1234943; openstax:m46495:fs-id2059721; openstax:m46495:fs-id1389703): disagree; both: glenohumeral abduction, glenohumeral stabilization; only theirs: glenohumeral lateral_rotation
  - OpenStax contradicts itself: one passage says it abducts the arm, and its figure description says it turns the elbow outwards. We follow the abduction, as every other source does.

## teres_major_muscle

- origin against UW (uw:teres-major): agree (scapula)
- origin against Loyola (loyola:tmj): agree (scapula)
- origin against Wikipedia (Teres major muscle, infobox, revision 1387369750): agree (scapula)
- origin against OpenStax (openstax:m46495:fs-id2501482; openstax:m46495:fs-id1234943; openstax:m46495:fs-id1389703): agree (scapula)
- insertion against UW (uw:teres-major): agree (humerus)
- insertion against Loyola (loyola:tmj): agree (humerus)
- insertion against Wikipedia (Teres major muscle, infobox, revision 1387369750): agree (humerus)
- action against UW (uw:teres-major): disagree; both: adduction, medial_rotation; only ours: glenohumeral extension, glenohumeral stabilization
  - Extension is OpenStax's and Wikipedia's, stabilisation is Loyola's. Washington lists neither. Kept.
- action against Loyola (loyola:tmj): disagree; both: adduction, medial_rotation, stabilization; only ours: glenohumeral extension
  - Loyola is silent on extension, which OpenStax gives. Kept.
- action against Wikipedia (Teres major muscle, infobox, revision 1387369750): disagree; both: adduction, extension, medial_rotation; only ours: glenohumeral stabilization
  - Extension is OpenStax's and Wikipedia's, stabilisation is Loyola's. Washington lists neither. Kept.
- action against OpenStax (openstax:m46495:fs-id2501482; openstax:m46495:fs-id1234943; openstax:m46495:fs-id1389703): disagree; both: glenohumeral adduction, glenohumeral extension, glenohumeral medial_rotation; only ours: glenohumeral stabilization
  - Extension is OpenStax's and Wikipedia's, stabilisation is Loyola's. Washington lists neither. Kept.

## teres_minor_muscle

- origin against UW (uw:teres-minor): agree (scapula)
- origin against Loyola (loyola:tmn): agree (scapula)
- origin against Wikipedia (Teres minor muscle, infobox, revision 1387367472): agree (scapula)
- origin against OpenStax (openstax:m46495:fs-id2501482; openstax:m46495:fs-id1234943; openstax:m46495:fs-id2059721; openstax:m46495:fs-id1389703): agree (scapula)
- insertion against UW (uw:teres-minor): agree (humerus)
- insertion against Loyola (loyola:tmn): agree (humerus)
- insertion against Wikipedia (Teres minor muscle, infobox, revision 1387367472): agree (humerus)
- action against UW (uw:teres-minor): disagree; both: lateral_rotation, stabilization; only ours: glenohumeral extension
  - Extension is Gray's and OpenStax's. Washington, Loyola and Wikipedia are silent. Kept.
- action against Loyola (loyola:tmn): disagree; both: lateral_rotation, stabilization; only ours: glenohumeral extension
  - Extension is Gray's and OpenStax's. Washington, Loyola and Wikipedia are silent. Kept.
- action against Wikipedia (Teres minor muscle, infobox, revision 1387367472): disagree; both: lateral_rotation, stabilization; only ours: glenohumeral extension
  - Extension is Gray's and OpenStax's. Washington, Loyola and Wikipedia are silent. Kept.
- action against OpenStax (openstax:m46495:fs-id2501482; openstax:m46495:fs-id1234943; openstax:m46495:fs-id2059721; openstax:m46495:fs-id1389703): agree (glenohumeral extension, glenohumeral lateral_rotation, glenohumeral stabilization)
