# Motion Bench

Run a spring, pendulum or slider-crank experiment in Python. Replay the result in a browser, pause at any sample, and compare displacement and velocity with the values in a spreadsheet. Works offline with Python 3.10+ and the standard library.

![Damped spring response over six seconds](examples/spring.svg)

**First experiment** · [Download the repository](https://github.com/crk20006-dotcom/python-all-in-one-mechanical-simulator/archive/refs/heads/main.zip), extract it, and open `examples/spring.html`. Press Play or drag the timeline. The example works without Python.

## Generate your own runs

From the extracted folder run any of these commands. Use `py` instead of `python` on Windows if needed.

```sh
python motion.py spring --mass 1 --stiffness 32 --damping 0.9 --start 0.08
python motion.py pendulum --length 1.2 --angle 55
python motion.py crank --radius 30 --rod 120 --rpm 45
```

Open `out/spring/replay.html`, `out/pendulum/replay.html` or `out/crank/replay.html`. Each run also creates **samples.csv** (time, position and signed velocity), **trace.svg** (position plot) and **settings.json** (input values and units). Existing folders are protected. Specify `--out out/trial2` for a second run. Try `python motion.py spring --help` for every option.

## Three experiments to try

| Model | Change one input | Compare |
|---|---|---|
| Spring | Set damping to 0, then 2, then 4 N·s/m with mass 1 kg and stiffness 1 N/m. | The undamped, critical and overdamped responses from the same starting displacement. |
| Pendulum | Compare 5° and 90° with the same length. | The first crossing of zero takes longer at the larger angle. |
| Slider-crank | Change rod length while keeping the radius fixed. | Stroke stays at twice the radius. Intermediate positions change. |

## Models and limits

- **Spring** solves `m x″ + c x′ + k x = 0` analytically from rest. Position is in metres and velocity in m/s. Displacement is measured from equilibrium.
- **Pendulum** uses fourth-order Runge–Kutta for `θ″ = −(9.81/L) sin θ`. Input and output angles are in degrees from the downward vertical. The solver uses radians internally and starts at rest. The bob is a point mass on a massless rigid rod.
- **Slider-crank** assumes a constant crank speed, rigid links and an in-line slider. Position from the crank centre is `r cos θ + √(L² − r² sin² θ)` in mm. Velocity is its time derivative in mm/s. The rod must be longer than the crank radius.

Runs default to 6 seconds at 60 samples per second including both endpoints. Set `--seconds` (1–60) and `--rate` (10–500) to adjust. A minimum sampling check catches coarse runs. Increase the rate for sharp transients. The SVG preserves local extremes on long traces. The CSV keeps every sample. The moving drawings are fitted schematics for study, with no stress or load certification.

## Verify

```sh
python -m unittest discover -s tests -v
node --test tests/replay.test.cjs
```

Only the second command needs Node.js (20+). To exercise three custom six-second replays, run `node tests/replay.test.cjs out/spring/replay.html out/pendulum/replay.html out/crank/replay.html`. The optional test executes the generated script against simulated controls. Only use trusted local output.

[MIT license](LICENSE)
