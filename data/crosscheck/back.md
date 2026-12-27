# Cross-check: back

Written by `tools/crosscheck.py`. Bones and movements are compared, not landmarks, nerves or roles.

| Comparison | Count |
|---|---|
| agree | 151 |
| disagree | 112 |
| unread | 11 |
| no second source | 6 |

## Seen by reading, beyond what the script compares

- spinalis extension: Cervical extension of spinalis rests on Gray's sentence about holding the column upright, carried on into the neck.
- erector_spinae roles: OpenStax calls the erector spinae the main extensor of the spine. The prime mover role is carried only on the longissimus and iliocostalis of the thoracic and lumbar regions, a judgement of ours: the neck slips and the spinalis are small, and their role stays unspecified.
- multifidus_lumborum_muscle origin: Gray's sorts the multifidus origins by region. We give the sacral and lumbar ones to the lumbar part, which is our reading.
- multifidus_lumborum_muscle insertion: Gray's gives one insertion for the whole multifidus. The bone group named for each part is our reading.
- semispinalis_capitis_muscle rotation: Sources conflict: Gray's and OpenStax name opposite sides. A University of Arkansas table, one row for all three semispinalis parts, sides with Gray's, but its site puts a bot check before the page. No copy is saved, so it is not counted and no rotation is recorded.
- semispinalis_capitis_muscle nerve: Loyola gives the dorsal rami. Wikipedia's greater occipital nerve is not used.
- rectus_posterior_minor_capitis_muscle rotation: Loyola says it rotates without a side, so no rotation is recorded.
- obliquus_superior_capitis_muscle insertion: Gray's puts it between the two nuchal lines, Loyola and Wikipedia on the lower line. Gray's is kept, as the areas overlap.
- rectus_posterior_major_capitis_muscle joints: Gray's names no joint. Loyola names the joint between skull and atlas, used for both actions.
- long_rotatores origin: No open source describes the long and short rotators apart well enough, so both take what Gray's says of all rotators.
- medial_posterior_intertransversarii_colli_muscles parts: Gray's does not split the posterior muscles into medial and lateral, so both take the same attachments and nerve.
- dorsal_parts_of_lateral_intertransversarii_lumborum_muscles origin: No saved source describes the dorsal and ventral parts, so they have no attachments.
- anterior_intertransversarii_colli_muscles nerve: Gray's gives the anterior rami for the neck and lateral lumbar ones. Loyola's page gives posterior rami for all. Both are kept in the text.
- trapezius_muscle positions: Gray's draws the head back with both sides and sideways with one when the shoulders are fixed. Both are recorded with the fixed end in the text.
- latissimus_dorsi_muscle positions: Rib raising with the arm fixed is recorded. Hauling the trunk up in climbing moves no joint in our list.
- levator_scapulae positions: Neck bending and turning with the shoulder fixed are recorded from Gray's, with the fixed end in the text.
- serratus_posterior_inferior_muscle respiration: Gray's calls it a muscle of breathing in, because it holds the lower ribs down against the diaphragm. Loyola says it helps breathing out. Both fit the recorded rib depression.
- iliocostalis_lumborum_muscle joints: Gray's speaks of the vertebral column without naming a level. We give each column the spinal levels its attachments span.
- spinalis_thoracis_muscle joints: It starts on the upper two lumbar spines. Its action is recorded on the thoracic spine only, where nearly all of it lies.
- spinalis_capitis_muscle origin: Gray's calls it the inseparable inner part of semispinalis capitis and gives it no origin of its own, so the origin is empty.
- lumbar_part_of_longissimus_thoracis_muscle origin: No source describes this part separately. It takes the common erector origin and the lumbar ends from Gray's account of the lumbar region.

## anterior_intertransversarii_colli_muscles

- origin against Loyola (loyola:intt): agree (vertebrae)
- origin against OpenStax (openstax:m46484:fs-id2080091; openstax:m46484:fs-id1953872): agree (vertebrae)
- insertion against Loyola (loyola:intt): agree (vertebrae)
- action against Loyola (loyola:intt): disagree; both: lateral_flexion; only ours: cervical_spine stabilization
  - Loyola and Gray's give the movement and OpenStax the steadying of the column. Each source gives only part, so both are kept.
- action against OpenStax (openstax:m46484:fs-id2080091; openstax:m46484:fs-id1953872): disagree; both: stabilization; only ours: cervical_spine lateral_flexion
  - Loyola and Gray's give the movement and OpenStax the steadying of the column. Each source gives only part, so both are kept.

## ascending_part_of_trapezius_muscle

- origin against UW (uw:trapezius): agree (vertebrae)
- origin against Loyola (loyola:trap): agree (vertebrae)
- insertion against Loyola (loyola:trap): agree (scapula)
- insertion against Wikipedia (Trapezius, infobox, revision 1392819148): agree (scapula)
- action against UW (uw:trapezius): agree (depression, retraction, upward_rotation)
- action against Loyola (loyola:trap): disagree; both: retraction; only ours: scapulothoracic depression, scapulothoracic upward_rotation; only theirs: lateral_rotation
  - Loyola describes the whole muscle. Its lateral flexion needs a fixed shoulder blade, and its lateral rotation is the same thing as upward rotation.
- action against Wikipedia (Trapezius, infobox, revision 1392819148): disagree; both: depression, retraction; only ours: scapulothoracic upward_rotation
  - Washington gives upward rotation to the upper and lower fibres together, Gray to the middle and lower. Retraction by the lower fibres is Gray's. Kept.

## descending_part_of_trapezius_muscle

- origin against UW (uw:trapezius): agree (occipital, vertebrae)
- origin against Loyola (loyola:trap): agree (occipital, vertebrae)
- insertion against UW (uw:trapezius): agree (clavicle)
- insertion against Loyola (loyola:trap): agree (clavicle)
- insertion against Wikipedia (Trapezius, infobox, revision 1392819148): agree (clavicle)
- action against UW (uw:trapezius): disagree; both: elevation, upward_rotation; only ours: atlanto_occipital extension, atlanto_occipital lateral_flexion, cervical_spine extension, cervical_spine lateral_flexion
  - Upward rotation is Washington's, neck extension is Gray's and OpenStax's. Sources that leave one out add nothing. Kept.
- action against Loyola (loyola:trap): disagree; both: elevation, extension, lateral_flexion; only ours: scapulothoracic upward_rotation; only theirs: lateral_rotation
  - Loyola describes the whole muscle. Its lateral rotation is upward rotation of the shoulder blade, and its neck side bending needs the shoulder blade fixed.
