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
    ns["_collapse_cr_text"] = lambda t: "\n".join(([p for p in s.split("\r") if p.strip()] or [""])[-1] for s in t.split("\n")) if t else ""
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


def write_run_applio(root, name, mel_fn, epochs, steps_per_epoch=60, seed=1, noise=0.6, d_fn=None, gadv_fn=None):
    rnd = random.Random(seed)
    mdir = Path(root) / "logs" / name
    mdir.mkdir(parents=True, exist_ok=True)
    blob = bytearray(_record(_vi((1 << 3) | 1) + struct.pack("<d", 1.0) + _fb(3, b"brain.Event:2")))
    step, lines, buf = 0, [], []
    for e in range(1, epochs + 1):
        for s in range(steps_per_epoch):
            step += 1
            b = {"mel": mel_fn(e) + rnd.gauss(0, noise), "dadv": (d_fn(e) if d_fn else 2.6) + rnd.gauss(0, .2),
                 "gadv": (gadv_fn(e) if gadv_fn else 3.1) + rnd.gauss(0, .2), "g": 30 * (1 + rnd.gauss(0, .1))}
            buf = (buf + [b])[-50:]
            if step % 50 == 0:
                avg = lambda k: sum(x[k] for x in buf) / len(buf)
                blob += tb_event(1000.0 + step, step, [
                    ("loss_avg_50/g/mel", avg("mel")), ("loss_avg_50/g/total", avg("mel") + avg("gadv") + 8),
                    ("loss_avg_50/d/adv", avg("dadv")), ("loss_avg_50/g/adv", avg("gadv")), ("grad_avg_50/norm_g", avg("g"))])
        blob += tb_event(1000.0 + step + 0.5, step, [
            ("loss/g/mel", b["mel"]), ("loss/g/total", b["mel"] + b["gadv"] + 8), ("loss/d/adv", b["dadv"]),
            ("loss/g/adv", b["gadv"]), ("grad/norm_g", b["g"])])
        lines.append(f"{name} | epoch={e} | step={step} | time=10:00:00 | training_speed=0:00:20")
        if e % 5 == 0:
            (mdir / f"{name}_{e}e_{step}s.pth").write_bytes(b"\0" * 8192)
    (mdir / "events.out.tfevents.1.host").write_bytes(bytes(blob))
    (mdir / "nr_train.log").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_slices(root, name, clips, sr=32000, args=None):
    from scipy.io import wavfile
    d = Path(root) / "logs" / name / "sliced_audios"
    d.mkdir(parents=True, exist_ok=True)
    for fname, x in clips:
        wavfile.write(d / fname, sr, x.astype("float32"))
    if args is not None:
        (Path(root) / "logs" / name / "nr_train.args.json").write_text(json.dumps(args), encoding="utf-8")
    return Path(root) / "logs" / name


def voice_like(n, seed, sr=32000):
    import numpy as np
    r = np.random.default_rng(seed)
    t = r.uniform(0, 30) + np.arange(n) / sr
    f0 = 140 + 20 * np.sin(2 * np.pi * 0.7 * t)
    ph = 2 * np.pi * np.cumsum(f0) / sr
    x = sum(np.sin(k * ph) / k for k in range(1, 25)) * 0.12 * (0.6 + 0.4 * np.sin(2 * np.pi * 2.1 * t) ** 2)
    return x + r.normal(0, 2e-3, n)


