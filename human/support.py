"""What a figure stands on: feet, knees and hands on the floor or a box, and whether its weight is over them."""
import numpy as np

from . import body
from . import skeleton as sk
from .skeleton import J

GROUND = -0.03      # the floor under the solids: the toe joint is at 0, and the sole is this far below it
SETTLE = 0.01       # flesh gives this much where a figure sits or kneels
KNEE_Y = GROUND + body.LIMBS["left thigh"][3] - SETTLE   # the knee joint of a knee on the floor
WRIST_Y = 0.035     # the wrist joint over what a flat palm is on
PALM = 15.0         # the back of a flat hand slopes down from the wrist this much, degrees. Our own choice
HEEL = 0.05         # the heel is this far behind the ankle
FOOT_HALF = 0.045   # half the width of a sole, for balance
KNEE_HALF, HAND_HALF, HAND_LONG = 0.04, 0.04, 0.14   # the same of a knee and a palm, and wrist to fingertips
AWAY = 1.0          # the knee that is less far down doesn't hold the hips yet: it counts as this much higher, metres
LIFTED = 5.0        # nor does a knee lifted off the floor: it counts as this many times higher than it is

FOOT = {"forward": 0.0, "out": 0.09, "up": 0.0, "pitch": 0.0, "turn": 8.0, "knee_out": 0.15}
KNEE = {"forward": 0.0, "out": 0.11, "up": 0.0, "pitch": 80.0, "turn": 0.0}
HAND = {"forward": 0.0, "out": 0.20, "up": 0.0, "turn": 0.0, "elbow_out": 45.0}


def place_foot(p, s, sign):
    """Ankle, toe and turn of one foot. It pivots on the ball with the heel up, on the heel with the toes up."""
    f = {k: p[f"{s}_foot.{k}"] for k in FOOT}
    turn = sk.ry(p["turn"] + sign * f["turn"])
    ankle = np.array([sign * f["out"], sk.ANKLE_Y + f["up"], f["forward"]])
    pivot = sk.FOOT if f["pitch"] > 0 else np.array([0.0, -sk.ANKLE_Y, -HEEL])
    tip = turn @ sk.rx(f["pitch"])
    at = ankle + turn @ pivot
    return at - tip @ pivot, at + tip @ (sk.FOOT - pivot), turn


def place_knee(p, s, sign):
    """Knee, ankle and toe of a leg that kneels: the shin runs back from the knee, the toes touch behind it."""
    k = {key: p[f"{s}_knee.{key}"] for key in KNEE}
    ground = p[f"{s}_knee.ground"] + k["up"]
    turn = sk.ry(p["turn"] + sign * k["turn"])
    knee = np.array([sign * k["out"], KNEE_Y + ground, k["forward"]])
    foot = turn @ sk.rx(k["pitch"]) @ sk.FOOT
    drop = ground - foot[1] - knee[1]
    ankle = knee + turn @ np.array([0.0, 0.0, -np.sqrt(max(sk.SHANK**2 - drop**2, 0.0))]) + [0.0, drop, 0.0]
    return knee, ankle, ankle + foot


def place_leg(p, s, sign):
    """Where one leg's ankle and toe go, which way its foot is turned, and its knee's place if it kneels."""
    ankle, toe, turn = place_foot(p, s, sign)
    down = p[f"{s}_knee.down"]
    if down < 1e-9:
        return ankle, toe, turn, None
    knee, _, end = place_knee(p, s, sign)
    toe = toe + down * (end - toe)
    pitch, yaw = (p[f"{s}_foot.{k}"] + down * (p[f"{s}_knee.{k}"] - p[f"{s}_foot.{k}"]) for k in ("pitch", "turn"))
    turn = sk.ry(p["turn"] + sign * yaw)
    return toe - turn @ sk.rx(pitch) @ sk.FOOT, toe, turn, knee


def under_it(state, part, boxes):
    """The box a hand or a knee is on, or None for the floor."""
    n = int(state[f"{part}.box"])
    return list(boxes.values())[n - 1] if n else None


def top(box, forward):
    """How high the top of a box is this far forward; it slopes when the box tilts. The floor is at 0."""
    if box is None:
        return 0.0
    (_, y, z), half, a = box["centre"], box["size"][1] / 2, np.radians(box.get("tilt", 0.0))
    return float(y + half * np.cos(a) - (forward - z - half * np.sin(a)) * np.tan(a))


def find_ground(state, boxes):
    """How high what each knee and hand is on is, where they are on it."""
    for part in ("l_knee", "r_knee", "l_hand", "r_hand"):
        state[f"{part}.ground"] = top(under_it(state, part, boxes), state[f"{part}.forward"])


def past(point, box):
    """How far a point is past the edge of a box's top, metres; 0 over it."""
    out = np.abs(body.local(point, box))[[0, 2]] - np.array(box["size"])[[0, 2]] / 2
    return float(np.linalg.norm(np.maximum(out, 0.0)))


def hips_over_knees(p, hips, knees):
    """How high the middle of the hips is with the thighs standing on the knees that are down, and how far too far away it is."""
    height, far, most = np.inf, 0.0, max(p["l_knee.down"], p["r_knee.down"])
    for s, sign in sk.SIDES:
        down = p[f"{s}_knee.down"]
        if down < 1e-9:
            continue
        joint = hips + sk.ry(p["turn"]) @ (sk.HIP * [sign, 0, 0])
        level = np.linalg.norm((joint - knees[s])[[0, 2]])
        if down > 1 - 1e-6 and p[f"{s}_knee.up"] < 1e-6:
            far = max(far, level - sk.THIGH)
        # on the way down the hips aren't over the knee yet: that counts only as far as the knee is down
        height = min(height, knees[s][1] + np.sqrt(max(sk.THIGH**2 - (level * most)**2, 0.0)) + (most - down) * AWAY + p[f"{s}_knee.up"] * LIFTED)
    return height, far


