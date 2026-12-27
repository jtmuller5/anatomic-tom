# Consistency across regions

Written by tools/consistency.py from 339 records. A line here is something to look at, not always a fault.

## One landmark under two names: 0

Names that differ only in the bone's own name or a plural. A test keeps this at 0; other names for one place are mapped by hand in vocab/landmarks.json.


## One name inside another: 86

Left apart: most are a part of the other place (a border of a trochanter). Some may be one place; no passage has been matched to show it.

- aponeurosis: galea aponeurotica / lateral edge of the galea aponeurotica
- calcaneus: surfaces of the calcaneus / inferior surface of the calcaneus
- calcaneus: surfaces of the calcaneus / medial concave surface
- calcaneus: surfaces of the calcaneus / posterior surface of the calcaneus
- cervical_vertebra_1: transverse process / root of its transverse process
- cervical_vertebra_1: transverse process / transverse process of the atlas
- costal_cartilage: first rib / cartilage of the first rib
- costal_cartilage: inner surfaces / lower borders and inner surfaces
- cricoid_cartilage: arch / arch of cricoid
- cricoid_cartilage: side of the cricoid / front and side of the cricoid
- fascia: deep fascia / deep fascia of the forearm
- fascia: deep fascia / deep transverse fascia
- fascia: fascia of the urogenital diaphragm / inferior fascia of the urogenital diaphragm
- fascia: intermuscular septum / lateral intermuscular septum
- fascia: intermuscular septum / medial intermuscular septum
- femur: body of the femur / lateral surfaces of the body
- femur: greater trochanter / anterior border of the greater trochanter
- femur: greater trochanter / medial surface of the greater trochanter
- femur: greater trochanter / upper border of the greater trochanter
- femur: linea aspera / lateral prolongation of the linea aspera
- foot_proximal_phalanx_2: phalanges / bases of the first phalanges
- foot_proximal_phalanx_3: phalanges / bases of the first phalanges
- foot_proximal_phalanx_4: phalanges / bases of the first phalanges
- foot_proximal_phalanx_5: phalanges / bases of the first phalanges
- hand_proximal_phalanx_2: expansion / extensor expansion
- hand_proximal_phalanx_5: first phalanx / base of the first phalanx
- hand_proximal_phalanx_5: first phalanx / first phalanx of the little finger
- humerus: intertubercular groove / lateral lip of the intertubercular groove
- humerus: lesser tubercle / crest of the lesser tubercle
- humerus: supracondylar ridge / lateral supracondylar ridge
- hyoid: body of the hyoid bone / lower border of the hyoid body
- hyoid: body of the hyoid bone / side of the body of the hyoid
- hyoid: greater cornu / junction with the greater cornu
- hyoid: greater cornu / lower border of the greater cornu
- ilium: iliac crest / outer lip of the iliac crest
- ischium: inferior ramus / junction of the inferior rami
- ischium: ramus of ischium / inferior ramus
- ischium: ramus of ischium / junction of the inferior rami
- ischium: ramus of ischium / rami of the pubis and ischium
- joint_capsule: capsule / capsule of the knee
- joint_capsule: capsule / front of the shoulder joint capsule
- lateral_cuneiform: cuneiforms / third cuneiform
- ligament: iliolumbar ligament / anterior sacroiliac and the iliolumbar ligaments
- ligament: iliolumbar ligament / iliolumbar ligaments
- ligament: iliolumbar ligaments / anterior sacroiliac and the iliolumbar ligaments
- ligament: transverse ligament / superior transverse ligament
- ligament: transverse ligament / transverse carpal ligament
- mandible: mylohyoid line / above the mylohyoid line
- mandible: oblique line / below the oblique line
- mandible: ramus / anterior border of the ramus
- mandible: ramus / lower ramus
- mandible: ramus / upper ramus
- medial_cuneiform: cuneiforms / first cuneiform
- metacarpal_1: metacarpal / base of the first metacarpal
- metacarpal_1: metacarpal / ulnar side of the first metacarpal
- metacarpal_2: metacarpal / base of the second metacarpal
- metacarpal_3: metacarpal / base of the third metacarpal
- metacarpal_3: metacarpal / volar surface of the third metacarpal
- metacarpal_5: metacarpal / base of the fifth metacarpal
- metatarsal_1: metatarsal / base of the first metatarsal
- metatarsal_5: metatarsal / 5th metatarsal
- metatarsal_5: metatarsal / base of the fifth metatarsal
- muscle: angle of the mouth / modiolus at the angle of the mouth
- muscle: constrictors / inferior constrictor muscle fibers
- pubis: crest of the pubis / tubercle and crest of the pubis
- pubis: pubic tubercle / tubercle and crest of the pubis
- pubis: rami of the pubis / inferior ramus
- pubis: rami of the pubis / ischiopubic ramus
- pubis: rami of the pubis / superior ramus of the pubis
- raphe: median raphe / median fibrous raphe
- raphe: median raphe / median line
- raphe: median raphe / posterior median raphe
- ribs: angles / between the tubercle and the angle
- ribs: angles / between their tubercles and angles
- ribs: between the tubercle and the angle / between their tubercles and angles
- ribs: inner surfaces / ridge on the inner surface
- ribs: outer surface / outer surfaces and superior borders
- scapula: inferior angle / root of the spine to inferior angle
- scapula: root of the spine / root of the spine to inferior angle
- scapula: spine of the scapula / root of the spine
- scapula: spine of the scapula / root of the spine to inferior angle
- scapula: spine of the scapula / tubercle at the apex of the smooth triangle of the spine
- skin: skin of the nose / point of the nose
- tendon: central tendon / central tendinous point of the perineum
- thyroid_cartilage: oblique line / oblique line of the lamina
- thyroid_cartilage: posterior border / posterior border of the thyroid cartilage

