"""Compare the computed attachments with the licence-cleared OpenSim-family models.

    uv run --group mesh python tools/attach_compare.py          # after tools/attach.py

Needs the saved sources (ATLAS_SOURCES). Writes data/crosscheck/attachments-models.md.
"""

import collections
import json
import re
import sys
from pathlib import Path

import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from atlas import attach, attach_models  # noqa: E402
from atlas.paths import ATLAS, ROOT, sources_dir  # noqa: E402

OUT = ROOT / "data" / "crosscheck" / "attachments-models.md"
LARGE = 30  # mm, point to patch
# The models do not list these muscles' lines in one direction, so their ends are told apart by height:
# the record has the external oblique starting on the ribs (the higher end), and the internal oblique
# and quadratus lumborum on the iliac crest (the lower one).
ORIGIN_IS_HIGHER = {"external_abdominal_oblique_muscle": True, "internal_abdominal_oblique_muscle": False,
                    "quadratus_lumborum_muscle": False}

# A model's muscle name (side and number suffix removed) and our id. The abbreviations are those of
# Table II of the Rajagopal 2016 paper and our source coverage notes; arm26, gait2392 and MyoTorso
# names were matched by hand.
NAMES = {
    "BIClong": "long_head_of_biceps_brachii", "BICshort": "short_head_of_biceps_brachii",
    "BRA": "brachialis_muscle", "TRIlong": "long_head_of_triceps_brachii",
    "TRIlat": "lateral_head_of_triceps_brachii", "TRImed": "medial_head_of_triceps_brachii",
    "addbrev": "adductor_brevis", "add_brev": "adductor_brevis", "addlong": "adductor_longus",
    "add_long": "adductor_longus", "addmag": "adductor_magnus", "add_mag": "adductor_magnus",
    "bflh": "long_head_of_biceps_femoris", "bifemlh": "long_head_of_biceps_femoris",
    "bfsh": "short_head_of_biceps_femoris", "bifemsh": "short_head_of_biceps_femoris",
    "edl": "extensor_digitorum_longus", "ehl": "extensor_hallucis_longus", "ext_dig": "extensor_digitorum_longus",
    "ext_hal": "extensor_hallucis_longus", "fdl": "flexor_digitorum_longus", "flex_dig": "flexor_digitorum_longus",
    "fhl": "flexor_hallucis_longus", "flex_hal": "flexor_hallucis_longus",
    "gaslat": "lateral_head_of_gastrocnemius", "lat_gas": "lateral_head_of_gastrocnemius",
    "gasmed": "medial_head_of_gastrocnemius", "med_gas": "medial_head_of_gastrocnemius",
    "glmax": "gluteus_maximus_muscle", "glut_max": "gluteus_maximus_muscle", "glmed": "gluteus_medius_muscle",
    "glut_med": "gluteus_medius_muscle", "glmin": "gluteus_minimus_muscle", "glut_min": "gluteus_minimus_muscle",
    "grac": "gracilis_muscle", "iliacus": "iliacus_muscle", "perbrev": "fibularis_brevis_muscle",
    "per_brev": "fibularis_brevis_muscle", "perlong": "fibularis_longus_muscle",
    "per_long": "fibularis_longus_muscle", "per_tert": "fibularis_tertius_muscle", "piri": "piriformis_muscle",
    "peri": "piriformis_muscle", "psoas": "psoas_major", "Ps": "psoas_major",
    "recfem": "rectus_femoris_muscle", "rect_fem": "rectus_femoris_muscle", "sart": "sartorius_muscle",
    "sar": "sartorius_muscle", "semimem": "semimembranosus_muscle", "semiten": "semitendinosus_muscle",
    "soleus": "soleus_muscle", "tfl": "tensor_fasciae_latae", "tibant": "tibialis_anterior_muscle",
    "tib_ant": "tibialis_anterior_muscle", "tibpost": "tibialis_posterior_muscle",
    "tib_post": "tibialis_posterior_muscle", "vasint": "vastus_intermedius_muscle",
    "vas_int": "vastus_intermedius_muscle", "vaslat": "vastus_lateralis_muscle",
    "vas_lat": "vastus_lateralis_muscle", "vasmed": "vastus_medialis_muscle", "vas_med": "vastus_medialis_muscle",
    "pect": "pectineus_muscle", "quad_fem": "quadratus_femoris_muscle", "IL": "iliocostalis_lumborum_muscle",
    "LTpT": "longissimus_thoracis_muscle", "LTpL": "longissimus_thoracis_muscle",
    "MF": "multifidus_lumborum_muscle", "QL": "quadratus_lumborum_muscle", "rect_abd": "rectus_abdominis_muscle",
    "EO": "external_abdominal_oblique_muscle", "extobl": "external_abdominal_oblique_muscle",
    "IO": "internal_abdominal_oblique_muscle", "intobl": "internal_abdominal_oblique_muscle",
}


