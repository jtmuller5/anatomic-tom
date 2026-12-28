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
from . import support as on
from . import skeleton as sk
from .skeleton import J, SIDES
from .support import FOOT, HAND, KNEE, SETTLE

FPS = 30
SOFT = 0.985        # of a straight leg: how a figure stands when nobody says
STIFF = 0.998       # and in a plank
TOUCH = 0.02        # a part resting on something is no further from it than this, metres
SINK = 0.015        # and nothing goes further into a box than this
EDGE = 0.002        # a hand or knee is off a box when it is this far past its edge
MISS = 0.003        # a hand or foot is this near the place it was given

BODY = {"turn": 0.0, "lean": 0.0, "bend": 0.0, "chest_turn": 0.0, "side_bend": 0.0, "neck": 0.0, "shrug": 0.0}
HIPS = {"down": 0.0, "forward": 0.0, "left": 0.0}
ARM = {"raise": 0.0, "out": 8.0, "elbow": 12.0, "turn": 0.0}
STEPS = tuple(f"{s}_{part}.forward" for s in "lr" for part in ("knee", "hand"))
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
    state = {**BODY, **{f"hips.{k}": v for k, v in HIPS.items()}, "plank": 0.0, "plank.on": 0.0}
    for s in "lr":
        state |= {f"{s}_foot.{k}": v for k, v in FOOT.items()} | {f"{s}_arm.{k}": v for k, v in ARM.items()}
        state |= {f"{s}_arm.reach": 0.0, **{f"{s}_arm.{axis}": 0.0 for axis in "xyz"}}
        # a knee or a hand is `down` when it carries weight, on ground this high
        state |= {f"{s}_knee.{k}": v for k, v in KNEE.items()} | {f"{s}_knee.down": 0.0, f"{s}_knee.ground": 0.0, f"{s}_knee.box": 0.0}
        state |= {f"{s}_hand.{k}": v for k, v in HAND.items()} | {f"{s}_hand.down": 0.0, f"{s}_hand.ground": 0.0, f"{s}_hand.box": 0.0}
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


def _ground(state, part, given, boxes):
    """`on` in a knee's or a hand's words: the box it is on. Taken out of given."""
    if "on" in given:
        box = given.pop("on")
        if box != "floor" and box not in boxes:
            raise ValueError(f"{part} is on {box!r}, and no [[box]] is called that")
        state[f"{part}.box"] = 0.0 if box == "floor" else 1.0 + list(boxes).index(box)


def read_pose(pose, before, boxes):
    """One [[pose]] on top of the one before it."""
    state, knelt = dict(before), []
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
            state["plank.on"] = 0.0
        elif key == "plank":
            state |= {"plank": float(given), "plank.on": 1.0}
        elif key in ("feet", "left_foot", "right_foot"):
            for s in {"f": "lr", "l": "l", "r": "r"}[key[0]]:
                _group(state, f"{s}_foot", given, FOOT)
                state[f"{s}_knee.down"] = 0.0
        elif key in ("knees", "left_knee", "right_knee"):
            for s in {"k": "lr", "l": "l", "r": "r"}[key[0]]:
                own = dict(given)
                _ground(state, f"{s}_knee", own, boxes)
                _group(state, f"{s}_knee", own, KNEE)
                if not before[f"{s}_knee.down"]:
                    knelt.append((s, own))
                state[f"{s}_knee.down"] = 1.0
        elif key in ("hands", "left_hand", "right_hand"):
            for s in {"h": "lr", "l": "l", "r": "r"}[key[0]]:
                own = dict(given)
                _ground(state, f"{s}_hand", own, boxes)
                _group(state, f"{s}_hand", own, HAND)
                state[f"{s}_hand.down"] = 1.0
        elif key in ("arms", "left_arm", "right_arm"):
            for s in {"a": "lr", "l": "l", "r": "r"}[key[0]]:
                angles = {k: v for k, v in given.items() if k != "reach"}
                _group(state, f"{s}_arm", angles, ARM)
                state[f"{s}_arm.reach"] = state[f"{s}_hand.down"] = 0.0
                if "reach" in given:  # [out, up, forward]: a place for the hand
                    state[f"{s}_arm.reach"] = 1.0
                    state |= {f"{s}_arm.{axis}": float(v) for axis, v in zip("xyz", given["reach"])}
        else:
            raise ValueError(f"pose {pose.get('name', '?')}: unknown {key!r}")
    if "lean" in pose and "plank" not in pose:
        state["plank.on"] = 0.0
    on.find_ground(state, boxes)
    alone = [s for s, _ in knelt if not before[f"{'r' if s == 'l' else 'l'}_knee.down"]]
    for s, own in knelt:  # nobody said where: beside the knee that is down already, or else the toes stay
        other = "r" if s == "l" else "l"
        place = ({"forward": before[f"{other}_knee.forward"], "out": before[f"{other}_knee.out"]} if s not in alone
                 else dict(zip(("forward", "out"), on.knee_under(state, s, dict(SIDES)[s]))))
        state |= {f"{s}_knee.{k}": v for k, v in place.items() if k not in own and "forward" not in own}
    on.find_ground(state, boxes)   # a knee may have been given its place just now
    if alone and "forward" not in pose.get("hips", {}):  # and the hips go over the first knee
        state["hips.forward"] = float(np.mean([state[f"{s}_knee.forward"] for s in alone]))
    return state