- action against Wikipedia (Trapezius, infobox, revision 1392819148): disagree; both: elevation; only ours: atlanto_occipital extension, atlanto_occipital lateral_flexion, cervical_spine extension, cervical_spine lateral_flexion, scapulothoracic upward_rotation
  - Upward rotation is Washington's, neck extension is Gray's and OpenStax's. Sources that leave one out add nothing. Kept.

## dorsal_parts_of_lateral_intertransversarii_lumborum_muscles

- origin: no second source (ours: nothing)
- insertion: no second source (ours: nothing)
- action against Loyola (loyola:intt): disagree; both: lateral_flexion; only ours: lumbar_spine stabilization
  - Loyola and Gray's give the movement and OpenStax the steadying of the column. Each source gives only part, so both are kept.
- action against OpenStax (openstax:m46484:fs-id1953872; openstax:m46484:fs-id2080091): disagree; both: stabilization; only ours: lumbar_spine lateral_flexion
  - Loyola and Gray's give the movement and OpenStax the steadying of the column. Each source gives only part, so both are kept.

## iliocostalis_colli_muscle

- origin against Loyola (loyola:ili): disagree; only ours: ribs; only theirs: ilium, sacrum, vertebrae
  - Loyola describes the whole column on one page, so its bones are not this segment's. Ours are Gray's for this segment.
- insertion: no second source (ours: vertebrae)
- action against Loyola (loyola:ili): disagree; both: extension, lateral_flexion; only ours: costovertebral elevation
  - Rib raising from above is Gray's. Sources that leave it out add nothing.
- action against OpenStax (openstax:m46484:fs-id2586421; openstax:m46484:fs-id2419122; openstax:m46484:fs-id1953872): disagree; both: extension, lateral_flexion; only ours: costovertebral elevation; only theirs: flexion, ipsilateral_rotation
  - OpenStax says the erector group controls flexion and rotation. Controlling a movement is not clearly producing it, so neither is recorded for this muscle.

## iliocostalis_lumborum_muscle

- origin against Loyola (loyola:ili): agree (ilium, sacrum, vertebrae)
- origin against Wikipedia (Iliocostalis, infobox, revision 1387370557): agree (ilium, sacrum, vertebrae)
- insertion against Loyola (loyola:ili): disagree; both: ribs; only theirs: vertebrae
  - Loyola describes the whole column on one page, so its bones are not this segment's. Ours are Gray's for this segment.
- insertion against Wikipedia (Iliocostalis, infobox, revision 1387370557): agree (ribs)
- action against Loyola (loyola:ili): agree (extension, lateral_flexion)
- action against Wikipedia (Iliocostalis, infobox, revision 1387370557): agree (extension, lateral_flexion)
- action against OpenStax (openstax:m46484:fs-id2586421; openstax:m46484:fs-id2419122; openstax:m46484:fs-id1953872): disagree; both: extension, lateral_flexion; only theirs: flexion, ipsilateral_rotation
  - OpenStax says the erector group as a whole controls flexion and rotation too. Controlling a movement is not clearly producing it, so flexion is left out, and rotation is recorded only where Gray's gives a turn to the same side.

## iliocostalis_thoracis_muscle

- origin against Loyola (loyola:ili): disagree; only ours: ribs; only theirs: ilium, sacrum, vertebrae
  - The page describes the whole column, so its lower origins belong to other segments. Ours are Gray's ribs for this segment.
- origin against Wikipedia (Iliocostalis, infobox, revision 1387370557): disagree; only ours: ribs; only theirs: ilium, sacrum, vertebrae
  - The page describes the whole column, so its lower origins belong to other segments. Ours are Gray's ribs for this segment.
- insertion against Loyola (loyola:ili): agree (ribs, vertebrae)
- insertion against Wikipedia (Iliocostalis, infobox, revision 1387370557): disagree; both: ribs; only ours: vertebrae
  - Wikipedia describes the whole column in one box, so it covers other segments.
- action against Loyola (loyola:ili): agree (extension, lateral_flexion)
- action against Wikipedia (Iliocostalis, infobox, revision 1387370557): agree (extension, lateral_flexion)
- action against OpenStax (openstax:m46484:fs-id2586421; openstax:m46484:fs-id2419122; openstax:m46484:fs-id1953872): disagree; both: extension, lateral_flexion; only theirs: flexion, ipsilateral_rotation
  - OpenStax says the erector group as a whole controls flexion and rotation too. Controlling a movement is not clearly producing it, so flexion is left out, and rotation is recorded only where Gray's gives a turn to the same side.

## interspinales_colli_muscles

- origin against Loyola (loyola:ints): agree (vertebrae)
- origin against OpenStax (openstax:m46484:fs-id2080091; openstax:m46484:fs-id1953872): agree (vertebrae)
- insertion against Loyola (loyola:ints): agree (vertebrae)
- action against Loyola (loyola:ints): disagree; both: extension; only ours: cervical_spine stabilization
  - Loyola and Gray's give the movement and OpenStax the steadying of the column. Each source gives only part, so both are kept.
- action against OpenStax (openstax:m46484:fs-id2080091; openstax:m46484:fs-id1953872): disagree; both: stabilization; only ours: cervical_spine extension
  - Loyola and Gray's give the movement and OpenStax the steadying of the column. Each source gives only part, so both are kept.

## interspinales_lumborum_muscles

- origin against Loyola (loyola:ints): agree (vertebrae)
- origin against OpenStax (openstax:m46484:fs-id2080091; openstax:m46484:fs-id1953872): agree (vertebrae)
- insertion against Loyola (loyola:ints): agree (vertebrae)
- action against Loyola (loyola:ints): disagree; both: extension; only ours: lumbar_spine stabilization
  - Loyola and Gray's give the movement and OpenStax the steadying of the column. Each source gives only part, so both are kept.
- action against OpenStax (openstax:m46484:fs-id2080091; openstax:m46484:fs-id1953872): disagree; both: stabilization; only ours: lumbar_spine extension
  - Loyola and Gray's give the movement and OpenStax the steadying of the column. Each source gives only part, so both are kept.

## interspinales_thoracis_muscles

- origin against Loyola (loyola:ints): agree (vertebrae)
- origin against OpenStax (openstax:m46484:fs-id2080091; openstax:m46484:fs-id1953872): agree (vertebrae)
- insertion against Loyola (loyola:ints): agree (vertebrae)
- action against Loyola (loyola:ints): disagree; both: extension; only ours: thoracic_spine stabilization
  - Loyola and Gray's give the movement and OpenStax the steadying of the column. Each source gives only part, so both are kept.