## One landmark name on two bones: 43

Expected: the same word (base, border, spine) names a different place on each bone.

- Tibialis posterior: fascia, tendon
- alveolar processes: mandible, maxilla
- angle of the mouth: muscle, skin
- anterior surface: fibula, sternum
- base of the distal phalanx: foot_distal_phalanx_1, hand_distal_phalanx_1
- base of the first phalanx: foot_proximal_phalanx_1, foot_proximal_phalanx_5, hand_proximal_phalanx_1, hand_proximal_phalanx_5
- base of the last phalanx: foot_distal_phalanx_1, hand_distal_phalanx_1
- bases: metatarsal_2, metatarsal_3, metatarsal_4
- bases of the first phalanges: foot_proximal_phalanx_2, foot_proximal_phalanx_3, foot_proximal_phalanx_4, foot_proximal_phalanx_5
- bases of the last phalanges: foot_distal_phalanx_2, foot_distal_phalanx_3, foot_distal_phalanx_4, foot_distal_phalanx_5, hand_distal_phalanx_2, hand_distal_phalanx_3, hand_distal_phalanx_4, hand_distal_phalanx_5
- bodies: lumbar_vertebra_1, lumbar_vertebra_2, lumbar_vertebra_3, lumbar_vertebrae, thoracic_vertebra_12
- coronoid process: mandible, ulna
- cuneiforms: intermediate_cuneiform, lateral_cuneiform, medial_cuneiform
- dorsal surface: radius, ulna
- expansion: hand_proximal_phalanx_2, hand_proximal_phalanx_3, hand_proximal_phalanx_4, hand_proximal_phalanx_5
- first phalanx: hand_proximal_phalanx_2, hand_proximal_phalanx_4, hand_proximal_phalanx_5
- first rib: costal_cartilage, ribs
- incisive fossa: mandible, maxilla
- inferior ramus: ischium, pubis
- inner surfaces: costal_cartilage, ribs
- lateral border: epiglottis, humerus, radius, scapula
- lateral condyle: femur, tibia
- lateral surface: fibula, radius
- lower border: rib_12, ribs
- lower margin of the orbit: maxilla, zygomatic
- lower six ribs: costal_cartilage, ribs
- medial border: humerus, scapula
- metacarpal: metacarpal_1, metacarpal_2, metacarpal_3, metacarpal_4, metacarpal_5
- metatarsal: metatarsal_1, metatarsal_2, metatarsal_3, metatarsal_4, metatarsal_5
- middle and distal phalanges: foot_distal_phalanx_2, foot_distal_phalanx_3, foot_distal_phalanx_4, foot_distal_phalanx_5, foot_middle_phalanx_2, foot_middle_phalanx_3, foot_middle_phalanx_4, foot_middle_phalanx_5
- middle phalanges: hand_middle_phalanx_2, hand_middle_phalanx_3, hand_middle_phalanx_4, hand_middle_phalanx_5
- oblique line: mandible, thyroid_cartilage
- phalanges: foot_proximal_phalanx_2, foot_proximal_phalanx_3, foot_proximal_phalanx_4, foot_proximal_phalanx_5
- posterior tubercle of the transverse process: cervical_vertebra_3, cervical_vertebra_4
- second and third phalanges: hand_distal_phalanx_2, hand_distal_phalanx_3, hand_distal_phalanx_4, hand_distal_phalanx_5, hand_middle_phalanx_2, hand_middle_phalanx_3, hand_middle_phalanx_4, hand_middle_phalanx_5
- second phalanx: foot_middle_phalanx_2, foot_middle_phalanx_3, foot_middle_phalanx_4, foot_middle_phalanx_5
- spinous process: cervical_vertebra_2, cervical_vertebra_3, cervical_vertebra_4, cervical_vertebra_6, cervical_vertebra_7, lumbar_vertebra_1, lumbar_vertebra_2, thoracic_vertebra_1, thoracic_vertebra_10, thoracic_vertebra_11, thoracic_vertebra_12, thoracic_vertebra_2, thoracic_vertebra_3, thoracic_vertebra_4, thoracic_vertebra_5, thoracic_vertebra_6, thoracic_vertebra_7, thoracic_vertebra_8, thoracic_vertebra_9
- spinous processes: cervical_vertebrae, lumbar_vertebrae, thoracic_vertebrae
- styloid process: radius, temporal
- tendinous arch: fascia, tendon
- transverse process: cervical_vertebra_1, cervical_vertebra_2, cervical_vertebra_7, lumbar_vertebra_1
- transverse processes: lumbar_vertebra_2, lumbar_vertebra_3, lumbar_vertebra_4, lumbar_vertebrae, thoracic_vertebrae
- tuberosity: ischium, metatarsal_5, scaphoid

