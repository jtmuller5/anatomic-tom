# Cross-check: leg

Written by `tools/crosscheck.py`. Bones and movements are compared, not landmarks, nerves or roles.

| Comparison | Count |
|---|---|
| agree | 112 |
| disagree | 34 |
| unread | 10 |
| no second source | 0 |

## Seen by reading, beyond what the script compares

- gastrocnemius_muscle positions: Gray's bends the femur on the tibia when the foot is fixed; Loyola gives knee flexion without condition.
- popliteus_muscle positions: Gray's inward turning with a bent knee is position bound; Washington gives it plainly.
- flexor_hallucis_longus supination: Washington says it helps supinate the ankle; supination is not a movement of these joints in our list, so it is left out.
- leg nerves: Washington's levels where it gives them, else Loyola's.
- calf roles: Gray's calls the calf muscles the chief movers of the ankle; recorded for gastrocnemius and soleus.
- toe and great toe joints: Gray's speaks of the phalanges, all of them, so the long toe muscles move both the joint at the base of the toe (the first row, gray:230:19603) and the joints further out.
- tibialis_anterior_muscle training_areas: No training area fits: calf training works the muscles behind the shin, while this one lifts the foot.
- extensor_hallucis_longus sole turning: Sources count: inward 1 (Loyola), outward 0; Washington, Gray's and OpenStax are silent and Wikipedia allows both. Inward is recorded.
- popliteus_muscle rotation: No real conflict. Washington, Gray's and Loyola count 3 for one movement, inward turning of the shin, which Loyola describes from the thigh bone turning outward with the foot planted. Wikipedia gives both frames and OpenStax names no direction.

## extensor_digitorum_longus

- origin against UW (uw:extensor-digitorum-longus): agree (fibula, tibia)
- origin against Loyola (loyola:exdl): disagree; both: fibula; only ours: tibia
  - Gray's and Washington add the tibia; Loyola says less.
- origin against Wikipedia (Extensor digitorum longus muscle, infobox, revision 1380884194): agree (fibula, tibia)
- origin against OpenStax (openstax:m46482:fs-id2415928; openstax:m46482:fs-id2980597): agree (fibula, tibia)
- insertion against Loyola (loyola:exdl): agree (phalanges)
- insertion against Wikipedia (Extensor digitorum longus muscle, infobox, revision 1380884194): unread
  - Names a surface without a bone; the bones are in our record.
- insertion against Wikipedia (Extensor digitorum longus muscle, infobox, revision 1380884194): agree (phalanges)
- action against UW (uw:extensor-digitorum-longus): agree (dorsiflexion, extension)
- action against Loyola (loyola:exdl): disagree; both: extension; only ours: ankle dorsiflexion
  - Loyola writes extends for lifting the foot; our ankle entry is Washington's dorsiflexion.
- action against Wikipedia (Extensor digitorum longus muscle, infobox, revision 1380884194): agree (dorsiflexion, extension)
- action against OpenStax (openstax:m46482:fs-id2415928; openstax:m46482:fs-id2980597): agree (dorsiflexion, extension)

## extensor_hallucis_longus

- origin against UW (uw:extensor-hallucis-longus): agree (fibula)
- origin against Loyola (loyola:exhl): agree (fibula)
- origin against Wikipedia (Extensor hallucis longus muscle, infobox, revision 1380879008): agree (fibula)
- origin against OpenStax (openstax:m46482:fs-id2980597): agree (fibula)
- insertion against UW (uw:extensor-hallucis-longus): agree (phalanges)
- insertion against Loyola (loyola:exhl): agree (phalanges)
- insertion against Wikipedia (Extensor hallucis longus muscle, infobox, revision 1380879008): agree (phalanges)
- action against UW (uw:extensor-hallucis-longus): disagree; both: dorsiflexion, extension; only ours: subtalar inversion
  - Loyola alone adds turning the sole inward; the others say less.
- action against Loyola (loyola:exhl): disagree; both: extension, inversion; only ours: ankle dorsiflexion
  - Loyola writes extends for lifting the foot, which Washington calls dorsiflexion.