- action against OpenStax (openstax:m46484:fs-id2080091; openstax:m46484:fs-id1953872): disagree; both: stabilization; only ours: thoracic_spine extension
  - Loyola and Gray's give the movement and OpenStax the steadying of the column. Each source gives only part, so both are kept.

## intertransversarii_thoracis_muscles

- origin against Loyola (loyola:intt): agree (vertebrae)
- origin against OpenStax (openstax:m46484:fs-id2080091; openstax:m46484:fs-id1953872): agree (vertebrae)
- insertion against Loyola (loyola:intt): agree (vertebrae)
- action against Loyola (loyola:intt): disagree; both: lateral_flexion; only ours: thoracic_spine stabilization
  - Loyola and Gray's give the movement and OpenStax the steadying of the column. Each source gives only part, so both are kept.
- action against OpenStax (openstax:m46484:fs-id2080091; openstax:m46484:fs-id1953872): disagree; both: stabilization; only ours: thoracic_spine lateral_flexion
  - Loyola and Gray's give the movement and OpenStax the steadying of the column. Each source gives only part, so both are kept.

## lateral_intertransversarii_lumborum_muscles

- origin against Loyola (loyola:intt): agree (vertebrae)
- origin against OpenStax (openstax:m46484:fs-id2080091; openstax:m46484:fs-id1953872): agree (vertebrae)
- insertion against Loyola (loyola:intt): agree (vertebrae)
- action against Loyola (loyola:intt): disagree; both: lateral_flexion; only ours: lumbar_spine stabilization
  - Loyola and Gray's give the movement and OpenStax the steadying of the column. Each source gives only part, so both are kept.
- action against OpenStax (openstax:m46484:fs-id2080091; openstax:m46484:fs-id1953872): disagree; both: stabilization; only ours: lumbar_spine lateral_flexion
  - Loyola and Gray's give the movement and OpenStax the steadying of the column. Each source gives only part, so both are kept.

## lateral_posterior_intertransversarii_colli_muscles

- origin against Loyola (loyola:intt): agree (vertebrae)
- origin against OpenStax (openstax:m46484:fs-id2080091; openstax:m46484:fs-id1953872): agree (vertebrae)
- insertion against Loyola (loyola:intt): agree (vertebrae)
- action against Loyola (loyola:intt): disagree; both: lateral_flexion; only ours: cervical_spine stabilization
  - Loyola and Gray's give the movement and OpenStax the steadying of the column. Each source gives only part, so both are kept.
- action against OpenStax (openstax:m46484:fs-id2080091; openstax:m46484:fs-id1953872): disagree; both: stabilization; only ours: cervical_spine lateral_flexion
  - Loyola and Gray's give the movement and OpenStax the steadying of the column. Each source gives only part, so both are kept.

## latissimus_dorsi_muscle

- origin against UW (uw:latissimus-dorsi): disagree; both: ilium, ribs, vertebrae; only ours: scapula
  - Gray and Loyola also name the lower tip of the scapula and Gray, Loyola and Washington the iliac crest. Sources that leave one out add nothing.
- origin against Loyola (loyola:lat): disagree; both: ilium, ribs, scapula, vertebrae; only theirs: sacrum
  - Loyola counts the sacral spines as a bony origin. In Gray they are reached through the thoracolumbar fascia, which the record names.
- origin against Wikipedia (Latissimus dorsi muscle, infobox, revision 1387366306): agree (ilium, ribs, scapula, vertebrae)
- origin against OpenStax (openstax:m46495:fs-id2008704; openstax:m46495:fs-id1389703; openstax:m46495:fs-id1234943): disagree; both: ilium, ribs, vertebrae; only ours: scapula
  - Gray and Loyola also name the lower tip of the scapula and Gray, Loyola and Washington the iliac crest. Sources that leave one out add nothing.
- insertion against UW (uw:latissimus-dorsi): agree (humerus)
- insertion against Loyola (loyola:lat): agree (humerus)
- insertion against Wikipedia (Latissimus dorsi muscle, infobox, revision 1387366306): agree (humerus)
- insertion against OpenStax (openstax:m46495:fs-id2008704; openstax:m46495:fs-id1389703; openstax:m46495:fs-id1234943): disagree; only ours: humerus
  - OpenStax names only the tendinous sheet and no bone. The humerus is Gray's and Washington's.
- action against UW (uw:latissimus-dorsi): unread
  - Hauling the body up to the arms in climbing is the same pull with the arm held, which is a position and not recorded as a movement.
- action against UW (uw:latissimus-dorsi): disagree; both: adduction, extension, medial_rotation; only ours: costovertebral elevation
  - OpenStax describes one elbow movement and names no rotation. Adduction and medial rotation are Washington's and Loyola's. Kept.
- action against Loyola (loyola:lat): unread
  - The rib fibres helping forced breathing moves the ribs only with the arm held, so it is not recorded.
- action against Loyola (loyola:lat): disagree; both: adduction, extension, medial_rotation; only ours: costovertebral elevation
  - OpenStax describes one elbow movement and names no rotation. Adduction and medial rotation are Washington's and Loyola's. Kept.
- action against Wikipedia (Latissimus dorsi muscle, infobox, revision 1387366306): unread
  - Turning the trunk when the arm is the fixed end is a position, so it is not recorded.
- action against Wikipedia (Latissimus dorsi muscle, infobox, revision 1387366306): disagree; both: adduction, extension, medial_rotation; only ours: costovertebral elevation
  - OpenStax describes one elbow movement and names no rotation. Adduction and medial rotation are Washington's and Loyola's. Kept.
- action against OpenStax (openstax:m46495:fs-id2008704; openstax:m46495:fs-id1389703; openstax:m46495:fs-id1234943): disagree; both: glenohumeral extension; only ours: costovertebral elevation, glenohumeral adduction, glenohumeral medial_rotation
  - OpenStax describes one elbow movement and names no rotation. Adduction and medial rotation are Washington's and Loyola's. Kept.

## levator_scapulae

