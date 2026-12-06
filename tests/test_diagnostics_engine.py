"""Tests for the Diagnostics engine embedded in app.py.

Run from the repo root:  python3 -m unittest tests.test_diagnostics_engine -v
Needs numpy + scipy (scipy only to write synthetic WAVs). No gradio/tensorboard required.
"""
import json, math, os, random, re, struct, tempfile, unittest
from pathlib import Path
from typing import Any

APP = Path(__file__).resolve().parent.parent / "app.py"


def load_engine(now_dir):
    app = APP.read_text(encoding="utf-8")
    a = app.rfind("# ====", 0, app.index("# DIAGNOSTICS ENGINE"))
    b = app.index("# __NRD_ENGINE_END__")
    ns: dict[str, Any] = {"re": re, "json": json, "math": math, "os": os, "Path": Path, "Any": Any, "now_dir": str(now_dir), "html": __import__("html")}
    ns["_collapse_cr_text"] = lambda t: "\n".join(s.rsplit("\r", 1)[-1] for s in t.split("\n")) if t else ""
    ns["_safe_model_slug"] = lambda n: re.sub(r"[^A-Za-z0-9_.-]+", "_", n.strip() or "UnnamedModel")
    ns["_train_log_path"] = lambda n: Path(now_dir) / "logs" / ns["_safe_model_slug"](n) / "nr_train.log"
    ns["ACTIVE_TRAIN_META"] = Path(now_dir) / "none.json"
    ns["_inspect_generator_weights"] = lambda n: {"checked": False, "healthy": True, "summary": ""}
    ns["_dataset_slice_count"] = lambda n: 0
    exec(compile("from __future__ import annotations\n" + app[a:b], "engine", "exec"), ns)
    return ns


def _vi(n):
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


def _fb(f, b): return _vi((f << 3) | 2) + _vi(len(b)) + b
def _record(d): return struct.pack("<Q", len(d)) + b"\0\0\0\0" + d + b"\0\0\0\0"


def tb_event(wall, step, tv):
    vals = b"".join(_fb(1, _fb(1, t.encode()) + _vi((2 << 3) | 5) + struct.pack("<f", v)) for t, v in tv)
    return _record(_vi((1 << 3) | 1) + struct.pack("<d", wall) + _vi(2 << 3) + _vi(step) + _fb(5, vals))


def write_run(root, name, mel_fn, epochs, seed=1, d_fn=None, g_fn=None, noise=0.25, stdout=True, write_tb=True):
    rnd = random.Random(seed)
    mdir = Path(root) / "logs" / name
    mdir.mkdir(parents=True, exist_ok=True)
    blob = bytearray(_record(_vi((1 << 3) | 1) + struct.pack("<d", 1.0) + _fb(3, b"brain.Event:2")))
    step, lines, low = 0, [], (1e9, 0, 0)
    for e in range(1, epochs + 1):
        em = []
        for s in range(40):
            step += 1
            if step % 10 == 0:
                m = mel_fn(e) + rnd.gauss(0, noise)
                em.append(m)
                blob += tb_event(1000.0 + step, step, [
                    ("loss/g/mel", m), ("loss/g/total", (g_fn(e) if g_fn else 1.5 * mel_fn(e) + 10) + rnd.gauss(0, .3)),
                    ("loss/d/total", (d_fn(e) if d_fn else 2.6) + rnd.gauss(0, .05)), ("grad/norm_g", 30 * (1 + rnd.gauss(0, .05)))])
        mean = sum(em) / len(em)
        if mean < low[0]:
            low = (mean, e, step)
        lines.append(f"{name} | epoch={e} | step={step} | time=10:00:00 | training_speed=0:00:20" + (f" | lowest_value={low[0]:.3f} (epoch {low[1]} and step {low[2]})" if e >= 2 else ""))
        if e % 5 == 0:
            (mdir / f"{name}_{e}e_{step}s.pth").write_bytes(b"\0" * 8192)
    if write_tb:
        (mdir / "events.out.tfevents.1.host").write_bytes(bytes(blob))
    if stdout:
        (mdir / "nr_train.log").write_text("\n".join(lines) + "\n", encoding="utf-8")


decay = lambda f, A, t: (lambda e: f + A * math.exp(-e / t))


