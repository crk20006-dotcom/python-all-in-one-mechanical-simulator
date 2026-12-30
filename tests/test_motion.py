import csv
import json
import math
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree

import artwork
from motion import MODELS, Sample, save, simulate

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class MotionTests(unittest.TestCase):
    def test_uniform_grid(self):
        for model in MODELS:
            rows, _ = simulate(model, rate=100, seconds=3)
            self.assertEqual([row.time for row in rows], [i/100 for i in range(301)])
            self.assertTrue(all(math.isfinite(x) for row in rows for x in (row.position, row.velocity)))

    def test_undamped_exact(self):
        rows, _ = simulate("spring", mass=2, stiffness=8, damping=0, start=.2)
        for r in rows:
            self.assertAlmostEqual(r.position, .2*math.cos(2*r.time))
            self.assertAlmostEqual(r.velocity, -.4*math.sin(2*r.time))

    def test_critical(self):
        rows, _ = simulate("spring", mass=1, stiffness=4, damping=4, start=.1)
        self.assertAlmostEqual(rows[60].position, .3*math.exp(-2))
        self.assertAlmostEqual(rows[60].velocity, -.4*math.exp(-2))

    def test_overdamped_exact(self):
        rows, _ = simulate("spring", mass=1, stiffness=2, damping=3, start=1)
        for r in rows:
            self.assertAlmostEqual(r.position, 2*math.exp(-r.time)-math.exp(-2*r.time))
            self.assertAlmostEqual(r.velocity, 2*(math.exp(-2*r.time)-math.exp(-r.time)))

    def test_damping_loses_energy(self):
        rows, _ = simulate("spring")
        e = [0.5*r.velocity**2 + 16*r.position**2 for r in rows]
        self.assertTrue(all(a >= b-1e-12 for a, b in zip(e, e[1:])))

    def test_pendulum_energy(self):
        for initial in [2, 90, 165]:
            rows, _ = simulate("pendulum", angle=initial, length=1, seconds=12)
            energy = [9.81*(1-math.cos(math.radians(r.position))) +
                      .5*math.radians(r.velocity)**2 for r in rows]
            self.assertLess((max(energy)-min(energy))/energy[0], 1e-7)

    def test_small_angle_limit(self):
        rows, _ = simulate("pendulum", angle=.2, length=9.81/(math.pi**2))
        self.assertAlmostEqual(rows[60].position, -.2, places=6)

    def test_crank_dead_centres(self):
        rows, _ = simulate("crank", rpm=60, seconds=1)
        self.assertAlmostEqual(rows[0].position, 150)
        self.assertAlmostEqual(rows[30].position, 90)
        self.assertAlmostEqual(rows[-1].position, 150)
        self.assertAlmostEqual(rows[30].velocity, 0)

    def test_crank_speed(self):
        rows, _ = simulate("crank", rpm=60, rate=500, seconds=1)
        for i in range(1, 500):
            diff = (rows[i+1].position - rows[i-1].position)*250
            self.assertAlmostEqual(diff, rows[i].velocity, delta=.02)

    def test_invalid_model_parameters(self):
        for name, params in [("crank", {"radius":120}), ("crank", {"rod":math.nan}),
                             ("crank", {"rpm":8000}), ("pendulum", {"angle":180}),
                             ("pendulum", {"length":.001, "rate":10}), ("spring", {"mass":0}),
                             ("spring", {"seconds":100}), ("spring", {"rate":0}),
                             ("spring", {"damping":-1}), ("spring", {"start":math.inf}),
                             ("spring", {"unknown":5}), ("spring", {"stiffness":10000})]:
            with self.subTest(model=name, params=params), self.assertRaises(ValueError):
                simulate(name, **params)

    def test_extremes_survive_chart_thinning(self):
        rows = [Sample(i, 100 if i == 2335 else 0, 0) for i in range(3000)]
        keep = artwork.trace_indices(rows)
        self.assertEqual((keep[0], keep[-1]), (0, 2999))
        self.assertIn(2335, keep)

    def test_demo_chart(self):
        rows, info = simulate("spring")
        self.assertEqual(artwork.chart(rows, info), (EXAMPLES / "spring.svg").read_text(encoding="utf-8"))

    def test_all_exports(self):
        with tempfile.TemporaryDirectory() as folder:
            for name in MODELS:
                out = Path(folder) / name
                rows, info = simulate(name)
                save(rows, info, out)
                with (out / "samples.csv").open() as f:
                    data = list(csv.reader(f))
                self.assertEqual(len(data), len(rows)+1)
                self.assertEqual(float(data[-1][1]), rows[-1].position)
                self.assertEqual(json.loads((out/"settings.json").read_text(encoding="utf-8")), info)
                svg = ElementTree.parse(out/"trace.svg")
                self.assertIsNotNone(svg.find(".//{*}polyline"))
                page = (out/"replay.html").read_text(encoding="utf-8")
                self.assertNotIn("{{", page)
                self.assertIn('max="360"', page)
                with self.assertRaises(FileExistsError):
                    save(rows, info, out)