- origin against UW (uw:levator-scapulae): agree (vertebrae)
- origin against Loyola (loyola:ls): agree (vertebrae)
- origin against Wikipedia (Levator scapulae muscle, infobox, revision 1381764154): agree (vertebrae)
- insertion against UW (uw:levator-scapulae): agree (scapula)
- insertion against Loyola (loyola:ls): agree (scapula)
- insertion against Wikipedia (Levator scapulae muscle, infobox, revision 1381764154): agree (scapula)
- action against UW (uw:levator-scapulae): disagree; both: elevation; only ours: cervical_spine ipsilateral_rotation, cervical_spine lateral_flexion, scapulothoracic downward_rotation
  - Neck bending and turning with the shoulder fixed are Gray's. Sources that leave them out add nothing.
- action against Loyola (loyola:ls): unread
  - Raising the inner border of the shoulder blade is the elevation and downward rotation already recorded.
- action against Wikipedia (Levator scapulae muscle, infobox, revision 1381764154): disagree; both: downward_rotation, elevation; only ours: cervical_spine ipsilateral_rotation, cervical_spine lateral_flexion
  - Neck bending and turning with the shoulder fixed are Gray's. Sources that leave them out add nothing.

## long_rotatores

- origin against Loyola (loyola:rota): agree (vertebrae)
- insertion against Loyola (loyola:rota): agree (vertebrae)
- action against Loyola (loyola:rota): unread
  - Loyola says it turns the spine without a side. The side recorded is Gray's.

## longissimus_capitis_muscle

- origin against Loyola (loyola:long): agree (vertebrae)
- origin against Wikipedia (Longissimus, infobox, revision 1387370582): agree (vertebrae)
- origin against OpenStax (openstax:m46484:fs-id2586421; openstax:m46484:fs-id2419122; openstax:m46484:fs-id1953872; openstax:m46484:tbl-ch11_05; openstax:m46484:fs-id1917122): agree (vertebrae)
- insertion against Loyola (loyola:long): disagree; only ours: temporal; only theirs: vertebrae
  - The page describes the column in general, running between vertebrae. Gray's gives this muscle's own end on the temporal bone.
- insertion against Wikipedia (Longissimus, infobox, revision 1387370582): disagree; only ours: temporal; only theirs: vertebrae
  - The page describes the column in general, running between vertebrae. Gray's gives this muscle's own end on the temporal bone.
- insertion against OpenStax (openstax:m46484:fs-id2586421; openstax:m46484:fs-id2419122; openstax:m46484:fs-id1953872; openstax:m46484:tbl-ch11_05; openstax:m46484:fs-id1917122): agree (temporal)
- action against Loyola (loyola:long): disagree; both: extension; only ours: atlanto_occipital ipsilateral_rotation, atlanto_occipital lateral_flexion, cervical_spine ipsilateral_rotation, cervical_spine lateral_flexion
  - Side bending and turning to the same side are Gray's and OpenStax's. Kept.
- action against Wikipedia (Longissimus, infobox, revision 1387370582): disagree; both: extension; only ours: atlanto_occipital ipsilateral_rotation, atlanto_occipital lateral_flexion, cervical_spine ipsilateral_rotation, cervical_spine lateral_flexion; only theirs: flexion
  - Wikipedia's infobox words side bending as flexing to one side, which the reader takes for forward flexion.
- action against OpenStax (openstax:m46484:fs-id2586421; openstax:m46484:fs-id2419122; openstax:m46484:fs-id1953872; openstax:m46484:tbl-ch11_05; openstax:m46484:fs-id1917122): disagree; both: extension, ipsilateral_rotation, lateral_flexion; only theirs: flexion
  - OpenStax's flexion comes from the group statement about control, which is not recorded as producing it.

## longissimus_colli_muscle

- origin against Loyola (loyola:long): agree (vertebrae)
- insertion against Loyola (loyola:long): agree (vertebrae)
- action against Loyola (loyola:long): agree (extension)
- action against OpenStax (openstax:m46484:fs-id2586421; openstax:m46484:fs-id2419122; openstax:m46484:fs-id1953872): disagree; both: extension; only theirs: flexion, ipsilateral_rotation, lateral_flexion
  - OpenStax says the erector group as a whole controls bending forward and sideways and turning. Controlling a movement is not clearly producing it, and no passage gives this muscle side bending itself, so none of those is recorded.

## longissimus_thoracis_muscle

- origin against Loyola (loyola:long): disagree; both: vertebrae; only ours: ilium, sacrum
  - Loyola describes the whole column on one page, so its bones are not this segment's. Ours are Gray's for this segment.
- origin against Wikipedia (Longissimus, infobox, revision 1387370582): disagree; both: vertebrae; only ours: ilium, sacrum
  - Loyola describes the whole column on one page, so its bones are not this segment's. Ours are Gray's for this segment.
- insertion against Loyola (loyola:long): disagree; both: vertebrae; only ours: ribs
  - Loyola describes the whole column on one page, so its bones are not this segment's. Ours are Gray's for this segment.
- insertion against Wikipedia (Longissimus, infobox, revision 1387370582): disagree; both: vertebrae; only ours: ribs
  - Loyola describes the whole column on one page, so its bones are not this segment's. Ours are Gray's for this segment.
- action against Loyola (loyola:long): disagree; both: extension; only ours: lumbar_spine lateral_flexion, thoracic_spine lateral_flexion
  - Side bending is Gray's and Loyola's. Sources that leave it out add nothing.
- action against Wikipedia (Longissimus, infobox, revision 1387370582): disagree; both: extension; only ours: lumbar_spine lateral_flexion, thoracic_spine lateral_flexion; only theirs: flexion
  - Wikipedia's infobox words side bending as flexing to one side, which the reader takes for forward flexion.
- action against OpenStax (openstax:m46484:fs-id2586421; openstax:m46484:fs-id2419122; openstax:m46484:fs-id1953872): disagree; both: extension, lateral_flexion; only theirs: flexion, ipsilateral_rotation
  - OpenStax says the erector group as a whole controls flexion and rotation too. Controlling a movement is not clearly producing it, so flexion is left out, and rotation is recorded only where Gray's gives a turn to the same side.

## lumbar_part_of_longissimus_thoracis_muscle

- origin against Loyola (loyola:long): disagree; both: vertebrae; only ours: ilium, sacrum
  - Loyola describes the whole column on one page, so its bones are not this segment's. Ours are Gray's for this segment.
- origin against Wikipedia (Longissimus, infobox, revision 1387370582): disagree; both: vertebrae; only ours: ilium, sacrum
  - Loyola describes the whole column on one page, so its bones are not this segment's. Ours are Gray's for this segment.
