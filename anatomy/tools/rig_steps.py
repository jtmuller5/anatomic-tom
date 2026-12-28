"""Which bones each movement carries, about what, and how far.

Each method below is one part of the body. Steps run proximal first and are
written in the rest pose; web/src/pose.ts composes them.
"""

import numpy as np
from scipy.spatial.transform import Rotation

from rig_bones import SIDES, Skeleton, sphere, unit

X, Y, Z = np.eye(3)

SKULL = ("frontal parietal occipital temporal sphenoid ethmoid zygomatic maxilla mandible nasal lacrimal "
         "palatine vomer inferior_nasal_concha malleus incus stapes auricular_cartilage nasal_cartilage").split()
LARYNX = "thyroid_cartilage cricoid_cartilage arytenoid_cartilage epiglottis".split()
CARPALS = "scaphoid lunate triquetrum pisiform trapezium trapezoid capitate hamate".split()
TARSALS = "calcaneus navicular cuboid medial_cuneiform intermediate_cuneiform lateral_cuneiform".split()
PHALANGES = ("proximal", "middle", "distal")

# Clavicle and scapula during arm raising, against 39 degrees of the blade's upward rotation (LUD).
UPWARD, ELEVATION, RETRACTION, ROLL, TILT = 39, 6, 16, 31, 21
# Arm to blade while the arm is raised (LUD).
RATIO = {"flexion": 2.4, "abduction": 2.1}
# Knee coupling at 0, 30, 60, 90 and 120 degrees of flexion (RAJ).
KNEE = (0, 30, 60, 90, 120)
TIBIA_TURN = (0, 9, 13, 15, 15)
PATELLA_TURN = (0, 15, 43, 72, 102)
# Per level, T1-T2 down to T12-L1 (FUJL for bending, FUJR for turning).
THORACIC = {"lateral_flexion": (1.4, 1.3, 1.4, 0.9, 0.8, 1.1, 1.7, 1.3, 1.6, 1.8, 2.3, 2.2),
            "rotation": (1.2, 1.6, 1.4, 1.6, 1.8, 1.9, 2.3, 2.5, 2.7, 2.6, 1.3, 0.5)}
LUMBAR_BENDING = (10, 10, 10, 6, 3)  # L1-L2 down to L5-S1 (PEARCY)

NO_SHAPE = "Our body has no shape for the part that moves."
SOFT = "This muscle moves skin or soft tissue. There is no bone to turn."
TONGUE = "The tongue moves by changing shape, so no bone turns."
NO_RANGE = "No source we have gives a range for this, so we do not make one up."
REASONS = {
    ("costovertebral", None): "The ribs move too little and in too many ways: no source gives their axes or range.",
    ("eyeball", None): NO_SHAPE,
    ("eyelid", None): NO_SHAPE,
    ("diaphragm", None): NO_SHAPE,
    ("middle_ear", None): "This damps the ear bones. There is nothing to see move.",
    ("brow", None): SOFT, ("nose", None): SOFT, ("mouth", None): SOFT, ("ear", None): SOFT, ("scalp", None): SOFT,
    ("tongue", None): TONGUE,
    ("glenohumeral", "horizontal_adduction"):
        "No source we have gives a range for bringing the raised arm across, so we do not make one up.",
    ("metacarpophalangeal", "abduction"): "Each finger moves its own way, and the source gives one number.",
    ("metacarpophalangeal", "adduction"): "Each finger moves its own way, and the source gives one number.",
    ("thumb_carpometacarpal", "opposition"): "Opposition is three turns at once and no source gives one range.",
    ("thumb_carpometacarpal", "reposition"): "Returning from opposition is three turns at once, with no one range.",
    ("interphalangeal_foot", "extension"): "The toe joints hardly straighten past rest.",
    ("larynx", "opening"): "The vocal folds part too little to see at this size.",
    ("larynx", "closing"): "The vocal folds close too little to see at this size.",
}


def numbered(prefix: str, numbers) -> list[str]:
    return [f"{prefix}_{n}" for n in numbers]


def digits(part: str, numbers, kinds=PHALANGES) -> list[str]:
    """Phalanx ids of the given fingers or toes. The thumb and big toe have no middle one."""
    return [f"{part}_{k}_phalanx_{n}" for n in numbers for k in kinds if not (k == "middle" and n == 1)]


def rounded(v) -> list[float]:
    return [round(float(x), 4) + 0.0 for x in v]