- action against Wikipedia (Extensor hallucis longus muscle, infobox, revision 1380879008): disagree; both: dorsiflexion, extension, inversion; only theirs: eversion
  - Wikipedia calls it a weak turner of the sole both ways; the script reads only the outward word.
- action against OpenStax (openstax:m46482:fs-id2980597): disagree; both: dorsiflexion, extension; only ours: subtalar inversion
  - Loyola alone adds turning the sole inward; the others say less.

## fibularis_brevis_muscle

- origin against UW (uw:peroneus-brevis): agree (fibula)
- origin against Loyola (loyola:perb): agree (fibula)
- origin against Wikipedia (Fibularis brevis, infobox, revision 1388697834): agree (fibula)
- insertion against UW (uw:peroneus-brevis): agree (metatarsals)
- insertion against Loyola (loyola:perb): agree (metatarsals)
- insertion against Wikipedia (Fibularis brevis, infobox, revision 1388697834): agree (metatarsals)
- action against Loyola (loyola:perb): unread
  - A footnote mark splits the word, and support of the arch moves no joint in our list.
- action against Loyola (loyola:perb): disagree; both: eversion; only ours: ankle plantarflexion; only theirs: flexion
  - Loyola writes plantar with a footnote mark before flexes, so the script reads plain flexion. It is our plantarflexion.
- action against Wikipedia (Fibularis brevis, infobox, revision 1388697834): agree (eversion, plantarflexion)

## fibularis_longus_muscle

- origin against UW (uw:peroneus-longus): agree (fibula)
- origin against Loyola (loyola:perl): agree (fibula)
- origin against Wikipedia (Fibularis longus, infobox, revision 1360659007): agree (fibula)
- origin against OpenStax (openstax:m46482:fs-id2980597; openstax:m46482:fs-id2772615): agree (fibula)
- insertion against UW (uw:peroneus-longus): agree (medial_cuneiform, metatarsals)
- insertion against Loyola (loyola:perl): agree (medial_cuneiform, metatarsals)
- insertion against Wikipedia (Fibularis longus, infobox, revision 1360659007): agree (medial_cuneiform, metatarsals)
- action against UW (uw:peroneus-longus): unread
  - Support of the arch of the foot, not a joint movement in our list.
- action against Loyola (loyola:perl): unread
  - Support of the arches, not a joint movement in our list.
- action against Loyola (loyola:perl): agree (eversion, plantarflexion)
- action against Wikipedia (Fibularis longus, infobox, revision 1360659007): agree (eversion, plantarflexion)
- action against OpenStax (openstax:m46482:fs-id2980597; openstax:m46482:fs-id2772615): disagree; both: plantarflexion; only ours: subtalar eversion
  - OpenStax figure text gives only lowering the foot.

## fibularis_tertius_muscle

- origin against UW (uw:peroneus-tertius): disagree; both: fibula; only theirs: tibia
  - Washington's page names tibialis anterior to place a partition; it is not an attachment to the tibia.
- origin against Loyola (loyola:pert): agree (fibula)
- origin against Wikipedia (Fibularis tertius, infobox, revision 1380884628): agree (fibula)
- origin against OpenStax (openstax:m46482:fs-id2415928): agree (fibula)
- insertion against Loyola (loyola:pert): agree (metatarsals)
- insertion against Wikipedia (Fibularis tertius, infobox, revision 1380884628): agree (metatarsals)
- action against Loyola (loyola:pert): disagree; both: eversion; only ours: ankle dorsiflexion, subtalar abduction; only theirs: extension
  - Loyola writes extends for lifting the foot, the same movement as Washington's dorsiflexion.
- action against Wikipedia (Fibularis tertius, infobox, revision 1380884628): disagree; both: dorsiflexion, eversion; only ours: subtalar abduction
  - Only Washington adds drawing the foot outward.

## flexor_digitorum_longus

- origin against UW (uw:flexor-digitorum-longus): disagree; both: tibia; only ours: fibula
  - Loyola adds the fibula; the others name the tibia only.
