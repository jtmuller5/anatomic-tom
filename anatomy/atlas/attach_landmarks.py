"""Landmarks that can be found on a bone by its shape alone, to check patches against.

Each rule restates, as geometry, where Gray's 1918 puts the landmark (the number is the
line in Google's text of the 1918 scan). A rule
gives a small region of the bone, not a point, and was written without looking at the
patches' distances.
"""

import numpy as np


def _height(v):
    return (v[:, 1] - v[:, 1].min()) / np.ptp(v[:, 1])


def _extreme(score, mask, within):
    """The part of `mask` that reaches within `within` metres of the highest score there."""
    return mask & (score >= score[mask].max() - within)


# (bone, words in the record's landmark): (Gray's OCR line, rule(vertices, lateral, forward, up))
RULES = {
    ("humerus", "lateral epicondyle"): (18363, lambda v, lat, fwd, up: _extreme(lat, _height(v) < 0.08, 0.006)),
    ("humerus", "medial epicondyle"): (18366, lambda v, lat, fwd, up: _extreme(-lat, _height(v) < 0.08, 0.006)),
    ("humerus", "greater tubercle"): (18066, lambda v, lat, fwd, up: _extreme(lat, _height(v) > 0.88, 0.008)),
    ("humerus", "greater tuberosity"): (18066, lambda v, lat, fwd, up: _extreme(lat, _height(v) > 0.88, 0.008)),
    ("scapula", "acromion"): (17793, lambda v, lat, fwd, up: _extreme(lat, _height(v) > 0.65, 0.012)),
    ("scapula", "coracoid process"): (17948, lambda v, lat, fwd, up: _extreme(fwd, _height(v) > 0.5, 0.012)),
    ("scapula", "inferior angle"): (17905, lambda v, lat, fwd, up: _extreme(-up, _height(v) < 0.5, 0.012)),
    ("ulna", "olecranon"): (18479, lambda v, lat, fwd, up: _extreme(up, _height(v) > 0.9, 0.012)),
    ("femur", "greater trochanter"): (20487, lambda v, lat, fwd, up: _extreme(lat, _height(v) > 0.8, 0.010)),
    ("fibula", "head of the fibula"): (21649, lambda v, lat, fwd, up: _extreme(up, _height(v) > 0.9, 0.018)),
    ("tibia", "tubercle of tibia"): (21301, lambda v, lat, fwd, up:
                                     _extreme(fwd, (_height(v) > 0.8) & (_height(v) < 0.93), 0.006)),
    ("patella", "base of the patella"): (21231, lambda v, lat, fwd, up: _extreme(up, _height(v) > 0.5, 0.010)),
    ("ischium", "tuberosity of the ischium"): (19940, lambda v, lat, fwd, up:
                                               _extreme(-up, _height(v) < 0.2, 0.020)),
    ("ilium", "anterior superior iliac spine"): (19877, lambda v, lat, fwd, up:
                                                 _extreme(fwd, _height(v) > 0.6, 0.010)),
}
FAR = 0.015     # farther than this from the landmark's region and the patch is doubtful


def region(vertices: np.ndarray, side: str, bone: str, landmark: str):
    """(points of the landmark on this bone, Gray's line), or None when no rule covers it."""
    for (name, words), (line, rule) in RULES.items():
        if name == bone and words in landmark.lower():
            sign = -1.0 if side == "right" else 1.0
            mask = rule(vertices, vertices[:, 0] * sign, vertices[:, 2], vertices[:, 1])
            return vertices[mask], line
    return None


# The two processes of a vertebra that tell the ends of the short back muscles apart.
# Gray's 1918 OCR lines 10584 (spinous process: from the back of the arch, in the midline)
# and 10594 (transverse processes: one on either side).
PROCESSES = ("spinous process", "transverse process")


def process(vertices: np.ndarray, centre_x: float, bone: str, landmark: str):
    """A mask of the vertex's named process on one vertebra, or None when the words name neither."""
    words = landmark.lower()
    named = [p for p in PROCESSES if p in words]
    if "_vertebra" not in bone or len(named) != 1:
        return None
    off = np.abs(vertices[:, 0] - centre_x) / np.ptp(vertices[:, 0])
    if named[0] == "transverse process":
        return off >= 0.25
    back = (vertices[:, 2] - vertices[:, 2].min()) / np.ptp(vertices[:, 2])
    return (off <= 0.2) & (back <= 0.4)
