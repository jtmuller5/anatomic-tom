# The skeleton

One definition, in `data/skeleton/skeleton.json`, made by `tools/make_skeleton.py` from the atlas bones, the
joint centres of `rig.json` and the ranges in `movements.csv`. Change an input, run the script, and
`--check` (a test does) keeps the committed file honest. Joint centres are `rig.json`'s where it has one (a few joints it turns about a second point too:
`other_rig_centres`). `rig.json` stays as it is: it holds which bones each
movement carries and how, which the skeleton does not.

## What a joint has

`parent`, `link` (the body it moves), `position` (rest, metres, +Y up, +Z front, +X the body's left), `end`,
`length`, `rest_rotation`, `axes`. Each axis has a direction, the movement a right-hand turn about it makes
(`positive`) and its opposite, `isb`, a note, and `limits` with a source id (in the rig's `sources.json`; `null`
means no source was found). Spine limits are for a whole region, shared by its levels.

A pose is `{joint id: quaternion x y z w, parent relative}`, plus `root` for the pelvis. `atlas/skeleton.py`
has `positions`, `turn`, `expand` and `reduce`.

`links` lists each link's bones and the muscles that start or end on them. Each link's `meshes` lists its bone
shapes; every bone shape is on exactly one. Muscle ends on things with no link (ligament, fascia, tendon, skin,
the coccyx, the ear bones and so on) are listed in `muscle_bones_without_a_link`.

## Joints

| type | count |
|---|---|
| lumbar, thoracic, cervical levels | 5, 12, 7 |
| atlanto-occipital, jaw | 1, 1 |
| per side: sternoclavicular, acromioclavicular, glenohumeral, elbow, radioulnar, wrist | 6 |
| per side: thumb CMC, 5th CMC, MCP 1-5, finger IPs | 1, 1, 5, 9 |
| per side: hip, knee, patellofemoral, ankle, subtalar, MTP 1-5, toe IPs | 1, 1, 1, 1, 1, 5, 9 |

108 joints, 192 axes. `not_in_skeleton` gives the vocabulary joints left out (soft tissue; ribs, which ride on their vertebra; the coccyx, which has no shape).

## ISB

Read in full text: Wu et al. 2002 (ankle, hip, spine) and 2005 (shoulder, elbow, wrist, hand). Each axis says
which of these it is:

- `isb` (26 axes): built as the paper says, from landmarks we find as extreme points of our bones. They are not
  palpated landmarks, so expect a few degrees of difference.
- `approximated` (153): spine (no pedicle landmarks), wrist, hand, toes, ankle turn.
- `deviated` (6): the shoulder's flexion and abduction are turns about fixed body axes, not ISB's plane of
  elevation and elevation; the subtalar axis is the gait model's that `rig.json` uses.
- `not covered` (7): knee, kneecap, jaw.

The rest pose is the atlas as modelled, not ISB's neutral: the elbows are bent 12.5° and 12.8°, the knees 3.4°
(`rest_flexion`). A limit counts from anatomical neutral, so allow for that.

## Two more poses

`t_pose` (arms out, palms down, legs upright; the thumb is not turned to VRM's 45°) and `figure_neutral`
(limbs straight, arms hanging: where the 22-point rotations are all nothing). `vrm` maps 53 VRM 1.0 humanoid
bone names to joints (`hips` is the pelvis link). It was written from the VRM bone list as we know it, not
checked against the specification text.

## Characters

A character is the skeleton with other lengths: `characters/<name>.json` holds each of the 22 points' offset
from its parent in the neutral pose. `atlas_man` is measured on the atlas.
A character holds only those 22-point lengths, not the other joints'. Nothing rescales the atlas meshes yet.

## The 22 points

The figure's points are a reduced view. `points` names the joint behind each (`spine1` L2-L3, `spine2`
T11-T12, `spine3` T7-T8, `neck` C7-T1, `head` atlanto-occipital, `collar` SC, `toe` 2nd MTP).

- To the full skeleton (`expand`): each segment turns the joints inside it. The spine turns as one from each
  trunk point up to the next, so it kinks at L2-L3, T11-T12 and T7-T8 instead of curving. The blade follows
  the collarbone. The 22 points then land where the figure has them, to within the atlas man's own left-right
  difference: at most 4.1 mm on the twelve movements, 1.8 mm on average.
- To the figure (`reduce`): lost are the spine's curve between the four points, the blade on the collarbone,
  the forearm's turn, fingers and thumb, the subtalar joint, other toes and the jaw.

## Positions to rotations

`atlas/pose.py`. Twist of the upper arm and thigh comes from the bend plane of elbow and knee. Straight limbs:
under 8 mm off the root-end line the plane is noise and is not read, above 25 mm it is; in between it is
blended, and the gap is filled from the bent frames on either side along the bone's smallest turns. A limb that
never bends takes the parent's twist. Trunk twist is shared evenly between pelvis and chest.

Unknown from positions, and left at nothing: the forearm's turn, the wrist, the head about its own axis, the
foot's roll. `pose.solve` reads positions only; the exporter also reads the movement files' `hands` and turns
the wrist to point the hand that way (its twist stays unknown).

The root is centred on what is left over after fitting, so it can differ from the pelvis point by under 1 mm.
Without that the worst point is 1.26 mm off. Lengths are fixed; the input is whole millimetres.

