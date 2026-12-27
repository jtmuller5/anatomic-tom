"""Build data/skeleton/: the one skeleton definition, its VRM names and its two characters.

    uv run --group mesh python tools/make_skeleton.py [--check]

Inputs, all committed: data/atlas/rig.json (joint centres, so that there is one source for
them), the bone shapes (landmarks for the axes), the muscle records, data/rig/movements.csv
and data/rig/sources.json (ranges). Frame: +X the body's left, +Y up, +Z front, metres.
Quaternions are x, y, z, w.
"""

import argparse
import csv
import json
import sys
from functools import cached_property
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from atlas import pose, skeleton  # noqa: E402
from rig_bones import ROOT, SIDES, Skeleton, load, unit  # noqa: E402

DATA, OUT = ROOT / "data" / "atlas", ROOT / "data" / "skeleton"
X, Y, Z = np.eye(3)
VERSION = "0.1.0"
NUMBERS = range(1, 6)
CARPALS = "scaphoid lunate triquetrum pisiform trapezium trapezoid capitate hamate".split()


NOT_IN_SKELETON = {
    "costovertebral": "Ribs ride on their vertebra: no source gives an axis or a range for each.",
    "coccyx": "The atlas has no shape for the coccyx.",
    **{k: "No bone to turn: soft tissue, or no shape in the atlas." for k in (
        "eyeball eyelid brow nose mouth ear scalp tongue diaphragm middle_ear larynx soft_palate pharynx "
        "abdominal_wall pelvic_floor sphincter knee_capsule elbow_capsule").split()},
}


def r(v, n=5) -> list[float]:
    return [round(float(x), n) + 0.0 for x in v]


