# Cross-check: abdomen

Written by `tools/crosscheck.py`. Bones and movements are compared, not landmarks, nerves or roles.

| Comparison | Count |
|---|---|
| agree | 19 |
| disagree | 29 |
| unread | 6 |
| no second source | 1 |

## Seen by reading, beyond what the script compares

- external_abdominal_oblique_muscle flexion: Gray's has the flat muscles bend the trunk forward only with the pelvis fixed. The unconditional flexion for this muscle is Wikipedia's, so it rests on Wikipedia.
- internal_abdominal_oblique_muscle rotation: Same side turning rests on a surface EMG study of 11 men (PMC4793016), at the lumbar levels only. Its one electrode site also picks up transversus. A fine-wire study of 6 people (Urquhart and Hodges 2005, PMID 15940481, abstract read) records the two apart and has the lower internal oblique turning the same way, with no difference in the middle. Gray's gives the abdominal group as a whole the opposite side and names no muscle, so it is not used.
- internal_abdominal_oblique_muscle flexion: Only Gray's gives it, with the pelvis fixed, so it is not recorded.
- transversus_abdominis_muscle rotation: Sources conflict, so none is recorded. PMC4793016 finds same side activity on one electrode site shared with internal oblique, so it can't speak for this muscle alone. A fine-wire study that records it alone (PMID 15940481, abstract read) has its upper fibres turn the opposite way to its middle and lower ones, which gives the whole muscle no one side. Wikipedia says same side, and Gray's group sentence says opposite.
- rectus_abdominis_muscle positions: Gray's lowers the chest or tilts the pelvis according to which end is fixed. Both are recorded, the pelvis tilt as the lumbar flexion.
- quadratus_lumborum_muscle positions: Gray's lifts the pelvis with the chest fixed, noted on the side bend.
- quadratus_lumborum_muscle flexion: The sources disagree: Gray's has both sides bend the trunk forward, Wikipedia and Kenhub (not counted) say they extend it. Gray's is the one counted source that commits, so flexion is recorded.
- cremaster action: It draws up the testis, which is no joint of this atlas, and the head rule would also give that action to internal oblique. No action is recorded.
- pyramidalis_muscle action: It only tenses the linea alba, which moves no joint.

## cremaster

- origin against Loyola (loyola:crem): unread
  - Means the lower edges of the two deeper flat muscles in the groin, which the record gives as the inguinal ligament beside internal oblique.
- origin against Wikipedia (Abdominal internal oblique muscle, infobox, revision 1387363135): agree ()
- insertion against Loyola (loyola:crem): agree (pubis)
- insertion against Wikipedia (Abdominal internal oblique muscle, infobox, revision 1387363135): agree (pubis)
- action: no second source (ours: nothing)

## external_abdominal_oblique_muscle

- origin against Loyola (loyola:exab): agree (ribs)
- origin against Wikipedia (Abdominal external oblique muscle, infobox, revision 1387363141): agree (ribs)
- origin against OpenStax (openstax:m46485:tbl-ch11_06; openstax:m46485:fs-id2241972; openstax:m46485:fs-id2830198; openstax:m46485:fs-id2723900; openstax:m46485:fs-id2612229; openstax:m46495:fs-id1234943): disagree; both: ribs; only theirs: ilium
  - The table row is shared with internal oblique, so the ilium belongs to that muscle.
- insertion against Loyola (loyola:exab): disagree; both: ilium; only ours: pubis
  - The pubic tubercle is Gray's.
- insertion against Wikipedia (Abdominal external oblique muscle, infobox, revision 1387363141): agree (ilium, pubis)
- insertion against OpenStax (openstax:m46485:tbl-ch11_06; openstax:m46485:fs-id2241972; openstax:m46485:fs-id2830198; openstax:m46485:fs-id2723900; openstax:m46485:fs-id2612229; openstax:m46495:fs-id1234943): disagree; both: ilium; only ours: pubis; only theirs: ribs
  - The table row is shared with internal oblique, so its ribs belong to that muscle.
- action against Loyola (loyola:exab): disagree; only ours: abdominal_wall compression, lumbar_spine contralateral_rotation, lumbar_spine flexion, lumbar_spine lateral_flexion, thoracic_spine contralateral_rotation, thoracic_spine flexion, thoracic_spine lateral_flexion; only theirs: abduction
  - Loyola's abducting and rotating the trunk is side bending and turning with no side named.
- action against Wikipedia (Abdominal external oblique muscle, infobox, revision 1387363141): disagree; both: contralateral_rotation, flexion; only ours: abdominal_wall compression, lumbar_spine lateral_flexion, thoracic_spine lateral_flexion; only theirs: lateral_rotation
  - Wikipedia words the turn as rotation to the other side, which the reader also takes for a limb rotation.