class DiagnosticsEngine(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.ns = load_engine(self.tmp)
        self.run_ = self.ns["_nrd_run"]

    def test_no_data_never_guesses(self):
        z = self.run_("Nothing", 5, 200, 32000)
        self.assertEqual(z["verdict"], "untrained")
        self.assertIsNone(z["best_epoch"])

    def test_plateau_is_sweet_spot_with_real_checkpoint(self):
        write_run(self.tmp, "H", decay(14, 12, 25), 200, seed=3)
        z = self.run_("H", 5, 200, 32000)
        self.assertEqual(z["verdict"], "sweet_spot")
        self.assertTrue(z["best_checkpoint"]["exists"])
        self.assertEqual(z["instability_failed"], 0)
        self.assertGreaterEqual(z["best_epoch"], 100)

    def test_still_improving_is_undertrained_and_latest(self):
        write_run(self.tmp, "S", decay(12, 14, 60), 60, seed=5)
        z = self.run_("S", 5, 200, 32000)
        self.assertEqual(z["verdict"], "undertrained")
        self.assertEqual(z["best_epoch"], 60)

    def test_overfit_detected_with_onset_near_truth(self):
        mel = lambda e: 14 + 12 * math.exp(-e / 25) + (0.045 * (e - 120) if e > 120 else 0)
        write_run(self.tmp, "O", mel, 200, seed=7,
                  d_fn=lambda e: 2.6 - (0.012 * (e - 120) if e > 120 else 0),
                  g_fn=lambda e: 1.5 * mel(e) + 10 + (0.03 * (e - 120) if e > 120 else 0))
        z = self.run_("O", 5, 200, 32000)
        self.assertEqual(z["verdict"], "overtrained")
        self.assertLess(z["best_epoch"], 120)
        self.assertTrue(110 <= z["onset_epoch"] <= 135)

    def test_false_alarm_rate_on_healthy_noisy_runs(self):
        bad = 0
        for sd in range(60):
            write_run(self.tmp, f"N{sd}", decay(14, 12, 25), 200, seed=900 + sd, noise=0.6, stdout=False)
            if self.run_(f"N{sd}", 5, 200, 32000)["verdict"] == "overtrained":
                bad += 1
        self.assertLessEqual(bad, 3)

    def test_listening_feedback_is_a_hard_constraint(self):
        write_run(self.tmp, "E", decay(14, 12, 25), 200, seed=3)
        z = self.run_("E", 5, 200, 32000, ratings={150: "overtrained"})
        self.assertLess(z["best_epoch"], 150)
        self.assertEqual(z["verdict"], "overtrained")

    def test_stdout_only_is_limited_and_says_it_cannot_see_overfit(self):
        write_run(self.tmp, "L", decay(14, 12, 25), 120, seed=2, write_tb=False)
        z = self.run_("L", 5, 200, 32000)
        self.assertEqual(z["mode"], "limited")
        self.assertTrue(any("CANNOT" in w for w in z["warnings"]))

    def test_truncated_event_file_tail_is_tolerated(self):
        write_run(self.tmp, "P", decay(14, 12, 25), 80, seed=2)
        f = next((Path(self.tmp) / "logs" / "P").glob("events.*"))
        f.write_bytes(f.read_bytes() + b"\x10\x00\x00\x00\x00\x00\x00\x00abc")
        self.assertEqual(self.run_("P", 5, 200, 32000)["mode"], "full")

    def test_dataset_profile_measures_real_audio(self):
        import numpy as np
        from scipy.io import wavfile
        d = Path(self.tmp) / "logs" / "D" / "sliced_audios"
        d.mkdir(parents=True)
        r = np.random.default_rng(0)
        for i in range(24):
            t = np.arange(96000) / 32000
            x = sum(np.sin(2 * np.pi * 130 * k * t) / k for k in range(1, 40)) * 0.15 * np.sin(2 * np.pi * 1.5 * t) ** 8
            X = np.fft.rfft(x + r.normal(0, 3e-4, x.size)); fr = np.fft.rfftfreq(x.size, 1 / 32000); X[fr > 4000] = 0
            wavfile.write(d / f"c{i}.wav", 32000, np.clip(np.fft.irfft(X, x.size), -1, 1).astype(np.float32))
        p = self.ns["_nrd_profile_dataset"](Path(self.tmp) / "logs" / "D", 32000)
        self.assertTrue(p["ok"])
        self.assertLess(p["bandwidth_hz"], 4600)
        st = {c["id"]: c["status"] for c in p["checks"]}
        self.assertEqual(st["bandwidth"], "bad")
        self.assertEqual(st["noise"], "ok")


if __name__ == "__main__":
    unittest.main()
