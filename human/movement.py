"""Write a movement as a few key poses; get every frame of it, and what a body could not do.

    from human import movement
    result = movement.load("examples/stand_up.toml")
    result.motion["pos"]   # (frames, 22, 3)
    result.fails           # [] when all is well

README.md describes the file. A pose says only what changes: the rest carries over from the pose before.
"""
import dataclasses
import pathlib
import tomllib

import numpy as np

from . import body, curve, limits, rules
from . import skeleton as sk
from .skeleton import J, SIDES

FPS = 30
SOFT = 0.985        # of a straight leg: how a figure stands when nobody says
HEEL = 0.05         # the heel is this far behind the ankle
TOUCH = 0.02        # a part resting on something is no further from it than this, metres
SETTLE = 0.01       # flesh gives this much where a figure sits
SINK = 0.015        # and nothing goes further into a box than this
FOOT_HALF = 0.045   # half the width of a sole, for balance
MISS = 0.003        # a hand or foot is this near the place it was given

BODY = {"turn": 0.0, "lean": 0.0, "bend": 0.0, "chest_turn": 0.0, "side_bend": 0.0, "neck": 0.0, "shrug": 0.0}
HIPS = {"down": 0.0, "forward": 0.0, "left": 0.0}
FOOT = {"forward": 0.0, "out": 0.09, "up": 0.0, "pitch": 0.0, "turn": 8.0, "knee_out": 0.15}
ARM = {"raise": 0.0, "out": 8.0, "elbow": 12.0, "turn": 0.0}
MIRRORED = ("turn", "chest_turn", "side_bend", "hips.left")  # change sign with the sides


@dataclasses.dataclass
class Result:
    name: str
    motion: dict
    fails: list
    poses: list      # (seconds, name)
    boxes: list
    loop: bool


def standing():
    """How high the hip joints are over the floor when the figure stands with soft knees."""
    return sk.ANKLE_Y + (sk.THIGH + sk.SHANK) * SOFT


def default():
    state = {**BODY, **{f"hips.{k}": v for k, v in HIPS.items()}}
    for s in "lr":
        state |= {f"{s}_foot.{k}": v for k, v in FOOT.items()} | {f"{s}_arm.{k}": v for k, v in ARM.items()}
        state |= {f"{s}_arm.reach": 0.0, **{f"{s}_arm.{axis}": 0.0 for axis in "xyz"}}
    return state


def _group(state, key, given, known):
    unknown = set(given) - set(known)
    if unknown:
        raise ValueError(f"{key}: unknown {sorted(unknown)} (one of {', '.join(known)})")
    state.update({f"{key}.{k}": float(v) for k, v in given.items()})


def seated(box):
    """How far down the hips are with the thighs resting on a box."""
    top = box["centre"][1] + box["size"][1] / 2
    return standing() - (top + body.LIMBS["left thigh"][2] - SETTLE)


def read_pose(pose, before, boxes):
    """One [[pose]] on top of the one before it."""
    state = dict(before)
    for key, given in pose.items():
        if key in ("at", "name", "rests", "balanced"):
            continue
        if key in BODY:
            state[key] = float(given)
        elif key == "hips":
            given = dict(given)
            if "on" in given:  # sitting: the height comes from what is sat on
                box = given.pop("on")
                if box not in boxes:
                    raise ValueError(f"the hips are on {box!r}, and no [[box]] is called that")
                given["down"] = seated(boxes[box])
            _group(state, "hips", given, HIPS)
        elif key in ("feet", "left_foot", "right_foot"):
            for s in {"f": "lr", "l": "l", "r": "r"}[key[0]]:
                _group(state, f"{s}_foot", given, FOOT)
        elif key in ("arms", "left_arm", "right_arm"):
            for s in {"a": "lr", "l": "l", "r": "r"}[key[0]]:
                angles = {k: v for k, v in given.items() if k != "reach"}
                _group(state, f"{s}_arm", angles, ARM)
                state[f"{s}_arm.reach"] = 0.0
                if "reach" in given:  # [out, up, forward]: a place for the hand
                    state[f"{s}_arm.reach"] = 1.0
                    state |= {f"{s}_arm.{axis}": float(v) for axis, v in zip("xyz", given["reach"])}
        else:
            raise ValueError(f"pose {pose.get('name', '?')}: unknown {key!r}")
    return state