- action against OpenStax (openstax:m46485:tbl-ch11_06; openstax:m46485:fs-id2241972; openstax:m46485:fs-id2830198; openstax:m46485:fs-id2723900; openstax:m46485:fs-id2612229; openstax:m46495:fs-id1234943): disagree; both: lateral_flexion; only ours: abdominal_wall compression, lumbar_spine contralateral_rotation, lumbar_spine flexion, thoracic_spine contralateral_rotation, thoracic_spine flexion
  - Turning to the opposite side is Gray's and Wikipedia's, side bending Loyola's and OpenStax's, bracing Loyola's. Each gives only part.

## internal_abdominal_oblique_muscle

- origin against Loyola (loyola:inab): agree (ilium)
- origin against Wikipedia (Abdominal internal oblique muscle, infobox, revision 1387363135): agree (ilium)
- origin against OpenStax (openstax:m46485:tbl-ch11_06; openstax:m46485:fs-id2241972; openstax:m46485:fs-id2830198; openstax:m46485:fs-id2723900; openstax:m46485:fs-id2612229): disagree; both: ilium; only theirs: ribs
  - The table row is shared with external oblique, so its ribs belong to that muscle.
- insertion against Loyola (loyola:inab): disagree; both: pubis; only ours: costal_cartilage
  - Ribs are Gray's, the pubis Gray's and Loyola's. Loyola's costal margin is the same place in other words.
- insertion against Wikipedia (Abdominal internal oblique muscle, infobox, revision 1387363135): disagree; both: pubis; only ours: costal_cartilage; only theirs: ribs
  - Rib cartilage, which the page files under ribs.
- insertion against OpenStax (openstax:m46485:tbl-ch11_06; openstax:m46485:fs-id2241972; openstax:m46485:fs-id2830198; openstax:m46485:fs-id2723900; openstax:m46485:fs-id2612229): disagree; only ours: costal_cartilage, pubis; only theirs: ilium, ribs
  - The table row is shared, so its ilium is the external oblique's insertion.
- action against Loyola (loyola:inab): unread
  - Describes the inguinal canal wall, which moves no joint.
- action against Loyola (loyola:inab): disagree; only ours: abdominal_wall compression, lumbar_spine flexion, lumbar_spine ipsilateral_rotation, lumbar_spine lateral_flexion, thoracic_spine flexion, thoracic_spine lateral_flexion; only theirs: abduction
  - Loyola speaks of pulling the trunk away, with the other side's muscles, which names no movement in our list. Ours are Gray's, OpenStax's and the study's.
- action against Wikipedia (Abdominal internal oblique muscle, infobox, revision 1387363135): disagree; both: compression, ipsilateral_rotation; only ours: lumbar_spine flexion, lumbar_spine lateral_flexion, thoracic_spine flexion, thoracic_spine lateral_flexion
  - Wikipedia turns the trunk to the same side, as the muscle activity study does.
- action against OpenStax (openstax:m46485:tbl-ch11_06; openstax:m46485:fs-id2241972; openstax:m46485:fs-id2830198; openstax:m46485:fs-id2723900; openstax:m46485:fs-id2612229): disagree; both: lateral_flexion; only ours: abdominal_wall compression, lumbar_spine flexion, lumbar_spine ipsilateral_rotation, thoracic_spine flexion
  - Side bending and bracing are OpenStax's and Loyola's. Kept.

## pyramidalis_muscle

- origin against Loyola (loyola:pyr): agree (pubis)
- origin against Wikipedia (Pyramidalis muscle, infobox, revision 1387363060): agree (pubis)
- insertion against Loyola (loyola:pyr): unread
  - Means the linea alba, recorded.
- insertion against Wikipedia (Pyramidalis muscle, infobox, revision 1387363060): unread
  - Means the linea alba, recorded.
- action against Loyola (loyola:pyr): unread
  - Strengthening the rectus sheath moves no joint.

## quadratus_lumborum_muscle

- origin against Loyola (loyola:ql): disagree; both: ilium; only theirs: vertebrae
  - Loyola and others count the lumbar transverse processes as origin. Gray's counts them as the insertion, where the record has them.
- origin against Wikipedia (Quadratus lumborum muscle, infobox, revision 1340238342): agree (ilium)
- origin against OpenStax (openstax:m46485:tbl-ch11_06; openstax:m46485:fs-id2738851; openstax:m46485:fs-id2723900): disagree; both: ilium; only theirs: ribs, vertebrae
  - OpenStax's table gives ribs five to ten as an origin, which no other source does. The record keeps the pelvis.
- insertion against Loyola (loyola:ql): disagree; both: ribs; only ours: vertebrae
  - The lumbar transverse processes are Gray's and Wikipedia's and OpenStax's. Loyola counts them as origin.
- insertion against Wikipedia (Quadratus lumborum muscle, infobox, revision 1340238342): disagree; both: ribs; only ours: vertebrae
  - The lumbar transverse processes are Gray's and Wikipedia's and OpenStax's. Loyola counts them as origin.