class Builder:
    def __init__(self, bones: Skeleton):
        self.s = bones
        self.rig = json.loads((DATA / "rig.json").read_text())
        with open(ROOT / "data" / "rig" / "movements.csv", newline="") as f:
            self.table = {(row["joint"], row["movement"]): row for row in csv.DictReader(f)}
        self.joints: dict[str, dict] = {}

    # ---- centres

    def rig_pivot(self, joint: str, movement: str, chain: str, side: str = "left") -> np.ndarray:
        for m in self.rig["movements"]:
            if (m["joint"], m["movement"]) == (joint, movement):
                for step in m["steps"]:
                    if step["chain"] == chain:
                        return np.array(step["pivot"]["value"][side])
        raise KeyError(f"rig.json has no step for {joint} {movement} {chain}")

    def pt(self, bone, side=None) -> np.ndarray:
        return self.s.points(bone, side)

    def most(self, points, direction):
        return self.s.extreme(points, direction)

    def end(self, bone: str, side: str, direction, depth=0.008) -> np.ndarray:
        """The middle of a bone's far end in a direction."""
        p, d = self.pt(bone, side), unit(direction)
        t = p @ d
        return p[t >= t.max() - depth].mean(axis=0)

    # ---- landmarks

    def epicondyles(self, bone, side, out):
        low = self.s.slab(bone, side, "bottom", 0.045)
        return self.most(low, -out), self.most(low, out)            # medial, lateral

    def lm(self, side: str) -> dict:
        out = X if side == "left" else -X
        p = self.pt("scapula", side)
        high = p[p[:, 1] >= p[:, 1].max() - 0.035]
        hip = self.pt("hip_bone", side)
        half = hip[(hip[:, 0] * out[0] > 0)]
        upper = half[half[:, 1] >= half[:, 1].max() - 0.09]
        sternum = self.pt("sternum")
        return {
            "AI": self.most(p, -Y), "AA": self.most(high, out - Z), "TS": self.most(p, -out),
            "ASIS": self.most(upper, Z), "PSIS": self.most(upper, -Z),
            "EM": self.epicondyles("humerus", side, out)[0], "EL": self.epicondyles("humerus", side, out)[1],
            "FM": self.epicondyles("femur", side, out)[0], "FL": self.epicondyles("femur", side, out)[1],
            "US": self.end("ulna", side, -Y), "RS": self.end("radius", side, -Y),
            "MM": self.most(self.s.slab("tibia", side, "bottom", 0.03), -out),
            "LM": self.most(self.s.slab("fibula", side, "bottom", 0.03), out),
            "IJ": self.end_near(sternum, Y), "PX": self.most(sternum, -Y),
            "C7": self.most(self.pt("cervical_vertebra_7"), -Z),
            "T8": self.most(self.pt("thoracic_vertebra_8"), -Z),
        }

    @staticmethod
    def end_near(points, up):
        """The notch: the highest point of the middle of the sternum."""
        mid = points[np.abs(points[:, 0] - points[:, 0].mean()) < 0.006]
        return mid[np.argmax(mid @ up)]

    # ---- joints

    def limits(self, table_joint: str, movement: str) -> dict | None:
        row = self.table.get((table_joint, movement))
        if row is None:
            return None
        try:
            value = float(row["value"])
        except ValueError:
            return {"value": None, "unit": row["unit"], "source": None, "note": "no source found"}
        return {"value": value, "unit": row["unit"], "source": f"mv_{row['degrees_source'].lower()}"}

    def axis(self, joint_type: str, centre, line, positive, negative, point, toward, isb: str, note: str,
             table: str | None = None, names: tuple | None = None) -> dict:
        """One degree of freedom. The line's sign is set so that a positive turn takes `point` `toward`."""
        line = unit(line)
        if np.cross(line, np.asarray(point, float) - centre) @ np.asarray(toward, float) < 0:
            line = -line
        table = table or joint_type
        return {"positive": positive, "negative": negative, "axis": r(line), "isb": isb, "note": note,
                "limits": {name: self.limits(table, name) for name in (names or (positive, negative))}}

    def joint(self, jid, kind, parent, link, centre, to, side="mid", axes=(), **extra):
        self.joints[jid] = {"id": jid, "type": kind, "side": side, "parent": parent, "link": link,
                            "position": r(centre), "end": r(to), "length": round(float(np.linalg.norm(to - centre)), 5),
                            "rest_rotation": [0, 0, 0, 1], "axes": list(axes), **extra}

    # ---- the trunk

    def levels(self):
        """(joint id, link bone, type) from the pelvis up."""
        out = [("l5_s1", "lumbar_vertebra_5", "lumbar_spine"), *(
            (f"l{n}_l{n + 1}", f"lumbar_vertebra_{n}", "lumbar_spine") for n in range(4, 0, -1))]
        out.append(("t12_l1", "thoracic_vertebra_12", "thoracic_spine"))
        out += [(f"t{n}_t{n + 1}", f"thoracic_vertebra_{n}", "thoracic_spine") for n in range(11, 0, -1)]
        out.append(("c7_t1", "cervical_vertebra_7", "cervical_spine"))
        out += [(f"c{n}_c{n + 1}", f"cervical_vertebra_{n}", "cervical_spine") for n in range(6, 0, -1)]
        out.append(("atlanto_occipital", "head", "atlanto_occipital"))
        return out

    def trunk(self):
        levels = self.levels()
        chain = [f"above_{f'lumbar_vertebra_{n}'}" for n in range(5, 0, -1)]
        chain += [f"above_thoracic_vertebra_{n}" for n in range(12, 0, -1)]
        chain += [f"above_cervical_vertebra_{n}" for n in range(7, 0, -1)] + ["head"]
        centres = []
        for (jid, _, kind), name in zip(levels, chain, strict=True):
            centres.append(self.rig_pivot(kind, "flexion" if kind != "thoracic_spine" else "lateral_flexion", name))
        skull = self.end("parietal", None, Y)
        parent = "root"
        for i, (jid, link, kind) in enumerate(levels):
            c = centres[i]
            to = centres[i + 1] if i + 1 < len(levels) else np.array([c[0], skull[1], c[2]])
            up = unit(to - c)
            across = -X - up * (-X @ up)
            ahead = np.cross(up, across)
            note = ("ISB 2002 takes the lateral axis from the two pedicles of each vertebra; we have no pedicle "
                    "landmark, so it is the body's side to side line, square to the line between disc centres.")
            axes = [self.axis(kind, c, across, "flexion", "extension", to, ahead, "approximated", note),
                    self.axis(kind, c, ahead, "lateral_flexion_right", "lateral_flexion_left", to, -X, "approximated",
                              note, names=("lateral_flexion",)),
                    self.axis(kind, c, up, "rotation_left", "rotation_right", c + 0.05 * Z, X, "approximated",
                              "The long axis through the disc centres below and above.",
                              names=("ipsilateral_rotation",))]
            self.joint(jid, kind, parent, link, c, to, axes=axes, limits_scope="the whole region, shared by its levels")
            parent = jid

    def thorax_frame(self):
        a = self.lm("left")
        low, up = (a["PX"] + a["T8"]) / 2, (a["IJ"] + a["C7"]) / 2
        yt = unit(up - low)
        zt = unit(np.cross(a["C7"] - a["IJ"], low - a["IJ"]))
        zt = zt if zt @ X < 0 else -zt
        xt = unit(np.cross(yt, zt))
        return xt if xt @ Z > 0 else -xt, yt, zt

    # ---- arms

    def arm(self, s: str):
        out = X if s == "left" else -X
        a = self.lm(s)
        xt, yt, zt = self.thorax_frame()
        sc = self.rig_pivot("scapulothoracic", "upward_rotation", "girdle", s)
        ac = self.rig_pivot("scapulothoracic", "upward_rotation", "blade", s)
        gh = self.rig_pivot("glenohumeral", "flexion", "arm", s)
        elbow = self.rig_pivot("elbow", "flexion", "forearm", s)
        head = self.rig_pivot("radioulnar", "pronation", "radius_hand", s)
        wrist = self.rig_pivot("wrist", "flexion", "hand", s)

        zc = unit(ac - sc)
        xc = unit(np.cross(yt, zc))
        xc = xc if xc @ Z > 0 else -xc
        yc = unit(np.cross(zc, xc))
        yc = yc if yc @ Y > 0 else -yc
        self.joint(f"{s}_sternoclavicular", "sternoclavicular", "t5_t6", f"{s}_clavicle", sc, ac, s, [
            self.axis("scapulothoracic", sc, yt, "protraction", "retraction", ac, Z, "isb",
                      "e1: the thorax's up axis."),
            self.axis("scapulothoracic", sc, np.cross(yt, zc), "elevation", "depression", ac, Y, "isb",
                      "e2: square to e1 and e3."),
            self.axis("sternoclavicular", sc, zc, "posterior_rotation", "anterior_rotation", sc + 0.03 * yc, -Z,
                      "isb", "e3: the line from the SC joint to the AC joint.", names=())],
            limits_scope="scapulothoracic ranges are those of the blade on the ribs: SC and AC together")

        zs = unit(a["AA"] - a["TS"])
        xs = unit(np.cross(a["AI"] - a["AA"], a["TS"] - a["AA"]))
        xs = xs if xs @ Z > 0 else -xs
        ys = unit(np.cross(zs, xs))
        ai = a["AI"]
        self.joint(f"{s}_acromioclavicular", "acromioclavicular", f"{s}_sternoclavicular", f"{s}_scapula", ac, gh, s, [
            self.axis("scapulothoracic", ac, yc, "protraction", "retraction", a["AA"], Z, "isb",
                      "e1: the clavicle's up axis."),
            self.axis("scapulothoracic", ac, np.cross(yc, zs), "upward_rotation", "downward_rotation", ai, out, "isb",
                      "e2: square to e1 and e3."),
            self.axis("acromioclavicular", ac, zs, "posterior_tilt", "anterior_tilt", ai, Z, "isb",
                      "e3: root of the spine (TS) to acromial angle (AA).", names=())],
            landmarks={k: r(a[k]) for k in ("AI", "AA", "TS")})

        mid = (a["EM"] + a["EL"]) / 2
        yh = unit(gh - mid)
        forward = unit(np.cross(yh, a["EL"] - a["EM"]))
        forward = forward if forward @ Z > 0 else -forward
        note = ("Named movements about fixed body axes. ISB 2005 describes this joint by plane of elevation, "
                "elevation and turn (Y-X-Y), which has no single value with the arm hanging.")
        self.joint(f"{s}_glenohumeral", "glenohumeral", f"{s}_acromioclavicular", f"{s}_humerus", gh, elbow, s, [
            self.axis("glenohumeral", gh, zt, "flexion", "extension", elbow, Z, "deviated", note),
            self.axis("glenohumeral", gh, xt, "abduction", "adduction", elbow, out, "deviated", note),
            self.axis("glenohumeral", gh, yh, "medial_rotation", "lateral_rotation", gh + 0.05 * forward, -out,
                      "isb", "e3: the humerus long axis, GH to the middle of the epicondyles.")],
            landmarks={k: r(a[k]) for k in ("EM", "EL")})

        yf = unit(mid - a["US"])
        self.joint(f"{s}_elbow", "elbow", f"{s}_glenohumeral", f"{s}_ulna", elbow, wrist, s, [
            self.axis("elbow", elbow, np.cross(yh, forward), "flexion", "extension", wrist, Z, "isb",
                      "e1: the humerus Z axis, square to GH and the two epicondyles (humerus option 1).")],
            rest_flexion=round(float(np.degrees(np.arccos(unit(elbow - gh) @ unit(wrist - elbow)))), 2))

        lateral = out * 0.04
        yr = unit(a["EL"] - a["RS"])
        self.joint(f"{s}_radioulnar", "radioulnar", f"{s}_elbow", f"{s}_radius", head, wrist, s, [
            self.axis("radioulnar", head, yr, "pronation", "supination", wrist + lateral, Z, "isb",
                      "e3: the radius Y axis, radial styloid to lateral epicondyle.")],
            landmarks={"US": r(a["US"]), "RS": r(a["RS"])})

        zr = a["RS"] - a["US"]
        zr = unit(zr - yf * (zr @ yf))
        xr = unit(np.cross(yf, zr))
        xr = xr if xr @ Z > 0 else -xr
        mc3 = self.rig_pivot("metacarpophalangeal", "flexion", "finger_base_3", s)
        self.joint(f"{s}_wrist", "wrist", f"{s}_radioulnar", f"{s}_hand", wrist, mc3, s, [
            self.axis("wrist", wrist, zr, "flexion", "extension", mc3, Z, "approximated",
                      "ISB takes the radius axes from its joint faces; here: styloid to styloid for Z."),
            self.axis("wrist", wrist, xr, "radial_deviation", "ulnar_deviation", mc3, out, "approximated",
                      "Square to the forearm and styloid axes.")])
        self.hand(s, out, wrist)

    def hand(self, s, out, wrist):
        base = {n: self.rig_pivot("metacarpophalangeal", "flexion", f"finger_base_{n}", s) for n in NUMBERS}
        saddle = self.rig_pivot("thumb_carpometacarpal", "flexion", "thumb", s) if self.has(
            "thumb_carpometacarpal", "flexion") else self.s.between("trapezium", "metacarpal_1", s, 0.004)
        cmc5 = self.s.between("hamate", "metacarpal_5", s, 0.004)
        note = "ISB takes these from each bone's joint faces; here: across the palm, square to the bone."
        self.joint(f"{s}_thumb_carpometacarpal", "thumb_carpometacarpal", f"{s}_wrist", f"{s}_metacarpal_1",
                   saddle, base[1], s, [
                       self.axis("thumb_carpometacarpal", saddle, np.cross(base[1] - saddle, -out), "flexion",
                                 "extension", base[1], -out, "approximated", "Across the palm. " + note),
                       self.axis("thumb_carpometacarpal", saddle, np.cross(base[1] - saddle, Z), "abduction",
                                 "adduction", base[1], Z, "approximated", "Forward out of the palm. " + note)])
        self.joint(f"{s}_carpometacarpal_5", "carpometacarpal_5", f"{s}_wrist", f"{s}_metacarpal_5", cmc5, base[5], s, [
            self.axis("carpometacarpal_5", cmc5, np.cross(base[5] - cmc5, Z), "flexion", "extension", base[5], Z,
                      "approximated", note)])
        for n in NUMBERS:
            parent = {1: f"{s}_thumb_carpometacarpal", 5: f"{s}_carpometacarpal_5"}.get(n, f"{s}_wrist")
            bend = -out if n == 1 else Z
            next_ = self.rig_pivot_optional("interphalangeal_hand", f"finger_middle_{n}", s)
            if next_ is None:
                next_ = self.s.between(f"hand_proximal_phalanx_{n}",
                                       f"hand_{'distal' if n == 1 else 'middle'}_phalanx_{n}", s, 0.004)
            apart = out if n < 3 else -out
            self.joint(f"{s}_mcp_{n}", "metacarpophalangeal", parent, f"{s}_hand_proximal_phalanx_{n}",
                       base[n], next_, s, [
                           self.axis("metacarpophalangeal", base[n], np.cross(next_ - base[n], bend), "flexion",
                                     "extension", next_, bend, "approximated", note),
                           self.axis("metacarpophalangeal", base[n], np.cross(next_ - base[n], apart), "abduction",
                                     "adduction", next_, apart, "approximated",
                                     "Away from the middle finger (the middle finger: towards the little finger).")])
            tip = self.end(f"hand_distal_phalanx_{n}", s, -Y, 0.004)
            if n == 1:
                joints = [(f"{s}_ip_1", f"{s}_mcp_1", f"{s}_hand_distal_phalanx_1", next_, tip)]
            else:
                dip = self.s.between(f"hand_middle_phalanx_{n}", f"hand_distal_phalanx_{n}", s, 0.004)
                joints = [(f"{s}_pip_{n}", f"{s}_mcp_{n}", f"{s}_hand_middle_phalanx_{n}", next_, dip),
                          (f"{s}_dip_{n}", f"{s}_pip_{n}", f"{s}_hand_distal_phalanx_{n}", dip, tip)]
            for jid, up, link, c, to in joints:
                self.joint(jid, "interphalangeal_hand", up, link, c, to, s, [
                    self.axis("interphalangeal_hand", c, np.cross(to - c, bend), "flexion", "extension", to, bend,
                              "approximated", note)])

    def has(self, joint, movement) -> bool:
        return any((m["joint"], m["movement"]) == (joint, movement) and m["steps"] for m in self.rig["movements"])

    def rig_pivot_optional(self, joint, chain, side):
        for m in self.rig["movements"]:
            if m["joint"] == joint and m["movement"] == "flexion":
                for step in m["steps"]:
                    if step["chain"] == chain:
                        return np.array(step["pivot"]["value"][side])
        return None

    # ---- legs

    def leg(self, s: str):
        out = X if s == "left" else -X
        a, b = self.lm("left"), self.lm("right")
        mine = a if s == "left" else b
        z_pelvis = unit(b["ASIS"] - a["ASIS"])
        x = (a["ASIS"] + b["ASIS"]) / 2 - (a["PSIS"] + b["PSIS"]) / 2
        x = unit(x - z_pelvis * (x @ z_pelvis))
        y_pelvis = unit(np.cross(z_pelvis, x))
        y_pelvis = y_pelvis if y_pelvis @ Y > 0 else -y_pelvis
        hip = self.rig_pivot("hip", "flexion", "leg", s)
        knee = self.rig_pivot("knee", "flexion", "shank", s)
        ankle = self.rig_pivot("ankle", "dorsiflexion", "foot", s)
        sub = self.rig_pivot("subtalar", "inversion", "forefoot", s)
        yf = unit(hip - (mine["FM"] + mine["FL"]) / 2)
        forward = unit(np.cross(yf, mine["FL"] - mine["FM"]))
        forward = forward if forward @ Z > 0 else -forward
        self.joint(f"{s}_hip", "hip", "root", f"{s}_femur", hip, knee, s, [
            self.axis("hip", hip, z_pelvis, "flexion", "extension", knee, Z, "isb",
                      "e1: the pelvis Z axis, ASIS to ASIS. ASIS and PSIS are the foremost and hindmost points of "
                      "the top of the hip bones."),
            self.axis("hip", hip, np.cross(yf, z_pelvis), "abduction", "adduction", knee, out, "isb",
                      "e2: square to e1 and e3."),
            self.axis("hip", hip, yf, "medial_rotation", "lateral_rotation", hip + 0.05 * forward, -out, "isb",
                      "e3: the femur Y axis, middle of the epicondyles to the hip centre.")],
            landmarks={k: r(mine[k]) for k in ("ASIS", "PSIS", "FM", "FL")})
        self.joint(f"{s}_knee", "knee", f"{s}_hip", f"{s}_tibia", knee, ankle, s, [
            self.axis("knee", knee, mine["FL"] - mine["FM"], "flexion", "extension", ankle, -Z, "not covered",
                      "ISB 2002 gives no knee. The axis is the line through the two femur epicondyles."),
            self.axis("knee", knee, knee - ankle, "medial_rotation", "lateral_rotation", knee + 0.05 * Z, -out,
                      "not covered", "The shank's long axis.")],
            rest_flexion=round(float(np.degrees(np.arccos(unit(knee - hip) @ unit(ankle - knee)))), 2))
        patella = self.rig_pivot("knee", "flexion", "patella", s)
        kneecap = self.s.centre("patella", s)
        self.joint(f"{s}_patellofemoral", "patellofemoral", f"{s}_hip", f"{s}_patella", patella, kneecap, s, [
            self.axis("knee", patella, mine["FL"] - mine["FM"], "flexion", "extension", kneecap, -Z, "not covered",
                      "Follows the knee (rig.json's coupling); it has no range of its own.", names=())],
            coupled_to=f"{s}_knee")
        ymm = unit(mine["LM"] - mine["MM"])
        zt = ymm if ymm @ -X > 0 else -ymm
        heel_y = unit(np.cross(zt, Z))
        heel_y = heel_y if heel_y @ Y > 0 else -heel_y
        toes = self.rig_pivot("metatarsophalangeal", "extension", "toe_2", s)
        ankle_axis = self.axis("ankle", ankle, zt, "dorsiflexion", "plantarflexion", toes, Y, "isb",
                               "e1: the tibia Z axis, tip of the medial to tip of the lateral malleolus.")
        for m in self.rig["movements"]:
            if (m["joint"], m["movement"]) == ("ankle", "dorsiflexion"):
                theirs = unit(m["steps"][0]["axis"]["value"][s])
                ankle_axis["degrees_from_the_rig_axis"] = round(float(np.degrees(np.arccos(min(1, abs(
                    theirs @ np.array(ankle_axis["axis"])))))), 1)
        self.joint(f"{s}_ankle", "ankle", f"{s}_knee", f"{s}_talus", ankle, sub, s, [ankle_axis,
            self.axis("ankle", ankle, heel_y, "internal_rotation", "external_rotation", toes, -out, "approximated",
                      "e3: up, square to e1. ISB takes the calcaneus long axis from calcaneus landmarks.", names=())],
            landmarks={"MM": r(mine["MM"]), "LM": r(mine["LM"])})
        line = next(unit(m["steps"][0]["axis"]["value"][s]) for m in self.rig["movements"]
                    if (m["joint"], m["movement"]) == ("subtalar", "inversion"))
        self.joint(f"{s}_subtalar", "subtalar", f"{s}_ankle", f"{s}_calcaneus", sub, toes, s, [
            self.axis("subtalar", sub, line, "inversion", "eversion", sub - 0.04 * Y, -out, "deviated",
                      "The slanted axis of the gait model that rig.json uses, not ISB's ankle complex.")])
        for n in NUMBERS:
            base = self.rig_pivot("metatarsophalangeal", "extension", f"toe_{n}", s)
            next_bone = "distal" if n == 1 else "middle"
            ip = self.s.between(f"foot_proximal_phalanx_{n}", f"foot_{next_bone}_phalanx_{n}", s, 0.004)
            tip = self.end(f"foot_distal_phalanx_{n}", s, Z, 0.004)
            parts = [(f"{s}_mtp_{n}", "metatarsophalangeal", f"{s}_subtalar", f"{s}_foot_proximal_phalanx_{n}", base, ip)]
            if n == 1:
                parts.append((f"{s}_toe_ip_1", "interphalangeal_foot", f"{s}_mtp_1", f"{s}_foot_distal_phalanx_1", ip, tip))
            else:
                dip = self.s.between(f"foot_middle_phalanx_{n}", f"foot_distal_phalanx_{n}", s, 0.004)
                parts += [(f"{s}_toe_pip_{n}", "interphalangeal_foot", f"{s}_mtp_{n}", f"{s}_foot_middle_phalanx_{n}", ip, dip),
                          (f"{s}_toe_dip_{n}", "interphalangeal_foot", f"{s}_toe_pip_{n}",
                           f"{s}_foot_distal_phalanx_{n}", dip, tip)]
            for jid, kind, up, link, c, to in parts:
                first = ("extension", "flexion", Y) if kind == "metatarsophalangeal" else ("flexion", "extension", -Y)
                self.joint(jid, kind, up, link, c, to, s, [self.axis(
                    kind, c, np.cross(to - c, Y), first[0], first[1], to, first[2], "approximated",
                    "Side to side across the joint, square to the bone.")])

    def other_centres(self):
        """rig.json turns some bones about a second point as well: say how far off each is."""
        for s in SIDES:
            for jid, joint, movement, chain, nth, what in (
                    ("knee", "knee", "flexion", "shank", 1, "tibial condyles: the shank's long-axis turn"),
                    ("wrist", "wrist", "radial_deviation", "hand", 0, "radial and ulnar deviation"),
                    ("patellofemoral", "knee", "flexion", "patella", -1, "the kneecap's tilt about itself")):
                found = [step["pivot"]["value"][s] for m in self.rig["movements"]
                         if (m["joint"], m["movement"]) == (joint, movement)
                         for step in m["steps"] if step["chain"] == chain and "pivot" in step]
                entry = self.joints[f"{s}_{jid}"]
                entry.setdefault("other_rig_centres", []).append({
                    "for": what, "position": r(found[nth]),
                    "off_mm": round(float(np.linalg.norm(np.array(found[nth]) - entry["position"]) * 1000), 1)})

    def rest(self):
        jaw = self.rig_pivot("temporomandibular", "depression", "jaw")
        chin = self.most(self.pt("mandible"), Z - Y)
        self.joint("temporomandibular", "temporomandibular", "atlanto_occipital", "mandible", jaw, chin, axes=[
            self.axis("temporomandibular", jaw, X, "depression", "elevation", chin, -Y, "not covered",
                      "Side to side through the two jaw joints. It also slides, which is not an axis.")])
    # ---- links

    def links(self) -> dict:
        links = {"pelvis": {"joint": None, "bones": ["hip_bone", "sacrum"]}}
        for jid, joint in self.joints.items():
            links[joint["link"]] = {"joint": jid, "bones": []}
        for jid, bone, _ in self.levels():
            if bone != "head":
                links[self.joints[jid]["link"]]["bones"].append(bone)
        by_level = {chain: members["value"] for chain, members in self.rig["chains"].items()}
        for chain, members in by_level.items():
            if not chain.startswith("above_"):
                continue
            link = chain.removeprefix("above_")
            for m in members:
                if m.startswith("rib_") or m == "hyoid" or m.startswith(("thyroid", "sternum", "intervertebral")):
                    links[link]["bones"].append(m)
                elif m.startswith("costal_cartilage") and "costal_cartilage" not in links[link]["bones"]:
                    links[link]["bones"].append("costal_cartilage")
        links["cervical_vertebra_5"]["bones"] += ["cricoid_cartilage", "arytenoid_cartilage", "epiglottis"]
        head = [m for m in by_level["head"] if m != "mandible"]
        links["head"]["bones"] = head
        links["mandible"]["bones"] = ["mandible"]
        for s in SIDES:
            for name, bones in {"clavicle": ["clavicle"], "scapula": ["scapula"], "humerus": ["humerus"],
                                "ulna": ["ulna"], "radius": ["radius"], "hand": [*CARPALS, "metacarpal_2",
                                "metacarpal_3", "metacarpal_4"], "femur": ["femur"], "tibia": ["tibia", "fibula"],
                                "patella": ["patella"], "talus": ["talus"], "calcaneus": [
                                    "calcaneus", "navicular", "cuboid", "medial_cuneiform", "intermediate_cuneiform",
                                    "lateral_cuneiform", *(f"metatarsal_{n}" for n in NUMBERS)],
                                "metacarpal_1": ["metacarpal_1"], "metacarpal_5": ["metacarpal_5"]}.items():
                links[f"{s}_{name}"]["bones"] = bones
            for name, link in links.items():
                if name.startswith(f"{s}_") and "phalanx" in name:
                    link["bones"] = [name.removeprefix(f"{s}_")]
        return links

    def meshes(self, links: dict) -> None:
        """Every bone shape on exactly one link."""
        keyed = {}
        for chain, members in self.rig["chains"].items():
            if chain.startswith("above_"):
                for member in members["value"]:
                    if ":" in member:
                        keyed[member] = chain.removeprefix("above_")
            elif chain == "forefoot":
                keyed |= {m: "calcaneus" for m in members["value"] if ":" in m}
            elif chain == "hand":
                keyed |= {m: "hand" for m in members["value"] if ":" in m}
        for link in links.values():
            link["meshes"] = []
        for bone in json.loads((DATA / "skeleton.json").read_text()):
            for side, path in bone["mesh"]["value"].items():
                key = f"{bone['bone']}:{Path(path).stem}"
                if key in keyed:
                    name = keyed[key]
                    name = name if name in links else f"{side}_{name}"
                elif bone["bone"] == "intervertebral_disc":
                    name = "pelvis"     # the disc under L5 sits on the sacrum
                else:
                    on = [n for n, link in links.items() if bone["bone"] in link["bones"]
                          and (side == "mid" or not n.startswith(("left_", "right_")) or n.startswith(side))]
                    assert len(on) == 1, (key, side, on)
                    name = on[0]
                links[name]["meshes"].append(path)

    def muscles(self, links: dict) -> dict:
        """Which muscles start and end on each link, from the records' bone ids."""
        where = {}
        for name, link in links.items():
            link["muscles"] = {"origin": [], "insertion": []}
            side = name.split("_")[0] if name.startswith(("left_", "right_")) else None
            for bone in link["bones"]:
                where.setdefault(bone, []).append((side, name))
        for part in ("ilium", "ischium", "pubis"):
            where[part] = where["hip_bone"]
        for group, prefix in (("ribs", "rib_"), ("cervical_vertebrae", "cervical_vertebra_"),
                              ("thoracic_vertebrae", "thoracic_vertebra_"), ("lumbar_vertebrae", "lumbar_vertebra_")):
            where[group] = [place for bone, places in where.items() if bone.startswith(prefix) for place in places]
        unplaced = {}
        for path in sorted((DATA / "muscles").rglob("*.json")):
            record = json.loads(path.read_text())
            for end, key in (("origins", "origin"), ("insertions", "insertion")):
                for site in record.get(end, []):
                    bone = site["bone"]["value"]
                    if bone not in where:
                        unplaced.setdefault(bone, set()).add(record["id"])
                    for _, name in where.get(bone, []):
                        if record["id"] not in links[name]["muscles"][key]:
                            links[name]["muscles"][key].append(record["id"])
        return {bone: sorted(ids) for bone, ids in sorted(unplaced.items())}

    def build(self) -> dict:
        self.trunk()
        for s in SIDES:
            self.arm(s)
            self.leg(s)
        self.rest()
        self.other_centres()
        links = self.links()
        self.meshes(links)
        unplaced = self.muscles(links)
        return {
            "id": "anatomic_tom_skeleton", "version": VERSION,
            "licence": "CC BY 4.0, anatomic-tom by Joe Muller; what it cites keeps its own licence",
            "frame": {"up": "+Y", "front": "+Z", "left": "+X", "unit": "m", "quaternion": "x y z w, parent relative",
                      "isb_to_ours": "ISB X forward = our +Z, ISB Y up = our +Y, ISB Z right = our -X"},
            "rest_pose": "The atlas bones as modelled: every rest_rotation is nothing. Not the ISB neutral pose "
                         "(see rest_flexion at elbow and knee).",
            "root": {"link": "pelvis", "position": r(self.joints["l5_s1"]["position"])},
            "joints": self.joints, "links": links,
            "t_pose": {"rotations": self.t_pose(), "note": "Arms out, palms down, legs upright. The thumb is not "
                                                          "turned to VRM's 45 degrees."},
            "figure_neutral": {"rotations": self.neutral(), "note": "The pose in which the 22-point figure's "
                               "rotations are all nothing: limbs straight, arms hanging."},
            "not_in_skeleton": NOT_IN_SKELETON,
            "muscle_bones_without_a_link": unplaced,
        }

    # ---- second rest pose

    def chain_to(self, jid):
        out = []
        while jid != "root":
            out.append(jid)
            jid = self.joints[jid]["parent"]
        return out[::-1]

    def turned(self, targets) -> dict:
        """Local quaternions that give each listed joint a world rotation from its parent's."""
        world, local = {"root": Rotation.identity()}, {}
        for jid in self.joints:
            j = self.joints[jid]
            up = world[j["parent"]]
            g = targets[jid](j, up) if jid in targets else up
            world[jid] = g
            if jid in targets:
                local[jid] = r((up.inv() * g).as_quat(), 6)
        return local

    @staticmethod
    def along(direction):
        return lambda j, up: pose.arc(up.apply(np.array(j["end"]) - j["position"]), direction) * up

    def neutral(self) -> dict:
        targets = {}
        for s in SIDES:
            for name in ("hip", "knee", "glenohumeral", "elbow", "wrist"):
                targets[f"{s}_{name}"] = self.along(-Y)
            ankle, toes = (np.array(self.joints[f"{s}_{n}"]["position"]) for n in ("ankle", "mtp_2"))

            def forward(j, up, v=toes - ankle):     # the figure's foot points straight ahead
                now = up.apply(v)
                return Rotation.from_rotvec(Y * pose.angle_about(Y, unit(now * [1, 0, 1]), Z)) * up

            targets[f"{s}_ankle"] = forward
        return self.turned(targets)

    def t_pose(self) -> dict:
        targets = {}
        for s in SIDES:
            out = X if s == "left" else -X
            targets[f"{s}_hip"] = self.along(-Y)
            targets[f"{s}_knee"] = self.along(-Y)
            targets[f"{s}_glenohumeral"] = self.along(out)
            targets[f"{s}_elbow"] = self.along(out)
            targets[f"{s}_wrist"] = self.along(out)
            w, m2, m5 = (np.array(self.joints[f"{s}_{n}"]["position"]) for n in ("wrist", "mcp_2", "mcp_5"))
            palm = unit(np.cross(m5 - w, m2 - w)) * (1 if s == "left" else -1)

            def turn(j, up, palm=palm, out=out):
                now = up.apply(palm)
                return Rotation.from_rotvec(out * pose.angle_about(
                    out, unit(now - out * (now @ out)), -Y)) * up

            targets[f"{s}_radioulnar"] = turn
        return self.turned(targets)