def swapped(state):
    """The same pose with left and right changed over."""
    out = {}
    for key, value in state.items():
        key = {"l_": "r_", "r_": "l_"}.get(key[:2], key[:2]) + key[2:]
        out[key] = -value if key in MIRRORED else value
    return out


def moved(state, forward):
    return {k: v + forward if k in ("hips.forward", "l_foot.forward", "r_foot.forward") else v for k, v in state.items()}


def keys(spec):
    """[(seconds, name, state, the pose as written)], repeats written out, and the period of a loop."""
    if not spec.get("pose"):
        raise ValueError("a movement needs at least one [[pose]]")
    out, state = [], default()
    for i, pose in enumerate(spec["pose"]):
        state = read_pose(pose, state, {b["name"]: b for b in spec.get("box", [])})
        if "at" not in pose:
            raise ValueError(f"pose {pose.get('name', i + 1)} needs `at`, its time in seconds")
        out.append((float(pose["at"]), pose.get("name", str(i + 1)), state, pose))
    for s in "lr":  # a hand that is not on its way yet already knows its first place, so it goes there straight
        first = next((k[2] for k in out if k[2][f"{s}_arm.reach"]), None)
        for _, _, state, _ in out:
            if first is None or state is first:
                break
            state.update({f"{s}_arm.{axis}": first[f"{s}_arm.{axis}"] for axis in "xyz"})
    times = [k[0] for k in out]
    if any(b <= a for a, b in zip(times, times[1:])):
        raise ValueError("each pose's `at` has to be later than the one before")
    again = spec.get("repeat")
    if again:  # the poses are one step: it is done `times` times, further `forward` each time
        long = again["seconds"]
        if times[-1] >= long:
            raise ValueError("repeat.seconds has to be later than the last pose")
        once, out = out, []
        for n in range(again["times"] + 1):
            for at, name, state, pose in once if n < again["times"] else once[:1]:
                state = swapped(state) if again.get("mirror") and n % 2 else state
                out.append((at + n * long, name, moved(state, n * again.get("forward", 0.0)), pose))
        return out, None
    if spec.get("loop"):
        if "seconds" not in spec or spec["seconds"] <= times[-1]:
            raise ValueError("a loop needs `seconds`, how long it takes to be back at its first pose")
        return out, float(spec["seconds"])
    if len(out) < 2:
        raise ValueError("a movement that is no loop needs at least two poses")
    return out, None


def place_foot(p, s, sign):
    """Ankle, toe and turn of one foot. It pivots on the ball with the heel up, on the heel with the toes up."""
    f = {k: p[f"{s}_foot.{k}"] for k in FOOT}
    turn = sk.ry(p["turn"] + sign * f["turn"])
    ankle = np.array([sign * f["out"], sk.ANKLE_Y + f["up"], f["forward"]])
    pivot = sk.FOOT if f["pitch"] > 0 else np.array([0.0, -sk.ANKLE_Y, -HEEL])
    tip = turn @ sk.rx(f["pitch"])
    at = ankle + turn @ pivot
    return at - tip @ pivot, at + tip @ (sk.FOOT - pivot), turn


