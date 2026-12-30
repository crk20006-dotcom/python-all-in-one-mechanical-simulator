"""Motion Bench: sample three ideal mechanical models and replay them offline."""
from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
import json
from math import cos, degrees, exp, isfinite, pi, radians, sin, sqrt
from pathlib import Path

import artwork


@dataclass(frozen=True)
class Sample:
    time: float
    position: float
    velocity: float


def positive(**values):
    for key, x in values.items():
        if not isfinite(x) or not .001 <= x <= 10000:
            raise ValueError(f"{key} must be between 0.001 and 10000.")


def spring(times, mass, stiffness, damping, start):
    """Free vibration from rest. Return displacement (m) and speed with sign (m/s)."""
    positive(mass=mass, stiffness=stiffness)
    if not isfinite(damping) or not 0 <= damping <= 10000:
        raise ValueError("Damping must be between 0 and 10000 N·s/m.")
    if not isfinite(start) or not .001 <= abs(start) <= 10:
        raise ValueError("Use a starting offset of 0.001 to 10 m in either direction.")
    alpha = damping / (2 * mass)
    omega2 = stiffness / mass
    if sqrt(omega2) * (times[1] - times[0]) > pi/10:
        raise ValueError("Use at least 20 samples per natural period. Increase --rate.")
    disc = alpha**2 - omega2
    rows = []
    for t in times:
        if abs(disc) < 1e-12 * omega2:
            x = start * (1 + alpha*t) * exp(-alpha*t)
            v = -start * omega2 * t * exp(-alpha*t)
        elif disc < 0:
            w = sqrt(-disc)
            x = start * exp(-alpha*t) * (cos(w*t) + alpha*sin(w*t)/w)
            v = -start * exp(-alpha*t) * omega2 * sin(w*t)/w
        else:
            # Avoid cancellation in the slow root for heavily damped systems.
            fast = -alpha - sqrt(disc)
            slow = omega2 / fast
            scale = start / (slow-fast)
            x = scale * (-fast*exp(slow*t) + slow*exp(fast*t))
            v = scale * omega2 * (exp(fast*t) - exp(slow*t))
        rows.append(Sample(t, x, v))
    return rows


def pendulum(times, length, angle):
    """Nonlinear, frictionless pendulum. Integrate in radians with RK4."""
    positive(length=length)
    if not isfinite(angle) or not 0.1 <= abs(angle) <= 170:
        raise ValueError("Use an angle from 0.1 to 170 degrees in either direction.")
    omega2 = 9.81 / length
    if sqrt(omega2) * (times[1] - times[0]) > pi/10:
        raise ValueError("Increase --rate to resolve the pendulum.")
    a, v = radians(angle), 0.0
    rows = [Sample(0, angle, 0)]

    def acc(x):
        return -omega2 * sin(x)

    for before, t in zip(times, times[1:]):
        steps = int((t-before)*sqrt(omega2)/0.012) + 1
        dt = (t-before)/steps
        for _ in range(steps):
            p, q = v, acc(a)
            r, s = v+dt*q/2, acc(a+dt*p/2)
            u, w = v+dt*s/2, acc(a+dt*r/2)
            z, b = v+dt*w, acc(a+dt*u)
            a += dt*(p+2*r+2*u+z)/6
            v += dt*(q+2*s+2*w+b)/6
        rows.append(Sample(t, degrees(a), degrees(v)))
    return rows


def crank(times, radius, rod, rpm):
    """In-line slider-crank. Position from crank centre in mm."""
    positive(radius=radius, rod=rod, rpm=rpm)
    if rod <= radius:
        raise ValueError("The connecting rod must be longer than the crank radius.")
    w = 2*pi*rpm/60
    if w * (times[1]-times[0]) > pi/10:
        raise ValueError("Use at least 20 samples per revolution. Increase --rate.")
    rows = []
    for t in times:
        a = w*t
        reach = sqrt(rod**2 - (radius*sin(a))**2)
        x = radius*cos(a) + reach
        v = -radius*w*sin(a) * (1 + radius*cos(a)/reach)
        rows.append(Sample(t, x, v))
    return rows


# Command-line arguments, defaults and displayed units share one definition.
MODELS = {
    "spring": (spring, "Spring & damper", "m", {
        "mass": (1, "kg"), "stiffness": (32, "N/m"),
        "damping": (0.9, "N·s/m"), "start": (0.08, "m")}),
    "pendulum": (pendulum, "Simple pendulum", "deg", {
        "length": (1.2, "m"), "angle": (55, "deg")}),
    "crank": (crank, "Slider-crank", "mm", {
        "radius": (30, "mm"), "rod": (120, "mm"), "rpm": (45, "rpm")}),
}


def simulate(model, seconds=6, rate=60, **overrides):
    if type(seconds) is not int or not 1 <= seconds <= 60:
        raise ValueError("Use 1 to 60 whole seconds.")
    if type(rate) is not int or not 10 <= rate <= 500:
        raise ValueError("Use 10 to 500 samples per second.")
    func, title, unit, params = MODELS[model]
    if set(overrides) - params.keys():
        raise ValueError("Unknown parameter for this model.")
    values = {k: overrides.get(k, v[0]) for k, v in params.items()}
    times = [i / rate for i in range(seconds*rate+1)]
    rows = func(times, **values)
    labels = [f"{name.capitalize()} {value:g} {params[name][1]}" for name, value in values.items()]
    return rows, {"model": model, "title": title, "unit": unit, "labels": labels,
                  "values": values, "seconds": seconds, "rate": rate}


def save(rows, info, out):
    chart = artwork.chart(rows, info)
    page = artwork.player(rows, info, chart)
    out.mkdir(parents=True, exist_ok=False)
    unit = info["unit"]
    with (out / "samples.csv").open("x", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["time_s", "position_"+unit, "velocity_"+unit+"_per_s"])
        writer.writerows((r.time, r.position, r.velocity) for r in rows)
    for path, data in [("trace.svg", chart), ("replay.html", page),
                       ("settings.json", json.dumps(info, indent=2) + "\n")]:
        with (out / path).open("x", encoding="utf-8", newline="\n") as f:
            f.write(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(required=True, dest="model")
    for model, (_, title, unit, params) in MODELS.items():
        tool = sub.add_parser(model, help=title, formatter_class=argparse.ArgumentDefaultsHelpFormatter)
        for key, (value, label) in params.items():
            tool.add_argument("--"+key, default=value, type=float, help=label)
        tool.add_argument("--seconds", type=int, default=6, help="Whole seconds, 1–60")
        tool.add_argument("--rate", type=int, default=60, help="Samples per second, 10–500")
        tool.add_argument("--out", default=Path("out") / model, type=Path, help="New output directory")
    options = vars(parser.parse_args())
    out = options.pop("out")
    try:
        rows, info = simulate(**options)
        save(rows, info, out)
    except FileExistsError:
        parser.error("Output already exists. Use --out with a new directory.")
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(f"{len(rows)} samples | open {out / 'replay.html'}")


if __name__ == "__main__":
    main()