def swapped(state):
    """The same pose with left and right changed over."""
    out = {}
    for key, value in state.items():
        key = {"l_": "r_", "r_": "l_"}.get(key[:2], key[:2]) + key[2:]
        out[key] = -value if key in MIRRORED else value
    return out


def moved(state, forward):
    return {k: v + forward if k in ("hips.forward", "l_foot.forward", "r_foot.forward", *STEPS) else v for k, v in state.items()}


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
        for part, words in (("knee", KNEE), ("hand", HAND)):  # and so do a knee and a hand that come down later
            first = next((k[2] for k in out if k[2][f"{s}_{part}.down"]), None)
            for _, _, state, _ in out:
                if first is None or state is first:
                    break
                state.update({f"{s}_{part}.{k}": first[f"{s}_{part}.{k}"] for k in (*words, "ground", "box")})
    first = next((k[2] for k in out if k[2]["plank.on"]), None)
    for _, _, state, _ in out:
        if first is None or state is first:
            break
        state["plank"] = first["plank"]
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


def solve(p):
    """The 22 joints and the two hands' directions of one moment, and how far short any hand or foot falls."""
    pos, hands, short = np.zeros((22, 3)), np.zeros((2, 3)), {}
    # the place given is the middle of the hip joints, so a figure leans about its hips and not its waist
    hips, lean = np.array([p["hips.left"], standing() - p["hips.down"], p["hips.forward"]]), p["lean"]
    legs = {s: on.place_leg(p, s, sign) for s, sign in SIDES}
    kneels = max(p["l_knee.down"], p["r_knee.down"])
    if p["plank.on"] > 1e-9:  # one straight line from the ankles, or from the knees that are down
        line = sk.ry(p["turn"]) @ sk.rx(p["plank"]) @ np.array([0.0, 1.0, 0.0])
        ends = [leg[0] + line * (sk.THIGH + sk.SHANK) * STIFF if leg[3] is None else leg[3] + line * sk.THIGH for leg in legs.values()]
        hips = hips + p["plank.on"] * (np.mean(ends, axis=0) * [0, 1, 1] + [p["hips.left"], 0, 0] - hips)
        lean = lean + p["plank.on"] * (p["plank"] - lean)
    if kneels > 1e-9:
        height, far = on.hips_over_knees(p, hips, {s: leg[3] for s, leg in legs.items()})
        hips[1] += kneels * (height - hips[1])
        short["body"] = max(far, 0.0)
    pelvis = hips - sk.ry(p["turn"]) @ sk.rx(lean) @ (sk.HIP * [0, 1, 1])
    _, chest = sk.torso(pos, pelvis, lean, spine=p["bend"], neck=p["neck"], shrug=p["shrug"], twist=p["turn"],
                        chest_turn=p["chest_turn"], side_bend=p["side_bend"])
    for i, (s, sign) in enumerate(SIDES):
        side = "left" if s == "l" else "right"
        want, toe, turn, down = legs[s]
        pole = turn @ np.array([sign * p[f"{s}_foot.knee_out"], 0.0, 1.0])
        if down is not None:
            pole = sk.unit(pole) + p[f"{s}_knee.down"] * (sk.unit(down - pos[J[f"{s}_hip"]]) - sk.unit(pole))
        knee, ankle = sk.two_bone(pos[J[f"{s}_hip"]], want, sk.THIGH, sk.SHANK, pole)
        short[f"{side} foot"] = float(np.linalg.norm(want - ankle))
        if p[f"{s}_knee.down"] > 1 - 1e-6 and p[f"{s}_knee.up"] < 1e-6:
            short[f"{side} knee"] = float(np.linalg.norm(down - knee))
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
        flat = p[f"{s}_hand.down"]
        if flat > 1e-9:  # the hand goes flat on something and the arm follows from it
            place, way = on.place_hand(p, s, sign)
            open_ = np.radians(p[f"{s}_hand.elbow_out"])
            back = sk.unit(elbow - (shoulder + wrist) / 2)
            back = back + flat * (sk.unit(chest @ np.array([sign * np.sin(open_), -np.cos(open_), -0.5])) - back)
            want = wrist + flat * (place - wrist)
            elbow, wrist = sk.two_bone(shoulder, want, sk.UPPER, sk.FORE, back)
            fore = sk.unit(fore + flat * (way - fore))
            if flat > 1 - 1e-6:
                short[f"{side} hand"] = float(np.linalg.norm(want - wrist))
        pos[J[f"{s}_elbow"]], pos[J[f"{s}_wrist"]], hands[i] = elbow, wrist, fore
    return pos, hands, short