- origin against Loyola (loyola:fdl): agree (fibula, tibia)
- origin against Wikipedia (Flexor digitorum longus muscle, infobox, revision 1380880760): disagree; both: tibia; only ours: fibula
  - Loyola adds the fibula; the others name the tibia only.
- origin against OpenStax (openstax:m46482:fs-id2980597): disagree; both: tibia; only ours: fibula
  - Loyola adds the fibula; the others name the tibia only.
- insertion against UW (uw:flexor-digitorum-longus): agree (phalanges)
- insertion against Loyola (loyola:fdl): agree (phalanges)
- insertion against Wikipedia (Flexor digitorum longus muscle, infobox, revision 1380880760): unread
  - Names a surface without a bone; the toe bones are in our record.
- insertion against Wikipedia (Flexor digitorum longus muscle, infobox, revision 1380880760): agree (phalanges)
- action against UW (uw:flexor-digitorum-longus): disagree; both: flexion, plantarflexion; only ours: subtalar inversion
  - Washington and Gray's add the ankle; Loyola's text reads as the toes only to the script.
- action against Loyola (loyola:fdl): unread
  - Support of the arch, not a joint movement.
- action against Loyola (loyola:fdl): disagree; both: flexion; only ours: ankle plantarflexion, subtalar inversion
  - Washington and Gray's add the ankle; Loyola's text reads as the toes only to the script.
- action against Wikipedia (Flexor digitorum longus muscle, infobox, revision 1380880760): disagree; both: flexion; only ours: ankle plantarflexion, subtalar inversion
  - Washington and Gray's add the ankle; Loyola's text reads as the toes only to the script.
- action against OpenStax (openstax:m46482:fs-id2980597): agree (flexion, inversion, plantarflexion)

## flexor_hallucis_longus

- origin against UW (uw:flexor-hallucis-longus): agree (fibula)
- origin against Loyola (loyola:fhl): agree (fibula)
- origin against Wikipedia (Flexor hallucis longus muscle, infobox, revision 1380890547): agree (fibula)
- insertion against UW (uw:flexor-hallucis-longus): agree (phalanges)
- insertion against Loyola (loyola:fhl): agree (phalanges)
- insertion against Wikipedia (Flexor hallucis longus muscle, infobox, revision 1380890547): unread
  - Names a surface without a bone; the bone is in our record.
- insertion against Wikipedia (Flexor hallucis longus muscle, infobox, revision 1380890547): agree (phalanges)
- action against UW (uw:flexor-hallucis-longus): disagree; both: flexion, plantarflexion; only theirs: supination
  - Washington says it helps supinate the ankle; supination is not a movement of these joints in our list.
- action against Loyola (loyola:fhl): disagree; both: flexion; only ours: ankle plantarflexion
  - Washington and Gray's add the ankle.
- action against Wikipedia (Flexor hallucis longus muscle, infobox, revision 1380890547): agree (flexion, plantarflexion)

## gastrocnemius_muscle

- origin against UW (uw:gastrocnemius): agree (femur)
- origin against Loyola (loyola:gast): agree (femur)
- origin against Wikipedia (Gastrocnemius muscle, infobox, revision 1380879124): agree (femur)
- origin against OpenStax (openstax:m46482:fs-id2980597): agree (femur)
- insertion against UW (uw:gastrocnemius): agree (calcaneus)
- insertion against Loyola (loyola:gast): agree (calcaneus)
- insertion against Wikipedia (Gastrocnemius muscle, infobox, revision 1380879124): agree (calcaneus)
- action against UW (uw:gastrocnemius): disagree; both: plantarflexion; only ours: knee flexion
  - Washington names only the ankle. Gray's and Loyola also bend the knee.
- action against Loyola (loyola:gast): agree (flexion, plantarflexion)
- action against Wikipedia (Gastrocnemius muscle, infobox, revision 1380879124): agree (flexion, plantarflexion)
- action against OpenStax (openstax:m46482:fs-id2980597): agree (flexion, plantarflexion)

## lateral_head_of_gastrocnemius