def simple_cut(x, chunk_s=3.0, overlap_s=0.3, sr=32000, prefix="0_0"):
    L, ov = int(sr * chunk_s), int(sr * overlap_s)
    out, i = [], 0
    while i + L <= x.size:
        out.append((f"{prefix}_{i // (L - ov)}.wav", x[i:i + L]))
        i += L - ov
    return out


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

    def test_dip_bump_dip_is_sweet_spot_not_undertrained(self):
        base = decay(14, 12, 25)
        write_run(self.tmp, "B", lambda e: base(e) + 1.5 * math.exp(-((e - 176) / 8.0) ** 2), 200, seed=11)
        z = self.run_("B", 5, 200, 32000)
        self.assertEqual(z["verdict"], "sweet_spot")
        self.assertFalse(z["improving"])
        self.assertTrue(any("plateau" in r for r in z["reasons"]))

    def test_gain_wording_shows_both_tests(self):
        f = self.ns["_nrd_gain_text"]
        txt = f(25, 234, 14.1, 13.3, 0.8, 29.9, 1.018)
        self.assertIn("29.9%", txt)
        self.assertIn("passes 5%", txt)
        self.assertIn("within noise (1.018)", txt)
        self.assertTrue(txt.endswith("plateau."))
        self.assertTrue(f(25, 234, 14.1, 12.1, 2.0, 29.9, 1.018).endswith("still improving."))

    def test_averaged_tag_wins_when_both_exist(self):
        write_run_applio(self.tmp, "A", decay(14, 12, 25), 120, seed=4)
        z = self.run_("A", 5, 120, 32000)
        self.assertEqual(z["mode"], "full")
        self.assertEqual(z["tag_map"]["mel"], "loss_avg_50/g/mel")
        self.assertEqual(z["tag_map"]["grad_g"], "grad_avg_50/norm_g")
        self.assertEqual(z["verdict"], "sweet_spot")

    def test_new_applio_d_and_g_adv_tags_are_found(self):
        pick = self.ns["_nrd_pick_series"]
        few = [(i * 400, 1.0) for i in range(1, 8)]
        _s, tm = pick({"loss/g/mel": few, "loss/d/adv": few, "loss/g/adv": few, "loss/g/total": few})
        self.assertEqual(tm["d_total"], "loss/d/adv")
        self.assertEqual(tm["g_adv"], "loss/g/adv")
        write_run_applio(self.tmp, "G", decay(14, 12, 25), 120, seed=6)
        z = self.run_("G", 5, 120, 32000)
        self.assertEqual(z["tag_map"]["d_total"], "loss_avg_50/d/adv")
        self.assertEqual(z["tag_map"]["g_adv"], "loss_avg_50/g/adv")
        gan = next(c for c in z["checks"] if c["id"] == "gan")
        self.assertEqual(gan["status"], "ok")
        self.assertIn("G adv", gan["value"])

    def test_d_winning_flags_gd_balance_with_adv_tags(self):
        write_run_applio(self.tmp, "W", decay(14, 12, 25), 150, seed=8,
                         d_fn=lambda e: 2.6 - (0.012 * (e - 90) if e > 90 else 0),
                         gadv_fn=lambda e: 3.1 + (0.02 * (e - 90) if e > 90 else 0))
        gan = next(c for c in self.run_("W", 5, 150, 32000)["checks"] if c["id"] == "gan")
        self.assertEqual(gan["status"], "bad")

    def test_one_source_overlap_counted_once(self):
        import numpy as np
        n = 7
        x = voice_like(int(32000 * (3.0 + (n - 1) * 2.7)) + 10, seed=1)
        clips = simple_cut(x)
        self.assertEqual(len(clips), n)
        mdir = write_slices(self.tmp, "V", clips, args={"cut": "Simple", "overlap_len": 0.3})
        p = self.ns["_nrd_profile_dataset"](mdir, 32000)
        self.assertTrue(p["ok"])
        self.assertAlmostEqual(p["overlap_seconds"], (n - 1) * 0.3, places=2)
        self.assertAlmostEqual(p["total_minutes"] * 60.0, n * 3.0 - (n - 1) * 0.3, delta=0.6)

    def test_overlap_found_without_saved_settings_and_post_normalization(self):
        n = 6
        x = voice_like(int(32000 * (3.0 + (n - 1) * 2.7)) + 10, seed=2)
        clips = [(f, c * (0.7 / max(1e-9, abs(c).max())) + 0.25 * c) for f, c in simple_cut(x)]
        p = self.ns["_nrd_profile_dataset"](write_slices(self.tmp, "U", clips), 32000)
        self.assertEqual(p["overlap_pairs"], n - 1)

    def test_skip_mode_gets_no_subtraction(self):
        n = 6
        x = voice_like(int(32000 * (3.0 + (n - 1) * 2.7)) + 10, seed=3)
        mdir = write_slices(self.tmp, "K", simple_cut(x), args={"cut": "Skip", "overlap_len": 0.3})
        p = self.ns["_nrd_profile_dataset"](mdir, 32000)
        self.assertEqual(p["overlap_seconds"], 0.0)
        self.assertAlmostEqual(p["total_minutes"] * 60.0, n * 3.0, delta=0.6)

    def test_automatic_segment_boundaries_are_not_subtracted(self):
        clips = [(f"0_0_{k}.wav", voice_like(int(32000 * 2.4), seed=20 + k)) for k in range(5)]
        p = self.ns["_nrd_profile_dataset"](write_slices(self.tmp, "M", clips, args={"cut": "Automatic", "overlap_len": 0.3}), 32000)
        self.assertEqual(p["overlap_pairs"], 0)
        self.assertAlmostEqual(p["total_minutes"] * 60.0, 5 * 2.4, delta=0.6)

    def test_small_dataset_lean_is_gradual(self):
        lean = self.ns["_nrd_small_lean"]
        self.assertEqual(lean(5.0), 1.0)
        self.assertEqual(lean(15.0), 0.0)
        self.assertLess(abs(lean(9.9) - lean(10.1)), 0.05)
        self.assertEqual(lean(None), 0.0)

    def test_suggested_stop_moves_back_after_new_low(self):
        base = decay(14, 12, 15)
        write_run(self.tmp, "P1", base, 200, seed=21)
        write_run(self.tmp, "P2", lambda e: base(e) - 1.2 / (1 + math.exp(-(e - 150) / 3.0)), 200, seed=21)
        a = self.run_("P1", 5, 200, 32000)["stop"]
        b = self.run_("P2", 5, 200, 32000)["stop"]
        self.assertEqual(a["patience"], 25)
        self.assertLess(a["anchor"], 100)
        self.assertGreaterEqual(b["anchor"], 150)
        self.assertEqual(b["epoch"], b["anchor"] + 25)
        self.assertGreater(b["epoch"], a["epoch"])
        self.assertTrue(a["now"])

    def test_still_improving_puts_stop_ahead(self):
        write_run(self.tmp, "S2", decay(12, 14, 60), 60, seed=5)
        st = self.run_("S2", 5, 200, 32000)["stop"]
        self.assertEqual(st["anchor"], 60)
        self.assertFalse(st["now"])

    def test_verdict_and_countdown_agree(self):
        step = lambda e: decay(14, 12, 15)(e) - 1.2 / (1 + math.exp(-(e - 150) / 3.0))
        for name, fn, epochs in (("VA", decay(14, 12, 15), 200), ("VB", decay(12, 14, 60), 60), ("VC", step, 170), ("VD", step, 200)):
            write_run(self.tmp, name, fn, epochs, seed=9)
            r = self.run_(name, 5, 200, 32000)
            self.assertEqual(r["improving"], r["stop"]["anchor"] == epochs, name)
            if not r["improving"]:
                self.assertLess(r["stop"]["anchor"], epochs, name)

    def test_best_checkpoint_has_a_path(self):
        write_run(self.tmp, "Q", decay(14, 12, 25), 120, seed=2)
        bc = self.run_("Q", 5, 120, 32000)["best_checkpoint"]
        self.assertTrue(bc["path"].endswith(bc["name"]))
        write_run(self.tmp, "Q2", decay(14, 12, 25), 60, seed=2, write_tb=False)
        bc2 = self.run_("Q2", 5, 120, 32000)["best_checkpoint"]
        self.assertTrue(bc2["path"].endswith(bc2["name"]))


if __name__ == "__main__":
    unittest.main()