- insertion against Loyola (loyola:long): agree (vertebrae)
- insertion against Wikipedia (Longissimus, infobox, revision 1387370582): agree (vertebrae)
- action against Loyola (loyola:long): disagree; both: extension; only ours: lumbar_spine lateral_flexion
  - Side bending is Gray's and Loyola's. Sources that leave it out add nothing.
- action against Wikipedia (Longissimus, infobox, revision 1387370582): disagree; both: extension; only ours: lumbar_spine lateral_flexion; only theirs: flexion
  - Wikipedia's infobox words side bending as flexing to one side, which the reader takes for forward flexion.
- action against OpenStax (openstax:m46484:fs-id2586421; openstax:m46484:fs-id2419122; openstax:m46484:fs-id1953872): disagree; both: extension, lateral_flexion; only theirs: flexion, ipsilateral_rotation
  - OpenStax says the erector group as a whole controls flexion and rotation too. Controlling a movement is not clearly producing it, so flexion is left out, and rotation is recorded only where Gray's gives a turn to the same side.

## medial_intertransversarii_lumborum_muscles

- origin against Loyola (loyola:intt): agree (vertebrae)
- origin against OpenStax (openstax:m46484:fs-id2080091; openstax:m46484:fs-id1953872): agree (vertebrae)
- insertion against Loyola (loyola:intt): agree (vertebrae)
- action against Loyola (loyola:intt): disagree; both: lateral_flexion; only ours: lumbar_spine stabilization
  - Loyola and Gray's give the movement and OpenStax the steadying of the column. Each source gives only part, so both are kept.
- action against OpenStax (openstax:m46484:fs-id2080091; openstax:m46484:fs-id1953872): disagree; both: stabilization; only ours: lumbar_spine lateral_flexion
  - Loyola and Gray's give the movement and OpenStax the steadying of the column. Each source gives only part, so both are kept.

## medial_posterior_intertransversarii_colli_muscles

- origin against Loyola (loyola:intt): agree (vertebrae)
- origin against OpenStax (openstax:m46484:fs-id2080091; openstax:m46484:fs-id1953872): agree (vertebrae)
- insertion against Loyola (loyola:intt): agree (vertebrae)
- action against Loyola (loyola:intt): disagree; both: lateral_flexion; only ours: cervical_spine stabilization
  - Loyola and Gray's give the movement and OpenStax the steadying of the column. Each source gives only part, so both are kept.
- action against OpenStax (openstax:m46484:fs-id2080091; openstax:m46484:fs-id1953872): disagree; both: stabilization; only ours: cervical_spine lateral_flexion
  - Loyola and Gray's give the movement and OpenStax the steadying of the column. Each source gives only part, so both are kept.

## multifidus_colli_muscle

- origin against Loyola (loyola:mult): agree (vertebrae)
- insertion against Loyola (loyola:mult): agree (vertebrae)
- action against Loyola (loyola:mult): disagree; both: extension; only ours: cervical_spine contralateral_rotation
  - Turning to the opposite side is Gray's. Loyola names only extension.

## multifidus_lumborum_muscle

- origin against Loyola (loyola:mult): disagree; both: vertebrae; only ours: ilium, sacrum
  - Loyola speaks only of the laminae for the whole muscle. The sacrum and ilium are Gray's for the lowest fibres.
- insertion against Loyola (loyola:mult): agree (vertebrae)
- action against Loyola (loyola:mult): disagree; both: extension; only ours: lumbar_spine contralateral_rotation, lumbar_spine lateral_flexion
  - Turning to the opposite side is Gray's and side bending is OpenStax's. Each source gives only part.
- action against OpenStax (openstax:m46484:fs-id2808964; openstax:m46484:fs-id1953872): disagree; both: extension, lateral_flexion; only ours: lumbar_spine contralateral_rotation
  - Turning to the opposite side is Gray's and side bending is OpenStax's. Each source gives only part.

## multifidus_thoracis_muscle

- origin against Loyola (loyola:mult): agree (vertebrae)
- insertion against Loyola (loyola:mult): agree (vertebrae)
- action against Loyola (loyola:mult): disagree; both: extension; only ours: thoracic_spine contralateral_rotation
  - Turning to the opposite side is Gray's. Loyola names only extension.

## obliquus_inferior_capitis_muscle

- origin against Loyola (loyola:obci): agree (vertebrae)
- origin against Wikipedia (Obliquus capitis inferior muscle, infobox, revision 1354035125): agree (vertebrae)
- insertion against Loyola (loyola:obci): agree (vertebrae)
- insertion against Wikipedia (Obliquus capitis inferior muscle, infobox, revision 1354035125): agree (vertebrae)
- action against Loyola (loyola:obci): unread
  - Turning at the joint between atlas and axis, the rotation we record on the neck with Gray's side.
- action against Wikipedia (Obliquus capitis inferior muscle, infobox, revision 1354035125): unread
  - Means turning the head and neck, recorded as rotation to the same side.

## obliquus_superior_capitis_muscle

- origin against Loyola (loyola:obcs): agree (vertebrae)
- origin against Wikipedia (Obliquus capitis superior muscle, infobox, revision 1387367511): agree (vertebrae)
- insertion against Loyola (loyola:obcs): agree (occipital)
- insertion against Wikipedia (Obliquus capitis superior muscle, infobox, revision 1387367511): agree (occipital)
- action against Loyola (loyola:obcs): disagree; both: lateral_flexion; only ours: atlanto_occipital extension
  - Extension is Gray's and side bending is Gray's and Loyola's. Kept.
- action against Wikipedia (Obliquus capitis superior muscle, infobox, revision 1387367511): disagree; both: extension; only ours: atlanto_occipital lateral_flexion; only theirs: flexion
  - Its wording for bending the head to one side is read as forward flexion. No source says it flexes forward.

## rectus_posterior_major_capitis_muscle

- origin against Loyola (loyola:rpmj): agree (vertebrae)
- origin against Wikipedia (Rectus capitis posterior major muscle, infobox, revision 1387369253): agree (vertebrae)
- insertion against Loyola (loyola:rpmj): agree (occipital)
- insertion against Wikipedia (Rectus capitis posterior major muscle, infobox, revision 1387369253): agree (occipital)
- action against Loyola (loyola:rpmj): disagree; both: extension; only ours: atlanto_occipital ipsilateral_rotation
  - Turning to the same side is Gray's and Loyola's. Kept.
