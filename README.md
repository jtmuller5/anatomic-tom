# anatomic-tom

A simple human body you can animate with a few lines of text. It has 22 joints and a set of rules, and it tells
you when a movement is one a body can't do.

![A figure doing a push-up, kneeling down onto all fours and walking](docs/movements.gif)

This is a working draft made with AI help, and no anatomist has read it. Don't use it for medical decisions.

## Make a movement

You need [uv](https://docs.astral.sh/uv/). Write a few key poses in a file, `wave.toml`:

```toml
name = "Wave"
loop = true
seconds = 0.9

[[pose]]
at = 0.0
right_arm = { out = 75, turn = 90, elbow = 100 }

[[pose]]
at = 0.45
right_arm = { elbow = 55 }
```

Then run it:

```bash
uv run python -m human wave.toml
```

That checks the movement and writes `wave.html`, a page that plays it offline in any browser. A pose says only
what changes. Everything else carries over from the pose before.

If the body can't do it, you get the reason and the time. With `elbow = 170` in the first pose, one of the messages is:

```
right elbow flexion 170 over 145 at 0.00 s (near pose 1)
```

[human/examples/](human/examples) has six to start from: a wave, a walk, standing up from a chair, a push-up, kneeling
down onto all fours, and a crawl.

## What a pose can say

Distances are in metres, angles in degrees and times in seconds. Forward is where the figure faces.

| In a pose | Meaning |
|---|---|
| `at` | the time. Every pose needs one. |
| `name` | what messages and the page call the pose |
| `hips` | `down` from standing, `forward`, `left`, or `on = "<box>"` to sit on a box |
| `lean`, `bend` | the whole trunk tipped forward from the hips, and the spine curled forward |
| `chest_turn`, `side_bend`, `turn` | the chest turned to its left, the chest bent to its left, the whole body turned to its left |
| `neck`, `shrug` | the head forward, the shoulders up |
| `feet`, `left_foot`, `right_foot` | `forward`, `out`, `up`, `pitch` (heel up is positive), `turn`, `knee_out` |
| `arms`, `left_arm`, `right_arm` | `raise` forward, `out` to the side, `elbow` bend, `turn` of the upper arm, or `reach = [out, up, forward]` to put the hand in a place |
| `knees`, `left_knee`, `right_knee` | kneeling: `forward`, `out`, `up`, `turn`, `pitch` of the foot (80 tucks the toes under, 145 lays the top of the foot down), or `on = "<box>"`. `{}` keeps the toes where they are, or puts a second knee beside the first. `feet` stands the leg up again. |
| `hands`, `left_hand`, `right_hand` | flat on the floor: `forward`, `out`, `up`, `turn`, `elbow_out` (0 tucked in, 90 out to the side), or `on = "<box>"`. `arms` lifts the hand off again. |
| `plank` | a straight line from the feet or knees to the shoulders, tipped this far forward. `hips` or `lean` ends it. |
| `rests` | `{ seat = "thighs" }`: the thighs have to touch the box named `seat` |
| `balanced = true` | the weight has to be over the feet, knees and hands that are down in this pose |

A hand or a knee that is `on` a box has to be over it, and hips `on` a box have to have the thighs on it.

| In the file | Meaning |
|---|---|
| `loop = true`, `seconds` | the movement returns to its first pose, and how long one loop takes |
| `repeat` | `{ times, seconds, forward, mirror }`: do the poses again, further on, with the sides swapped |
| `[[box]]` | something solid, with a `name`, `centre` and `size` |
| `allow` | a limit the movement passes on purpose, such as `{ hip_flexion = 140 }` |

A foot, knee or hand that is in the same place in two poses, and not `up`, stays there between them.

On the knees, `hips.down` isn't used: `forward` says how far the hips are over the knees and the height follows. With
both knees down in different places, the hips have to be halfway between them.

## The rules

The checks cover how far joints go, arms going into the trunk or the legs, feet crossing, the body going into a
box or the floor, planted feet, knees and hands that slide, and jerky motion.
[human/limits.toml](human/limits.toml) holds the joint limits. Each says where its number comes from, or that we
chose it. Most come from [the movement table](anatomy/data/rig/movements.csv) in this repository.

You can check a motion from another tool too:

```python
from human import rules

fails = rules.run(motion, planted={"l_toe": [[0, 1]], "r_toe": [[0, 1]]}, loop=False)
```

`motion` is `{"pos": (frames, 22, 3), "hands": (frames, 2, 3)}` at 30 frames a second, y up, facing +z.
[human/skeleton.py](human/skeleton.py) lists the joints. `fails` is a list of sentences, empty when all is well.

To change the figure's size, copy [human/proportions.toml](human/proportions.toml), edit it, and pass it with
`--figure my-figure.toml`.

## Not working yet

- Lying down, sitting on the floor, and leaning on the forearms.
- Strength. A hand can carry the whole weight and the checks don't object.
- Turning the forearm, or the leg at the hip.
- Balance while moving. `balanced` treats the pose as if the figure stood still in it.
- Noticing an arm that goes through the head or the other arm, or a thigh through the other thigh.
- Export to GLB or BVH.

## The detailed anatomy

[anatomy/](anatomy) is a separate, more detailed model: 339 muscle records with their sources, 3D bones and
muscles, a skeleton with 108 joints, and a web viewer. It has its own README and runs from its own folder.

## Licence

The code is MIT. The data, the figure's measurements and the documents are CC BY 4.0. [LICENSES.md](LICENSES.md) says which is which.

The figure's joint distances were measured on BodyParts3D. If you show the figure, credit it with the line in
[CREDITS.md](CREDITS.md).