def vrm(joints: dict) -> dict:
    """VRM 1.0 humanoid bone -> joint of this skeleton (None: the pelvis link)."""
    out = {"hips": None, "spine": "l2_l3", "chest": "t11_t12", "upperChest": "t7_t8", "neck": "c7_t1",
           "head": "atlanto_occipital", "jaw": "temporomandibular"}
    for s in SIDES:
        out |= {f"{s}Shoulder": f"{s}_sternoclavicular", f"{s}UpperArm": f"{s}_glenohumeral",
                f"{s}LowerArm": f"{s}_elbow", f"{s}Hand": f"{s}_wrist", f"{s}UpperLeg": f"{s}_hip",
                f"{s}LowerLeg": f"{s}_knee", f"{s}Foot": f"{s}_ankle", f"{s}Toes": f"{s}_mtp_2",
                f"{s}ThumbMetacarpal": f"{s}_thumb_carpometacarpal", f"{s}ThumbProximal": f"{s}_mcp_1",
                f"{s}ThumbDistal": f"{s}_ip_1"}
        for n, finger in enumerate(("Index", "Middle", "Ring", "Little"), 2):
            out |= {f"{s}{finger}Proximal": f"{s}_mcp_{n}", f"{s}{finger}Intermediate": f"{s}_pip_{n}",
                    f"{s}{finger}Distal": f"{s}_dip_{n}"}
    missing = [j for j in out.values() if j and j not in joints]
    assert not missing, missing
    return out