def place_hand(p, s, sign):
    """The wrist and the direction of a hand that lies flat on something."""
    h = {k: p[f"{s}_hand.{k}"] for k in HAND}
    wrist = np.array([sign * h["out"], WRIST_Y + p[f"{s}_hand.ground"] + h["up"], h["forward"]])
    if p[f"{s}_hand.ground"] == 0:
        wrist[1] += GROUND
    return wrist, sk.ry(p["turn"] + sign * h["turn"]) @ sk.rx(PALM) @ np.array([0.0, 0.0, 1.0])


def knee_under(p, s, sign):
    """The `forward` and `out` of a knee that goes down while its toes stay where they are."""
    toe = place_foot(p, s, sign)[1]
    end = place_knee(p | {f"{s}_knee.forward": 0.0, f"{s}_knee.out": 0.0}, s, sign)[2]
    return float(toe[2] - end[2]), float(sign * (toe[0] - end[0]))


# ---- what stays put, and the weight over it

def contacts(found, count, period, fps):
    """(planted, heels up), as rules.run takes them: what has the same place in two poses stays there between them."""
    planted, up = {}, {"l": [], "r": []}
    pairs = list(zip(found, found[1:]))
    if period:
        pairs.append((found[-1], (found[0][0] + period, *found[0][1:])))
    for (t0, _, a, _), (t1, _, b, _) in pairs:
        first, last = np.ceil(t0 * fps - 1e-6), min(np.floor(t1 * fps + 1e-6), count - 1)
        if last <= first:
            continue
        window = [(first - 0.25) / count, (last + 0.25) / count]

        def stays(part, keys):
            return a[f"{part}.up"] == 0 and all(a[k] == b[k] for k in [*(f"{part}.{key}" for key in keys), "turn"])

        for s, sign in sk.SIDES:
            if a[f"{s}_hand.down"] == b[f"{s}_hand.down"] == 1 and stays(f"{s}_hand", ("forward", "out", "up", "ground")):
                planted.setdefault(f"{s}_wrist", []).append(window)
            kneels = a[f"{s}_knee.down"], b[f"{s}_knee.down"]
            if kneels == (1, 1) and stays(f"{s}_knee", ("forward", "out", "up", "ground", "turn")):
                planted.setdefault(f"{s}_knee", []).append(window)
                if a[f"{s}_knee.pitch"] == b[f"{s}_knee.pitch"] and a[f"{s}_knee.ground"] == 0:
                    planted.setdefault(f"{s}_toe", []).append(window)
                    up[s].append(window)
            elif sorted(kneels) == [0, 1]:  # the knee goes down or comes up: the toes may stay where they are
                toes = [place_leg(q, s, sign)[1] for q in (a, b)]
                if np.linalg.norm(toes[0] - toes[1]) < 1e-6 and abs(toes[0][1]) < 1e-6:
                    planted.setdefault(f"{s}_toe", []).append(window)
                    up[s].append(window)
            elif kneels == (0, 0) and stays(f"{s}_foot", ("forward", "out", "up", "turn")):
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


def under(pos, hands, state):
    """([(one end, other end, half width)], names) of everything the figure stands on in one pose."""
    out, names = [], set()
    for i, (s, _) in enumerate(sk.SIDES):
        ankle, toe, knee, wrist = (pos[J[f"{s}_{n}"]] for n in ("ankle", "toe", "knee", "wrist"))
        ahead = sk.unit((toe - ankle) * [1, 0, 1])
        if state[f"{s}_knee.down"] == 1:
            if state[f"{s}_knee.up"] == 0:
                out.append((knee, toe, KNEE_HALF))
                names.add("knees")
        elif state[f"{s}_foot.up"] == 0:
            heel = ankle - ahead * body.HEEL_BEHIND_ANKLE if ankle[1] < sk.ANKLE_Y + 0.01 else toe
            out.append((heel, toe + ahead * body.TOE_BEYOND_JOINT, FOOT_HALF))
            names.add("feet")
        if state[f"{s}_hand.down"] == 1 and state[f"{s}_hand.up"] == 0:
            out.append((wrist, wrist + sk.unit(hands[i] * [1, 0, 1]) * HAND_LONG, HAND_HALF))
            names.add("hands")
    return out, [n for n in ("feet", "knees", "hands") if n in names]


def steadiness(pos, standing_on):
    """How far the weight is inside the outline of what the figure stands on, metres; negative outside it."""
    corners = []
    for one, other, half in standing_on:
        along = sk.unit((other - one) * [1, 0, 1]) if np.linalg.norm((other - one)[[0, 2]]) > 1e-6 else np.array([0.0, 0.0, 1.0])
        across = np.array([along[2], 0.0, -along[0]]) * half
        corners += [end + side for end in (one, other) for side in (across, -across)]
    edge = hull(np.array(corners)[:, [0, 2]])
    whole = sum(m for _, _, m, _ in body.MASSES)
    at = sum(m * (pos[J[a]] + (pos[J[b]] - pos[J[a]]) * part) for a, b, m, part in body.MASSES)[[0, 2]] / whole
    step = np.roll(edge, -1, axis=0) - edge
    return float(((step[:, 0] * (at - edge)[:, 1] - step[:, 1] * (at - edge)[:, 0]) / np.linalg.norm(step, axis=1)).min())