def parse_name(model: str, name: str) -> tuple[str | None, str]:
    side = "left" if re.search(r"_l(_tendon)?$", name) else "right"
    stem = re.sub(r"(_tendon)?$", "", name)
    stem = re.sub(r"_(r|l)$", "", stem)
    if model == "MyoTorso":
        head = "rect_abd" if stem.startswith("rect_abd") else re.split(r"[_\d]", stem)[0]
        return NAMES.get(head), side
    return NAMES.get(stem) or NAMES.get(re.sub(r"\d+$", "", stem)) or NAMES.get(
        re.sub(r"(Dist|Isch|Mid|Prox)$", "", stem)), side


def distance(patches: list[dict], point: np.ndarray) -> tuple[float, float]:
    """(mm from the point to the nearest patch surface, mm to the nearest patch point)."""
    surface = min(trimesh.proximity.closest_point(
        trimesh.Trimesh(p["vertices"], p["triangles"], process=False), point[None])[1][0] for p in patches)
    centre = min(np.linalg.norm(np.array(p["point"]) - point) for p in patches)
    return float(surface) * 1000, float(centre) * 1000


def compare(atlas: attach.Atlas, computed: dict, dropped: list | None = None) -> tuple[list[dict], list[str]]:
    """Every end of every model line against our patches. `dropped` collects the ends left out."""
    patches: dict[tuple, list[dict]] = {}
    for p in computed["patches"]:
        patches.setdefault((p["muscle"], p["side"], p["role"]), []).append(p)
    rows, fits = [], []
    for model in [*attach_models.MODELS, "MyoTorso"]:
        reader = attach_models.read_myotorso(sources_dir()) if model == "MyoTorso" else \
            attach_models.read_osim(sources_dir(), model)
        meshes, muscles = reader
        placed: dict[str, list] = {}
        for file, (body, mesh) in meshes.items():
            side, bones = attach_models.bone_of(file)
            names = [n for b in bones for n in [b, *(x for x, g in atlas.groups.items() if g == b)]]
            sides = ("left", "right", "mid") if side == "mid" else (side, "mid")
            ours = [atlas.meshes.load(p) for n in names for s in sides for p in atlas.bones.get((n, s), [])]
            if not ours:
                continue
            found = attach_models.fit(mesh, trimesh.util.concatenate(ours))
            placed.setdefault(body, []).append((file, mesh, found))
            fits.append(f"| {model} | {file} | {found['rms'] * 1000:.1f} | {found['scale']:.3f} "
                        f"| {found['off_axes_deg']:.0f} |")
        for name, path in muscles.items():
            muscle, side = parse_name(model, name)
            if not muscle:
                continue
            found = []
            for role, (body, point) in (("origin", path[0]), ("insertion", path[-1])):
                options = [(float(trimesh.proximity.closest_point(mesh, point[None])[1][0]), file, fit)
                           for file, mesh, fit in placed.get(body, [])]
                if options:
                    off, file, fit = min(options, key=lambda o: o[0])
                    moved = fit["scale"] * fit["turn"] @ point + fit["shift"]
                    found.append((role, off, file, fit, moved))
                else:
                    found.append((role, None, None, None, None))
            if muscle in ORIGIN_IS_HIGHER and all(f[1] is not None for f in found):
                first_higher = found[0][4][1] > found[1][4][1]
                if first_higher != ORIGIN_IS_HIGHER[muscle]:
                    found = [("origin", *found[1][1:]), ("insertion", *found[0][1:])]
            elif muscle in ORIGIN_IS_HIGHER:
                continue    # one end is not on a bone we fitted, so the direction cannot be told
            for role, off, file, fit, moved in found:
                ours = patches.get((muscle, side, role))
                if off is None or off > 0.04 or not ours:
                    if dropped is not None:
                        why = "no bone mesh" if off is None else "off bone" if off > 0.04 else "no patch of ours"
                        dropped.append((model, muscle, role, side, why))
                    continue
                surface, centre = distance(ours, moved)
                rows.append({"model": model, "path": name, "muscle": muscle, "side": side, "role": role,
                             "mm": surface, "centre_mm": centre, "off_bone_mm": off * 1000,
                             "fit_mm": fit["rms"] * 1000, "bone": file,
                             "confidence": "/".join(sorted({p["confidence"] for p in ours}))})
    return rows, fits