# The 22 points of the figure on this skeleton.
POINTS = {"pelvis": "l5_s1", "spine1": "l2_l3", "spine2": "t11_t12", "spine3": "t7_t8", "neck": "c7_t1",
          "head": "atlanto_occipital"}
for _s, _side in (("l", "left"), ("r", "right")):
    POINTS |= {f"{_s}_{p}": f"{_side}_{j}" for p, j in (
        ("hip", "hip"), ("knee", "knee"), ("ankle", "ankle"), ("toe", "mtp_2"), ("collar", "sternoclavicular"),
        ("shoulder", "glenohumeral"), ("elbow", "elbow"), ("wrist", "wrist"))}


def characters(document: dict) -> dict:
    """Neutral offsets of the 22 points (straight limbs, hanging arms), one file per character."""
    standing = skeleton.positions(document, document["figure_neutral"]["rotations"])
    at = {p: standing[j] for p, j in POINTS.items()}
    man = {}
    for i, name in enumerate(pose.NAMES[1:], 1):
        parent = pose.NAMES[pose.PARENT[i]]
        v = at[name] - at[parent]
        man[name] = v
    for name in list(man):
        if name.startswith("l_"):
            other = "r_" + name[2:]
            mean = (man[name] + man[other] * [-1, 1, 1]) / 2
            man[name], man[other] = mean, mean * [-1, 1, 1]
        elif not name.startswith("r_"):
            man[name] = man[name] * [0, 1, 1]
    head = {"skeleton": "anatomic_tom_skeleton", "version": VERSION, "unit": "m",
            "licence": "CC BY 4.0, anatomic-tom by Joe Muller; what it cites keeps its own licence",
            "order": "offsets of each point from its parent, neutral pose"}
    out = {
        "atlas_man": {"id": "atlas_man", **head, "source": "Measured between the joint centres of this skeleton "
                      "(BodyParts3D bones, CC BY 4.0), left and right averaged.",
                      "offsets": {n: r(man[n]) for n in pose.NAMES[1:]}},
    }
    return out


def files() -> dict:
    builder = Builder(Skeleton(load(DATA)))
    document = builder.build()
    document["vrm"] = vrm(builder.joints)
    document["points"] = POINTS
    lines = []
    for key, value in document.items():
        if key in ("joints", "links"):
            body = ",\n".join(f"  {json.dumps(k)}: {json.dumps(v)}" for k, v in value.items())
            lines.append(f' {json.dumps(key)}: {{\n{body}\n }}')
        else:
            lines.append(f" {json.dumps(key)}: {json.dumps(value)}")
    out = {OUT / "skeleton.json": "{\n" + ",\n".join(lines) + "\n}\n"}
    for name, doc in characters(document).items():
        out[OUT / "characters" / f"{name}.json"] = json.dumps(doc, indent=1) + "\n"
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="fail if the committed files differ")
    args = parser.parse_args()
    made = files()
    if args.check:
        stale = [str(p.relative_to(ROOT)) for p, t in made.items() if not p.is_file() or p.read_text() != t]
        if stale:
            print("stale:", ", ".join(stale))
        return 1 if stale else 0
    for path, text in made.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        print(path.relative_to(ROOT), len(text), "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