- origin against UW (uw:gastrocnemius): agree (femur)
- origin against Loyola (loyola:gast): agree (femur)
- origin against Wikipedia (Gastrocnemius muscle, infobox, revision 1380879124): agree (femur)
- insertion against UW (uw:gastrocnemius): agree (calcaneus)
- insertion against Loyola (loyola:gast): agree (calcaneus)
- insertion against Wikipedia (Gastrocnemius muscle, infobox, revision 1380879124): agree (calcaneus)
- action against UW (uw:gastrocnemius): disagree; both: plantarflexion; only ours: knee flexion
  - Washington names only the ankle. Gray's and Loyola also bend the knee.
- action against Loyola (loyola:gast): agree (flexion, plantarflexion)
- action against Wikipedia (Gastrocnemius muscle, infobox, revision 1380879124): agree (flexion, plantarflexion)

## medial_head_of_gastrocnemius

- origin against UW (uw:gastrocnemius): agree (femur)
- origin against Loyola (loyola:gast): agree (femur)
- origin against Wikipedia (Gastrocnemius muscle, infobox, revision 1380879124): agree (femur)
- insertion against UW (uw:gastrocnemius): agree (calcaneus)
- insertion against Loyola (loyola:gast): agree (calcaneus)
- insertion against Wikipedia (Gastrocnemius muscle, infobox, revision 1380879124): agree (calcaneus)
- action against UW (uw:gastrocnemius): disagree; both: plantarflexion; only ours: knee flexion
  - Washington names only the ankle. Gray's and Loyola also bend the knee.
- action against Loyola (loyola:gast): agree (flexion, plantarflexion)
- action against Wikipedia (Gastrocnemius muscle, infobox, revision 1380879124): agree (flexion, plantarflexion)

## plantaris_muscle

- origin against UW (uw:plantaris): agree (femur)
- origin against Loyola (loyola:plnt): agree (femur)
- origin against Wikipedia (Plantaris muscle, infobox, revision 1380881097): agree (femur)
- origin against OpenStax (openstax:m46482:fs-id2980597): agree (femur)
- insertion against UW (uw:plantaris): agree (calcaneus)
- insertion against Loyola (loyola:plnt): agree (calcaneus)
- insertion against Wikipedia (Plantaris muscle, infobox, revision 1380881097): agree (calcaneus)
- action against Loyola (loyola:plnt): agree (flexion, plantarflexion)
- action against Wikipedia (Plantaris muscle, infobox, revision 1380881097): agree (flexion, plantarflexion)
- action against OpenStax (openstax:m46482:fs-id2980597): agree (flexion, plantarflexion)

## popliteus_muscle

- origin against UW (uw:popliteus): agree (femur)
- origin against Loyola (loyola:pop): disagree; only ours: femur; only theirs: tibia
  - Loyola swaps the two ends, naming the tibia as origin. We follow Gray's and Washington: femur to tibia.
- origin against Wikipedia (Popliteus muscle, infobox, revision 1380881418): agree (femur)
- origin against OpenStax (openstax:m46482:fs-id2980597): agree (femur)
- insertion against UW (uw:popliteus): agree (tibia)
- insertion against Loyola (loyola:pop): disagree; only ours: tibia; only theirs: femur
  - The same swap: Loyola ends the muscle on the femur.
- insertion against Wikipedia (Popliteus muscle, infobox, revision 1380881418): agree (tibia)
- action against Loyola (loyola:pop): unread
  - Pulls the meniscus, which is not a joint movement.
- action against Loyola (loyola:pop): disagree; only ours: knee flexion, knee medial_rotation; only theirs: lateral_rotation
  - Loyola turns the femur outward on a fixed tibia, which is the same joint movement as turning the tibia inward.
- action against Wikipedia (Popliteus muscle, infobox, revision 1380881418): disagree; both: flexion, medial_rotation; only theirs: lateral_rotation
  - Outward turning of the thigh bone is the same movement seen from the other end.
- action against OpenStax (openstax:m46482:fs-id2980597): disagree; both: flexion; only ours: knee medial_rotation
  - OpenStax leaves the direction of turning open.