def main() -> None:
    computed = json.loads((ATLAS / "attachments.json").read_text())
    links = computed["shape_links"]
    dropped: list = []
    rows, fits = compare(attach.Atlas(shapes_ref=attach.links_ref(links)), computed, dropped)
    ends: dict[tuple, list[dict]] = {}    # one muscle end on one side of one model, all its lines
    for row in rows:
        ends.setdefault((row["muscle"], row["role"], row["model"], row["side"]), []).append(row)
    table: dict[tuple, dict] = {}
    for (muscle, role, model, side), found in ends.items():
        table.setdefault((muscle, role, model), {})[side] = found
    lines, large = [], []
    for (muscle, role, model), by in sorted(table.items()):
        worst = max((r for found in by.values() for r in found), key=lambda r: r["mm"])
        def cell(side, pick):
            return f"{pick(r['mm'] for r in by[side]):.0f}" if side in by else "-"
        lines.append(f"| {muscle} | {role} | {model} | {max(len(f) for f in by.values())} "
                     f"| {cell('right', max)} | {cell('left', max)} | {cell('right', min)} "
                     f"| {worst['fit_mm']:.0f} | {worst['off_bone_mm']:.0f} | {worst['confidence']} |")
        if worst["mm"] > LARGE:
            over = sum(r["mm"] > LARGE for found in by.values() for r in found)
            total = sum(len(found) for found in by.values())
            large.append(f"- {muscle} {role} ({model}): {worst['mm']:.0f} mm, {over} of {total} line ends")
    worst_of = np.array([max(r["mm"] for r in found) for found in ends.values()])
    every = np.array([r["mm"] for r in rows])

    def spread(v):
        return (f"median {np.median(v):.0f} mm, three quarters within {np.quantile(v, 0.75):.0f} mm, nine in ten "
                f"within {np.quantile(v, 0.9):.0f} mm; {int((v <= 15).sum())} of {len(v)} within 15 mm, "
                f"{int((v > LARGE).sum())} over {LARGE} mm")

    left_out = collections.Counter(d[4] for d in dropped)
    summary = (f"{len(table)} muscle ends compared (each side counted below). Worst line of each muscle end: "
               f"{spread(worst_of)}. All line ends: {spread(every)}. Left out: "
               + ", ".join(f"{n} {why}" for why, n in sorted(left_out.items())) + " (off bone means the model's "
               "point floats more than 40 mm from its own bone).")
    head = ("# Computed attachments against musculoskeletal models\n\n"
            "Written by `tools/attach_compare.py`. Both sides of the comparison are approximations: our patches are "
            "computed from one man's shapes, and a model's path point is a point on a line of action, often a via "
            "point in a tendon, on a different body. Models: arm26 and gait2392 (CC BY 3.0, their authors, via "
            "opensim-models), Rajagopal 2016 (MIT, Stanford), MyoTorso (Apache 2.0, MyoSim).\n\n" + summary + "\n\n")
    OUT.write_text(head + "## Per muscle (mm)\n\n'fit' is how well the model's bone lies on ours (90th centile, "
                   "both ways); 'off bone' is how far the model's point floats from its own bone. A muscle can be "
                   "drawn by several lines: 'right' and 'left' give the worst of them, 'best' the closest.\n\n"
                   "| muscle | end | model | lines | right | left | best, right | fit | off bone | our confidence |\n"
                   "|---|---|---|---|---|---|---|---|---|---|\n" + "\n".join(lines)
                   + "\n\n## Bone fits\n\n| model | mesh | fit mm | scale | turn from the model's axes, degrees |\n"
                     "|---|---|---|---|---|\n" + "\n".join(fits) + "\n")
    print(summary)
    print("\n".join(large))


if __name__ == "__main__":
    main()