- action against Wikipedia (Rectus capitis posterior major muscle, infobox, revision 1387369253): disagree; both: extension, ipsilateral_rotation; only theirs: lateral_rotation
  - The reader takes turning to the same side for an outward limb rotation. It agrees with ours.

## rectus_posterior_minor_capitis_muscle

- origin against Loyola (loyola:rpmn): agree (vertebrae)
- origin against Wikipedia (Rectus capitis posterior minor muscle, infobox, revision 1387369265): agree (vertebrae)
- insertion against Loyola (loyola:rpmn): agree (occipital)
- insertion against Wikipedia (Rectus capitis posterior minor muscle, infobox, revision 1387369265): agree (occipital)
- action against Loyola (loyola:rpmn): agree (extension)
- action against Wikipedia (Rectus capitis posterior minor muscle, infobox, revision 1387369265): agree (extension)

## rhomboid_major_muscle

- origin against UW (uw:rhomboid-major-and-minor): agree (vertebrae)
- origin against Loyola (loyola:rhmj): disagree; both: vertebrae; only theirs: scapula
  - The scapula is a false reading of the supraspinous ligaments, which run over the spine tips.
- origin against Wikipedia (Rhomboid major muscle, infobox, revision 1349920065): agree (vertebrae)
- origin against OpenStax (openstax:m46495:tbl-ch11_08; openstax:m46495:fs-id2129930; openstax:m46495:fs-id1389703; openstax:m46495:fs-id2162081): agree (vertebrae)
- insertion against UW (uw:rhomboid-major-and-minor): agree (scapula)
- insertion against Loyola (loyola:rhmj): agree (scapula)
- insertion against Wikipedia (Rhomboid major muscle, infobox, revision 1349920065): agree (scapula)
- insertion against OpenStax (openstax:m46495:tbl-ch11_08; openstax:m46495:fs-id2129930; openstax:m46495:fs-id1389703; openstax:m46495:fs-id2162081): agree (scapula)
- action against Loyola (loyola:rhmj): disagree; both: downward_rotation, retraction; only ours: scapulothoracic stabilization
  - Downward rotation and fixing the shoulder blade are Washington's. Loyola words the rotation as a return to rest.
- action against Wikipedia (Rhomboid major muscle, infobox, revision 1349920065): disagree; both: downward_rotation, retraction, stabilization; only theirs: depression
  - Depression is a false reading: the words are about tipping the shoulder socket downward, which is downward rotation.
- action against OpenStax (openstax:m46495:tbl-ch11_08; openstax:m46495:fs-id2129930; openstax:m46495:fs-id1389703; openstax:m46495:fs-id2162081): agree (scapulothoracic downward_rotation, scapulothoracic retraction, scapulothoracic stabilization)

## rhomboid_minor_muscle

- origin against UW (uw:rhomboid-major-and-minor): agree (vertebrae)
- origin against Loyola (loyola:rhmn): agree (vertebrae)
- origin against Wikipedia (Rhomboid minor muscle, infobox, revision 1380886856): agree (vertebrae)
- origin against OpenStax (openstax:m46495:tbl-ch11_08; openstax:m46495:fs-id2129930; openstax:m46495:fs-id1389703): agree (vertebrae)
- insertion against UW (uw:rhomboid-major-and-minor): agree (scapula)
- insertion against Loyola (loyola:rhmn): agree (scapula)
- insertion against Wikipedia (Rhomboid minor muscle, infobox, revision 1380886856): agree (scapula)
- insertion against OpenStax (openstax:m46495:tbl-ch11_08; openstax:m46495:fs-id2129930; openstax:m46495:fs-id1389703): agree (scapula)
- action against Loyola (loyola:rhmn): disagree; both: downward_rotation, retraction; only ours: scapulothoracic stabilization
  - Downward rotation and fixing the shoulder blade are Washington's and OpenStax's. Kept.
- action against Wikipedia (Rhomboid minor muscle, infobox, revision 1380886856): disagree; both: retraction, stabilization; only ours: scapulothoracic downward_rotation
  - Downward rotation and fixing the shoulder blade are Washington's and OpenStax's. Kept.
- action against OpenStax (openstax:m46495:tbl-ch11_08; openstax:m46495:fs-id2129930; openstax:m46495:fs-id1389703): agree (scapulothoracic downward_rotation, scapulothoracic retraction, scapulothoracic stabilization)

## rotatores_thoracis

- origin against Loyola (loyola:rota): agree (vertebrae)
- insertion against Loyola (loyola:rota): agree (vertebrae)
- action against Loyola (loyola:rota): unread
  - Loyola says it turns the spine without a side. The side recorded is Gray's.

## semispinalis_capitis_muscle

- origin against Loyola (loyola:ssps): agree (vertebrae)
- origin against OpenStax (openstax:m46484:tbl-ch11_05; openstax:m46484:fs-id1917122; openstax:m46484:fs-id2808964; openstax:m46484:fs-id1953872): agree (vertebrae)
- insertion against Loyola (loyola:ssps): disagree; both: occipital; only theirs: vertebrae
  - Loyola's page covers the whole group and notes only this muscle reaches the skull, as recorded.
- insertion against OpenStax (openstax:m46484:tbl-ch11_05; openstax:m46484:fs-id1917122; openstax:m46484:fs-id2808964; openstax:m46484:fs-id1953872): agree (occipital)
- action against Loyola (loyola:ssps): agree (extension, lateral_flexion)
- action against OpenStax (openstax:m46484:tbl-ch11_05; openstax:m46484:fs-id1917122; openstax:m46484:fs-id2808964; openstax:m46484:fs-id1953872): disagree; both: extension, lateral_flexion; only theirs: ipsilateral_rotation
  - OpenStax says the head turns to the same side, Gray's the opposite. The table repeats the splenius wording, so neither side is recorded until a page settles it.

## semispinalis_colli_muscle

- origin against Loyola (loyola:ssps): agree (vertebrae)
- insertion against Loyola (loyola:ssps): disagree; both: vertebrae; only theirs: occipital
  - The occiput on Loyola's group page belongs only to semispinalis capitis.
- action against Loyola (loyola:ssps): disagree; both: extension, lateral_flexion; only ours: cervical_spine contralateral_rotation
  - Turning to the opposite side is Gray's. Loyola names none.

## semispinalis_thoracis_muscle

- origin against Loyola (loyola:ssps): agree (vertebrae)
- insertion against Loyola (loyola:ssps): disagree; both: vertebrae; only theirs: occipital
  - The occiput on Loyola's group page belongs only to semispinalis capitis.