def solve(p):
    """The 22 joints and the two hands' directions of one moment, and how far short any hand or foot falls."""
    pos, hands, short = np.zeros((22, 3)), np.zeros((2, 3)), {}
    # the place given is the middle of the hip joints, so a figure leans about its hips and not its waist
    hips = np.array([p["hips.left"], standing() - p["hips.down"], p["hips.forward"]])
    pelvis = hips - sk.ry(p["turn"]) @ sk.rx(p["lean"]) @ (sk.HIP * [0, 1, 1])
    _, chest = sk.torso(pos, pelvis, p["lean"], spine=p["bend"], neck=p["neck"], shrug=p["shrug"], twist=p["turn"],
                        chest_turn=p["chest_turn"], side_bend=p["side_bend"])
    for i, (s, sign) in enumerate(SIDES):
        side = "left" if s == "l" else "right"
        want, toe, turn = place_foot(p, s, sign)
        pole = turn @ np.array([sign * p[f"{s}_foot.knee_out"], 0.0, 1.0])
        knee, ankle = sk.two_bone(pos[J[f"{s}_hip"]], want, sk.THIGH, sk.SHANK, pole)
        short[f"{side} foot"] = float(np.linalg.norm(want - ankle))
        pos[J[f"{s}_knee"]], pos[J[f"{s}_ankle"]], pos[J[f"{s}_toe"]] = knee, ankle, toe + ankle - want

        arm = {k: p[f"{s}_arm.{k}"] for k in (*ARM, "reach", *"xyz")}
        shoulder = pos[J[f"{s}_shoulder"]]
        out = chest @ sk.rz(sign * arm["out"])
        down = np.array([0.0, -1.0, 0.0])
        elbow = shoulder + sk.UPPER * (out @ sk.rx(-arm["raise"]) @ down)
        fore = out @ sk.rx(-arm["raise"]) @ sk.ry(sign * arm["turn"]) @ sk.rx(-arm["elbow"]) @ down
        wrist = elbow + sk.FORE * fore
        if arm["reach"] > 1e-6:  # on its way to a place: part of the way there from where the angles put it
            grip = wrist + fore * sk.GRIP
            grip = grip + arm["reach"] * (np.array([sign * arm["x"], arm["y"], arm["z"]]) - grip)
            back = elbow - (shoulder + wrist) / 2 + chest @ np.array([sign * 0.02, 0.0, -0.05])
            for _ in range(12):  # the hand goes on from the forearm, so settle the two
                elbow, wrist = sk.two_bone(shoulder, grip - fore * sk.GRIP, sk.UPPER, sk.FORE, back)
                fore = sk.unit(fore + sk.unit(wrist - elbow))
            short[f"{side} hand"] = float(np.linalg.norm(wrist + fore * sk.GRIP - grip))
        pos[J[f"{s}_elbow"]], pos[J[f"{s}_wrist"]], hands[i] = elbow, wrist, fore
    return pos, hands, short


def contacts(found, count, period):
    """(planted, heels up), as rules.run takes them: a foot whose place is the same in two poses stays there."""
    planted, up = {}, {"l": [], "r": []}
    pairs = list(zip(found, found[1:]))
    if period:
        pairs.append((found[-1], (found[0][0] + period, *found[0][1:])))
    for (t0, _, a, _), (t1, _, b, _) in pairs:
        for s in "lr":
            fixed = [f"{s}_foot.{k}" for k in ("forward", "out", "up", "turn")] + ["turn"]
            if a[f"{s}_foot.up"] != 0 or any(a[k] != b[k] for k in fixed):
                continue
            first, last = np.ceil(t0 * FPS - 1e-6), min(np.floor(t1 * FPS + 1e-6), count - 1)
            if last <= first:
                continue
            window = [(first - 0.25) / count, (last + 0.25) / count]
            tips = a[f"{s}_foot.pitch"], b[f"{s}_foot.pitch"]
            if min(tips) >= 0:
                planted.setdefault(f"{s}_toe", []).append(window)
                if max(tips) == 0:
                    planted.setdefault(f"{s}_ankle", []).append(window)
                else:
                    up[s].append(window)
    return planted, up


def hull(points):
    """The corners of the smallest outline round some points on the floor, in order."""
    points = sorted(map(tuple, points))

    def half(run):
        out = []
        for p in run:
            while len(out) > 1 and ((out[-1][0] - out[-2][0]) * (p[1] - out[-2][1])
                                    - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0])) <= 0:
                out.pop()
            out.append(p)
        return out[:-1]
    return np.array(half(points) + half(points[::-1]))


def steadiness(pos, feet):
    """How far the weight is inside the outline of the feet that are down, metres; negative outside it."""
    corners = []
    for s in feet:
        ankle, toe = pos[J[f"{s}_ankle"]], pos[J[f"{s}_toe"]]
        ahead = sk.unit((toe - ankle) * [1, 0, 1])
        across = np.array([ahead[2], 0.0, -ahead[0]]) * FOOT_HALF
        heel = ankle - ahead * body.HEEL_BEHIND_ANKLE if ankle[1] < sk.ANKLE_Y + 0.01 else toe
        corners += [end + side for end in (heel, toe + ahead * body.TOE_BEYOND_JOINT) for side in (across, -across)]
    edge = hull(np.array(corners)[:, [0, 2]])
    whole = sum(m for _, _, m, _ in body.MASSES)
    at = sum(m * (pos[J[a]] + (pos[J[b]] - pos[J[a]]) * part) for a, b, m, part in body.MASSES)[[0, 2]] / whole
    along = np.roll(edge, -1, axis=0) - edge
    return float(((along[:, 0] * (at - edge)[:, 1] - along[:, 1] * (at - edge)[:, 0]) / np.linalg.norm(along, axis=1)).min())