## soleus_muscle

- origin against UW (uw:soleus): agree (fibula, tibia)
- origin against Loyola (loyola:sole): agree (fibula, tibia)
- origin against Wikipedia (Soleus muscle, infobox, revision 1392440893): agree (fibula, tibia)
- origin against OpenStax (openstax:m46482:fs-id2980597): agree (fibula, tibia)
- insertion against UW (uw:soleus): agree (calcaneus)
- insertion against Loyola (loyola:sole): agree (calcaneus)
- insertion against Wikipedia (Soleus muscle, infobox, revision 1392440893): agree (calcaneus)
- action against Loyola (loyola:sole): agree (plantarflexion)
- action against Wikipedia (Soleus muscle, infobox, revision 1392440893): agree (plantarflexion)
- action against OpenStax (openstax:m46482:fs-id2980597): agree (plantarflexion)

## tibialis_anterior_muscle

- origin against UW (uw:tibialis-anterior): agree (tibia)
- origin against Loyola (loyola:tiba): agree (tibia)
- origin against Wikipedia (Tibialis anterior muscle, infobox, revision 1380879440): agree (tibia)
- origin against OpenStax (openstax:m46482:fs-id2980597): agree (tibia)
- insertion against UW (uw:tibialis-anterior): agree (medial_cuneiform, metatarsals)
- insertion against Loyola (loyola:tiba): agree (medial_cuneiform, metatarsals)
- insertion against Wikipedia (Tibialis anterior muscle, infobox, revision 1380879440): agree (medial_cuneiform, metatarsals)
- action against Loyola (loyola:tiba): unread
  - Support of the arch of the foot, which moves no joint in our list.
- action against Loyola (loyola:tiba): disagree; both: inversion; only ours: ankle dorsiflexion; only theirs: extension
  - Loyola writes extends for bending the foot upward. Washington's dorsiflexion is the same movement.
- action against Wikipedia (Tibialis anterior muscle, infobox, revision 1380879440): agree (dorsiflexion, inversion)
- action against OpenStax (openstax:m46482:fs-id2980597): agree (dorsiflexion, inversion)

## tibialis_posterior_muscle

- origin against UW (uw:tibialis-posterior): agree (fibula, tibia)
- origin against Loyola (loyola:tibp): agree (fibula, tibia)
- origin against Wikipedia (Tibialis posterior muscle, infobox, revision 1382821012): agree (fibula, tibia)
- origin against OpenStax (openstax:m46482:fs-id2980597): agree (fibula, tibia)
- insertion against UW (uw:tibialis-posterior): disagree; both: intermediate_cuneiform, medial_cuneiform, metatarsals, navicular; only ours: calcaneus, cuboid, lateral_cuneiform
  - Washington and Wikipedia list fewer slips; Gray's lists them all.
- insertion against Loyola (loyola:tibp): disagree; both: navicular; only ours: calcaneus, cuboid, intermediate_cuneiform, lateral_cuneiform, medial_cuneiform, metatarsals; only theirs: talus
  - Loyola says all the tarsal bones but the talus; we list the ones Gray's names and leave the talus out.
- insertion against Wikipedia (Tibialis posterior muscle, infobox, revision 1382821012): disagree; both: medial_cuneiform, navicular; only ours: calcaneus, cuboid, intermediate_cuneiform, lateral_cuneiform, metatarsals
  - Washington and Wikipedia list fewer slips; Gray's lists them all.
- action against Loyola (loyola:tibp): unread
  - Support of the arch, not a joint movement.
- action against Loyola (loyola:tibp): disagree; both: inversion, plantarflexion; only ours: subtalar adduction
  - Washington's drawing the foot inward is added.
- action against Wikipedia (Tibialis posterior muscle, infobox, revision 1382821012): disagree; both: inversion, plantarflexion; only ours: subtalar adduction
  - Washington's drawing the foot inward is added.
- action against OpenStax (openstax:m46482:fs-id2980597): disagree; both: plantarflexion; only ours: subtalar adduction, subtalar inversion
  - Washington's drawing the foot inward is added.