- action against Loyola (loyola:ssps): disagree; both: extension, lateral_flexion; only ours: thoracic_spine contralateral_rotation
  - Turning to the opposite side is Gray's. Loyola names none.

## serratus_posterior_inferior_muscle

- origin against Loyola (loyola:spi): disagree; both: vertebrae; only theirs: scapula
  - The supraspinous ligament runs over the vertebral spines; the shoulder blade is not meant.
- origin against Wikipedia (Serratus posterior inferior muscle, infobox, revision 1387369423): agree (vertebrae)
- insertion against Loyola (loyola:spi): agree (ribs)
- insertion against Wikipedia (Serratus posterior inferior muscle, infobox, revision 1387369423): agree (ribs)
- action against Loyola (loyola:spi): unread
  - Helping forced breathing out is an effect. The movement behind it, pulling the ribs down, is recorded from Gray's.
- action against Wikipedia (Serratus posterior inferior muscle, infobox, revision 1387369423): disagree; both: depression; only ours: costovertebral stabilization
  - Holding the lowest ribs still is Gray's. Sources that leave it out add nothing.

## serratus_posterior_superior_muscle

- origin against Loyola (loyola:sps): disagree; both: vertebrae; only theirs: scapula
  - The scapula is a false reading of the supraspinous ligaments, which run over the spine tips.
- origin against Wikipedia (Serratus posterior superior muscle, infobox, revision 1387369431): agree (vertebrae)
- insertion against Loyola (loyola:sps): agree (ribs)
- insertion against Wikipedia (Serratus posterior superior muscle, infobox, revision 1387369431): agree (ribs)
- action against Loyola (loyola:sps): unread
  - Helping forced breathing in is an effect. The movement behind it, raising the ribs, is recorded from Gray's.
- action against Wikipedia (Serratus posterior superior muscle, infobox, revision 1387369431): agree (elevation)

## short_rotatores

- origin against Loyola (loyola:rota): agree (vertebrae)
- insertion against Loyola (loyola:rota): agree (vertebrae)
- action against Loyola (loyola:rota): unread
  - Loyola says it turns the spine without a side. The side recorded is Gray's.

## spinalis_capitis_muscle

- origin: no second source (ours: nothing)
- insertion against Loyola (loyola:spin): disagree; only ours: occipital; only theirs: vertebrae
  - The page describes the spinalis column in general, spine to spine. Gray's places this muscle's end on the occiput.
- insertion against Wikipedia (Spinalis, infobox, revision 1387370572): disagree; only ours: occipital; only theirs: vertebrae
  - The page describes the spinalis column in general, spine to spine. Gray's places this muscle's end on the occiput.
- action against Loyola (loyola:spin): disagree; both: lateral_flexion; only ours: cervical_spine extension
  - Extension is Gray's and side bending is Loyola's. Each source gives only part.
- action against Wikipedia (Spinalis, infobox, revision 1387370572): disagree; both: extension; only ours: cervical_spine lateral_flexion; only theirs: flexion
  - Wikipedia's infobox words side bending as flexing to one side, which the reader takes for forward flexion.
- action against OpenStax (openstax:m46484:fs-id2586421; openstax:m46484:fs-id2419122; openstax:m46484:fs-id1953872): disagree; both: extension, lateral_flexion; only theirs: flexion, ipsilateral_rotation
  - OpenStax says the erector group controls flexion and rotation. Controlling a movement is not clearly producing it, so neither is recorded for this muscle.

## spinalis_colli_muscle

- origin against Loyola (loyola:spin): agree (vertebrae)
- origin against Wikipedia (Spinalis, infobox, revision 1387370572): agree (vertebrae)
- insertion against Loyola (loyola:spin): agree (vertebrae)
- insertion against Wikipedia (Spinalis, infobox, revision 1387370572): agree (vertebrae)
- action against Loyola (loyola:spin): disagree; both: lateral_flexion; only ours: cervical_spine extension
  - Extension is Gray's and side bending is Loyola's. Each source gives only part.
- action against Wikipedia (Spinalis, infobox, revision 1387370572): disagree; both: extension; only ours: cervical_spine lateral_flexion; only theirs: flexion
  - Wikipedia's infobox words side bending as flexing to one side, which the reader takes for forward flexion.
- action against OpenStax (openstax:m46484:fs-id2586421; openstax:m46484:fs-id2419122; openstax:m46484:fs-id1953872): disagree; both: extension, lateral_flexion; only theirs: flexion, ipsilateral_rotation
  - OpenStax says the erector group controls flexion and rotation. Controlling a movement is not clearly producing it, so neither is recorded for this muscle.

## spinalis_thoracis_muscle

- origin against Loyola (loyola:spin): agree (vertebrae)
- origin against Wikipedia (Spinalis, infobox, revision 1387370572): agree (vertebrae)
- insertion against Loyola (loyola:spin): agree (vertebrae)
- insertion against Wikipedia (Spinalis, infobox, revision 1387370572): agree (vertebrae)
- action against Loyola (loyola:spin): disagree; both: lateral_flexion; only ours: thoracic_spine extension
  - Extension is Gray's. Loyola names only side bending.
- action against Wikipedia (Spinalis, infobox, revision 1387370572): disagree; both: extension; only ours: thoracic_spine lateral_flexion; only theirs: flexion
  - Wikipedia's infobox words side bending as flexing to one side, which the reader takes for forward flexion.
- action against OpenStax (openstax:m46484:fs-id2586421; openstax:m46484:fs-id2419122; openstax:m46484:fs-id1953872): disagree; both: extension, lateral_flexion; only theirs: flexion, ipsilateral_rotation
  - OpenStax says the erector group controls flexion and rotation. Controlling a movement is not clearly producing it, so neither is recorded for this muscle.

## splenius_capitis_muscle

- origin against Loyola (loyola:spca): disagree; both: vertebrae; only theirs: scapula
  - The scapula is a false reading of the supraspinous ligaments.
- origin against Wikipedia (Splenius capitis muscle, infobox, revision 1387369236): agree (vertebrae)
- origin against OpenStax (openstax:m46484:tbl-ch11_05; openstax:m46484:fs-id1489644; openstax:m46484:fs-id1953872; openstax:m46484:fs-id1917122): agree (vertebrae)
- insertion against Loyola (loyola:spca): disagree; both: occipital; only ours: temporal
  - Loyola names only the occiput. Gray's also gives the temporal bone's mastoid process.
