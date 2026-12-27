"""What rig.json must get right beyond its schema."""


def _cited(node):
    if isinstance(node, dict):
        if "source" in node:
            yield node["source"]
        for child in node.values():
            yield from _cited(child)
    elif isinstance(node, list):
        for child in node:
            yield from _cited(child)


def check(rig: dict, vocab: dict, shapes: set[str], report) -> None:
    """shapes holds every bone id and "bone:mesh" key in skeleton.json."""
    # A value we chose ourselves must say how.
    for source in sorted(set(_cited(rig))):
        if source.startswith("own_") and not report.sources.get(source, {}).get("note"):
            report.error("NO_EXPLANATION", "rig.json", f"{source} has no note saying how it was chosen")
    bones = set(vocab["bones"])
    chains = rig["chains"]
    for name, chain in chains.items():
        for member in chain["value"]:
            if member.startswith("@"):
                if member[1:] not in chains:
                    report.error("BAD_CHAIN", name, f"no chain {member[1:]}")
            elif member.split(":")[0] not in bones:
                report.error("UNKNOWN_BONE", f"rig.json chain {name}", member)
            elif shapes and member not in shapes:
                report.error("UNKNOWN_BONE", f"rig.json chain {name}", f"no shape for {member}")
    for name in chains:
        if _loops(name, chains, ()):
            report.error("BAD_CHAIN", name, "the chain contains itself")

    moves = {(m["joint"], m["movement"]): m for m in rig["movements"]}
    if len(moves) != len(rig["movements"]):
        report.error("DUPLICATE_MOVEMENT", "rig.json", "a joint and movement appears twice")
    for item in [*rig["movements"], *rig["unplayed"]]:
        joint, movement = item["joint"], item["movement"]
        if joint not in vocab["joints"] or movement not in vocab["joints"][joint]:
            report.error("UNKNOWN_MOVEMENT", "rig.json", f"{movement} is not a movement of {joint}")
    for unplayed in rig["unplayed"]:
        if (unplayed["joint"], unplayed["movement"]) in moves:
            report.error("DUPLICATE_MOVEMENT", "rig.json",
                         f"{unplayed['joint']} {unplayed['movement']} both plays and does not")
    for (joint, movement), move in moves.items():
        where = f"rig.json {joint} {movement}"
        if "reverse_of" in move:
            other = moves.get((joint, move["reverse_of"]))
            if move["steps"] or not other or "reverse_of" in other:
                report.error("BAD_REVERSE", where, "needs no steps and a movement of its own to reverse")
        elif not move["steps"]:
            report.error("NO_STEPS", where, "nothing moves")
        start = move.get("start")
        if start:
            held = moves.get((start["joint"], start["movement"]))
            if not held or "start" in held or "reverse_of" in held:
                report.error("BAD_START", where, "the start pose must be a plain movement")
        for step in move["steps"]:
            if step["chain"] not in chains:
                report.error("BAD_CHAIN", where, f"no chain {step['chain']}")
            if "after_start" in step and not start:
                report.error("BAD_START", where, "after_start without a start pose")
            keys = ("left", "right") if move["sides"] == "muscle" else tuple(step["axis"]["value"])
            for part in ("axis", "pivot"):
                if part in step and not set(keys) <= set(step[part]["value"]):
                    report.error("MISSING_SIDE", where, f"{part} lacks a side")


def _loops(name: str, chains: dict, seen: tuple) -> bool:
    if name in seen:
        return True
    return any(_loops(m[1:], chains, (*seen, name))
               for m in chains.get(name, {}).get("value", []) if m.startswith("@") and len(seen) < 100)
