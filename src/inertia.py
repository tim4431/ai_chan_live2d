"""Second-order motion sampled at render frame times, with no persistent state."""

from math import pi

import numpy as np


def spring(target, frequency, damping, fps):
    """Semi-implicit Euler with a linearly interpolated target at six substeps."""
    result = np.empty_like(target, dtype=float)
    if not len(target):
        return result
    omega = 2 * pi * frequency
    dt = 1 / (6 * fps)
    x = result[0] = target[0]
    velocity = 0.0
    for i in range(1, len(target)):
        prev = target[i - 1]
        slope = (target[i] - prev) / 6
        for j in range(1, 7):
            force = (prev + j * slope - x) * omega**2
            velocity += (force - 2 * damping * omega * velocity) * dt
            x += dt * velocity
        result[i] = x
    return result


def bust_tracks(track, strength=1.0, fps=30):
    """Relative offsets at the chest in screen axes (+right, +down)."""
    if not 0 <= strength <= 2:
        raise ValueError("Bust motion strength must be between 0 and 2")

    def offset(anchor, frequency, damping, gain):
        # In a moving reference frame, inertia opposes the acceleration of
        # the support. Start with zero force to avoid a jolt on the first pose.
        target = np.zeros_like(anchor, dtype=float)
        if strength == 0 or target.size < 3:
            return target
        target[2:] = -np.diff(anchor, n=2) * (fps / (2 * pi * frequency)) ** 2
        displacement = spring(target, frequency, damping, fps)
        return np.tanh(strength * gain * displacement)

    # The shoulder track already trails the turn. Only a fraction of head
    # rotation reaches the ribcage. Inhaling and raising the chin move it up.
    x = track["BodyAngleX"] + 0.06 * track["AngleX"] + 0.08 * track["AngleZ"]
    y = -track["Breath"] - 0.10 * track["AngleY"]
    return {
        "BustX": offset(x, 1.86, 0.54, 1.25),
        "BustY": offset(y, 2.28, 0.47, 2.90),
    }


def wind_tracks(track, wind=0.0, fps=30, *, speed=1.0):
    """Signed breeze with independent gust tempo. Speed is a ratio, not m/s."""
    if not -1 <= wind <= 1:
        raise ValueError("Wind must be between -1 and 1")
    if not 0 <= speed <= 3:
        raise ValueError("Wind speed must be between 0 and 3")
    if wind == 0 or speed == 0:
        return {}
    t = np.arange(len(track["HairFront"])) / fps
    # Only the passing gusts run on scaled time. The startup envelope and
    # all three damped oscillators stay on real time so fast gusts still lag.
    phase = t * speed
    flow = (
        wind
        * (1 - np.exp(-3.2 * t))
        * (
            0.66
            + 0.29 * np.sin(2.14 * phase)
            + 0.12 * np.sin(5.67 * phase + 0.6)
            + 0.05 * np.sin(11.3 * phase)
        )
    )
    drag = flow * np.abs(flow)
    responses = {
        "HairFront": spring(drag, 2.85, 0.44, fps) * 0.86,
        "HairSide": spring(drag, 1.55, 0.65, fps) * 0.84,
        "DropSwing": spring(drag, 1.83, 0.40, fps) * 0.58,
    }
    return {key: np.clip(track[key] + value, -1, 1) for key, value in responses.items()}