def pose_fails(found, motion, boxes):
    """What a pose says about itself: `rests` on something, or `balanced` on its feet."""
    fails = []
    for at, name, state, pose in found:
        pos = motion["pos"][min(int(round(at * FPS)), len(motion["pos"]) - 1)]
        seat = pose.get("hips", {}).get("on")   # who sits on a box touches it
        for box, part in [*([(seat, "thighs")] if seat else []), *pose.get("rests", {}).items()]:
            if box not in boxes:
                raise ValueError(f"pose {name} rests on {box!r}, and no [[box]] is called that")
            for points, radii in body.parts(pos, part):
                clear, off = body.support(points, radii, boxes[box])
                if clear > TOUCH:
                    far = f"{off * 1000:.0f} mm past its edge" if clear == np.inf else f"{clear * 1000:.0f} mm clear of it"
                    fails.append(f"pose {name}: the {part} should rest on the {box}, {far}")
        if pose.get("balanced"):
            standing_on, names = on.under(pos, motion["hands"][min(int(round(at * FPS)), len(motion["hands"]) - 1)], state)
            inside = on.steadiness(pos, standing_on) if standing_on else 0.0
            if not standing_on:
                fails.append(f"pose {name}: it would fall, nothing holds it up")
            if inside < 0:
                fails.append(f"pose {name}: it would fall, the weight is {-inside * 1000:.0f} mm outside the {' and '.join(names) or 'feet'}")
    return fails


def off_box_fails(found, rows, period, boxes, at):
    """A hand or a knee that carries weight on a box has to be over that box, in every frame and at each pose."""
    keys = [(t, state) for t, _, state, _ in found]
    moments = [(t, state, {i}) for i, (t, state) in enumerate(keys)]
    times = np.array([t for t, _ in keys])
    for f, row in enumerate(rows):
        i = int(np.searchsorted(times, f / FPS + 1e-9, side="right")) - 1
        moments.append((f / FPS, row, {i, (i + 1) % len(keys) if period else min(i + 1, len(keys) - 1)}))
    worst = {}
    for t, p, near in moments:
        for s, sign in SIDES:
            for part, side in ((f"{s}_hand", "hand"), (f"{s}_knee", "knee")):
                ends = [keys[i][1] for i in near]
                on_its_way = np.ptp([q[f"{part}.ground"] for q in ends]) > TOUCH and len({q[f"{part}.box"] for q in ends}) > 1
                if on_its_way or any(q[f"{part}.down"] < 1 or q[f"{part}.up"] or not q[f"{part}.box"] for q in ends):
                    continue
                under = [on.under_it(q, part, boxes) for q in ends]
                point = np.array([sign * p[f"{part}.out"], p[f"{part}.ground"], p[f"{part}.forward"]])
                past, name = min((on.past(point, box), box["name"]) for box in under)
                if past > max(EDGE, worst.get((part, side), (0.0,))[0] + 1e-6):
                    worst[part, side] = past, name, t
    return [f"the {'left' if part[0] == 'l' else 'right'} {side} should be on the {name}, {past * 1000:.0f} mm past its edge at {at(int(round(t * FPS)))}"
            for (part, side), (past, name, t) in worst.items()]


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


def floor_fails(motion, at):
    """Nothing but the soles and palms, which have rules of their own, goes into the floor."""
    worst = {}
    for f, pos in enumerate(motion["pos"]):
        solids = {"trunk": body.trunk(pos), "head": (pos[J["head"]][None], np.array([sk.RADIUS["head"]])),
                  **{limb: body.limb(pos, limb) for limb in body.LIMBS}}
        for part, (points, radii) in solids.items():
            deep = float((on.GROUND + radii - points[:, 1]).max())
            if deep > max(SINK, worst.get(part, (0, 0))[0]):
                worst[part] = deep, f
    return [f"the {part} goes {deep * 1000:.0f} mm into the floor at {at(f)}" for part, (deep, f) in worst.items()]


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
    planted, heels_up = on.contacts(found, count, period, FPS)
    fails += off_box_fails(found, [dict(zip(names, row)) for row in rows], period, boxes, at)
    fails += turn_fails(found, spec.get("allow", {})) + pose_fails(found, motion, boxes) + box_fails(motion, boxes, at)
    fails += floor_fails(motion, at)
    fails += rules.run(motion, planted, heels_up, loop=bool(period), allow=spec.get("allow"), at=at)
    return Result(spec.get("name", "movement"), motion, fails, [(k[0], k[1]) for k in found], list(boxes.values()), bool(period))


def load(path):
    return build(tomllib.loads(pathlib.Path(path).read_text()))