class Rig:
    def __init__(self, skeleton: Skeleton, table: dict):
        self.skeleton = skeleton
        self.table = table
        self.chains: dict[str, dict] = {}
        self.movements: dict[tuple[str, str], dict] = {}
        self.unplayed: list[dict] = []
        self.pivots: dict[str, tuple] = {}
        self.angles: dict[str, float] = {}
        self.moved: dict[str, float] = {}  # mm a centre was moved off its landmark

    def seated(self, name: str, landmark: dict, turns, socket, ball, socket_moves, reach) -> dict:
        """pivot() again, with each side's centre moved to suit the joint faces."""
        def find(side):
            found = self.skeleton.seat(landmark[side], turns(side), socket, ball, side, socket_moves, reach)
            self.moved[f"{name} {side}"] = float(np.linalg.norm(found - landmark[side]) * 1000)
            return found
        return self.pivot(f"{name} seated", find)

    # ---- writing the document

    def chain(self, name: str, members: list[str]) -> str:
        shaped = {b.bone for b in self.skeleton.bones} | {b.key for b in self.skeleton.bones}
        kept = [m for m in members if m.startswith("@") or m in shaped]
        missing = [m for m in members if m not in kept]
        if not kept:
            raise ValueError(f"chain {name} has no shapes: {missing}")
        self.chains[name] = {"value": kept, "source": "own_chains"}
        return name

    def sourced(self, joint: str, movement: str) -> dict | None:
        row = self.table[joint, movement]
        try:
            value = float(row["value"])
        except ValueError:
            return None
        return {"value": value, "unit": row["unit"], "source": f"mv_{row['degrees_source'].lower()}"}

    def degrees(self, joint: str, movement: str, played: float) -> dict:
        found = self.sourced(joint, movement)
        same = found and found["value"] == played
        return {"value": round(played, 2), "source": found["source"] if same else "own_range"}

    def rig_degrees(self, joint: str, movement: str) -> float:
        return float(self.table[joint, movement]["rig_degrees"])

    def add(self, joint: str, movement: str, steps: list, sides: str = "bone", **extra) -> None:
        found = self.sourced(joint, movement)
        entry = {"joint": joint, "movement": movement, "range": found, "plays": self.plays(joint, movement, steps, extra),
                 "sides": sides, **extra, "steps": steps}
        self.movements[joint, movement] = entry

    def plays(self, joint: str, movement: str, steps: list, extra: dict) -> dict:
        """How far the whole movement goes here, for the reader."""
        if "reverse_of" in extra:
            return self.movements[joint, extra["reverse_of"]]["plays"]
        if "total" in extra:
            return {"value": extra.pop("total"), "unit": "deg", "source": "own_range"}
        if "slide" in steps[0]:
            return {**steps[0]["slide"], "unit": "mm"}
        row = self.table[joint, movement]
        if row["rig_degrees"] and row["unit"] != "mm":
            value = float(row["rig_degrees"])
        elif row["show"] == "highlight":  # played now that the bones have ids
            value = steps[0]["turn"]["value"] if joint == "knee" else float(row["value"])
        else:
            value = steps[0]["turn"]["value"]
        found = self.sourced(joint, movement)
        same = found and found["value"] == value and found["unit"] == "deg"
        return {"value": value, "unit": "deg", "source": found["source"] if same else "own_range"}

    def reverse(self, joint: str, movement: str, of: str, **extra) -> None:
        self.add(joint, movement, [], self.movements[joint, of]["sides"], reverse_of=of, **extra)

    def step(self, chain: str, pivot, axis, degrees: dict, axis_source="own_landmarks",
             pivot_source="own_landmarks", curve=None, **extra) -> dict:
        out = {"chain": chain, "turn": degrees,
               "pivot": {"value": {k: rounded(v) for k, v in pivot.items()}, "source": pivot_source},
               "axis": {"value": {k: rounded(v) for k, v in axis.items()}, "source": axis_source}, **extra}
        if curve:
            out["curve"] = curve
        return out

    def pivot(self, name: str, find) -> dict:
        """One point per side, remembered so that the two sides can be compared."""
        found = {side: np.asarray(find(side), float) for side in SIDES}
        self.pivots[name] = (found["left"], found["right"])
        return found

    def toward(self, name: str, lines: dict, nominal) -> dict:
        """Unit axes along fitted lines, pointing the way the nominal ones point."""
        out = {}
        for side, line in lines.items():
            aim = np.asarray(nominal[side] if isinstance(nominal, dict) else nominal, float)
            line = unit(line)
            if line @ aim < 0:
                line = -line
            self.angles[f"{name} {side}"] = float(np.degrees(np.arccos(np.clip(line @ unit(aim), -1, 1))))
            out[side] = line
        return out

    @staticmethod
    def pair(left, right=None) -> dict:
        return {"left": np.asarray(left, float),
                "right": np.asarray(left if right is None else right, float)}

    def both(self, point) -> dict:
        return self.pair(point)

    def nominal(self, joint: str, movement: str) -> dict:
        """The table's direction for each side of a limb movement (right-hand rule)."""
        row = self.table[joint, movement]
        return {side: np.array([float(x) for x in row[f"axis_{side}"].split()]) for side in SIDES}

    # ---- spine and head

    def levels(self) -> list[list[str]]:
        """The shapes that sit at each height, from L5 (0) to C1 (23) and the head (24)."""
        s = self.skeleton
        order = s.vertebrae
        levels = [[v] for v in order] + [list(SKULL)]
        for i, vertebra in enumerate(order):
            disc = s.disc_below(vertebra)
            if disc and i:  # a disc stays with the vertebra under it
                levels[i - 1].append(disc.key)
        for n in range(1, 13):
            levels[order.index(f"thoracic_vertebra_{n}")].append(f"rib_{n}")
        for cartilage in s.shapes("costal_cartilage"):
            number = s.rib_number(cartilage)
            levels[order.index(f"thoracic_vertebra_{number}")].append(cartilage.key)
        arms = ["clavicle", "scapula", "humerus", "radius", "ulna", *CARPALS, *numbered("metacarpal", range(1, 6)),
                *digits("hand", range(1, 6)), *[b.key for b in s.shapes("sesamoid") if b.surface.centroid[1] > 0.4]]
        levels[order.index("thoracic_vertebra_5")] += ["sternum", *arms]
        levels[order.index("cervical_vertebra_5")] += LARYNX
        levels[order.index("cervical_vertebra_3")] += ["hyoid"]
        return levels

    def disc_point(self, vertebra: str) -> np.ndarray:
        disc = self.skeleton.disc_below(vertebra)
        if disc:
            return disc.surface.bounds.mean(axis=0)
        # No disc between the first two vertebrae: the middle of where they touch.
        return self.skeleton.between("cervical_vertebra_1", "cervical_vertebra_2", None)

    def spine(self) -> None:
        order = self.skeleton.vertebrae
        levels = self.levels()
        above = [f"above_{v}" for v in order] + ["head"]
        for i in range(len(above) - 1, -1, -1):
            self.chain(above[i], levels[i] + ([f"@{above[i + 1]}"] if i + 1 < len(above) else []))

        def shared(joint, movement, vertebrae, weights):
            """vertebrae bottom up; each bends about the disc under it, with all above."""
            total = self.rig_degrees(joint, movement)
            axis, mirrored = self.spine_axis(movement)
            even = len(set(weights)) == 1
            steps = [self.step(
                above[order.index(v)], self.both(self.disc_point(v)), mirrored,
                {"value": round(total * w / sum(weights), 3),
                 "source": "own_shares" if even else "own_weights"},
                axis_source="own_axes") for v, w in zip(vertebrae, weights)]
            self.add(joint, movement, steps, "muscle")

        lumbar, thoracic, cervical = order[:5], order[5:17], order[17:]
        turns = ("ipsilateral_rotation", "contralateral_rotation")
        for movement in ("flexion", "extension", "lateral_flexion", *turns):
            kind = "rotation" if movement in turns else movement
            if movement in ("lateral_flexion", *turns):
                shared("thoracic_spine", movement, thoracic, THORACIC[kind][::-1])
            shared("lumbar_spine", movement, lumbar,
                   LUMBAR_BENDING[::-1] if movement == "lateral_flexion" else (1,) * 5)
            shared("cervical_spine", movement, cervical, (1,) * 7)

        # The head on the neck: about a point a little above the two occipital condyles.
        s = self.skeleton
        touching = s.contact(s.points("occipital"), s.points("cervical_vertebra_1"), 0.005)
        condyles = [touching[touching[:, 0] * sign > 0].mean(0) for sign in (1, -1)]
        head = (condyles[0] + condyles[1]) / 2 + [0, 0.012, 0]
        for movement in ("flexion", "extension", "lateral_flexion", *turns):
            _, axis = self.spine_axis(movement)
            self.add("atlanto_occipital", movement,
                     [self.step("head", self.both(head), axis,
                                self.degrees("atlanto_occipital", movement,
                                             self.rig_degrees("atlanto_occipital", movement)),
                                axis_source="own_axes", pivot_source="own_offset")], "muscle")

    def spine_axis(self, movement: str) -> tuple[np.ndarray, dict]:
        """The turn for a muscle on each side. A right-side muscle bends and turns the mirrored way."""
        axis = {"flexion": self.pair(X), "extension": self.pair(-X),
                "lateral_flexion": self.pair(-Z, Z),
                "ipsilateral_rotation": self.pair(Y, -Y),
                "contralateral_rotation": self.pair(-Y, Y)}[movement]
        return axis["left"], axis

    # ---- jaw

    def jaw(self) -> None:
        s = self.skeleton
        self.chain("jaw", ["mandible"])
        touching = s.contact(s.points("mandible"), s.points("temporal"), 0.006)
        condyles = [touching[touching[:, 0] * sign > 0].mean(0) for sign in (1, -1)]
        hinge = self.both((condyles[0] + condyles[1]) / 2)
        for joint, movement in (("temporomandibular", "depression"), ("mouth", "opening")):
            degrees = float(self.table[joint, movement]["rig_degrees"])
            found = self.sourced(joint, movement)
            source = found["source"] if found and found["unit"] == "deg" else "mv_tmj1"
            self.add(joint, movement, [self.step("jaw", hinge, self.pair(X),
                                                 {"value": degrees, "source": source}, axis_source="own_axes")],
                     "muscle")
        self.reverse("temporomandibular", "elevation", "depression")
        self.reverse("mouth", "closing", "opening")
        for movement, axis in (("protrusion", self.pair(Z)), ("lateral_excursion", self.pair(-X, X))):
            found = self.sourced("temporomandibular", movement)
            self.add("temporomandibular", movement, [{
                "chain": "jaw", "slide": {"value": found["value"], "source": found["source"]},
                "axis": {"value": {k: rounded(v) for k, v in axis.items()}, "source": "own_axes"}}], "muscle")
        self.reverse("temporomandibular", "retrusion", "protrusion")

    # ---- shoulder girdle, shoulder, elbow, forearm, wrist

    def girdle_and_arm(self) -> None:
        s = self.skeleton
        hand = [*CARPALS, *numbered("metacarpal", range(1, 6)), *digits("hand", range(1, 6)),
                *[b.key for b in s.shapes("sesamoid") if b.surface.centroid[1] > 0.4]]
        self.chain("hand", hand)
        self.chain("radius_hand", ["radius", "@hand"])
        self.chain("forearm", ["ulna", "@radius_hand"])
        self.chain("arm", ["humerus", "@forearm"])
        self.chain("blade", ["scapula", "@arm"])
        self.chain("girdle", ["clavicle", "@blade"])
        self.chain("clavicle", ["clavicle"])

        def sc_point(side):
            p = s.points("clavicle", side)
            inner = p[np.abs(p[:, 0]) <= np.abs(p[:, 0]).min() + 0.03]
            return s.extreme(inner, Z)

        def ac_point(side):
            return s.between("clavicle", "scapula", side, 0.006)

        def landmarks(side):
            """Inferior angle, acromial angle and the root of the spine of the blade."""
            out = {"left": X, "right": -X}[side]
            p = s.points("scapula", side)
            high = p[p[:, 1] >= p[:, 1].max() - 0.035]
            return (s.extreme(p, -Y), s.extreme(high, out - Z), s.extreme(p, -out))

        sc = self.pivot("sternoclavicular", sc_point)
        ac = self.pivot("acromioclavicular", ac_point)
        normal, spine, long_axis = {}, {}, {}
        for side in SIDES:
            ai, aa, ts = landmarks(side)
            normal[side] = np.cross(ts - aa, ai - aa)
            spine[side] = aa - ts
            long_axis[side] = ac[side] - sc[side]
        # Right-hand rule. The blade turns up so that its lower tip moves out.
        upward = self.toward("blade upward rotation", normal, self.nominal("scapulothoracic", "upward_rotation"))
        tilt = self.toward("blade posterior tilt", spine, self.pair(-X))
        roll = self.toward("clavicle roll", long_axis, self.pair(-X))
        up = self.nominal("scapulothoracic", "elevation")  # raises the outer end
        back = self.nominal("scapulothoracic", "retraction")  # carries the outer end back

        def turn(value, source):
            return {"value": round(value, 2), "source": source}

        def raising(upward_total):
            """Collarbone and blade while the arm goes up, scaled to the blade's share."""
            f = upward_total / UPWARD
            return [
                self.step("girdle", sc, up, turn(ELEVATION * f, "mv_lud"), "own_axes"),
                self.step("girdle", sc, back, turn(RETRACTION * f, "mv_lud"), "own_axes"),
                self.step("clavicle", sc, roll, turn(ROLL * f, "mv_lud")),
                self.step("blade", ac, upward, turn((UPWARD - ELEVATION) * f, "own_range")),
                self.step("blade", ac, tilt, turn(TILT * f, "mv_lud")),
            ]

        head = self.pivot("glenohumeral", lambda side: s.head("humerus", "scapula", side, 0.007))

        def unturned(step, chain, about):
            """The same turn back again, about a point further out: what lies beyond moves along without turning."""
            axis = {side: np.asarray(v) for side, v in step["axis"]["value"].items()}
            return self.step(chain, about, axis, turn(-step["turn"]["value"], "own_hanging"), "own_hanging")

        def hanging(steps):
            """A blade that turns leaves the arm hanging from it."""
            carried = [step for step in steps if step["chain"] in ("girdle", "blade")]
            return [*steps, *(unturned(step, "arm", head) for step in reversed(carried))]

        girdle = "scapulothoracic"
        hung = "The arm is left hanging, so that only the shoulder blade and collarbone are seen to turn."
        self.add(girdle, "upward_rotation", hanging(raising(self.rig_degrees(girdle, "upward_rotation"))), note=hung)
        self.reverse(girdle, "downward_rotation", "upward_rotation", note=hung)
        self.add(girdle, "elevation", hanging([self.step(
            "girdle", sc, up, self.degrees(girdle, "elevation", 25), "own_axes")]),
            note=f"{hung} The blade does not slide over the ribs here, so it can leave them a little.")
        # Turning about the upright leaves a hanging arm hanging, so nothing is undone here.
        self.add(girdle, "protraction", [
            self.step("girdle", sc, self.nominal(girdle, "protraction"), self.degrees(girdle, "protraction", 10),
                      "own_axes"),
            self.step("blade", ac, self.nominal(girdle, "protraction"), turn(7, "mv_cadsh"), "own_axes")])
        self.add(girdle, "retraction", hanging([
            self.step("girdle", sc, back, self.degrees(girdle, "retraction", 9), "own_axes"),
            self.step("blade", ac, upward, turn(4, "mv_cadsh"))]), note=hung)

        # The shoulder joint itself, carried by the girdle when the arm is raised.
        epicondyles = {side: self.epicondyles("humerus", side) for side in SIDES}
        elbow = self.pivot("elbow", lambda side: (epicondyles[side][0] + epicondyles[side][1]) / 2)
        shaft = self.toward("humerus long axis", {k: elbow[k] - head[k] for k in SIDES}, self.pair(Y, -Y))
        arm = "glenohumeral"

        def joint(movement, axis, axis_source="own_axes"):
            return self.step("arm", head, axis, self.degrees(arm, movement, self.rig_degrees(arm, movement)),
                             axis_source)

        for movement in ("flexion", "abduction"):
            total = self.rig_degrees(arm, movement)
            blade = total / RATIO[movement]
            self.add(arm, movement, [*raising(blade), joint(movement, self.nominal(arm, movement))],
                     total=round(total + blade),
                     note=f"Shown to {round(total + blade)}°: {round(total)}° at the shoulder joint and "
                          f"{round(blade)}° from the blade. The source's ratio does not reach higher.")
        self.add(arm, "extension", [joint("extension", self.nominal(arm, "extension"))])
        self.reverse(arm, "adduction", "abduction")
        # Each fitted axis points the way the table's does, so the same turn mirrors.
        for movement in ("medial_rotation", "lateral_rotation"):
            self.add(arm, movement, [joint(movement, self.pair_along(shaft, self.nominal(arm, movement)),
                                           "own_landmarks")])

        # The source starts this one with the arm raised forward to shoulder height.
        forward = self.rig_degrees(arm, "flexion") * (1 + 1 / RATIO["flexion"])
        flat = float(self.table[arm, "horizontal_abduction"]["value"])
        self.add(arm, "horizontal_abduction",
                 [self.step("arm", head, self.nominal(arm, "horizontal_abduction"),
                            self.degrees(arm, "horizontal_abduction", flat), "own_axes", after_start="humerus")],
                 start={"joint": arm, "movement": "flexion",
                        "amount": {"value": round(90 / forward, 3), "source": "own_start"}})

        # Elbow: about the line through the two epicondyles.
        line = {k: epicondyles[k][1] - epicondyles[k][0] for k in SIDES}
        hinge = self.toward("elbow", line, self.pair(-X))
        bend = self.rig_degrees("elbow", "flexion")
        elbow = self.seated("elbow", elbow, lambda side: [(hinge[side], bend)], ("ulna",), ("humerus",),
                            True, 0.015)
        self.add("elbow", "flexion", [self.step(
            "forearm", elbow, hinge, self.degrees("elbow", "flexion", bend), pivot_source="own_seated")])
        self.reverse("elbow", "extension", "flexion")

        # Forearm turning: the radius goes round a line from its head to the head of the ulna.
        top = self.pivot("radial head", lambda side: s.slab("radius", side, "top", 0.012).mean(0))
        bottom = self.pivot("ulnar head", lambda side: s.slab("ulna", side, "bottom", 0.012).mean(0))
        twist = self.toward("radioulnar", {k: top[k] - bottom[k] for k in SIDES}, self.nominal("radioulnar", "pronation"))
        self.add("radioulnar", "pronation", [self.step(
            "radius_hand", top, twist,
            self.degrees("radioulnar", "pronation", self.rig_degrees("radioulnar", "pronation")))],
            start={"joint": "elbow", "movement": "flexion",
                   "amount": {"value": round(75 / self.rig_degrees("elbow", "flexion"), 3),
                              "source": "own_start"}})
        self.reverse("radioulnar", "supination", "pronation")

        wrist = self.pivot("wrist", lambda side: s.centre("capitate", side))
        for plane, names in (("bending", ("flexion", "extension")),
                             ("deviation", ("radial_deviation", "ulnar_deviation"))):
            movements = [(m, self.nominal("wrist", m)) for m in names]
            centre = self.seated(
                f"wrist {plane}", wrist,
                lambda side: [(axis[side], self.rig_degrees("wrist", m)) for m, axis in movements],
                ("radius",), ("scaphoid", "lunate"), False, 0.015)
            for movement, axis in movements:
                self.add("wrist", movement, [self.step(
                    "hand", centre, axis, self.degrees("wrist", movement, self.rig_degrees("wrist", movement)),
                    "own_axes", pivot_source="own_seated")])

    def pair_along(self, lines: dict, aim: dict) -> dict:
        return {k: lines[k] if lines[k] @ aim[k] > 0 else -lines[k] for k in SIDES}

    def epicondyles(self, bone: str, side: str) -> tuple[np.ndarray, np.ndarray]:
        """The medial and lateral tips at the lower end of the humerus or femur."""
        out = {"left": X, "right": -X}[side]
        low = self.skeleton.slab(bone, side, "bottom", 0.045)
        return self.skeleton.extreme(low, -out), self.skeleton.extreme(low, out)

    # ---- fingers and thumb

    def along(self, bone: str, side: str, depth: float = 0.012,
              forward: bool = False) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """A long bone's direction (away from the wrist or ankle: down, or forward in a foot) and ends."""
        p = self.skeleton.points(bone, side)
        mean = p.mean(0)
        direction = np.linalg.svd(p - mean, full_matrices=False)[2][0]
        if (direction[2] < 0) if forward else (direction[1] > 0):
            direction = -direction
        t = (p - mean) @ direction
        near, far = p[t <= t.min() + depth].mean(0), p[t >= t.max() - depth].mean(0)
        return unit(far - near), near, far

    def hand(self) -> None:
        s = self.skeleton
        fingers = range(1, 6)

        def volar_of(side, n):
            # Fingers bend toward the palm (front); the thumb bends across it, toward the body.
            return np.array([-1.0 if side == "left" else 1.0, 0, 0]) if n == 1 else Z

        def bend(joint, pairs, names):
            """One step per digit: flexion about the line across the head of the bone above."""
            flexion, extension = [], []
            for n, (above, moved) in pairs.items():
                pivot, axis = {}, {}
                for side in SIDES:
                    direction, _, far = self.along(above, side)
                    pivot[side] = far
                    axis[side] = unit(np.cross(direction, volar_of(side, n)))
                self.pivots[f"{joint} {names} {n}"] = (pivot["left"], pivot["right"])
                chain = self.chain(f"{names}_{n}", moved)
                for movement, steps, sign in (("flexion", flexion, 1), ("extension", extension, -1)):
                    steps.append(self.step(chain, pivot, {k: v * sign for k, v in axis.items()},
                                           self.degrees(joint, movement, float(self.table[joint, movement]["value"]))))
            note = "The source gives one value for the joint, and every digit is played with it."
            self.add(joint, "flexion", flexion, note=note)
            self.add(joint, "extension", extension, note=note)

        bend("metacarpophalangeal",
             {n: (f"metacarpal_{n}", digits("hand", [n])) for n in fingers}, "finger_base")
        bend("interphalangeal_hand",
             {n: (f"hand_proximal_phalanx_{n}", digits("hand", [n], ("middle", "distal"))) for n in fingers},
             "finger_middle")

        # The thumb's own joint, on the saddle of the trapezium.
        saddle = self.pivot("thumb_carpometacarpal", lambda side: s.between("trapezium", "metacarpal_1", side, 0.004))
        thumb = self.chain("thumb", ["metacarpal_1", *digits("hand", [1]),
                                     *[b.key for b in s.shapes("sesamoid") if b.surface.centroid[1] > 0.4]])
        joint = "thumb_carpometacarpal"
        axes = {"flexion": {}, "extension": {}, "abduction": {}}
        for side in SIDES:
            tip = self.along("metacarpal_1", side)[2] - saddle[side]
            medial = np.array([-1.0 if side == "left" else 1.0, 0, 0])
            # Flexion carries the thumb across the palm; abduction lifts it forward, out of it.
            # A turn about cross(tip, way) carries the tip that way.
            axes["flexion"][side] = unit(np.cross(tip, medial))
            axes["extension"][side] = -axes["flexion"][side]
            axes["abduction"][side] = unit(np.cross(tip, Z))
        for movement, axis in axes.items():
            self.add(joint, movement, [self.step(
                thumb, saddle, axis, self.degrees(joint, movement, float(self.table[joint, movement]["value"])))])
        self.reverse(joint, "adduction", "abduction")

    # ---- hip and knee

    def leg(self) -> None:
        s = self.skeleton
        low = lambda b: b.surface.centroid[1] <= 0.4  # noqa: E731
        sesamoids = [b.key for b in s.shapes("sesamoid") if low(b)]
        self.chain("toes", digits("foot", range(1, 6)))
        self.chain("forefoot", ["calcaneus", "navicular", "cuboid", "medial_cuneiform", "intermediate_cuneiform",
                                "lateral_cuneiform", *numbered("metatarsal", range(1, 6)), "@toes", *sesamoids])
        self.chain("foot", ["talus", "@forefoot"])
        self.chain("shank", ["tibia", "fibula", "@foot"])
        self.chain("leg", ["femur", "patella", "@shank"])
        self.chain("patella", ["patella"])

        hip = self.pivot("hip", lambda side: s.head("femur", "hip_bone", side, 0.007))
        epicondyles = {side: self.epicondyles("femur", side) for side in SIDES}
        knee = self.pivot("knee", lambda side: (epicondyles[side][0] + epicondyles[side][1]) / 2)
        shaft = {k: hip[k] - knee[k] for k in SIDES}
        for movement in ("flexion", "extension", "abduction", "adduction", "medial_rotation", "lateral_rotation"):
            aim = self.nominal("hip", movement)
            if movement.endswith("rotation"):
                axis, source = self.pair_along(shaft, aim), "own_landmarks"
                self.toward(f"hip {movement}", shaft, aim)
            elif movement in ("abduction", "adduction"):
                floating = {k: np.cross(X, shaft[k]) for k in SIDES}
                axis, source = self.toward(f"hip {movement}", floating, aim), "own_landmarks"
            else:
                axis, source = aim, "own_axes"
            self.add("hip", movement, [self.step(
                "leg", hip, axis, self.degrees("hip", movement, self.rig_degrees("hip", movement)), source)])

        line = {k: epicondyles[k][1] - epicondyles[k][0] for k in SIDES}
        hinge = self.toward("knee", line, self.pair(X))
        total = self.rig_degrees("knee", "flexion")

        def curve(values, end):
            points = [[round(k / total, 4), round(v / end, 4) + 0.0] for k, v in zip(KNEE, values)]
            return {"value": points + [[1, round(values[-1] / end, 4)]], "source": "own_curve"}

        ankle = self.ankle()
        condyle_top = self.pivot("tibial condyles", lambda side: s.slab("tibia", side, "top", 0.012).mean(0))
        long_axis = {k: condyle_top[k] - ankle[k] for k in SIDES}
        inward = self.toward("tibia long axis", long_axis, self.nominal("knee", "medial_rotation"))
        knee = self.seated("knee", knee, lambda side: [(hinge[side], total)], ("tibia",), ("femur",),
                           True, 0.03)
        kneecap = self.pivot("patella", lambda side: s.centre("patella", side))
        patella = self.kneecap(knee, kneecap, hinge, total, curve)
        self.add("knee", "flexion", [
            self.step("shank", knee, hinge, self.degrees("knee", "flexion", total), pivot_source="own_seated"),
            self.step("shank", condyle_top, inward, {"value": TIBIA_TURN[-1], "source": "mv_raj"},
                      curve=curve(TIBIA_TURN, TIBIA_TURN[-1])),
            *patella])
        self.reverse("knee", "extension", "flexion")

        # Turning the shin, which the knee allows only when bent. 40 degrees of it, two thirds outward (MOSS).
        bent = {"joint": "knee", "movement": "flexion",
                "amount": {"value": round(90 / total, 3), "source": "own_start"}}
        for movement, degrees in (("medial_rotation", 13), ("lateral_rotation", 27)):
            aim = self.nominal("knee", movement)
            self.add("knee", movement, [self.step(
                "shank", condyle_top, self.pair_along(inward, aim), {"value": degrees, "source": "own_range"})],
                start=bent, note="Played with the knee bent to 90°.")

    def kneecap(self, knee: dict, centre: dict, hinge: dict, total: float, curve) -> list:
        """The patella goes round the knee so as to stay in its groove, and tilts by the source's table.

        Two turns about parallel lines: round the knee by the angle that keeps its back face on the
        femur, then about itself by what is left of the sourced tilt. The kneecap's path is ours.
        """
        s = self.skeleton
        flex, tilt = [*KNEE, total], [*PATELLA_TURN, PATELLA_TURN[-1]]
        orbit, lift, outward = {}, {}, {}
        for side in SIDES:
            face = s.face(("patella",), ("femur",), side)
            arm = centre[side] - knee[side]
            outward[side] = unit(arm - (arm @ hinge[side]) * hinge[side])
            found = []
            for bent, own in zip(flex, tilt):
                def stray(at, side=side, own=own):
                    around, out = at
                    points, rest, ball = face
                    turn = lambda p, about, degrees: Rotation.from_rotvec(  # noqa: E731
                        hinge[side] * np.radians(degrees)).apply(p - about) + about
                    tilted = turn(points, centre[side], own - around)
                    moved = turn(tilted + outward[side] * out, knee[side], around)
                    return np.abs(s.signed(ball, moved) - rest).mean()
                tries = [(a, mm / 1000) for a in range(0, 151, 3) for mm in range(-15, 16, 3)]
                found.append((0, 0) if bent == 0 else min(tries, key=stray))
            orbit[side], lift[side] = [a for a, _ in found], [o * 1000 for _, o in found]

        def keys(values, scale):
            points = [[round(k / total, 4), round(float(v / scale), 4) + 0.0] for k, v in zip(flex[:-1], values)]
            return {"value": points + [[1, round(float(values[-1] / scale), 4)]], "source": "own_curve"}

        def mean(by_side):
            return np.mean([by_side[side] for side in SIDES], axis=0)

        around, out = mean(orbit), mean(lift)
        own = np.asarray(tilt) - around

        def span(values):
            return float(max(values, key=abs)) or 1.0

        return [
            self.step("patella", knee, hinge, {"value": round(span(around), 2), "source": "own_seated"},
                      pivot_source="own_seated", curve=keys(around, span(around))),
            {"chain": "patella", "slide": {"value": round(span(out), 2), "source": "own_seated"},
             "axis": {"value": {k: rounded(v) for k, v in outward.items()}, "source": "own_landmarks"},
             "curve": keys(out, span(out))},
            self.step("patella", centre, hinge, {"value": round(span(own), 2), "source": "own_range"},
                      curve=keys(own, span(own))),
        ]

    def ankle(self) -> dict:
        s = self.skeleton
        return self.pivot("ankle", lambda side: (
            s.extreme(s.slab("tibia", side, "bottom", 0.03), -Y)
            + s.extreme(s.slab("fibula", side, "bottom", 0.03), -Y)) / 2)

    # ---- ankle, foot and toes

    def foot(self) -> None:
        s = self.skeleton
        ankle = self.ankle()
        # gait2392's ankle axis, mirrored for the left side.
        flex = self.pair([-0.979, 0.174, 0.105], [-0.979, -0.174, -0.105])
        for movement, sign in (("dorsiflexion", 1), ("plantarflexion", -1)):
            self.add("ankle", movement, [self.step(
                "foot", ankle, {k: unit(v) * sign for k, v in flex.items()},
                self.degrees("ankle", movement, self.rig_degrees("ankle", movement)), "mv_gait")])
        # gait2392's subtalar joint: behind, below and outward of the ankle.
        subtalar = {side: ankle[side] + [(0.0079 if side == "left" else -0.0079), -0.042, -0.0488]
                    for side in SIDES}
        tilt = self.pair([0.121, -0.605, -0.787], [0.121, 0.605, 0.787])
        for movement, sign in (("inversion", 1), ("eversion", -1)):
            self.add("subtalar", movement, [self.step(
                "forefoot", subtalar, {k: unit(v) * sign for k, v in tilt.items()},
                self.degrees("subtalar", movement, self.rig_degrees("subtalar", movement)), "mv_gait",
                "own_offset")])
        line = self.pair([-0.814, 0, 0.581], [-0.814, 0, -0.581])
        self.angles["toe line"] = 0.0
        steps = []
        for n in range(1, 6):
            ball = self.pivot(f"metatarsophalangeal {n}",
                              lambda side: self.along(f"metatarsal_{n}", side, forward=True)[2])
            steps.append(self.step(
                self.chain(f"toe_{n}", digits("foot", [n])), ball, {k: unit(v) for k, v in line.items()},
                self.degrees("metatarsophalangeal", "extension",
                             self.rig_degrees("metatarsophalangeal", "extension")), "mv_gait"))
        self.add("metatarsophalangeal", "extension", steps)

    # ---- everything that does not play

    def rest(self) -> None:
        for (joint, movement), row in self.table.items():
            if (joint, movement) in self.movements:
                continue
            reason = REASONS.get((joint, movement)) or REASONS.get((joint, None))
            if reason is None:
                if row["show"] != "highlight":
                    raise ValueError(f"{joint} {movement} should play ({row['show']}) but has no steps")
                reason = NO_RANGE
            found = self.sourced(joint, movement)
            self.unplayed.append({"joint": joint, "movement": movement, "reason": reason,
                                  **({"range": found} if found and row["degrees_source"] else {})})

    def document(self) -> dict:
        order = list(self.table)
        return {
            "chains": self.chains,
            "movements": [self.movements[k] for k in order if k in self.movements],
            "unplayed": self.unplayed,
        }