## A muscle with both directions at a joint: 8

Looked at: broad muscles whose sets of fibres pull different ways.

- trapezius_muscle: scapulothoracic elevation and depression
- gluteus_maximus_muscle: hip abduction and adduction
- gluteus_medius_muscle: hip medial_rotation and lateral_rotation
- digastric_muscle: hyoid protraction and retraction
- deltoid_muscle: glenohumeral flexion and extension
- deltoid_muscle: glenohumeral medial_rotation and lateral_rotation
- adductor_magnus: hip flexion and extension
- pectoralis_major_muscle: glenohumeral flexion and extension

## An action against the muscle's name: 1

Looked at: the source gives the wrist extensor a small bend at the elbow.

- extensor_carpi_radialis_longus: elbow flexion

## Paired names sharing a directed action: 23

Looked at: muscles of one group, or two that cross the joint on the same side of one axis.

- external_abdominal_oblique_muscle and internal_abdominal_oblique_muscle share: abdominal_wall compression, lumbar_spine flexion, lumbar_spine lateral_flexion, thoracic_spine flexion, thoracic_spine lateral_flexion
- superior_head_of_lateral_pterygoid_muscle and inferior_head_of_lateral_pterygoid_muscle share: temporomandibular depression, temporomandibular lateral_excursion, temporomandibular protrusion (all their actions)
- superior_longitudinal_lingual_muscle and inferior_longitudinal_lingual_muscle share: tongue retraction, tongue shape_change (all their actions)
- superior_oblique_muscle and inferior_oblique_muscle share: eyeball abduction
- superior_rectus_muscle and inferior_rectus_muscle share: eyeball adduction
- superior_gemellus_muscle and inferior_gemellus_muscle share: hip lateral_rotation, hip stabilization (all their actions)
- superior_belly_of_omohyoid_muscle and inferior_belly_of_omohyoid_muscle share: hyoid depression, hyoid retraction, larynx depression (all their actions)
- medial_head_of_triceps_brachii and lateral_head_of_triceps_brachii share: elbow extension
- medial_head_of_flexor_hallucis_brevis and lateral_head_of_flexor_hallucis_brevis share: metatarsophalangeal flexion (all their actions)
- medial_head_of_gastrocnemius and lateral_head_of_gastrocnemius share: ankle plantarflexion, knee flexion (all their actions)
- anterior_fascicle_of_palatopharyngeus_muscle and posterior_fascicle_of_palatopharyngeus_muscle share: larynx elevation, pharynx elevation (all their actions)
- tibialis_anterior_muscle and tibialis_posterior_muscle share: subtalar inversion
- anterior_belly_of_digastric_muscle and posterior_belly_of_digastric_muscle share: hyoid elevation, larynx elevation
- scalenus_anterior_muscle and scalenus_posterior_muscle share: cervical_spine flexion, cervical_spine lateral_flexion, costovertebral elevation (all their actions)
- rectus_posterior_major_capitis_muscle and rectus_posterior_minor_capitis_muscle share: atlanto_occipital extension
- rhomboid_major_muscle and rhomboid_minor_muscle share: scapulothoracic downward_rotation, scapulothoracic retraction, scapulothoracic stabilization (all their actions)
- zygomaticus_major_muscle and zygomaticus_minor_muscle share: mouth elevation
- teres_major_muscle and teres_minor_muscle share: glenohumeral extension, glenohumeral stabilization
- pectoralis_major_muscle and pectoralis_minor_muscle share: costovertebral elevation, scapulothoracic depression, scapulothoracic protraction
- flexor_carpi_ulnaris and extensor_carpi_ulnaris share: wrist ulnar_deviation
- humeral_head_of_flexor_carpi_ulnaris and humeral_head_of_extensor_carpi_ulnaris share: wrist ulnar_deviation
- ulnar_head_of_flexor_carpi_ulnaris and ulnar_head_of_extensor_carpi_ulnaris share: wrist ulnar_deviation
- abductor_hallucis and adductor_hallucis share: metatarsophalangeal flexion

## A part's action missing from its muscle (each needs an [[except]] in the record): 1

The record check enforces the [[except]].

- vocalis_muscle has larynx tension, thyroarytenoid_muscle does not

## Head movements under the wrong joint: 0

Against the rule in docs/ADDING-REGIONS.md. A test keeps this at 0.