- insertion against OpenStax (openstax:m46485:tbl-ch11_06; openstax:m46485:fs-id2738851; openstax:m46485:fs-id2723900): agree (ribs, vertebrae)
- action against Loyola (loyola:ql): disagree; both: lateral_flexion; only ours: costovertebral depression, lumbar_spine flexion, lumbar_spine stabilization
  - Lowering the last rib is Gray's, and steadying the trunk OpenStax's. Kept.
- action against Wikipedia (Quadratus lumborum muscle, infobox, revision 1340238342): disagree; both: depression, lateral_flexion; only ours: lumbar_spine flexion, lumbar_spine stabilization
  - Lowering the last rib is Gray's, and steadying the trunk OpenStax's. Kept.
- action against OpenStax (openstax:m46485:tbl-ch11_06; openstax:m46485:fs-id2738851; openstax:m46485:fs-id2723900): disagree; both: lateral_flexion, stabilization; only ours: costovertebral depression, lumbar_spine flexion
  - Lowering the last rib is Gray's, and steadying the trunk OpenStax's. Kept.

## rectus_abdominis_muscle

- origin against Loyola (loyola:reca): agree (pubis)
- origin against Wikipedia (Rectus abdominis muscle, infobox, revision 1387375752): agree (pubis)
- origin against OpenStax (openstax:m46485:tbl-ch11_06; openstax:m46487:fs-id2166217; openstax:m46485:fs-id2429994; openstax:m46485:fs-id2241972; openstax:m46485:fs-id2723900; openstax:m46485:fs-id2612229): agree (pubis)
- insertion against Loyola (loyola:reca): disagree; both: costal_cartilage; only ours: sternum
  - The xiphoid is Gray's, OpenStax's and Wikipedia's. Loyola's list of cartilages agrees.
- insertion against Wikipedia (Rectus abdominis muscle, infobox, revision 1387375752): disagree; both: costal_cartilage, sternum; only theirs: ribs
  - Wikipedia writes the cartilages in a way that reads as ribs.
- insertion against OpenStax (openstax:m46485:tbl-ch11_06; openstax:m46487:fs-id2166217; openstax:m46485:fs-id2429994; openstax:m46485:fs-id2241972; openstax:m46485:fs-id2723900; openstax:m46485:fs-id2612229): disagree; both: sternum; only ours: costal_cartilage; only theirs: ribs
  - OpenStax writes the cartilages as ribs.
- action against Loyola (loyola:reca): disagree; both: flexion; only ours: abdominal_wall compression, costovertebral depression
  - Bracing the abdomen is Loyola's. Sources that leave it out add nothing.
- action against Wikipedia (Rectus abdominis muscle, infobox, revision 1387375752): disagree; both: flexion; only ours: abdominal_wall compression, costovertebral depression
  - Bracing the abdomen is Loyola's. Sources that leave it out add nothing.
- action against OpenStax (openstax:m46485:tbl-ch11_06; openstax:m46487:fs-id2166217; openstax:m46485:fs-id2429994; openstax:m46485:fs-id2241972; openstax:m46485:fs-id2723900; openstax:m46485:fs-id2612229): disagree; both: flexion; only ours: abdominal_wall compression, costovertebral depression
  - Bracing the abdomen is Loyola's. Sources that leave it out add nothing.

## transversus_abdominis_muscle

- origin against Loyola (loyola:trab): disagree; both: ilium; only ours: costal_cartilage
  - Gray's and Wikipedia give the rib cartilages. Loyola names the costal margin.
- origin against Wikipedia (Transverse abdominal muscle, infobox, revision 1387362948): agree (costal_cartilage, ilium)
- origin against OpenStax (openstax:m46485:tbl-ch11_06; openstax:m46485:fs-id2241972; openstax:m46485:fs-id2830198; openstax:m46485:fs-id2723900; openstax:m46485:fs-id2612229): disagree; both: ilium; only ours: costal_cartilage; only theirs: ribs
  - The cartilages of the lower ribs, which the passage calls ribs.
- insertion against Loyola (loyola:trab): agree (pubis)
- insertion against Wikipedia (Transverse abdominal muscle, infobox, revision 1387362948): agree (pubis)
- insertion against OpenStax (openstax:m46485:tbl-ch11_06; openstax:m46485:fs-id2241972; openstax:m46485:fs-id2830198; openstax:m46485:fs-id2723900; openstax:m46485:fs-id2612229): disagree; both: pubis; only theirs: sternum
  - OpenStax alone gives the sternum, and Gray's does not. It is left out.
- action against Loyola (loyola:trab): unread
  - Describes the inguinal canal wall, which moves no joint.
- action against Wikipedia (Transverse abdominal muscle, infobox, revision 1387362948): agree (compression)