def pose_fails(found, motion, boxes):
    """What a pose says about itself: `rests` on something, or `balanced` on its feet."""
    fails = []
    for at, name, state, pose in found:
        pos = motion["pos"][min(int(round(at * FPS)), len(motion["pos"]) - 1)]
        for box, part in pose.get("rests", {}).items():
            if box not in boxes:
                raise ValueError(f"pose {name} rests on {box!r}, and no [[box]] is called that")
            for points, radii in body.parts(pos, part):
                clear, off = body.support(points, radii, boxes[box])
                if clear > TOUCH:
                    far = f"{off * 1000:.0f} mm past its edge" if clear == np.inf else f"{clear * 1000:.0f} mm clear of it"
                    fails.append(f"pose {name}: the {part} should rest on the {box}, {far}")
        if pose.get("balanced"):
            feet = [s for s in "lr" if state[f"{s}_foot.up"] == 0]
            inside = steadiness(pos, feet) if feet else -np.inf
            if inside < 0:
                fails.append(f"pose {name}: it would fall, the weight is {-inside * 1000:.0f} mm outside the feet")
    return fails


def turn_fails(found, allow):
    """The upper arm turned about its own length further than a shoulder does."""
    fails = []
    for _, name, state, _ in found:
        for s, side in (("l", "left"), ("r", "right")):
            got = state[f"{s}_arm.turn"]
            way = "turn_out" if got > 0 else "turn_in"
            most = allow.get(f"arm_{way}", limits.ARM[way])
            if abs(got) > most + 0.5:
                fails.append(f"pose {name}: the {side} arm is turned {way[5:]} {abs(got):.0f} degrees, over {most:.0f}")
    return fails


def box_fails(motion, boxes, at):
    worst = {}
    for f, pos in enumerate(motion["pos"]):
        solids = {"trunk": body.trunk(pos), "head": (pos[J["head"]][None], np.array([sk.RADIUS["head"]])),
                  **{limb: body.limb(pos, limb) for limb in body.LIMBS}}
        for part, solid in solids.items():
            for name, box in boxes.items():
                deep = body.box_depth(*solid, box)
                if deep > max(SINK, worst.get((part, name), (0, 0))[0]):
                    worst[part, name] = deep, f
    return [f"the {part} goes {deep * 1000:.0f} mm into the {name} at {at(f)}" for (part, name), (deep, f) in worst.items()]


def build(spec):
    """A Result from a description already read (the same words as the file's)."""
    known = {"name", "loop", "seconds", "repeat", "allow", "box", "pose"}
    if set(spec) - known:
        raise ValueError(f"unknown {sorted(set(spec) - known)} (one of {', '.join(sorted(known))})")
    found, period = keys(spec)
    names = list(found[0][2])
    long = period or found[-1][0] - found[0][0]
    count = int(round(long * FPS)) + (0 if period else 1)
    start = found[0][0]
    found = [(at - start, *rest) for at, *rest in found]
    rows = curve.sample([k[0] for k in found], [[k[2][n] for n in names] for k in found], np.arange(count) / FPS, period)
    pos, hands, short = zip(*(solve(dict(zip(names, row))) for row in rows))
    motion = {"pos": np.array(pos), "hands": np.array(hands)}
    times = np.array([k[0] for k in found])

    def at(f):
        return f"{f / FPS:.2f} s (near pose {found[int(np.abs(times - f / FPS).argmin())][1]})"

    fails = []
    for limb in sorted({name for frame in short for name in frame}):
        miss = [frame.get(limb, 0.0) for frame in short]
        if max(miss) > MISS:
            fails.append(f"the {limb} is {max(miss) * 1000:.0f} mm short of its place at {at(int(np.argmax(miss)))}")
    boxes = {b["name"]: b for b in spec.get("box", [])}
    planted, heels_up = contacts(found, count, period)
    fails += turn_fails(found, spec.get("allow", {})) + pose_fails(found, motion, boxes) + box_fails(motion, boxes, at)
    fails += rules.run(motion, planted, heels_up, loop=bool(period), allow=spec.get("allow"), at=at)
    return Result(spec.get("name", "movement"), motion, fails, [(k[0], k[1]) for k in found], list(boxes.values()), bool(period))


def load(path):
    return build(tomllib.loads(pathlib.Path(path).read_text()))
