"""Write vocab/*.json, the atlas's fixed lists. Edit the lists here, then run:

    uv run python tools/make_vocab.py

The bone, joint and movement lists are our own working vocabulary, written
before any source was chosen. Reconcile them with the sources at import time.
The training areas are a short list of the names a training app uses.
"""

import json
from pathlib import Path

VOCAB = Path(__file__).resolve().parent.parent / "vocab"

BONES = {
    "bone": """frontal parietal occipital temporal sphenoid ethmoid zygomatic maxilla mandible
        nasal lacrimal palatine vomer inferior_nasal_concha hyoid malleus incus stapes
        cervical_vertebrae thoracic_vertebrae lumbar_vertebrae sacrum coccyx ribs sternum
        clavicle scapula humerus radius ulna scaphoid lunate triquetrum pisiform trapezium
        trapezoid capitate hamate metacarpals hand_phalanges ilium ischium pubis femur patella
        tibia fibula talus calcaneus navicular cuboid medial_cuneiform intermediate_cuneiform
        lateral_cuneiform metatarsals foot_phalanges
        hip_bone sesamoid""",
    "cartilage": """costal_cartilage thyroid_cartilage cricoid_cartilage arytenoid_cartilage
        epiglottis auricular_cartilage nasal_cartilage intervertebral_disc""",
    # Not bones, but real muscles attach to them.
    "soft_tissue": """skin fascia aponeurosis ligament tendon raphe mucosa muscle eyeball
        tarsal_plate interosseous_membrane joint_capsule organ""",
}

SPINE = "flexion extension lateral_flexion ipsilateral_rotation contralateral_rotation"
BALL = "flexion extension abduction adduction medial_rotation lateral_rotation"
DIGIT = "flexion extension abduction adduction"

# Single bones of the group ids above. Both stay valid: use the single bone when
# a source names which one, the group when it does not.
NUMBERED = {
    "cervical_vertebrae": [("cervical_vertebra_{}", range(1, 8))],
    "thoracic_vertebrae": [("thoracic_vertebra_{}", range(1, 13))],
    "lumbar_vertebrae": [("lumbar_vertebra_{}", range(1, 6))],
    "ribs": [("rib_{}", range(1, 13))],
    "metacarpals": [("metacarpal_{}", range(1, 6))],
    "metatarsals": [("metatarsal_{}", range(1, 6))],
    # Digits count from the thumb and the great toe, which have no middle phalanx.
    "hand_phalanges": [("hand_proximal_phalanx_{}", range(1, 6)),
                       ("hand_middle_phalanx_{}", range(2, 6)),
                       ("hand_distal_phalanx_{}", range(1, 6))],
    "foot_phalanges": [("foot_proximal_phalanx_{}", range(1, 6)),
                       ("foot_middle_phalanx_{}", range(2, 6)),
                       ("foot_distal_phalanx_{}", range(1, 6))],
}

JOINTS = {
    "temporomandibular": "elevation depression protrusion retrusion lateral_excursion",
    "atlanto_occipital": SPINE,
    "cervical_spine": SPINE,
    "thoracic_spine": SPINE,
    "lumbar_spine": SPINE,
    "costovertebral": "elevation depression",
    "scapulothoracic": "elevation depression protraction retraction upward_rotation downward_rotation",
    "glenohumeral": BALL + " horizontal_abduction horizontal_adduction",
    "elbow": "flexion extension",
    "radioulnar": "pronation supination",
    "wrist": "flexion extension radial_deviation ulnar_deviation",
    "thumb_carpometacarpal": DIGIT + " opposition reposition",
    "metacarpophalangeal": DIGIT,
    "interphalangeal_hand": "flexion extension",
    "hip": BALL,
    "knee": "flexion extension medial_rotation lateral_rotation",
    "ankle": "dorsiflexion plantarflexion",
    "subtalar": "inversion eversion",
    "metatarsophalangeal": DIGIT,
    "interphalangeal_foot": "flexion extension",
    # Not joints: soft parts that muscles move.
    "eyeball": "elevation depression abduction adduction intorsion extorsion",
    "eyelid": "opening closing",
    "brow": "elevation depression adduction wrinkling",
    "nose": "dilation constriction wrinkling",
    "mouth": "opening closing elevation depression retraction protrusion compression",
    "ear": "elevation protraction retraction",
    "scalp": "protraction retraction",
    "tongue": "elevation depression protrusion retraction shape_change",
    "hyoid": "elevation depression protraction retraction",
    "larynx": "elevation depression opening closing tension relaxation",
    "soft_palate": "elevation depression tension",
    "pharynx": "elevation constriction",
    "middle_ear": "damping",
    "diaphragm": "depression",
    "abdominal_wall": "compression",
    "pelvic_floor": "elevation constriction",
    "sphincter": "constriction",
}

TRAINING_AREAS = """chest_upper chest_mid chest_lower lats traps_upper traps_mid rhomboids erectors
    delts_front delts_side delts_rear rotator_cuff biceps brachialis triceps forearms abs
    obliques quads hamstrings glutes adductors abductors calves hip_flexors neck
    cardiovascular"""

REGIONS = "head neck back thorax abdomen pelvis shoulder arm forearm hand hip thigh leg foot"
ROLES = "prime_mover synergist stabiliser unspecified"


def main() -> None:
    groups = {name.format(n): group for group, patterns in NUMBERED.items()
              for name, numbers in patterns for n in numbers}
    movements = sorted({m for text in JOINTS.values() for m in text.split()})
    files = {
        "bones": {bone: kind for kind, text in BONES.items() for bone in text.split()}
        | dict.fromkeys(groups, "bone"),
        "bone_groups": groups,
        "joints": {joint: text.split() for joint, text in JOINTS.items()},
        "movements": movements,
        "regions": REGIONS.split(),
        "roles": ROLES.split(),
        "training_areas": TRAINING_AREAS.split(),
    }
    VOCAB.mkdir(exist_ok=True)
    for name, value in files.items():
        (VOCAB / f"{name}.json").write_text(json.dumps(value, indent=1) + "\n")


if __name__ == "__main__":
    main()
