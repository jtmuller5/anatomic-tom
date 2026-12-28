"""Smooth curves through key values that never overshoot: a held value stays held, exactly."""
import numpy as np


def slopes(t, v, period=None):
    """Monotone cubic (Fritsch-Carlson) slopes. Rest at the ends, or round the join when there is a period."""
    if period:
        t = np.concatenate([[t[-1] - period], t, [t[0] + period]])
        v = np.concatenate([v[-1:], v, v[:1]])
    h = np.diff(t)[:, None]
    d = np.diff(v, axis=0) / h
    a, b = d[:-1], d[1:]
    mean = (a * h[1:] + b * h[:-1]) / (h[1:] + h[:-1])
    most = 3 * np.minimum(np.abs(a), np.abs(b))
    inner = np.where(a * b > 1e-12, np.clip(mean, -most, most), 0.0)
    return inner if period else np.concatenate([np.zeros_like(v[:1]), inner, np.zeros_like(v[:1])])


def sample(t, v, times, period=None):
    """Values at `times`. t: rising key times; v: (keys, channels). With a period the end joins the start."""
    t, v = np.asarray(t, float), np.asarray(v, float)
    m = slopes(t, v, period)
    if period:
        t, v, m = np.append(t, t[0] + period), np.concatenate([v, v[:1]]), np.concatenate([m, m[:1]])
        times = t[0] + np.mod(np.asarray(times) - t[0], period)
    i = np.clip(np.searchsorted(t, times, side="right") - 1, 0, len(t) - 2)
    h = (t[i + 1] - t[i])[:, None]
    s = np.clip((times - t[i])[:, None] / h, 0, 1)
    return ((2 * s**3 - 3 * s**2 + 1) * v[i] + (s**3 - 2 * s**2 + s) * h * m[i]
            + (-2 * s**3 + 3 * s**2) * v[i + 1] + (s**3 - s**2) * h * m[i + 1])
