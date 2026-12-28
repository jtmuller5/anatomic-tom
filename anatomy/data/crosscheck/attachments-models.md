# Computed attachments against musculoskeletal models

Written by `tools/attach_compare.py`. Both sides of the comparison are approximations: our patches are computed from one man's shapes, and a model's path point is a point on a line of action, often a via point in a tendon, on a different body. Models: arm26 and gait2392 (CC BY 3.0, their authors, via opensim-models), Rajagopal 2016 (MIT, Stanford), MyoTorso (Apache 2.0, MyoSim).

141 muscle ends compared (each side counted below). Worst line of each muscle end: median 8 mm, three quarters within 14 mm, nine in ten within 27 mm; 209 of 270 within 15 mm, 25 over 30 mm. All line ends: median 8 mm, three quarters within 17 mm, nine in ten within 29 mm; 459 of 643 within 15 mm, 62 over 30 mm. Left out: 16 no bone mesh, 16 no patch of ours, 73 off bone (off bone means the model's point floats more than 40 mm from its own bone).

## Per muscle (mm)

'fit' is how well the model's bone lies on ours (90th centile, both ways); 'off bone' is how far the model's point floats from its own bone. A muscle can be drawn by several lines: 'right' and 'left' give the worst of them, 'best' the closest.

| muscle | end | model | lines | right | left | best, right | fit | off bone | our confidence |
|---|---|---|---|---|---|---|---|---|---|
| adductor_brevis | insertion | Rajagopal2016 | 1 | 10 | 10 | 10 | 8 | 1 | high |
| adductor_brevis | insertion | gait2392 | 1 | 13 | 13 | 13 | 8 | 4 | high |
| adductor_brevis | origin | Rajagopal2016 | 1 | 19 | 18 | 19 | 6 | 16 | medium |
| adductor_brevis | origin | gait2392 | 1 | 11 | 10 | 11 | 6 | 0 | medium |
| adductor_longus | insertion | Rajagopal2016 | 1 | 9 | 8 | 9 | 7 | 0 | high |
| adductor_longus | insertion | gait2392 | 1 | 14 | 15 | 14 | 8 | 5 | high |
| adductor_longus | origin | Rajagopal2016 | 1 | 15 | 16 | 15 | 6 | 20 | medium |
| adductor_longus | origin | gait2392 | 1 | 9 | 9 | 9 | 6 | 0 | medium |
| adductor_magnus | insertion | Rajagopal2016 | 4 | 9 | 7 | 2 | 7 | 4 | high |
| adductor_magnus | insertion | gait2392 | 3 | 6 | 6 | 1 | 8 | 1 | high |
| adductor_magnus | origin | Rajagopal2016 | 4 | 31 | 30 | 16 | 6 | 19 | low |
| adductor_magnus | origin | gait2392 | 3 | 5 | 4 | 3 | 6 | 1 | low |
| brachialis_muscle | insertion | arm26 | 1 | 1 | - | 1 | 2 | 0 | high |
| brachialis_muscle | origin | arm26 | 1 | 2 | - | 2 | 5 | 0 | medium |
| extensor_digitorum_longus | origin | Rajagopal2016 | 1 | 8 | 8 | 8 | 4 | 9 | high/medium |
| extensor_digitorum_longus | origin | gait2392 | 1 | 4 | 5 | 4 | 4 | 0 | high/medium |
| extensor_hallucis_longus | origin | Rajagopal2016 | 1 | 14 | 13 | 14 | 4 | 9 | high |
| extensor_hallucis_longus | origin | gait2392 | 1 | 4 | 4 | 4 | 4 | 0 | high |
| external_abdominal_oblique_muscle | insertion | gait2392 | 1 | 123 | 122 | 123 | 6 | 7 | low |
| external_abdominal_oblique_muscle | origin | MyoTorso | 2 | 12 | 13 | 5 | 16 | 7 | medium |
| external_abdominal_oblique_muscle | origin | gait2392 | 1 | 20 | 21 | 20 | 17 | 0 | medium |
| fibularis_brevis_muscle | insertion | Rajagopal2016 | 1 | 13 | 14 | 13 | 6 | 0 | high |
| fibularis_brevis_muscle | insertion | gait2392 | 1 | 13 | 14 | 13 | 6 | 0 | high |
| fibularis_brevis_muscle | origin | Rajagopal2016 | 1 | 18 | 17 | 18 | 4 | 16 | high |
| fibularis_brevis_muscle | origin | gait2392 | 1 | 0 | 0 | 0 | 4 | 0 | high |
| fibularis_longus_muscle | insertion | Rajagopal2016 | 1 | 11 | 11 | 11 | 6 | 0 | high |
| fibularis_longus_muscle | insertion | gait2392 | 1 | 11 | 11 | 11 | 6 | 0 | high |
| fibularis_longus_muscle | origin | Rajagopal2016 | 1 | 15 | 14 | 15 | 4 | 11 | medium |
| fibularis_longus_muscle | origin | gait2392 | 1 | 0 | 0 | 0 | 4 | 0 | medium |
| fibularis_tertius_muscle | insertion | gait2392 | 1 | 10 | 8 | 10 | 6 | 0 | high |
| fibularis_tertius_muscle | origin | gait2392 | 1 | 36 | 39 | 36 | 4 | 0 | medium |
| flexor_digitorum_longus | origin | Rajagopal2016 | 1 | 1 | 0 | 1 | 7 | 3 | high/low |
| flexor_digitorum_longus | origin | gait2392 | 1 | 7 | 7 | 7 | 6 | 0 | high/low |
| flexor_hallucis_longus | origin | Rajagopal2016 | 1 | 25 | 25 | 25 | 4 | 23 | medium |
| flexor_hallucis_longus | origin | gait2392 | 1 | 7 | 7 | 7 | 4 | 0 | medium |
| gluteus_maximus_muscle | insertion | Rajagopal2016 | 3 | 17 | 16 | 2 | 7 | 0 | high |
| gluteus_maximus_muscle | insertion | gait2392 | 3 | 15 | 16 | 2 | 8 | 2 | high |
| gluteus_maximus_muscle | origin | Rajagopal2016 | 3 | 25 | 24 | 0 | 14 | 33 | medium |
| gluteus_maximus_muscle | origin | gait2392 | 3 | 10 | 11 | 5 | 6 | 0 | medium |
| gluteus_medius_muscle | insertion | Rajagopal2016 | 3 | 4 | 4 | 1 | 8 | 1 | high |
| gluteus_medius_muscle | insertion | gait2392 | 3 | 5 | 4 | 0 | 8 | 1 | high |
| gluteus_medius_muscle | origin | Rajagopal2016 | 3 | 19 | 18 | 6 | 6 | 9 | medium |
| gluteus_medius_muscle | origin | gait2392 | 3 | 6 | 5 | 1 | 6 | 0 | medium |
| gluteus_minimus_muscle | insertion | Rajagopal2016 | 3 | 5 | 6 | 4 | 8 | 0 | high |
| gluteus_minimus_muscle | insertion | gait2392 | 3 | 6 | 6 | 5 | 8 | 0 | high |
| gluteus_minimus_muscle | origin | Rajagopal2016 | 3 | 5 | 5 | 2 | 6 | 6 | medium |
| gluteus_minimus_muscle | origin | gait2392 | 3 | 4 | 3 | 0 | 6 | 0 | medium |
| gracilis_muscle | insertion | Rajagopal2016 | 1 | 3 | 2 | 3 | 7 | 5 | medium |
| gracilis_muscle | insertion | gait2392 | 1 | 2 | 2 | 2 | 6 | 9 | medium |
| gracilis_muscle | origin | Rajagopal2016 | 1 | 26 | 26 | 26 | 6 | 26 | low |
| gracilis_muscle | origin | gait2392 | 1 | 5 | 6 | 5 | 6 | 2 | low |
| iliacus_muscle | insertion | Rajagopal2016 | 1 | 9 | 9 | 9 | 8 | 0 | high |
| iliacus_muscle | insertion | gait2392 | 1 | 13 | 12 | 13 | 8 | 1 | high |
| iliacus_muscle | origin | Rajagopal2016 | 1 | 7 | 7 | 7 | 6 | 6 | low |
| iliacus_muscle | origin | gait2392 | 1 | 3 | 2 | 3 | 6 | 0 | low |
| iliocostalis_lumborum_muscle | insertion | MyoTorso | 12 | 81 | 81 | 8 | 16 | 9 | medium |
| iliocostalis_lumborum_muscle | origin | MyoTorso | 10 | 30 | 13 | 23 | 14 | 36 | high/medium |
| internal_abdominal_oblique_muscle | insertion | MyoTorso | 3 | 92 | 92 | 32 | 16 | 12 | high |
| internal_abdominal_oblique_muscle | origin | gait2392 | 1 | 2 | 3 | 2 | 6 | 2 | low |
| lateral_head_of_gastrocnemius | origin | Rajagopal2016 | 1 | 2 | 3 | 2 | 8 | 4 | high |
| lateral_head_of_gastrocnemius | origin | gait2392 | 1 | 0 | 1 | 0 | 8 | 5 | high |
| lateral_head_of_triceps_brachii | insertion | arm26 | 1 | 2 | - | 2 | 2 | 1 | high |
| lateral_head_of_triceps_brachii | origin | arm26 | 1 | 4 | - | 4 | 5 | 0 | high |
| long_head_of_biceps_brachii | insertion | arm26 | 1 | 1 | - | 1 | 3 | 0 | high |
| long_head_of_biceps_brachii | origin | arm26 | 1 | 8 | - | 8 | 7 | 0 | high |
| long_head_of_biceps_femoris | insertion | Rajagopal2016 | 1 | 8 | 10 | 8 | 7 | 7 | high/medium |
| long_head_of_biceps_femoris | insertion | gait2392 | 1 | 10 | 10 | 10 | 6 | 11 | high/medium |
| long_head_of_biceps_femoris | origin | Rajagopal2016 | 1 | 22 | 22 | 22 | 6 | 12 | medium |
| long_head_of_biceps_femoris | origin | gait2392 | 1 | 1 | 0 | 1 | 6 | 4 | medium |
| long_head_of_triceps_brachii | insertion | arm26 | 1 | 0 | - | 0 | 2 | 1 | high |
| long_head_of_triceps_brachii | origin | arm26 | 1 | 4 | - | 4 | 7 | 0 | high |
| longissimus_thoracis_muscle | insertion | MyoTorso | 26 | 28 | 42 | 1 | 4 | 7 | low/medium |
| longissimus_thoracis_muscle | origin | MyoTorso | 26 | 42 | 56 | 2 | 14 | 40 | high/low |
| medial_head_of_gastrocnemius | origin | Rajagopal2016 | 1 | 2 | 1 | 2 | 7 | 1 | high |
| medial_head_of_gastrocnemius | origin | gait2392 | 1 | 6 | 6 | 6 | 8 | 3 | high |
| medial_head_of_triceps_brachii | insertion | arm26 | 1 | 0 | - | 0 | 2 | 1 | high |
| medial_head_of_triceps_brachii | origin | arm26 | 1 | 2 | - | 2 | 5 | 0 | high |
| multifidus_lumborum_muscle | insertion | MyoTorso | 25 | 12 | 12 | 3 | 4 | 3 | low |
| multifidus_lumborum_muscle | origin | MyoTorso | 25 | 42 | 32 | 4 | 14 | 28 | low |
| pectineus_muscle | insertion | gait2392 | 1 | 18 | 18 | 18 | 8 | 2 | high |
| pectineus_muscle | origin | gait2392 | 1 | 3 | 2 | 3 | 6 | 0 | medium |
| piriformis_muscle | insertion | Rajagopal2016 | 1 | 4 | 3 | 4 | 7 | 0 | high |
| piriformis_muscle | insertion | gait2392 | 1 | 3 | 3 | 3 | 8 | 2 | high |
| piriformis_muscle | origin | Rajagopal2016 | 1 | 34 | 52 | 34 | 14 | 24 | high/medium |
| piriformis_muscle | origin | gait2392 | 1 | 3 | 14 | 3 | 14 | 0 | high/medium |
| psoas_major | insertion | Rajagopal2016 | 1 | 8 | 8 | 8 | 7 | 0 | high |
| psoas_major | insertion | gait2392 | 1 | 0 | 0 | 0 | 8 | 1 | high |
| psoas_major | origin | MyoTorso | 11 | 11 | 21 | 2 | 3 | 1 | high/low |
| psoas_major | origin | Rajagopal2016 | 1 | 30 | 11 | 30 | 14 | 32 | high/low |
| psoas_major | origin | gait2392 | 1 | 12 | 9 | 12 | 14 | 33 | high/low |
| quadratus_femoris_muscle | insertion | gait2392 | 1 | 2 | 2 | 2 | 8 | 2 | high |
| quadratus_femoris_muscle | origin | gait2392 | 1 | 5 | 3 | 5 | 6 | 0 | medium |
| quadratus_lumborum_muscle | insertion | MyoTorso | 18 | 36 | 35 | 2 | 4 | 0 | low/medium |
| quadratus_lumborum_muscle | origin | MyoTorso | 6 | 87 | 90 | 20 | 3 | 4 | medium |
| rectus_abdominis_muscle | insertion | MyoTorso | 1 | 44 | 45 | 44 | 16 | 0 | high/medium |
| rectus_femoris_muscle | insertion | Rajagopal2016 | 1 | 5 | 5 | 5 | 7 | 9 | high |
| rectus_femoris_muscle | insertion | gait2392 | 1 | 7 | 7 | 7 | 8 | 2 | high |
| rectus_femoris_muscle | origin | Rajagopal2016 | 1 | 11 | 9 | 11 | 6 | 9 | medium |
| rectus_femoris_muscle | origin | gait2392 | 1 | 5 | 4 | 5 | 6 | 0 | medium |
| sartorius_muscle | insertion | Rajagopal2016 | 1 | 5 | 5 | 5 | 7 | 1 | medium |
| sartorius_muscle | insertion | gait2392 | 1 | 11 | 11 | 11 | 6 | 8 | medium |
| sartorius_muscle | origin | Rajagopal2016 | 1 | 9 | 8 | 9 | 6 | 6 | low |
| sartorius_muscle | origin | gait2392 | 1 | 8 | 9 | 8 | 6 | 0 | low |
| semimembranosus_muscle | insertion | Rajagopal2016 | 1 | 14 | 15 | 14 | 7 | 4 | high |
| semimembranosus_muscle | insertion | gait2392 | 1 | 11 | 12 | 11 | 6 | 6 | high |
| semimembranosus_muscle | origin | Rajagopal2016 | 1 | 15 | 16 | 15 | 6 | 16 | medium |
| semimembranosus_muscle | origin | gait2392 | 1 | 16 | 17 | 16 | 6 | 2 | medium |
| semitendinosus_muscle | insertion | Rajagopal2016 | 1 | 4 | 4 | 4 | 7 | 2 | high |
| semitendinosus_muscle | insertion | gait2392 | 1 | 0 | 1 | 0 | 6 | 8 | high |
| semitendinosus_muscle | origin | Rajagopal2016 | 1 | 17 | 17 | 17 | 6 | 10 | medium |
| semitendinosus_muscle | origin | gait2392 | 1 | 1 | 0 | 1 | 6 | 6 | medium |
| short_head_of_biceps_brachii | insertion | arm26 | 1 | 1 | - | 1 | 3 | 0 | low |
| short_head_of_biceps_brachii | origin | arm26 | 1 | 11 | - | 11 | 7 | 0 | high |
| short_head_of_biceps_femoris | insertion | Rajagopal2016 | 1 | 7 | 8 | 7 | 7 | 7 | high |
| short_head_of_biceps_femoris | insertion | gait2392 | 1 | 11 | 10 | 11 | 6 | 11 | high/medium |
| short_head_of_biceps_femoris | origin | Rajagopal2016 | 1 | 3 | 3 | 3 | 8 | 5 | high |
| short_head_of_biceps_femoris | origin | gait2392 | 1 | 4 | 3 | 4 | 8 | 5 | high |
| soleus_muscle | origin | Rajagopal2016 | 1 | 4 | 4 | 4 | 7 | 2 | high/low |
| soleus_muscle | origin | gait2392 | 1 | 28 | 27 | 28 | 6 | 7 | high/low |
| tensor_fasciae_latae | origin | Rajagopal2016 | 1 | 11 | 10 | 11 | 6 | 0 | medium |
| tensor_fasciae_latae | origin | gait2392 | 1 | 11 | 10 | 11 | 6 | 0 | medium |
| tibialis_anterior_muscle | insertion | Rajagopal2016 | 1 | 2 | 2 | 2 | 6 | 0 | medium |
| tibialis_anterior_muscle | insertion | gait2392 | 1 | 2 | 2 | 2 | 6 | 0 | medium |
| tibialis_anterior_muscle | origin | Rajagopal2016 | 1 | 7 | 2 | 7 | 7 | 2 | medium |
| tibialis_anterior_muscle | origin | gait2392 | 1 | 3 | 3 | 3 | 6 | 3 | medium |
| tibialis_posterior_muscle | insertion | Rajagopal2016 | 1 | 7 | 7 | 7 | 6 | 0 | high/low/medium |
| tibialis_posterior_muscle | insertion | gait2392 | 1 | 7 | 7 | 7 | 6 | 0 | high/low/medium |
| tibialis_posterior_muscle | origin | Rajagopal2016 | 1 | 3 | 3 | 3 | 7 | 2 | high/medium |
| tibialis_posterior_muscle | origin | gait2392 | 1 | 2 | 2 | 2 | 6 | 1 | high/medium |
| vastus_intermedius_muscle | insertion | Rajagopal2016 | 1 | 10 | 11 | 10 | 7 | 9 | high |
| vastus_intermedius_muscle | insertion | gait2392 | 1 | 5 | 4 | 5 | 8 | 2 | high |
| vastus_intermedius_muscle | origin | Rajagopal2016 | 1 | 3 | 2 | 3 | 7 | 0 | medium |
| vastus_intermedius_muscle | origin | gait2392 | 1 | 2 | 2 | 2 | 8 | 3 | medium |
| vastus_lateralis_muscle | insertion | Rajagopal2016 | 1 | 3 | 3 | 3 | 7 | 6 | high |
| vastus_lateralis_muscle | insertion | gait2392 | 1 | 10 | 11 | 10 | 8 | 4 | high |
| vastus_lateralis_muscle | origin | Rajagopal2016 | 1 | 1 | 1 | 1 | 7 | 0 | low |
| vastus_lateralis_muscle | origin | gait2392 | 1 | 1 | 1 | 1 | 8 | 2 | low |
| vastus_medialis_muscle | insertion | Rajagopal2016 | 1 | 8 | 8 | 8 | 7 | 12 | high |
| vastus_medialis_muscle | insertion | gait2392 | 1 | 20 | 19 | 20 | 8 | 3 | high |
| vastus_medialis_muscle | origin | Rajagopal2016 | 1 | 9 | 8 | 9 | 7 | 0 | low |
| vastus_medialis_muscle | origin | gait2392 | 1 | 8 | 8 | 8 | 8 | 1 | low |

## Bone fits

| model | mesh | fit mm | scale | turn from the model's axes, degrees |
|---|---|---|---|---|
| arm26 | ground_ribs.vtp | 16.6 | 1.019 | 6 |
| arm26 | ground_r_clavicle.vtp | 2.9 | 1.187 | 23 |
| arm26 | ground_r_scapula.vtp | 6.9 | 1.046 | 20 |
| arm26 | arm_r_humerus.vtp | 4.9 | 0.956 | 14 |
| arm26 | arm_r_ulna.vtp | 2.3 | 0.970 | 18 |
| arm26 | arm_r_radius.vtp | 2.9 | 0.959 | 22 |
| Rajagopal2016 | r_pelvis.vtp | 5.9 | 0.983 | 12 |
| Rajagopal2016 | l_pelvis.vtp | 6.0 | 0.972 | 12 |
| Rajagopal2016 | sacrum.vtp | 13.8 | 1.023 | 17 |
| Rajagopal2016 | r_femur.vtp | 6.7 | 0.973 | 10 |
| Rajagopal2016 | r_tibia.vtp | 6.9 | 0.936 | 4 |
| Rajagopal2016 | r_fibula.vtp | 4.4 | 0.953 | 88 |
| Rajagopal2016 | r_patella.vtp | 2.9 | 0.738 | 17 |
| Rajagopal2016 | r_talus.vtp | 4.6 | 1.116 | 15 |
| Rajagopal2016 | r_foot.vtp | 5.9 | 0.944 | 14 |
| Rajagopal2016 | l_femur.vtp | 7.6 | 0.970 | 9 |
| Rajagopal2016 | l_tibia.vtp | 6.7 | 0.935 | 4 |
| Rajagopal2016 | l_fibula.vtp | 4.0 | 0.941 | 86 |
| Rajagopal2016 | l_patella.vtp | 2.9 | 0.736 | 17 |
| Rajagopal2016 | l_talus.vtp | 4.6 | 1.117 | 16 |
| Rajagopal2016 | l_foot.vtp | 6.0 | 0.946 | 15 |
| Rajagopal2016 | hat_ribs_scap.vtp | 20.8 | 1.022 | 5 |
| Rajagopal2016 | humerus_rv.vtp | 5.7 | 0.983 | 15 |
| Rajagopal2016 | ulna_rv.vtp | 2.9 | 0.999 | 19 |
| Rajagopal2016 | radius_rv.vtp | 3.1 | 0.980 | 53 |
| Rajagopal2016 | humerus_lv.vtp | 5.5 | 0.982 | 15 |
| Rajagopal2016 | ulna_lv.vtp | 2.9 | 0.998 | 19 |
| Rajagopal2016 | radius_lv.vtp | 3.2 | 0.982 | 54 |
| gait2392 | sacrum.vtp | 13.8 | 1.023 | 17 |
| gait2392 | pelvis.vtp | 5.9 | 0.983 | 12 |
| gait2392 | l_pelvis.vtp | 6.0 | 0.972 | 12 |
| gait2392 | femur_r.vtp | 7.5 | 0.970 | 10 |
| gait2392 | tibia_r.vtp | 6.3 | 0.887 | 15 |
| gait2392 | fibula.vtp | 4.4 | 0.953 | 88 |
| gait2392 | talus.vtp | 4.6 | 1.116 | 15 |
| gait2392 | foot.vtp | 5.9 | 0.944 | 14 |
| gait2392 | femur_l.vtp | 7.6 | 0.970 | 9 |
| gait2392 | tibia_l.vtp | 6.0 | 0.887 | 13 |
| gait2392 | l_fibula.vtp | 4.0 | 0.941 | 86 |
| gait2392 | l_talus.vtp | 4.6 | 1.117 | 16 |
| gait2392 | l_foot.vtp | 6.0 | 0.946 | 15 |
| gait2392 | hat_ribs.vtp | 16.6 | 1.019 | 6 |
| MyoTorso | sacrum.stl | 13.7 | 1.025 | 15 |
| MyoTorso | lumbar5.stl | 5.9 | 1.212 | 5 |
| MyoTorso | lumbar4.stl | 4.3 | 1.124 | 3 |
| MyoTorso | lumbar3.stl | 3.4 | 1.129 | 5 |
| MyoTorso | lumbar2.stl | 3.5 | 1.150 | 4 |
| MyoTorso | lumbar1.stl | 4.2 | 1.108 | 3 |
| MyoTorso | thoracic12_s.stl | 4.2 | 1.070 | 14 |
| MyoTorso | thoracic11_s.stl | 4.0 | 1.037 | 13 |
| MyoTorso | thoracic10_s.stl | 4.8 | 1.029 | 14 |
| MyoTorso | thoracic9_s.stl | 4.6 | 1.077 | 15 |
| MyoTorso | thoracic8_s.stl | 4.5 | 1.050 | 6 |
| MyoTorso | thoracic7_s.stl | 4.8 | 1.027 | 5 |
| MyoTorso | thoracic6_s.stl | 4.5 | 1.004 | 2 |
| MyoTorso | thoracic5_s.stl | 4.7 | 1.001 | 11 |
| MyoTorso | thoracic4_s.stl | 4.5 | 0.955 | 20 |
| MyoTorso | thoracic3_s.stl | 4.1 | 0.989 | 24 |
| MyoTorso | thoracic2_s.stl | 4.6 | 1.047 | 30 |
| MyoTorso | thoracic1_s.stl | 6.1 | 1.011 | 34 |
| MyoTorso | thorax.stl | 16.4 | 1.018 | 6 |