- insertion against Wikipedia (Splenius capitis muscle, infobox, revision 1387369236): agree (occipital, temporal)
- insertion against OpenStax (openstax:m46484:tbl-ch11_05; openstax:m46484:fs-id1489644; openstax:m46484:fs-id1953872; openstax:m46484:fs-id1917122): agree (occipital, temporal)
- action against Loyola (loyola:spca): disagree; both: extension; only ours: atlanto_occipital ipsilateral_rotation, atlanto_occipital lateral_flexion, cervical_spine ipsilateral_rotation, cervical_spine lateral_flexion
  - Loyola says it rotates without naming a side, so the direction is Gray's.
- action against Wikipedia (Splenius capitis muscle, infobox, revision 1387369236): disagree; both: extension, lateral_flexion; only ours: atlanto_occipital ipsilateral_rotation, cervical_spine ipsilateral_rotation
  - Side bending and turning the head to the same side are Gray's and OpenStax's. Sources that leave one out add nothing.
- action against OpenStax (openstax:m46484:tbl-ch11_05; openstax:m46484:fs-id1489644; openstax:m46484:fs-id1953872; openstax:m46484:fs-id1917122): agree (extension, ipsilateral_rotation, lateral_flexion)

## splenius_colli_muscle

- origin against Loyola (loyola:spce): disagree; both: vertebrae; only theirs: scapula
  - The scapula is a false reading of the supraspinous ligaments.
- origin against Wikipedia (Splenius cervicis muscle, infobox, revision 1350050737): agree (vertebrae)
- insertion against Loyola (loyola:spce): agree (vertebrae)
- insertion against Wikipedia (Splenius cervicis muscle, infobox, revision 1350050737): agree (vertebrae)
- action against Loyola (loyola:spce): disagree; both: extension; only ours: cervical_spine ipsilateral_rotation, cervical_spine lateral_flexion
  - Loyola says it rotates without naming a side, so the direction is Gray's.
- action against Wikipedia (Splenius cervicis muscle, infobox, revision 1350050737): agree (extension, ipsilateral_rotation, lateral_flexion)
- action against OpenStax (openstax:m46484:fs-id1489644; openstax:m46484:fs-id1953872): disagree; both: extension, lateral_flexion; only ours: cervical_spine ipsilateral_rotation
  - Turning to the same side is Gray's. OpenStax speaks of rotation without a side.

## transverse_part_of_trapezius_muscle

- origin against UW (uw:trapezius): agree (vertebrae)
- origin against Loyola (loyola:trap): agree (vertebrae)
- insertion against Loyola (loyola:trap): agree (scapula)
- insertion against Wikipedia (Trapezius, infobox, revision 1392819148): agree (scapula)
- action against UW (uw:trapezius): agree (retraction, upward_rotation)
- action against Loyola (loyola:trap): disagree; both: retraction; only ours: scapulothoracic upward_rotation; only theirs: lateral_rotation
  - Loyola describes the whole muscle. Its lateral flexion needs a fixed shoulder blade, and its lateral rotation is the same thing as upward rotation.
- action against Wikipedia (Trapezius, infobox, revision 1392819148): disagree; both: retraction; only ours: scapulothoracic upward_rotation
  - Upward rotation by the middle fibres is Gray's. Washington and Wikipedia do not give it to them. Kept.

## trapezius_muscle

- origin against UW (uw:trapezius): agree (occipital, vertebrae)
- origin against Loyola (loyola:trap): disagree; both: occipital, vertebrae; only theirs: scapula
  - The scapula is a false reading: the reader takes the ligament over the spine tips for part of the shoulder blade. Loyola's origins are the skull, nuchal ligament and spinous processes, as ours.
- origin against Wikipedia (Trapezius, infobox, revision 1392819148): agree (occipital, vertebrae)
- insertion against UW (uw:trapezius): agree (clavicle, scapula)
- insertion against Loyola (loyola:trap): agree (clavicle, scapula)
- insertion against Wikipedia (Trapezius, infobox, revision 1392819148): agree (clavicle, scapula)
- insertion against OpenStax (openstax:m46495:tbl-ch11_08; openstax:m46495:fs-id1234943): agree (clavicle, scapula)
- action against UW (uw:trapezius): disagree; both: depression, elevation, retraction, upward_rotation; only ours: atlanto_occipital extension, atlanto_occipital lateral_flexion, cervical_spine extension, cervical_spine lateral_flexion
  - Every source gives only some of these movements. Upward rotation is Washington's and Gray's, neck extension is Gray's and OpenStax's, depression is Washington's. Kept.
- action against Loyola (loyola:trap): disagree; both: elevation, extension, lateral_flexion, retraction; only ours: scapulothoracic depression, scapulothoracic upward_rotation; only theirs: lateral_rotation
  - Loyola's lateral rotation is its word for turning the shoulder blade upward, which we record as upward rotation. Its side bending of the neck holds only with the shoulder blade fixed.
- action against Wikipedia (Trapezius, infobox, revision 1392819148): disagree; both: depression, elevation, retraction; only ours: atlanto_occipital extension, atlanto_occipital lateral_flexion, cervical_spine extension, cervical_spine lateral_flexion, scapulothoracic upward_rotation
  - Every source gives only some of these movements. Upward rotation is Washington's and Gray's, neck extension is Gray's and OpenStax's, depression is Washington's. Kept.
- action against OpenStax (openstax:m46495:tbl-ch11_08; openstax:m46495:fs-id1234943): disagree; both: cervical_spine extension, scapulothoracic depression, scapulothoracic elevation, scapulothoracic retraction; only ours: atlanto_occipital extension, atlanto_occipital lateral_flexion, cervical_spine lateral_flexion, scapulothoracic upward_rotation
  - OpenStax does not give upward rotation and says the shoulder blade rotates downward. Washington, Gray and Wikipedia say upward, so OpenStax's downward rotation is left out.

## ventral_parts_of_lateral_intertransversarii_lumborum_muscles

- origin: no second source (ours: nothing)
- insertion: no second source (ours: nothing)
- action against Loyola (loyola:intt): disagree; both: lateral_flexion; only ours: lumbar_spine stabilization
  - Loyola and Gray's give the movement and OpenStax the steadying of the column. Each source gives only part, so both are kept.
- action against OpenStax (openstax:m46484:fs-id1953872; openstax:m46484:fs-id2080091): disagree; both: stabilization; only ours: lumbar_spine lateral_flexion
  - Loyola and Gray's give the movement and OpenStax the steadying of the column. Each source gives only part, so both are kept.
