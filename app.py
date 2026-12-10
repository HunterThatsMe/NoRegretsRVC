from __future__ import annotations

NR_BUILD_REV = 2026120910
APP_VERSION = "0.7.0"

import datetime
import functools
import hashlib
import html
import inspect
import json
import math
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path
from typing import Any

now_dir = os.getcwd()
if now_dir not in sys.path:
    sys.path.insert(0, now_dir)

NR_STATE_DIR = Path(now_dir) / ".nr_state"
NR_STATE_DIR.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("APPLIO_CONFIG_FILE", str(NR_STATE_DIR / "applio_config.json"))
os.environ.setdefault("TRANSFORMERS_NO_TORCHVISION", "1")
os.environ.setdefault("GRADIO_ANALYTICS_ENABLED", "False")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

IS_WIN = os.name == "nt"
PY = sys.executable
LOGS_DIR = Path(now_dir) / "logs"
ASSETS_DIR = Path(now_dir) / "assets"
AUDIO_DIR = ASSETS_DIR / "audios"
OUTPUT_DIR = AUDIO_DIR / "nr_outputs"
FREE_DIR = ASSETS_DIR / "free_samples"
DATASETS_DIR = ASSETS_DIR / "datasets"
EXPORT_DIR = ASSETS_DIR / "nr_exports"
PRETRAIN_DIR = Path(now_dir) / "rvc" / "models" / "pretraineds" / "custom"
ACTIVE_TRAIN_META = NR_STATE_DIR / "nr_active_train.json"
NR_SETTINGS_PATH = NR_STATE_DIR / "nr_settings.json"
RESTART_FLAG = NR_STATE_DIR / "nr_restart_webui"
LOGO_PATH = ASSETS_DIR / "nr_logo.png"
REPO_URL = "https://github.com/HunterThatsMe/NoRegretsRVC"
RAW_BASE = "https://raw.githubusercontent.com/HunterThatsMe/NoRegretsRVC/main"
APPLIO_PRETRAINS_URL = "https://huggingface.co/IAHispano/Applio/raw/main/pretrains.json"
LEGACY_CORE_NAME = "Legacy Core 1.5 V2"
LEGACY_CORE_G_URL = "https://huggingface.co/notiscBalbalEko/PretrainReupload/resolve/main/G_LegacyCore1.5v2.pth"
LEGACY_CORE_D_URL = "https://huggingface.co/notiscBalbalEko/PretrainReupload/resolve/main/D_LegacyCore1.5v2.pth"
SKIP_MODEL_DIRS = {"mute", "mute_spin", "mute_spin-v2", "reference", "zips", "downloads", "nr_exports"}
AUDIO_EXTS = (".wav", ".mp3", ".flac", ".ogg", ".m4a", ".aac", ".opus", ".webm", ".wma")
STUDIO_HOME = Path("/teamspace/studios/this_studio")


def _detect_platform() -> str:
    forced = os.environ.get("NR_PLATFORM", "").strip().lower()
    if forced in ("kaggle", "lightning", "local"):
        return forced
    if os.environ.get("KAGGLE_KERNEL_RUN_TYPE") or Path("/kaggle/working").is_dir():
        return "kaggle"
    if os.environ.get("LIGHTNING_CLOUD_SPACE_ID") or STUDIO_HOME.is_dir():
        return "lightning"
    return "local"


PLATFORM = _detect_platform()
PLATFORM_NAME = {"kaggle": "Kaggle", "lightning": "Lightning AI Studio", "local": "Local"}[PLATFORM]


def _ptext(kaggle: str, lightning: str, local: str) -> str:
    return {"kaggle": kaggle, "lightning": lightning}.get(PLATFORM, local)

STEP_LABELS = {
    "pretrain": "Pretrained download",
    "preprocess": "Preprocess",
    "extract": "Feature extraction",
    "train": "Training",
    "index": "Index build",
}
STEP_FAIL_TEXT = {
    "preprocess": "Preprocessing failed",
    "extract": "Feature extraction failed",
    "train": "Training failed for model",
    "index": "Index generation failed",
}

# __NR_DEFAULTS_BEGIN__
NR_DEFAULTS = {
    "sample_rate": 32000,
    "vocoder": "HiFi-GAN",
    "total_epoch": 200,
    "batch_size": 2,
    "save_every_epoch": 5,
    "pretrained": "Legacy Core 1.5 V2",
    "f0_method": "rmvpe",
    "embedder": "contentvec",
    "cut_preprocess": "Automatic",
    "chunk_len": 3.0,
    "overlap_len": 0.3,
    "normalization": "none",
    "process_effects": False,
    "include_mutes": 2,
    "index_algorithm": "Auto",
    "save_only_latest": True,
    "cache_data_in_gpu": False,
    "checkpointing": False,
    "precision": "fp16",
}
# __NR_DEFAULTS_END__


def _safe_model_slug(model_name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", model_name.strip() or "UnnamedModel")


def _train_log_path(model_name: str) -> Path:
    return LOGS_DIR / _safe_model_slug(model_name) / "nr_train.log"


def _last_cr_segment(line: str) -> str:
    parts = [p for p in line.split("\r") if p.strip()]
    return parts[-1] if parts else ""


def _collapse_cr_text(raw_text: str) -> str:
    if not raw_text:
        return ""
    return "\n".join(_last_cr_segment(seg) for seg in raw_text.split("\n"))


def _read_json(path: Path, default: Any = None) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def _read_range(path: Path, start: int = 0, cap: int = 262144) -> str:
    try:
        size = path.stat().st_size
        begin = max(start, size - cap)
        with path.open("rb") as fh:
            fh.seek(begin)
            return fh.read().decode("utf-8", errors="replace")
    except OSError:
        return ""


def _is_valid_torch_file(p: Path, min_bytes: int = 65536) -> bool:
    try:
        if not p.is_file() or p.stat().st_size < min_bytes:
            return False
        with p.open("rb") as fh:
            hdr = fh.read(8)
        if len(hdr) >= 2 and hdr[0] == 0x80 and 2 <= hdr[1] <= 5:
            return True
        return zipfile.is_zipfile(p)
    except Exception:
        return False


def _proc_start(pid: Any) -> str:
    try:
        stat = Path(f"/proc/{int(pid)}/stat").read_text()
        return stat.rsplit(")", 1)[1].split()[19]
    except Exception:
        return ""


# ==============================================================================
# BACKGROUND RUNNER (runs as its own process so training survives WebUI restarts)
# ==============================================================================
def _rn_state(meta_path: Path, **upd: Any) -> None:
    cur = _read_json(meta_path, {}) or {}
    cur.update(upd)
    _write_json(meta_path, cur)


def _rn_download(label: str, url: str, dst: Path) -> bool:
    if _is_valid_torch_file(dst, 1_000_000):
        print(f"✔ {label} already on disk ({dst.name})", flush=True)
        return True
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(dst.name + ".part")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "NoRegretsRVC"})
        with urllib.request.urlopen(req, timeout=60) as resp, tmp.open("wb") as fh:
            total = int(resp.headers.get("Content-Length") or 0)
            got, last = 0, 0.0
            while True:
                chunk = resp.read(1 << 20)
                if not chunk:
                    break
                fh.write(chunk)
                got += len(chunk)
                if time.time() - last > 3:
                    last = time.time()
                    pct = f" ({got * 100 // total}%)" if total else ""
                    print(f"  {label}: {got >> 20} MB{pct}", flush=True)
        if not _is_valid_torch_file(tmp, 1_000_000):
            raise RuntimeError("the downloaded file is not a valid PyTorch checkpoint")
        os.replace(tmp, dst)
        print(f"✔ {label} downloaded ({got >> 20} MB)", flush=True)
        return True
    except Exception as exc:
        tmp.unlink(missing_ok=True)
        print(f"✖ Could not download {label}: {exc}", flush=True)
        return False


def _rn_check(step: str, model: str) -> str:
    mdir = LOGS_DIR / model
    if step == "preprocess":
        sdir = mdir / "sliced_audios"
        if not sdir.is_dir() or not any(p.suffix.lower() == ".wav" for p in sdir.iterdir()):
            return "no audio slices were produced. Check that the dataset folder contains audio files."
    elif step == "extract":
        fl = mdir / "filelist.txt"
        if not fl.is_file() or not fl.read_text(encoding="utf-8", errors="ignore").strip():
            return "filelist.txt was not created."
    elif step == "train":
        if not any(mdir.glob(f"{model}_*e_*s.pth")) and not any(mdir.glob("G_*.pth")):
            return "no model file was saved."
    elif step == "index":
        if not (mdir / f"{model}.index").is_file():
            return "the index file was not created."
    return ""


def _runner_main(plan_file: str) -> int:
    plan = json.loads(Path(plan_file).read_text(encoding="utf-8"))
    meta = Path(plan["meta_path"])
    log_path = Path(plan["log_path"])
    model = plan["model"]
    env = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8")
    child: dict[str, Any] = {"p": None, "step": None}

    def finish(status: str, code: int, note: str = "") -> int:
        _rn_state(meta, status=status, ended=time.time(), current=None, note=note, exit_code=code, failed_step=child["step"] if code else None)
        return code

    def on_stop(signum: int, frame: Any) -> None:
        proc = child["p"]
        if proc is not None and proc.poll() is None:
            try:
                proc.terminate()
            except Exception:
                pass
        cur = _read_json(meta, {}) or {}
        if cur.get("stop_reason") == "auto":
            note = str(cur.get("stop_note") or "Stopped automatically at the suggested stop point.")
            print(f"■ {note}", flush=True)
            finish("done", 0, note)
        else:
            print("■ Training stopped by user.", flush=True)
            finish("stopped", 130, "Stopped by user.")
        os._exit(130)

    if not IS_WIN:
        signal.signal(signal.SIGTERM, on_stop)
    signal.signal(signal.SIGINT, on_stop)

    _rn_state(meta, status="running", pid=os.getpid(), pid_start=_proc_start(os.getpid()), current=None, done=[])
    print(f"==== NoRegretsRVC {APP_VERSION} | {model} | {datetime.datetime.now():%Y-%m-%d %H:%M:%S} ====", flush=True)
    for line in plan.get("notes") or []:
        print(line, flush=True)
    done: list[str] = []
    for step in plan["steps"]:
        name = step["name"]
        label = STEP_LABELS.get(name, name)
        child["step"] = name
        _rn_state(meta, current=name, step_started=time.time())
        print(f"⏳ Starting {label.lower()}", flush=True)
        if name == "pretrain":
            ok = all(_rn_download(lbl, url, Path(dst)) for lbl, url, dst in step["files"])
            err = "" if ok else "a pretrained file could not be downloaded."
        else:
            sys.stdout.flush()
            offset = log_path.stat().st_size if log_path.is_file() else 0
            proc = subprocess.Popen(step["cmd"], cwd=now_dir, env={**env, **(step.get("env") or {})})
            child["p"] = proc
            rc = proc.wait()
            child["p"] = None
            seg = _read_range(log_path, offset, 65536)
            fail_text = STEP_FAIL_TEXT.get(name, "")
            if rc != 0:
                err = f"the process exited with code {rc}."
            elif fail_text and fail_text in seg:
                err = "Applio reported a failure (see the lines above)."
            else:
                err = _rn_check(name, model)
            if name == "train" and not err and STEP_FAIL_TEXT["index"] in seg:
                print("⚠ Training finished but the index build failed. Use Build index on the Train tab to retry.", flush=True)
        if err:
            print(f"✖ {label} failed: {err}", flush=True)
            return finish("failed", 1, f"{label} failed: {err}")
        done.append(name)
        _rn_state(meta, done=list(done))
        print("✔ Training complete!" if name == "train" else f"✔ {label} complete!", flush=True)
    return finish("done", 0)


def _link_dir(src: Path, dst: Path) -> bool:
    try:
        os.symlink(str(src), str(dst), target_is_directory=True)
        return True
    except (OSError, NotImplementedError, AttributeError):
        pass
    if IS_WIN:
        try:
            import _winapi

            _winapi.CreateJunction(str(src), str(dst))
            return True
        except Exception:
            pass
    return False


def _clear_index_stage(stage_root: Path) -> None:
    if not stage_root.exists():
        return
    for link in stage_root.glob("*/extracted"):
        for rm in (os.unlink, os.rmdir):
            try:
                rm(str(link))
                break
            except OSError:
                continue
    shutil.rmtree(stage_root, ignore_errors=True)


def _index_runner_main(plan_file: str) -> int:
    plan = json.loads(Path(plan_file).read_text(encoding="utf-8"))
    meta = Path(plan["meta_path"])
    model = plan["model"]
    mdir = Path(plan["model_dir"])
    stage_root = Path(plan["stage_dir"])
    final = mdir / f"{model}.index"
    child: dict[str, Any] = {"p": None}

    def finish(status: str, code: int, note: str = "") -> int:
        _clear_index_stage(stage_root)
        _rn_state(meta, status=status, ended=time.time(), note=note, exit_code=code)
        return code

    def on_stop(signum: int, frame: Any) -> None:
        proc = child["p"]
        if proc is not None and proc.poll() is None:
            try:
                proc.terminate()
                proc.wait(timeout=5)
            except Exception:
                pass
        print("■ Index build stopped.", flush=True)
        finish("stopped", 130, "Stopped by user. The previous index (if any) was kept.")
        os._exit(130)

    if not IS_WIN:
        signal.signal(signal.SIGTERM, on_stop)
    signal.signal(signal.SIGINT, on_stop)
    _rn_state(meta, status="running", pid=os.getpid(), pid_start=_proc_start(os.getpid()))
    print(f"==== NoRegretsRVC {APP_VERSION} | index build | {model} | {datetime.datetime.now():%Y-%m-%d %H:%M:%S} ====", flush=True)
    feats = mdir / "extracted"
    if not feats.is_dir() or not any(feats.glob("*.npy")):
        print("✖ No extracted features found. Run Extract features first.", flush=True)
        return finish("failed", 1, "No extracted features found.")
    _clear_index_stage(stage_root)
    stage = stage_root / model
    stage.mkdir(parents=True, exist_ok=True)
    exp_dir = stage
    if not _link_dir(feats.resolve(), stage / "extracted"):
        print("⚠ Could not stage the build, so the old index is replaced directly.", flush=True)
        exp_dir = mdir
        try:
            final.unlink()
        except OSError:
            pass
    threads = str(max(1, min(2, (os.cpu_count() or 2) // 2)))
    env = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8", OMP_NUM_THREADS=threads, MKL_NUM_THREADS=threads,
               OPENBLAS_NUM_THREADS=threads, NUMEXPR_NUM_THREADS=threads)
    kw: dict[str, Any] = {"cwd": now_dir, "env": env}
    if not IS_WIN and hasattr(os, "nice"):
        kw["preexec_fn"] = lambda: os.nice(10)
    cmd = [PY, "-u", str(Path(now_dir) / "rvc" / "train" / "process" / "extract_index.py"), str(exp_dir), str(plan.get("algorithm") or "Auto")]
    print(f"⏳ Building the index with {threads} CPU thread(s) at low priority, so training keeps the GPU and most of the CPU.", flush=True)
    proc = subprocess.Popen(cmd, **kw)
    child["p"] = proc
    rc = proc.wait()
    child["p"] = None
    built = exp_dir / f"{model}.index"
    if rc != 0 or not built.is_file() or built.stat().st_size <= 0:
        print(f"✖ Index build failed (exit code {rc}).", flush=True)
        return finish("failed", 1, f"Index build failed (exit code {rc}). See the log above.")
    if exp_dir != mdir:
        try:
            os.replace(built, final)
        except OSError:
            tmp = mdir / f".{model}.index.tmp"
            shutil.copy2(built, tmp)
            os.replace(tmp, final)
    print(f"✔ Index ready: {final.name}", flush=True)
    return finish("done", 0)


if __name__ == "__main__" and len(sys.argv) >= 3 and sys.argv[1] == "--nr-run":
    sys.exit(_runner_main(sys.argv[2]))
if __name__ == "__main__" and len(sys.argv) >= 3 and sys.argv[1] == "--nr-index":
    sys.exit(_index_runner_main(sys.argv[2]))

import gradio as gr

try:
    from gradio_theme import CRIMSON_CSS, build_crimson_theme
except Exception:
    CRIMSON_CSS = ""

    def build_crimson_theme():
        return None

try:
    from gradio_theme import NR_HEAD
except Exception:
    NR_HEAD = ""


# ==============================================================================
# SMALL HELPERS
# ==============================================================================
_CACHE: dict[Any, tuple[float, Any]] = {}
_CACHE_LOCK = threading.Lock()


def _cached(key: Any, ttl: float, fn: Any) -> Any:
    now = time.time()
    with _CACHE_LOCK:
        hit = _CACHE.get(key)
        if hit and now - hit[0] < ttl:
            return hit[1]
    val = fn()
    with _CACHE_LOCK:
        _CACHE[key] = (now, val)
    return val


def _drop_cache(*prefixes: str) -> None:
    with _CACHE_LOCK:
        for k in list(_CACHE):
            if not prefixes or (isinstance(k, tuple) and k and k[0] in prefixes) or k in prefixes:
                _CACHE.pop(k, None)


_ACTIVITY: dict[str, Any] = {"t": time.time(), "busy": 0}
_ACTIVITY_LOCK = threading.Lock()


def _user_action(fn: Any) -> Any:
    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        with _ACTIVITY_LOCK:
            _ACTIVITY["t"] = time.time()
            _ACTIVITY["busy"] += 1
        try:
            return fn(*args, **kwargs)
        finally:
            with _ACTIVITY_LOCK:
                _ACTIVITY["t"] = time.time()
                _ACTIVITY["busy"] -= 1
    return wrapper


def _esc(v: Any) -> str:
    return html.escape(str(v), quote=True)


def _fmt_bytes(n: float) -> str:
    n = float(n or 0)
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit in ("B", "KB") else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} GB"


def _fmt_dur(sec: float | None) -> str:
    if sec is None:
        return "-"
    sec = max(0, int(round(sec)))
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    if h:
        return f"{h}h {m:02d}m"
    if m:
        return f"{m}m {s:02d}s"
    return f"{s}s"


def _file_url(path: Path | str) -> str:
    p = Path(path).resolve()
    try:
        ver = int(p.stat().st_mtime)
    except OSError:
        ver = 0
    return "gradio_api/file=" + urllib.parse.quote(p.as_posix(), safe="/:") + f"?v={ver}"


def _status(msg: str, kind: str = "") -> str:
    if not msg:
        return ""
    return f'<div class="nr-status {kind}">{msg}</div>'


def _head(num: Any, title: str, desc: str = "") -> str:
    badge = f'<div class="nr-num">{_esc(num)}</div>' if num not in (None, "") else ""
    d = f'<div class="nr-desc">{desc}</div>' if desc else ""
    return f'<div class="nr-head">{badge}<div><div class="nr-title">{_esc(title)}</div>{d}</div></div>'


def _rel(p: Path) -> str:
    try:
        return p.resolve().relative_to(Path(now_dir).resolve()).as_posix()
    except ValueError:
        return p.as_posix()


def _abs(rel: str) -> Path:
    p = Path(rel)
    return p if p.is_absolute() else Path(now_dir) / p


# ==============================================================================
# SETTINGS (Applio reads APPLIO_CONFIG_FILE, so training and inference see these)
# ==============================================================================
_SETTINGS_LOCK = threading.Lock()


def _applio_cfg() -> dict[str, Any]:
    base = _read_json(ASSETS_DIR / "config_template.json", {}) or {}
    user = _read_json(Path(os.environ["APPLIO_CONFIG_FILE"]), {}) or {}
    merged = dict(base)
    for k, v in user.items():
        if isinstance(v, dict) and isinstance(merged.get(k), dict):
            merged[k] = {**merged[k], **v}
        else:
            merged[k] = v
    merged.setdefault("precision", NR_DEFAULTS["precision"])
    merged.setdefault("model_author", "None")
    hr = merged.get("rmvpe_high_register") if isinstance(merged.get("rmvpe_high_register"), dict) else {}
    merged["rmvpe_high_register"] = {"enabled": bool(hr.get("enabled", False)), "mode": str(hr.get("mode", "true_pitch")), "f0_ceil": float(hr.get("f0_ceil", 1250))}
    return merged


def _save_applio_cfg(upd: dict[str, Any]) -> None:
    with _SETTINGS_LOCK:
        path = Path(os.environ["APPLIO_CONFIG_FILE"])
        cur = _read_json(path, {}) or {}
        cur.update(upd)
        cur["discord_presence"] = False
        _write_json(path, cur)


def _nr_settings() -> dict[str, Any]:
    data = _read_json(NR_SETTINGS_PATH, {}) or {}
    try:
        patience = max(0, min(200, int(data.get("stop_patience") or 0)))
    except (TypeError, ValueError):
        patience = 0
    try:
        off_min = max(5, min(120, int(data.get("studio_off_min") or 15)))
    except (TypeError, ValueError):
        off_min = 15
    return {"auto_index": bool(data.get("auto_index", False)), "auto_stop": bool(data.get("auto_stop", False)), "stop_patience": patience,
            "studio_off": bool(data.get("studio_off", True)), "studio_off_min": off_min}


def _save_nr_settings(upd: dict[str, Any]) -> None:
    with _SETTINGS_LOCK:
        cur = _read_json(NR_SETTINGS_PATH, {}) or {}
        cur.update(upd)
        _write_json(NR_SETTINGS_PATH, cur)


def _ensure_applio_cfg() -> None:
    path = Path(os.environ["APPLIO_CONFIG_FILE"])
    if path.is_file():
        return
    legacy = _read_json(ASSETS_DIR / "config.json", {}) or {}
    legacy.pop("version", None)
    legacy["precision"] = legacy.get("precision") or NR_DEFAULTS["precision"]
    legacy["discord_presence"] = False
    _write_json(path, legacy)


_ensure_applio_cfg()


# ==============================================================================
# GPU + SYSTEM INFO (nvidia-smi only, no torch import at startup)
# ==============================================================================
def _gpu_list() -> list[dict[str, Any]]:
    def probe() -> list[dict[str, Any]]:
        smi = shutil.which("nvidia-smi")
        if not smi:
            return []
        try:
            out = subprocess.run([smi, "--query-gpu=index,name,memory.total,memory.used,utilization.gpu", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=8).stdout
        except Exception:
            return []
        gpus = []
        for line in out.strip().splitlines():
            parts = [x.strip() for x in line.split(",")]
            if len(parts) >= 5:
                try:
                    gpus.append({"index": int(parts[0]), "name": parts[1].replace("NVIDIA ", ""), "total_mb": float(parts[2]), "used_mb": float(parts[3]), "util": float(parts[4])})
                except ValueError:
                    continue
        return gpus
    return _cached("gpus", 10, probe)


def _default_gpu_arg() -> str:
    gpus = _gpu_list()
    if not gpus:
        return "0"
    return "-".join(str(g["index"]) for g in gpus)


def _gpu_summary() -> str:
    gpus = _gpu_list()
    if not gpus:
        return "No GPU detected"
    names = {g["name"] for g in gpus}
    vram = max(g["total_mb"] for g in gpus) / 1024
    prefix = f"{len(gpus)}x " if len(gpus) > 1 else ""
    return f"{prefix}{' / '.join(sorted(names))} · {vram:.0f} GB"


def _gpu_caps() -> dict[int, float]:
    def probe() -> dict[int, float]:
        smi = shutil.which("nvidia-smi")
        if not smi:
            return {}
        try:
            out = subprocess.run([smi, "--query-gpu=index,compute_cap", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=8).stdout
        except Exception:
            return {}
        caps: dict[int, float] = {}
        for line in out.strip().splitlines():
            parts = [x.strip() for x in line.split(",")]
            try:
                caps[int(parts[0])] = float(parts[1])
            except (IndexError, ValueError):
                continue
        return caps
    return _cached("gpucaps", 600, probe)


def _train_precision(gpu_arg: str) -> tuple[str, str]:
    want = str(_applio_cfg().get("precision") or NR_DEFAULTS["precision"])
    caps = _gpu_caps()
    if want != "bf16" or not caps:
        return want, ""
    ids = [int(x) for x in re.findall(r"\d+", str(gpu_arg or "")) if int(x) in caps] or sorted(caps)
    slow = [i for i in ids if caps[i] < 8.0]
    if not slow:
        return want, ""
    name = next((g["name"] for g in _gpu_list() if g["index"] == slow[0]), "This GPU")
    return "fp16", f"⚠ {name} has no native BF16, so this run trains in FP16 instead (BF16 would be emulated and several times slower)."


def _ui_defaults() -> dict[str, Any]:
    d = dict(NR_DEFAULTS)
    if PLATFORM == "lightning" and len(_gpu_list()) <= 1:
        d["batch_size"] = 4
    return d


def _disk_line() -> str:
    try:
        du = shutil.disk_usage(now_dir)
        return f"{_fmt_bytes(du.used)} used of {_fmt_bytes(du.total)} ({_fmt_bytes(du.free)} free)"
    except OSError:
        return "unknown"


# ==============================================================================
# FILES: models, weights, indexes, datasets, pretrains
# ==============================================================================
_PTH_EPOCH_RE = re.compile(r"_(\d+)e(?:_(\d+)s)?(?:_best)?\.pth$", re.IGNORECASE)


def _list_models() -> list[str]:
    if not LOGS_DIR.is_dir():
        return []
    out = []
    for p in LOGS_DIR.iterdir():
        if p.is_dir() and p.name not in SKIP_MODEL_DIRS and not p.name.startswith((".", "mute")):
            out.append(p.name)
    return sorted(out, key=str.lower)


def _dataset_slice_count(model_name: str) -> int:
    raw = (model_name or "").strip()
    if not raw:
        return 0

    def count() -> int:
        for cand in (raw, _safe_model_slug(raw)):
            mdir = LOGS_DIR / cand
            sdir = mdir / "sliced_audios"
            if sdir.is_dir():
                n = sum(1 for p in sdir.iterdir() if p.suffix.lower() == ".wav")
                if n:
                    return n
            fl = mdir / "filelist.txt"
            if fl.is_file():
                n = sum(1 for ln in fl.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip())
                if n:
                    return n
        return 0
    return _cached(("slices", raw), 6, count)


def _weight_sort_key(p: Path) -> tuple[Any, ...]:
    m = _PTH_EPOCH_RE.search(p.name)
    ep = int(m.group(1)) if m else -1
    st = int(m.group(2)) if m and m.group(2) else -1
    return (p.parent.name.lower(), ep if ep >= 0 else 10 ** 9, st, p.name.lower())


_RESUME_PTH_RE = re.compile(r"^(?:[GD]_\d+|f0[GD]\d+k?)\.pth$", re.IGNORECASE)


def _is_inference_pth(p: Path) -> bool:
    return p.suffix.lower() == ".pth" and not _RESUME_PTH_RE.match(p.name) and p.stat().st_size > 4096


def _list_weights() -> list[Path]:
    def scan() -> list[Path]:
        if not LOGS_DIR.is_dir():
            return []
        found = []
        for p in LOGS_DIR.rglob("*.pth"):
            try:
                rel_parts = p.relative_to(LOGS_DIR).parts
                if rel_parts and rel_parts[0] in SKIP_MODEL_DIRS:
                    continue
                if _is_inference_pth(p):
                    found.append(p)
            except OSError:
                continue
        return sorted(found, key=_weight_sort_key)
    return _cached("weights", 4, scan)


def _list_indexes() -> list[Path]:
    def scan() -> list[Path]:
        if not LOGS_DIR.is_dir():
            return []
        found = []
        for p in LOGS_DIR.rglob("*.index"):
            rel_parts = p.relative_to(LOGS_DIR).parts
            if rel_parts and rel_parts[0] in SKIP_MODEL_DIRS:
                continue
            if p.name.lower().startswith("trained"):
                continue
            found.append(p)
        return sorted(found, key=lambda x: (x.parent.name.lower(), x.name.lower()))
    return _cached("indexes", 4, scan)


def _weight_label(p: Path) -> str:
    m = _PTH_EPOCH_RE.search(p.name)
    folder = p.parent.name if p.parent != LOGS_DIR else ""
    if m:
        ep = int(m.group(1))
        steps = f" · {int(m.group(2)):,} steps" if m.group(2) else ""
        base = folder or p.name[: m.start()]
        return f"{base} · epoch {ep}{steps}"
    return f"{folder} · {p.name}" if folder else p.name


def _weight_choices() -> list[tuple[str, str]]:
    return [(_weight_label(p), _rel(p)) for p in _list_weights()]


def _index_choices() -> list[tuple[str, str]]:
    out = []
    for p in _list_indexes():
        folder = p.parent.name if p.parent != LOGS_DIR else ""
        out.append((f"{folder} · {p.name}" if folder else p.name, _rel(p)))
    return out


def _match_index(pth_rel: str) -> str | None:
    if not pth_rel:
        return None
    pth = _abs(pth_rel)
    stem_model = _PTH_EPOCH_RE.sub("", pth.name).replace(".pth", "")
    idx = _list_indexes()
    for p in idx:
        if p.parent == pth.parent and pth.parent != LOGS_DIR:
            return _rel(p)
    for p in idx:
        if stem_model and p.stem.lower() == stem_model.lower():
            return _rel(p)
    return None


def _dataset_roots() -> list[tuple[Path, int, int]]:
    roots = [(DATASETS_DIR, 0, 5)]
    if PLATFORM == "kaggle" or Path("/kaggle/input").is_dir():
        roots.append((Path("/kaggle/input"), 0, 5))
    if PLATFORM == "lightning" and STUDIO_HOME.is_dir():
        roots.append((STUDIO_HOME, 1, 3))
    for raw in os.environ.get("NR_DATASET_ROOTS", "").split(os.pathsep):
        if raw.strip():
            roots.append((Path(raw.strip()), 0, 5))
    return roots


def _list_datasets() -> list[str]:
    def scan() -> list[str]:
        found: list[str] = []
        app_root = os.path.realpath(now_dir)
        for base, min_depth, max_depth in _dataset_roots():
            if not base.is_dir():
                continue
            base = Path(os.path.realpath(base))
            base_depth = len(base.parts)
            for root, dirs, files in os.walk(base, followlinks=True):
                depth = len(Path(root).parts) - base_depth
                dirs[:] = sorted(d for d in dirs if not d.startswith((".", "__")) and os.path.join(root, d) != app_root)
                if depth >= max_depth:
                    dirs[:] = []
                if depth >= min_depth and any(f.lower().endswith(AUDIO_EXTS) for f in files):
                    found.append(str(Path(root)))
                    dirs[:] = []
        return sorted(set(found), key=str.lower)
    return _cached("datasets", 8, scan)


def _dataset_summary(folder: str) -> str:
    path = Path(folder or "")
    if not folder or not path.is_dir():
        return ""
    files = [p for p in path.rglob("*") if p.is_file() and p.suffix.lower() in AUDIO_EXTS]
    if not files:
        return _status("No audio files found in this folder.", "warn")
    total = 0.0
    measured = 0
    try:
        import soundfile as sf
        for p in files[:400]:
            try:
                total += float(sf.info(str(p)).duration)
                measured += 1
            except Exception:
                continue
    except Exception:
        pass
    size = sum(p.stat().st_size for p in files)
    dur_txt = ""
    if measured:
        est = total * (len(files) / measured)
        dur_txt = f" · about {_fmt_dur(est)} of audio"
        if est < 120:
            dur_txt += " (very short: aim for 10+ minutes of clean speech)"
    return _status(f"<b>{len(files)}</b> audio files · {_fmt_bytes(size)}{dur_txt}", "ok" if measured else "")


def _custom_pretrain_files() -> list[str]:
    if not PRETRAIN_DIR.is_dir():
        return []
    return sorted((_rel(p) for p in PRETRAIN_DIR.rglob("*.pth") if p.stat().st_size > 1_000_000), key=str.lower)


def _load_pretrain_catalog() -> dict[str, Any]:
    def fetch() -> dict[str, Any]:
        cache = NR_STATE_DIR / "pretrains.json"
        data = _read_json(cache, None)
        fresh = cache.is_file() and time.time() - cache.stat().st_mtime < 86400
        if not fresh:
            try:
                req = urllib.request.Request(APPLIO_PRETRAINS_URL, headers={"User-Agent": "NoRegretsRVC"})
                with urllib.request.urlopen(req, timeout=10) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                _write_json(cache, data)
            except Exception:
                pass
        clean: dict[str, Any] = {}
        if isinstance(data, dict):
            for name, by_sr in data.items():
                if not isinstance(by_sr, dict):
                    continue
                ok = {}
                for sr_key, pair in by_sr.items():
                    if isinstance(pair, dict) and str(pair.get("G", "")).endswith(".pth") and str(pair.get("D", "")).endswith(".pth"):
                        ok[str(sr_key)] = {"G": "https://huggingface.co/" + pair["G"], "D": "https://huggingface.co/" + pair["D"]}
                if ok:
                    clean[str(name)] = ok
        return clean
    return _cached("catalog", 3600, fetch)


def _pretrain_sources(sample_rate: int, vocoder: str) -> dict[str, dict[str, str]]:
    sr_key = f"{int(sample_rate) // 1000}k"
    out: dict[str, dict[str, str]] = {}
    if vocoder != "HiFi-GAN":
        return out
    if int(sample_rate) == 32000:
        out[LEGACY_CORE_NAME] = {"G": LEGACY_CORE_G_URL, "D": LEGACY_CORE_D_URL}
    for name, by_sr in _load_pretrain_catalog().items():
        if sr_key in by_sr:
            out[name] = by_sr[sr_key]
    return out


def _pretrain_dest(name: str, sample_rate: int, url: str) -> Path:
    fname = urllib.parse.unquote(Path(urllib.parse.urlsplit(url).path).name) or "pretrained.pth"
    return PRETRAIN_DIR / _safe_model_slug(name) / f"{int(sample_rate) // 1000}k" / fname


def _pretrain_choices(sample_rate: int, vocoder: str) -> list[str]:
    return ["Applio default"] + list(_pretrain_sources(sample_rate, vocoder)) + ["Custom files", "None (from scratch)"]


# ==============================================================================
# JOBS: start, stop, status (zombie-safe liveness checks)
# ==============================================================================
_PROCS: dict[int, subprocess.Popen] = {}
_RUN_LOCK = threading.RLock()


def _pid_alive(pid: Any) -> bool:
    try:
        pid = int(pid or 0)
    except (TypeError, ValueError):
        return False
    if pid <= 0:
        return False
    proc = _PROCS.get(pid)
    if proc is not None:
        return proc.poll() is None
    if IS_WIN:
        try:
            out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True, timeout=5).stdout
            return re.search(rf"\b{pid}\b", out) is not None
        except Exception:
            return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    try:
        state = re.search(r"^State:\s+(\w)", Path(f"/proc/{pid}/status").read_text(), re.M)
        if state and state.group(1) in ("Z", "X"):
            return False
    except OSError:
        pass
    return True


def _same_proc(meta: dict[str, Any]) -> bool:
    want = str(meta.get("pid_start") or "")
    return IS_WIN or not want or _proc_start(meta.get("pid")) == want


def _interrupted_note(step: Any = None) -> str:
    note = "The background process ended unexpectedly (out of memory, session restart, or a crash). Check the log below."
    if PLATFORM == "lightning":
        again = {"train": "press 3 · Train only to carry on from the last saved checkpoint",
                 "index": "press 4 · Build index to run it again"}.get(str(step), "press Start training to run it again")
        note += f" If the Studio went to sleep or restarted, switch it back to a GPU, run the launch cell and {again}."
    return note


def _job_at(path: Path) -> dict[str, Any]:
    meta = _read_json(path, {}) or {}
    if not meta:
        return {}
    meta["alive"] = False
    if meta.get("status") in ("running", "starting"):
        if _pid_alive(meta.get("pid")) and _same_proc(meta):
            meta["alive"] = True
        elif meta.get("status") == "starting" and time.time() - float(meta.get("started") or 0) < 20:
            meta["alive"] = True
        else:
            again = _read_json(path, {}) or {}
            if again.get("status") in ("running", "starting"):
                step = again.get("current") if path == ACTIVE_TRAIN_META else "index"
                _rn_state(path, status="interrupted", ended=time.time(), current=None, failed_step=again.get("current"), note=_interrupted_note(step))
                again = _read_json(path, {}) or {}
            meta = {**again, "alive": False}
    return meta


def _job() -> dict[str, Any]:
    return _job_at(ACTIVE_TRAIN_META)


def _spawn_runner(flag: str, plan_p: Path, log_p: Path) -> subprocess.Popen:
    env = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8")
    kw: dict[str, Any] = {"cwd": now_dir, "stdin": subprocess.DEVNULL, "stderr": subprocess.STDOUT, "env": env}
    if IS_WIN:
        kw["creationflags"] = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0) | getattr(subprocess, "CREATE_NO_WINDOW", 0)
    else:
        kw["start_new_session"] = True
    with log_p.open("ab") as logf:
        proc = subprocess.Popen([PY, "-u", str(Path(__file__).resolve()), flag, str(plan_p)], stdout=logf, **kw)
    _PROCS[proc.pid] = proc
    return proc


def _start_job(model: str, steps: list[dict[str, Any]], info: dict[str, Any], notes: list[str] | None = None) -> tuple[bool, str]:
    with _RUN_LOCK:
        cur = _job()
        if cur.get("alive"):
            return False, f"<b>{_esc(cur.get('model_name', 'A job'))}</b> is still running. Stop it first or wait for it to finish."
        log_p = _train_log_path(model)
        log_p.parent.mkdir(parents=True, exist_ok=True)
        offset = log_p.stat().st_size if log_p.is_file() else 0
        meta = {
            "model_name": model, "log_path": str(log_p), "log_offset": offset, "started": time.time(),
            "status": "starting", "steps": [s["name"] for s in steps], "done": [], "current": None, "pid": 0, **info,
        }
        _write_json(ACTIVE_TRAIN_META, meta)
        args_p = log_p.parent / "nr_train.args.json"
        args = _read_json(args_p, {}) or {}
        args.update({"model_name": model, "total_epoch": info.get("total_epoch"), "save_every_epoch": info.get("save_every_epoch")})
        if "preprocess" in meta["steps"]:
            args.update({k: info.get(k) for k in ("cut", "chunk_len", "overlap_len", "normalization")})
        _write_json(args_p, args)
        plan_p = NR_STATE_DIR / "nr_plan.json"
        _write_json(plan_p, {"meta_path": str(ACTIVE_TRAIN_META), "log_path": str(log_p), "model": model, "steps": steps, "notes": list(notes or [])})
        try:
            proc = _spawn_runner("--nr-run", plan_p, log_p)
        except Exception as exc:
            _rn_state(ACTIVE_TRAIN_META, status="failed", ended=time.time(), note=f"Could not start: {exc}")
            return False, f"Could not start the background job: {_esc(exc)}"
        cur = _read_json(ACTIVE_TRAIN_META, {}) or {}
        if not cur.get("pid"):
            _rn_state(ACTIVE_TRAIN_META, pid=proc.pid, pid_start=_proc_start(proc.pid))
        return True, ""


def _kill_tree(pid: int, grace: float = 8.0) -> None:
    if IS_WIN:
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)], capture_output=True)
    else:
        try:
            pgid = os.getpgid(pid)
        except Exception:
            pgid = 0
        own = os.getpgid(0)

        def send(sig: int) -> None:
            try:
                if pgid and pgid != own:
                    os.killpg(pgid, sig)
                else:
                    os.kill(pid, sig)
            except Exception:
                pass

        send(signal.SIGTERM)
        end = time.time() + grace
        while time.time() < end and _pid_alive(pid):
            time.sleep(0.2)
        send(signal.SIGKILL)
    proc = _PROCS.pop(pid, None)
    if proc is not None:
        try:
            proc.wait(timeout=3)
        except Exception:
            pass


def _stop_job(auto_note: str = "") -> tuple[bool, str]:
    meta = _job()
    if not meta.get("alive"):
        return False, "Nothing is running right now."
    if auto_note:
        _rn_state(ACTIVE_TRAIN_META, stop_reason="auto", stop_note=auto_note, auto_stopped=True)
    pid = int(meta.get("pid") or 0)
    if pid:
        _kill_tree(pid)
    after = _read_json(ACTIVE_TRAIN_META, {}) or {}
    if after.get("status") in ("running", "starting"):
        if auto_note:
            _rn_state(ACTIVE_TRAIN_META, status="done", ended=time.time(), current=None, note=auto_note)
        else:
            _rn_state(ACTIVE_TRAIN_META, status="stopped", ended=time.time(), current=None, failed_step=after.get("current"), note="Stopped by user.")
        try:
            with Path(after.get("log_path") or _train_log_path(meta.get("model_name", ""))).open("a", encoding="utf-8") as fh:
                fh.write(f"■ {auto_note}\n" if auto_note else "■ Training stopped by user.\n")
        except OSError:
            pass
    return True, f"Stopped <b>{_esc(meta.get('model_name', 'the job'))}</b>. Checkpoints already saved are kept."


# ==============================================================================
# INDEX SLOT: builds an index next to a running job, without touching its state
# ==============================================================================
INDEX_JOB_META = NR_STATE_DIR / "nr_index_job.json"
INDEX_STAGE_DIR = NR_STATE_DIR / "index_build"


def _index_job() -> dict[str, Any]:
    return _job_at(INDEX_JOB_META)


def _features_ready(model: str) -> str:
    feats = LOGS_DIR / model / "extracted"
    if not feats.is_dir() or not any(feats.glob("*.npy")):
        return f"<b>{_esc(model)}</b> has no extracted features yet, so there is nothing to build an index from. Run Extract features first."
    job = _job()
    if job.get("alive") and job.get("model_name") == model:
        pending = [s for s in (job.get("steps") or []) if s not in (job.get("done") or [])]
        if job.get("current") in ("preprocess", "extract") or any(s in ("preprocess", "extract") for s in pending):
            return f"Feature extraction for <b>{_esc(model)}</b> has not finished yet. The index can be built once it has."
    return ""


def _start_index_job(model: str, algorithm: str) -> tuple[bool, str]:
    with _RUN_LOCK:
        cur = _index_job()
        if cur.get("alive"):
            return False, f"An index build for <b>{_esc(cur.get('model_name', ''))}</b> is already running."
        err = _features_ready(model)
        if err:
            return False, err
        log_p = LOGS_DIR / model / "nr_index.log"
        try:
            log_p.write_text("", encoding="utf-8")
        except OSError:
            pass
        _write_json(INDEX_JOB_META, {"model_name": model, "status": "starting", "started": time.time(), "pid": 0, "log_path": str(log_p),
                                     "algorithm": algorithm})
        plan_p = NR_STATE_DIR / "nr_index_plan.json"
        _write_json(plan_p, {"meta_path": str(INDEX_JOB_META), "model": model, "model_dir": str(LOGS_DIR / model),
                             "stage_dir": str(INDEX_STAGE_DIR), "algorithm": algorithm})
        try:
            proc = _spawn_runner("--nr-index", plan_p, log_p)
        except Exception as exc:
            _rn_state(INDEX_JOB_META, status="failed", ended=time.time(), note=f"Could not start: {exc}")
            return False, f"Could not start the index build: {_esc(exc)}"
        if not (_read_json(INDEX_JOB_META, {}) or {}).get("pid"):
            _rn_state(INDEX_JOB_META, pid=proc.pid, pid_start=_proc_start(proc.pid))
        return True, ""


def _stop_index_job() -> tuple[bool, str]:
    meta = _index_job()
    if not meta.get("alive"):
        return False, "No index build is running."
    pid = int(meta.get("pid") or 0)
    if pid:
        _kill_tree(pid)
    after = _read_json(INDEX_JOB_META, {}) or {}
    if after.get("status") in ("running", "starting"):
        _rn_state(INDEX_JOB_META, status="stopped", ended=time.time(), note="Stopped by user. The previous index (if any) was kept.")
    _clear_index_stage(INDEX_STAGE_DIR)
    return True, f"Stopped the index build for <b>{_esc(meta.get('model_name', ''))}</b>. The previous index (if any) was kept."


# ==============================================================================
# LOG PARSING + ETA
# ==============================================================================
_EPOCH_LINE_RE = re.compile(
    r"\|\s*epoch=(\d+)\s*\|\s*step=(\d+)\s*\|\s*time=(\d{1,2}):(\d{2}):(\d{2})\s*\|\s*training_speed=(\d+):(\d{2}):(\d{2})"
    r"(?:\s*\|\s*lowest_value=([0-9.]+)\s*\(epoch (\d+) and step (\d+)\))?"
)
_TQDM_RE = re.compile(r"epoch=(\d+)\s*\|\s*step=(\d+)\s*\|\s*(\d+)%\|[^|\r\n]*\|\s*batch=(\d+)/(\d+)\s*\[([0-9:]+)<([0-9:?]+),\s*([0-9.?]+)\s*(s/it|it/s)\]")
_NOISE_RE = re.compile(
    r"(FutureWarning|UserWarning|DeprecationWarning|RuntimeWarning|warnings\.warn|pkg_resources|oneDNN|TF_ENABLE_ONEDNN|"
    r"computation_placer|numa_node|weight_norm|torch\.nn\.utils|_find_and_load|_gcd_import|Examining the path of|potential_paths|"
    r"extract_paths|image_processing_|torchvision|HTTP Request:|libpng warning|ALSA lib|jack server)",
    re.IGNORECASE,
)


def _hms(txt: str) -> float:
    try:
        parts = [int(x) for x in txt.split(":")]
    except ValueError:
        return 0.0
    sec = 0
    for p in parts:
        sec = sec * 60 + p
    return float(sec)


def _parse_epochs(text: str) -> list[dict[str, Any]]:
    by_epoch: dict[int, dict[str, Any]] = {}
    order: list[int] = []
    for m in _EPOCH_LINE_RE.finditer(text):
        ep = int(m.group(1))
        row = {
            "epoch": ep, "step": int(m.group(2)), "clock": (int(m.group(3)), int(m.group(4)), int(m.group(5))),
            "speed": int(m.group(6)) * 3600 + int(m.group(7)) * 60 + int(m.group(8)),
            "lowest": float(m.group(9)) if m.group(9) else None, "lowest_epoch": int(m.group(10)) if m.group(10) else None,
        }
        if ep in by_epoch:
            order.remove(ep)
        by_epoch[ep] = row
        order.append(ep)
    rows = [by_epoch[e] for e in order]
    limit = datetime.datetime.now() + datetime.timedelta(minutes=5)
    for row in reversed(rows):
        h, mi, s = row["clock"]
        try:
            dt = limit.replace(hour=h, minute=mi, second=s, microsecond=0)
        except ValueError:
            dt = limit
        while dt > limit:
            dt -= datetime.timedelta(days=1)
        row["ts"] = dt.timestamp()
        limit = dt
    return rows


def _parse_tqdm(text: str) -> dict[str, Any] | None:
    last = None
    for m in _TQDM_RE.finditer(text[-8192:]):
        last = m
    if not last:
        return None
    n, total = int(last.group(4)), max(1, int(last.group(5)))
    return {"epoch": int(last.group(1)), "frac": min(1.0, n / total), "n": n, "total": total, "elapsed": _hms(last.group(6))}


def _estimate_eta(rows: list[dict[str, Any]], tq: dict[str, Any] | None, total: int, save_every: int, now: float) -> dict[str, Any]:
    est: dict[str, Any] = {"per_epoch": None, "deadline": None, "rough": True, "samples": 0}
    if total <= 0:
        return est
    ivals = []
    for a, b in zip(rows, rows[1:]):
        if b["epoch"] == a["epoch"] + 1:
            gap = b["ts"] - a["ts"]
            if gap > 0:
                ivals.append(gap)
    per_epoch = None
    if ivals:
        window = ivals[-min(len(ivals), max(6, min(30, 2 * max(1, save_every)))):]
        med = sorted(window)[len(window) // 2]
        clean = [x for x in window if x <= med * 3] or window
        per_epoch = sum(clean) / len(clean)
        est["samples"] = len(clean)
    elif rows and rows[-1]["speed"] > 0:
        per_epoch = float(rows[-1]["speed"])
    elif tq and tq["frac"] >= 0.15 and tq["elapsed"] > 0:
        per_epoch = tq["elapsed"] / tq["frac"]
    if not per_epoch:
        return est
    est["per_epoch"] = per_epoch
    est["rough"] = len(ivals) < 3
    tail = 30.0
    if rows:
        last = rows[-1]
        left = max(0, total - last["epoch"])
        if left == 0:
            est["deadline"] = now + tail
            return est
        deadline = last["ts"] + left * per_epoch + tail
        if now > last["ts"] + per_epoch * 1.15:
            frac = tq["frac"] if tq and tq["epoch"] == last["epoch"] + 1 else 0.5
            deadline = now + (1.0 - frac) * per_epoch + (left - 1) * per_epoch + tail
        est["deadline"] = deadline
    elif tq:
        left_after = max(0, total - tq["epoch"])
        est["deadline"] = now + (1.0 - tq["frac"]) * per_epoch + left_after * per_epoch + tail
    return est


def _clean_log_lines(text: str, limit: int = 70) -> list[str]:
    out: list[str] = []
    for raw in text.split("\n"):
        seg = _last_cr_segment(raw).rstrip()
        if not seg.strip():
            continue
        if ("%|" in seg and ("it/s" in seg or "s/it" in seg or "batch=" in seg)) or _NOISE_RE.search(seg):
            continue
        m = _EPOCH_LINE_RE.search(seg)
        if m:
            took = int(m.group(6)) * 3600 + int(m.group(7)) * 60 + int(m.group(8))
            seg = f"Epoch {int(m.group(1))} · step {int(m.group(2)):,} · {_fmt_dur(took)}"
            if m.group(9):
                seg += f" · best G {float(m.group(9)):.3f} (e{m.group(10)})"
        if out and out[-1] == seg:
            continue
        out.append(seg)
    return out[-limit:]


def _log_html(lines: list[str], key: str) -> str:
    if not lines:
        body = '<span class="nr-log-empty">Output from preprocessing, extraction and training appears here.</span>'
    else:
        parts = []
        for ln in lines:
            cls = ""
            if ln.startswith("✖") or "Traceback" in ln or re.search(r"\b(Error|Exception|CUDA out of memory)\b", ln):
                cls = "e"
            elif ln.startswith(("✔", "Epoch ")):
                cls = "s" if ln.startswith("✔") else ""
            elif ln.startswith(("⏳", "■", "====", "⚠")):
                cls = "m"
            parts.append(f'<span class="{cls}">{_esc(ln)}</span>' if cls else _esc(ln))
        body = "\n".join(parts)
    return (
        '<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:-4px">'
        '<span class="nr-stat-k">Log</span>'
        f'<button type="button" class="nr-mini-btn" data-nr-copy="nr-log-{key}">Copy log</button></div>'
        f'<div class="nr-log" id="nr-log-{key}" data-nr-key="{key}">{body}</div>'
    )


def _weights_on_disk(model: str) -> list[Path]:
    mdir = LOGS_DIR / model
    if not mdir.is_dir():
        return []
    return sorted((p for p in mdir.glob("*.pth") if _PTH_EPOCH_RE.search(p.name) and not _RESUME_PTH_RE.match(p.name)), key=_weight_sort_key)


def _job_snapshot() -> dict[str, Any]:
    meta = _job()
    snap: dict[str, Any] = {"meta": meta, "index_job": _index_job()}
    if not meta:
        return snap
    log_p = Path(meta.get("log_path") or _train_log_path(meta.get("model_name", "")))
    text = _read_range(log_p, int(meta.get("log_offset") or 0), 393216)
    rows = _parse_epochs(text)
    tq = _parse_tqdm(text) if meta.get("current") == "train" else None
    if tq and rows and tq["epoch"] <= rows[-1]["epoch"]:
        tq = None
    total = int(meta.get("total_epoch") or 0)
    snap.update({
        "rows": rows, "tqdm": tq, "lines": _clean_log_lines(text),
        "eta": _estimate_eta(rows, tq, total, int(meta.get("save_every_epoch") or 1), time.time()) if meta.get("alive") and meta.get("current") == "train" else {},
        "weights": _weights_on_disk(meta.get("model_name", "")),
        "diag": dict(_TRAIN_DIAG) if _TRAIN_DIAG.get("model") == meta.get("model_name") else {},
    })
    return snap


# ==============================================================================
# TRAINING WATCHER: live mel diagnostics for the monitor, plus the optional auto-stop
# ==============================================================================
_TRAIN_DIAG: dict[str, Any] = {}
_TRAIN_DIAG_LOCK = threading.Lock()
_TRAIN_LOG_CACHE: dict[str, Any] = {}
TRAIN_WATCH_EVERY = 45.0


def _train_stdout_points(model: str) -> list[dict[str, Any]]:
    log_p = _train_log_path(model)
    try:
        size = log_p.stat().st_size
    except OSError:
        return []
    c = _TRAIN_LOG_CACHE
    if c.get("path") != str(log_p) or size < int(c.get("offset", 0)):
        start = max(0, size - 24 * 1024 * 1024)
        c.clear()
        c.update({"path": str(log_p), "offset": start, "rest": "", "points": {}, "skip": start > 0})
    if size > c["offset"]:
        try:
            with log_p.open("rb") as fh:
                fh.seek(c["offset"])
                raw = fh.read(size - c["offset"])
        except OSError:
            return [c["points"][k] for k in sorted(c["points"])]
        c["offset"] = size
        text = c["rest"] + raw.decode("utf-8", errors="replace")
        if c.pop("skip", False) and "\n" in text:
            text = text.split("\n", 1)[1]
        cut = text.rfind("\n")
        c["rest"] = text[cut + 1:] if cut >= 0 else text
        for pt in _nrd_parse_stdout(text[:cut + 1] if cut >= 0 else ""):
            c["points"][pt["epoch"]] = pt
    return [c["points"][k] for k in sorted(c["points"])]


def _train_diag_compute(model: str, total: int, save_every: int, alive: bool) -> dict[str, Any]:
    mdir = _nrd_model_dir(model)
    if mdir is None:
        return {"model": model, "t": time.time(), "alive": alive}
    scalars, _n = _nrd_load_scalars(mdir)
    prof = _read_json(mdir / "nr_dataset_profile.json", None)
    if not (isinstance(prof, dict) and prof.get("ok") and prof.get("version") == NRD_DS_PROFILE_VERSION):
        prof = None
    zone = _nrd_analyze(scalars=scalars, stdout_points=_train_stdout_points(model), ckpts=_nrd_list_checkpoints(mdir), save_every=save_every,
                        total_epoch=total, ratings=_nrd_feedback_load(model), dataset=prof, model_slug=model,
                        stop_patience=_nr_settings()["stop_patience"])
    return {"model": model, "t": time.time(), "alive": alive, "mode": zone.get("mode"), "min_mel": zone.get("min_mel"),
            "min_mel_epoch": zone.get("min_mel_epoch"), "stop": zone.get("stop") if zone.get("mode") == "full" else None,
            "epochs": int(zone.get("epochs_completed") or 0), "verdict": zone.get("verdict"), "tag": (zone.get("tag_map") or {}).get("mel")}


def _newest_pth_age(model: str) -> float:
    newest = 0.0
    for p in (LOGS_DIR / model).glob("*.pth"):
        try:
            newest = max(newest, p.stat().st_mtime)
        except OSError:
            continue
    return time.time() - newest if newest else 1e9


def _maybe_auto_stop(meta: dict[str, Any], info: dict[str, Any]) -> None:
    st = info.get("stop") or {}
    done = int(info.get("epochs") or 0)
    if not st or st.get("early") or done < int(st.get("epoch") or 10 ** 9) or done < max(NRD_MIN_EPOCHS_VERDICT, 2 * int(st.get("patience") or 0)):
        return
    total = int(meta.get("total_epoch") or 0)
    if total and info.get("epochs", 0) >= total:
        return
    model = str(meta.get("model_name") or "")
    if _newest_pth_age(model) < 20:
        return
    note = (f"Stopped automatically at the suggested stop point (epoch {done}): mel has not passed the Still improving test since e{st.get('anchor')}, "
            f"{done - int(st.get('anchor') or 0)} epochs ago. Saved checkpoints are kept.")
    ok, _msg = _stop_job(auto_note=note)
    if ok and not (LOGS_DIR / model / f"{model}.index").is_file():
        _start_index_job(model, str(meta.get("index_algorithm") or "Auto"))


def _train_watch_tick() -> None:
    meta = _job()
    model = str(meta.get("model_name") or "")
    if not model or "train" not in (meta.get("steps") or []):
        return
    training = bool(meta.get("alive") and meta.get("current") == "train")
    cur = dict(_TRAIN_DIAG)
    same = cur.get("model") == model
    if training and same and time.time() - float(cur.get("t") or 0) < TRAIN_WATCH_EVERY:
        return
    if not training and same and not cur.get("alive"):
        return
    info = _train_diag_compute(model, int(meta.get("total_epoch") or 0), int(meta.get("save_every_epoch") or 1), training)
    with _TRAIN_DIAG_LOCK:
        _TRAIN_DIAG.clear()
        _TRAIN_DIAG.update(info)
    if training and _nr_settings()["auto_stop"]:
        _maybe_auto_stop(meta, info)


_BOOT_T = time.time()
_STUDIO_OFF: dict[str, Any] = {"due": 0.0, "fired": False, "error": "", "saw_job": False}
STUDIO_OFF_LOG = NR_STATE_DIR / "nr_studio_off.json"
STUDIO_OFF_DUE = NR_STATE_DIR / "nr_studio_off_due.json"


def _studio_off_ready() -> bool:
    return PLATFORM == "lightning" and bool(os.environ.get("NR_HOST_PYTHON"))


def _studio_off_due() -> float:
    if not _studio_off_ready() or _STUDIO_OFF["fired"]:
        return 0.0
    job, ij = _job(), _index_job()
    if job.get("alive") or ij.get("alive"):
        _STUDIO_OFF["saw_job"] = True
        return 0.0
    st = _nr_settings()
    if not st["studio_off"]:
        return 0.0
    with _ACTIVITY_LOCK:
        busy, last = int(_ACTIVITY["busy"]), float(_ACTIVITY["t"])
    if busy > 0:
        return 0.0
    if _STUDIO_OFF.get("saw_job"):
        ended = max(float(job.get("ended") or 0), float(ij.get("ended") or 0))
        return max(ended, last) + 60.0 * st["studio_off_min"]
    return max(_BOOT_T, last) + 60.0 * max(60, st["studio_off_min"])


def _studio_off_tick() -> None:
    due = _studio_off_due()
    if due != _STUDIO_OFF["due"] and PLATFORM == "lightning":
        _write_json(STUDIO_OFF_DUE, {"due": due})
    _STUDIO_OFF["due"] = due
    if not due or time.time() < due:
        return
    _STUDIO_OFF.update(fired=True, due=0.0)
    _write_json(STUDIO_OFF_DUE, {"due": 0})
    print("[NoRegretsRVC] Nothing is running and the WebUI has not been used for a while, so the Studio is being turned off to save credits.", flush=True)
    _write_json(STUDIO_OFF_LOG, {"t": time.time()})
    try:
        res = subprocess.run([os.environ["NR_HOST_PYTHON"], "-c", "from lightning_sdk import Studio; Studio().stop()"],
                             capture_output=True, text=True, timeout=180)
        if res.returncode != 0:
            tail = (res.stderr or res.stdout or "").strip().splitlines()
            raise RuntimeError(tail[-1] if tail else f"exit code {res.returncode}")
    except Exception as exc:
        _STUDIO_OFF["error"] = str(exc)[:300]
        STUDIO_OFF_LOG.unlink(missing_ok=True)
        print(f"[NoRegretsRVC] Could not turn the Studio off: {exc}", flush=True)


def _train_watch_loop() -> None:
    while True:
        for tick in (_train_watch_tick, _studio_off_tick):
            try:
                tick()
            except Exception as exc:
                print(f"[NoRegretsRVC] {tick.__name__.strip('_').replace('_', ' ')}: {exc}", flush=True)
        time.sleep(15.0)


# ==============================================================================
# MONITOR RENDERING
# ==============================================================================
_STATUS_PILL = {
    "starting": ("busy", "Starting"), "running": ("busy", "Running"), "done": ("ok", "Finished"),
    "failed": ("bad", "Failed"), "stopped": ("warn", "Stopped"), "interrupted": ("bad", "Interrupted"),
}


def _fmt_coarse(sec: float) -> str:
    mins = max(0, int(sec // 60))
    if mins >= 60:
        return f"{mins // 60}h {mins % 60:02d}m"
    return f"{mins}m" if mins else "under a minute"


def _stat(label: str, value: str, sub: str = "", cls: str = "") -> str:
    s = f'<div class="nr-stat-s">{sub}</div>' if sub else ""
    return f'<div class="nr-stat {cls}"><div class="nr-stat-k">{_esc(label)}</div><div class="nr-stat-v">{value}</div>{s}</div>'


def _index_strip(ij: dict[str, Any]) -> str:
    if not ij:
        return ""
    st = str(ij.get("status") or "")
    model = _esc(ij.get("model_name", ""))
    if ij.get("alive"):
        ts0 = float(ij.get("started") or time.time())
        return _status(f'Building the index for <b>{model}</b> · <span data-nr-since="{ts0:.0f}">{_fmt_coarse(time.time() - ts0)}</span> so far. '
                       'It has its own slot: Stop index build (under Run a single step) only stops this.', "")
    ended = float(ij.get("ended") or 0)
    if not ended or time.time() - ended > 6 * 3600:
        return ""
    if st == "done":
        return _status(f'Index for <b>{model}</b> built at <span data-nr-clock="{ended:.0f}">earlier</span>. It is ready on the Convert tab.', "ok")
    return _status(f"Index build for <b>{model}</b> {'was stopped' if st == 'stopped' else 'failed'}. {_esc(ij.get('note') or '')}",
                   "warn" if st == "stopped" else "bad")


def _studio_off_html() -> str:
    if PLATFORM != "lightning":
        return ""
    if _STUDIO_OFF.get("error"):
        return _status(f"Could not turn the Studio off by itself ({_esc(_STUDIO_OFF['error'])}). Stop it from the Studio menu when you are done.", "warn")
    due = float(_STUDIO_OFF.get("due") or 0)
    if due:
        left = due - time.time()
        return _status(f'Nothing is running, so the Studio turns itself off at <span data-nr-deadline="{due:.0f}" data-nr-mode="clock">soon</span> '
                       f'(<span data-nr-deadline="{due:.0f}" data-nr-pre="in " data-nr-past="any moment now">in {_fmt_coarse(left)}</span>) to save credits. '
                       'Using the WebUI pushes this back, and you can switch it off in Settings.', "warn" if left < 300 else "")
    t = float((_read_json(STUDIO_OFF_LOG, {}) or {}).get("t") or 0)
    if t and t < _BOOT_T and time.time() - t < 86400 and not _STUDIO_OFF.get("saw_job"):
        return _status(f'NoRegretsRVC turned the Studio off at <span data-nr-clock="{t:.0f}">earlier</span> because it was left idle, to save credits.', "ok")
    return ""


def _stop_stat(dg: dict[str, Any], rows: list[dict[str, Any]], eta: dict[str, Any], total: int) -> str:
    label = "Suggested stop"
    tail = " · auto-stop on" if _nr_settings()["auto_stop"] else ""
    st = dg.get("stop") if dg else None
    if not dg:
        return _stat(label, "Measuring", "reads the mel curve about once a minute")
    if not st:
        return _stat(label, "-", "needs TensorBoard mel data" if dg.get("mode") == "limited" else "needs about 6 epochs of mel data")
    last_ep = rows[-1]["epoch"] if rows else int(dg.get("epochs") or 0)
    stop_ep, anchor = int(st["epoch"]), int(st["anchor"])
    if st.get("why") == "overtrained" and not st.get("early"):
        return _stat(label, "Stop now", "instability or an overtrained rating")
    if last_ep >= stop_ep and not st.get("early"):
        return _stat(label, "Stop now", f"no real gain since e{anchor}{tail}")
    note = f"last real gain e{anchor}"
    if st.get("fit"):
        note = f"rough fit ~e{int(st['fit'])}"
    if st.get("early"):
        return _stat(label, f"~e{stop_ep}", "rough until epoch 10" + tail)
    if total and stop_ep >= total:
        return _stat(label, f"~e{stop_ep}", f"after the epoch limit · {note}")
    per = eta.get("per_epoch")
    if not per or not rows:
        return _stat(label, f"~e{stop_ep}", f"{note} · new lows push it back{tail}")
    dl = float(rows[-1]["ts"]) + (stop_ep - last_ep) * float(per)
    left = f"in {_fmt_coarse(dl - time.time())}" if dl - time.time() > 5 else "due now"
    return _stat(label, f"~e{stop_ep}", f'<span data-nr-deadline="{dl:.0f}" data-nr-pre="in " data-nr-past="due now">{left}</span> · {note}{tail}')


def _monitor_html(snap: dict[str, Any]) -> str:
    meta = snap.get("meta") or {}
    if not meta:
        return (
            '<div class="nr-monitor"><div class="nr-mon-head"><span class="nr-mon-title">Training monitor</span>'
            '<span class="nr-pill">Idle</span></div>'
            '<div class="nr-empty">Nothing is running. Fill in the steps on the left and press <b>Start training</b>.<br>'
            'Progress, a live ETA in your local time and the log will show up here.</div>'
            + _index_strip(snap.get("index_job") or {}) + _studio_off_html() + _log_html([], "train") + '</div>'
        )
    status = str(meta.get("status") or "")
    alive = bool(meta.get("alive"))
    model = str(meta.get("model_name") or "")
    current = meta.get("current")
    steps = list(meta.get("steps") or [])
    done = set(meta.get("done") or [])
    pill_cls, pill_txt = _STATUS_PILL.get(status, ("", status.title() or "Idle"))
    if alive and current:
        pill_txt = STEP_LABELS.get(current, current)
    parts = [
        f'<div class="nr-monitor" data-nr-now="{time.time():.3f}">',
        f'<div class="nr-mon-head"><span class="nr-mon-title">{_esc(model)}</span><span class="nr-pill {pill_cls}">{_esc(pill_txt)}</span></div>',
    ]
    if steps:
        chips = []
        bad = meta.get("failed_step")
        fail_word = {"failed": "Failed", "stopped": "Stopped", "interrupted": "Cut off"}.get(status, "Stopped")
        for st in steps:
            if st in done:
                cls, sub = "done", "Done"
            elif alive and st == current:
                cls, sub = "active", "Running"
            elif not alive and st == bad:
                cls, sub = "fail", fail_word
            else:
                cls, sub = "", "Waiting" if alive else "Not run"
            chips.append(f'<div class="nr-step {cls}"><b>{_esc(STEP_LABELS.get(st, st))}</b>{sub}</div>')
        cols = min(4, max(1, len(chips)))
        parts.append(f'<div class="nr-steps" style="grid-template-columns:repeat({cols},minmax(0,1fr))">{"".join(chips)}</div>')

    rows = snap.get("rows") or []
    tq = snap.get("tqdm")
    total = int(meta.get("total_epoch") or 0)
    show_train = "train" in steps and (current == "train" or "train" in done or rows)
    if show_train and total:
        last_ep = rows[-1]["epoch"] if rows else 0
        frac = tq["frac"] if tq else 0.0
        cur_ep = (tq["epoch"] if tq else last_ep)
        prog = min(100.0, 100.0 * (last_ep + (frac if tq else 0.0)) / total)
        sub_l = f"Epoch {cur_ep} of {total}" if alive else f"{last_ep} of {total} epochs"
        sub_r = f"batch {tq['n']}/{tq['total']}" if tq and alive else f"{prog:.0f}%"
        parts.append(
            f'<div><div class="nr-bar"><div class="nr-bar-fill" data-nr-key="train-{_esc(model)}" data-nr-w="{prog:.2f}%" style="width:{prog:.2f}%"></div></div>'
            f'<div class="nr-bar-meta"><span>{sub_l}</span><span>{sub_r}</span></div></div>'
        )
        eta = snap.get("eta") or {}
        stats = []
        if alive and current == "train":
            dl = eta.get("deadline")
            if dl:
                rough = " · rough until a few epochs finish" if eta.get("rough") else ""
                stats.append(_stat(
                    "Finishes around",
                    f'<span data-nr-deadline="{dl:.0f}" data-nr-mode="clock">calculating</span>',
                    f'epoch limit e{total} · in <span data-nr-deadline="{dl:.0f}">{_fmt_coarse(dl - time.time())}</span>{rough}', "nr-eta",
                ))
            else:
                stats.append(_stat("Finishes around", "Estimating", "needs the first epoch to finish", "nr-eta"))
            stats.append(_stop_stat(snap.get("diag") or {}, rows, eta, total))
            per = eta.get("per_epoch")
            stats.append(_stat("Time per epoch", _fmt_dur(per) if per else "-", f"average of {eta.get('samples')} recent epochs" if eta.get("samples") else "measuring"))
            ts0 = float(meta.get("step_started") or meta.get("started") or time.time())
            stats.append(_stat("Training for", f'<span data-nr-since="{ts0:.0f}">{_fmt_coarse(time.time() - ts0)}</span>', f'started <span data-nr-clock="{ts0:.0f}">earlier</span>'))
        else:
            took = None
            if meta.get("ended") and meta.get("started"):
                took = float(meta["ended"]) - float(meta["started"])
            stats.append(_stat("Epochs this run", str(len(rows)), f"reached epoch {last_ep}" if rows else "no epoch finished"))
            stats.append(_stat("Total time", _fmt_dur(took) if took else "-", "all steps of this run"))
        dg = snap.get("diag") or {}
        low = next((r for r in reversed(rows) if r.get("lowest") is not None), None)
        if dg.get("min_mel") is not None:
            stats.append(_stat("Best mel (smoothed)", f"{float(dg['min_mel']):.3f}", f"epoch {dg.get('min_mel_epoch')} · same as Diagnostics"))
        elif low and dg.get("mode") == "limited":
            stats.append(_stat("Best G loss", f"{low['lowest']:.3f}", f"epoch {low['lowest_epoch']} · single batch, no TensorBoard data"))
        else:
            stats.append(_stat("Best mel (smoothed)", "-", "measuring" if not dg else "needs about 6 epochs of mel data"))
        wts = snap.get("weights") or []
        if wts:
            m = _PTH_EPOCH_RE.search(wts[-1].name)
            stats.append(_stat("Saved models", str(len(wts)), f"latest: epoch {int(m.group(1))}" if m else wts[-1].name))
        else:
            stats.append(_stat("Saved models", "0", f"every {meta.get('save_every_epoch', '?')} epochs"))
        parts.append(f'<div class="nr-stats">{"".join(stats)}</div>')
    elif alive and current:
        ts0 = float(meta.get("step_started") or meta.get("started") or time.time())
        parts.append(
            '<div><div class="nr-bar indet"><div class="nr-bar-fill"></div></div>'
            f'<div class="nr-bar-meta"><span>{_esc(STEP_LABELS.get(current, current))} running</span>'
            f'<span data-nr-since="{ts0:.0f}">{_fmt_coarse(time.time() - ts0)}</span></div></div>'
        )
    note = str(meta.get("note") or "")
    if status == "done" and not note:
        note = "All steps finished. Your model is ready on the <b>Convert</b> and <b>Models</b> tabs."
        parts.append(_status(note, "ok"))
    elif note and not alive:
        parts.append(_status(_esc(note), "bad" if status in ("failed", "interrupted") else ("ok" if status == "done" else "warn")))
    parts.append(_index_strip(snap.get("index_job") or {}))
    parts.append(_studio_off_html())
    parts.append(_log_html(snap.get("lines") or [], "train"))
    parts.append("</div>")
    return "".join(parts)


def _status_chip_html(snap: dict[str, Any]) -> str:
    meta = snap.get("meta") or {}
    if meta.get("alive"):
        cur = meta.get("current") or "starting"
        rows = snap.get("rows") or []
        txt = STEP_LABELS.get(cur, cur)
        if cur == "train" and meta.get("total_epoch"):
            ep = rows[-1]["epoch"] if rows else 0
            txt = f"Training {ep}/{meta.get('total_epoch')}"
        return f'<span class="nr-chip"><span class="nr-dot busy"></span>{_esc(meta.get("model_name", ""))} · {_esc(txt)}</span>'
    status = meta.get("status")
    if status in ("failed", "interrupted"):
        return '<span class="nr-chip"><span class="nr-dot bad"></span>Last job failed</span>'
    return '<span class="nr-chip"><span class="nr-dot ok"></span>Ready</span>'


_NOW_ATTR_RE = re.compile(r' data-nr-now="[^"]*"')


def poll_monitor(sig: str | None):
    snap = _job_snapshot()
    mon = _monitor_html(snap)
    chip = _status_chip_html(snap)
    s_mon = hashlib.md5(_NOW_ATTR_RE.sub("", mon).encode("utf-8")).hexdigest()
    s_chip = hashlib.md5(chip.encode("utf-8")).hexdigest()
    old_mon, _, old_chip = str(sig or "").partition("|")
    out_mon = gr.skip() if s_mon == old_mon else mon
    out_top = gr.skip() if s_chip == old_chip else topbar_html(chip)
    return out_mon, out_top, f"{s_mon}|{s_chip}"


# ==============================================================================
# TRAIN ACTIONS
# ==============================================================================
TRAIN_KEYS = [
    "model", "dataset", "sample_rate", "vocoder", "total_epoch", "batch_size", "save_every", "pretrained",
    "custom_g", "custom_d", "f0_method", "embedder", "cpu_cores", "gpu", "cut", "chunk_len", "overlap_len",
    "normalization", "process_effects", "include_mutes", "index_algorithm", "save_only_latest", "cache_gpu",
    "checkpointing", "fresh",
]


def _cfg(vals: tuple[Any, ...]) -> dict[str, Any]:
    cfg = dict(zip(TRAIN_KEYS, vals))
    raw = str(cfg.get("model") or "").strip()
    cfg["model_raw"] = raw
    cfg["model"] = _safe_model_slug(raw) if raw else ""
    cfg["dataset"] = str(cfg.get("dataset") or "").strip()
    for key, default, lo, hi in (("sample_rate", 32000, 32000, 48000), ("total_epoch", 200, 1, 10000), ("batch_size", _ui_defaults()["batch_size"], 1, 50),
                                 ("save_every", 5, 1, 100), ("cpu_cores", os.cpu_count() or 2, 1, 64), ("include_mutes", 2, 0, 10)):
        try:
            cfg[key] = max(lo, min(hi, int(float(cfg.get(key) or default))))
        except (TypeError, ValueError):
            cfg[key] = default
    cfg["gpu"] = re.sub(r"[^0-9-]", "", str(cfg.get("gpu") or "")) or _default_gpu_arg()
    return cfg


def _existing_pretrain(dst: Path) -> Path:
    flat = PRETRAIN_DIR / dst.name
    if not _is_valid_torch_file(dst, 1_000_000) and _is_valid_torch_file(flat, 1_000_000):
        return flat
    return dst


def _pretrain_plan(cfg: dict[str, Any]) -> tuple[list[str], list[tuple[str, str, str]], str]:
    choice = str(cfg.get("pretrained") or "Applio default")
    if choice == "Applio default":
        return [], [], ""
    if choice.startswith("None"):
        return ["--no-pretrained"], [], ""
    files: list[tuple[str, str, str]] = []
    if choice == "Custom files":
        paths = []
        for role in ("G", "D"):
            val = str(cfg.get(f"custom_{role.lower()}") or "").strip()
            if not val:
                return [], [], "Custom pretrained needs both a G and a D file (pick them or paste Hugging Face links)."
            if val.startswith(("http://", "https://")):
                url = val.replace("/blob/", "/resolve/").split("?")[0]
                dst = _existing_pretrain(_pretrain_dest("custom", cfg["sample_rate"], url))
                if not _is_valid_torch_file(dst, 1_000_000):
                    files.append((f"Custom pretrained {role}", url, str(dst)))
                paths.append(str(dst))
            else:
                p = _abs(val)
                if not _is_valid_torch_file(p, 1_000_000):
                    return [], [], f"The custom {role} file is missing or not a valid checkpoint: {_esc(val)}"
                paths.append(str(p))
        return ["--custom-pretrained", "--g-pretrained-path", paths[0], "--d-pretrained-path", paths[1]], files, ""
    src = _pretrain_sources(cfg["sample_rate"], cfg["vocoder"]).get(choice)
    if not src:
        return [], [], f"<b>{_esc(choice)}</b> has no weights for {cfg['sample_rate'] // 1000}k {cfg['vocoder']}. Pick another pretrained model."
    paths = []
    for role in ("G", "D"):
        dst = _existing_pretrain(_pretrain_dest(choice, cfg["sample_rate"], src[role]))
        if not _is_valid_torch_file(dst, 1_000_000):
            files.append((f"{choice} {role}", src[role], str(dst)))
        paths.append(str(dst))
    return ["--custom-pretrained", "--g-pretrained-path", paths[0], "--d-pretrained-path", paths[1]], files, ""


def _audio_files_in(folder: str) -> int:
    p = Path(folder)
    if not folder or not p.is_dir():
        return 0
    return sum(1 for f in p.rglob("*") if f.is_file() and f.suffix.lower() in AUDIO_EXTS)


def _clear_outputs_of(model: str, stage: str) -> None:
    mdir = LOGS_DIR / model
    names = {
        "preprocess": ["sliced_audios", "sliced_audios_16k", "f0", "f0_voiced", "extracted", "filelist.txt", f"{model}.index"],
        "extract": ["f0", "f0_voiced", "extracted", "filelist.txt", f"{model}.index"],
    }.get(stage, [])
    for name in names:
        target = mdir / name
        try:
            if target.is_dir():
                shutil.rmtree(target)
            elif target.is_file():
                target.unlink()
        except OSError:
            pass


def _plan_steps(kind: str, cfg: dict[str, Any]) -> tuple[list[dict[str, Any]], str]:
    m, sr, gpu, cores = cfg["model"], str(cfg["sample_rate"]), cfg["gpu"], str(cfg["cpu_cores"])
    mdir = LOGS_DIR / m
    want = {"all": ["preprocess", "extract", "train"], "preprocess": ["preprocess"], "extract": ["extract"], "train": ["train"]}[kind]
    if "preprocess" in want:
        if not cfg["dataset"]:
            return [], "Pick a dataset folder (or upload audio) in step 1."
        if not Path(cfg["dataset"]).is_dir():
            return [], f"The dataset folder does not exist: <code>{_esc(cfg['dataset'])}</code>"
        if _audio_files_in(cfg["dataset"]) == 0:
            return [], "The dataset folder has no audio files (wav, mp3, flac, ogg, m4a)."
    if "extract" in want and "preprocess" not in want:
        if not (mdir / "sliced_audios").is_dir() or not any((mdir / "sliced_audios").glob("*.wav")):
            return [], f"<b>{_esc(m)}</b> has not been preprocessed yet. Run Preprocess first (or use Start training)."
    if "train" in want and "extract" not in want:
        if not (mdir / "filelist.txt").is_file():
            return [], f"<b>{_esc(m)}</b> has no extracted features yet. Run Extract features first (or use Start training)."
    steps: list[dict[str, Any]] = []
    if "train" in want:
        pre_args, files, err = _pretrain_plan(cfg)
        if err:
            return [], err
        if files:
            steps.append({"name": "pretrain", "files": files})
    if "preprocess" in want:
        cmd = [PY, "-u", "core.py", "preprocess", "--model-name", m, "--dataset-path", cfg["dataset"], "--sample-rate", sr,
               "--cpu-cores", cores, "--cut-preprocess", str(cfg["cut"]), "--chunk-len", f"{float(cfg['chunk_len']):.1f}",
               "--overlap-len", f"{float(cfg['overlap_len']):.1f}", "--normalization-mode", str(cfg["normalization"])]
        if cfg["process_effects"]:
            cmd.append("--process-effects")
        steps.append({"name": "preprocess", "cmd": cmd})
    if "extract" in want:
        steps.append({"name": "extract", "cmd": [PY, "-u", "core.py", "extract", "--model-name", m, "--f0-method", str(cfg["f0_method"]),
                                                 "--cpu-cores", cores, "--gpu", gpu, "--sample-rate", sr, "--embedder-model", str(cfg["embedder"]),
                                                 "--include-mutes", str(cfg["include_mutes"])]})
    if "train" in want:
        cmd = [PY, "-u", "core.py", "train", "--model-name", m, "--vocoder", str(cfg["vocoder"]), "--save-every-epoch", str(cfg["save_every"]),
               "--total-epoch", str(cfg["total_epoch"]), "--sample-rate", sr, "--batch-size", str(cfg["batch_size"]), "--gpu", gpu,
               "--index-algorithm", str(cfg["index_algorithm"])]
        for flag, key in (("--save-only-latest", "save_only_latest"), ("--cache-data-in-gpu", "cache_gpu"), ("--checkpointing", "checkpointing"), ("--cleanup", "fresh")):
            if cfg.get(key):
                cmd.append(flag)
        steps.append({"name": "train", "cmd": cmd + pre_args})
    return steps, ""


@_user_action
def start_job_action(kind: str, *vals: Any):
    cfg = _cfg(vals)
    if not cfg["model"]:
        gr.Warning("Give your model a name first.")
        return _status("Give your model a name in step 1.", "warn"), gr.skip(), gr.skip(), gr.skip()
    steps, err = _plan_steps(kind, cfg)
    if err:
        gr.Warning(re.sub(r"<[^>]+>", "", err))
        return _status(err, "warn"), gr.skip(), gr.skip(), gr.skip()
    if _job().get("alive"):
        msg = "Another job is still running. Stop it first or wait for it to finish."
        gr.Warning(msg)
        return _status(msg, "warn"), gr.skip(), gr.skip(), gr.skip()
    first = steps[0]["name"] if steps[0]["name"] != "pretrain" else (steps[1]["name"] if len(steps) > 1 else "train")
    ij = _index_job()
    if ij.get("alive") and ij.get("model_name") == cfg["model"] and first in ("preprocess", "extract"):
        msg = f"An index build for <b>{_esc(cfg['model'])}</b> is running and reads the features this step replaces. Wait for it or stop it first."
        gr.Warning(re.sub(r"<[^>]+>", "", msg))
        return _status(msg, "warn"), gr.skip(), gr.skip(), gr.skip()
    if first in ("preprocess", "extract"):
        _clear_outputs_of(cfg["model"], first)
    notes: list[str] = []
    train_step = next((s for s in steps if s["name"] == "train"), None)
    if train_step is not None:
        prec, note = _train_precision(cfg["gpu"])
        if note:
            run_cfg = NR_STATE_DIR / "applio_config.run.json"
            _write_json(run_cfg, {**(_read_json(Path(os.environ["APPLIO_CONFIG_FILE"]), {}) or {}), "precision": prec})
            train_step["env"] = {"APPLIO_CONFIG_FILE": str(run_cfg)}
            notes.append(note)
    info = {
        "kind": kind, "total_epoch": cfg["total_epoch"], "save_every_epoch": cfg["save_every"], "batch_size": cfg["batch_size"],
        "sample_rate": cfg["sample_rate"], "vocoder": cfg["vocoder"], "pretrained": cfg["pretrained"], "gpu": cfg["gpu"],
        "dataset": cfg["dataset"], "f0_method": cfg["f0_method"], "embedder": cfg["embedder"], "index_algorithm": cfg["index_algorithm"],
        "cut": cfg["cut"], "chunk_len": float(cfg["chunk_len"] or 3.0), "overlap_len": float(cfg["overlap_len"] or 0.0), "normalization": cfg["normalization"],
    }
    ok, msg = _start_job(cfg["model"], steps, info, notes)
    if not ok:
        gr.Warning(re.sub(r"<[^>]+>", "", msg))
        return _status(msg, "bad"), gr.skip(), gr.skip(), gr.skip()
    _drop_cache()
    renamed = f" (saved as <b>{_esc(cfg['model'])}</b>)" if cfg["model"] != cfg["model_raw"] else ""
    label = {"all": "Training pipeline", "preprocess": "Preprocess", "extract": "Feature extraction", "train": "Training"}[kind]
    gr.Info(f"{label} started for {cfg['model']}")
    mon, chip, sig = poll_monitor(None)
    extra = "".join(f" {_esc(n.lstrip('⚠ '))}" for n in notes)
    return _status(f"{label} started for <b>{_esc(cfg['model'])}</b>{renamed}. You can close this tab; the job keeps running.{extra}", "ok"), mon, chip, sig


@_user_action
def stop_job_action():
    ok, msg = _stop_job()
    (gr.Info if ok else gr.Warning)(re.sub(r"<[^>]+>", "", msg))
    mon, chip, sig = poll_monitor(None)
    return _status(msg, "warn" if ok else ""), mon, chip, sig


@_user_action
def index_job_action(model_raw: Any, algorithm: str):
    raw = str(model_raw or "").strip()
    model = _safe_model_slug(raw) if raw else ""
    if not model:
        gr.Warning("Give your model a name first.")
        return _status("Pick the model to build an index for in step 1.", "warn"), gr.skip(), gr.skip(), gr.skip()
    ok, msg = _start_index_job(model, str(algorithm or "Auto"))
    if not ok:
        gr.Warning(re.sub(r"<[^>]+>", "", msg))
        return _status(msg, "warn"), gr.skip(), gr.skip(), gr.skip()
    _drop_cache("indexes")
    busy = _job().get("alive")
    gr.Info(f"Index build started for {model}")
    mon, chip, sig = poll_monitor(None)
    extra = " It runs next to the current job at low priority, and stopping either one leaves the other running." if busy else ""
    return _status(f"Index build started for <b>{_esc(model)}</b>. The old index stays in place until the new one is ready.{extra}", "ok"), mon, chip, sig


@_user_action
def stop_index_action():
    ok, msg = _stop_index_job()
    (gr.Info if ok else gr.Warning)(re.sub(r"<[^>]+>", "", msg))
    mon, chip, sig = poll_monitor(None)
    return _status(msg, "warn" if ok else ""), mon, chip, sig


def autostop_values():
    st = _nr_settings()
    return bool(st["auto_stop"]), int(st["stop_patience"])


@_user_action
def save_autostop_action(on: bool, patience: Any):
    try:
        pat = max(0, min(200, int(float(patience or 0))))
    except (TypeError, ValueError):
        pat = 0
    _save_nr_settings({"auto_stop": bool(on), "stop_patience": pat})
    with _TRAIN_DIAG_LOCK:
        _TRAIN_DIAG.clear()


@_user_action
def upload_dataset(files: Any, model_name: str):
    if not files:
        return gr.skip(), ""
    files = files if isinstance(files, list) else [files]
    name = _safe_model_slug(model_name) if str(model_name or "").strip() else f"dataset_{time.strftime('%Y%m%d_%H%M%S')}"
    dest = DATASETS_DIR / name
    dest.mkdir(parents=True, exist_ok=True)
    added = 0
    for f in files:
        src = Path(f if isinstance(f, str) else getattr(f, "name", ""))
        if not src.is_file():
            continue
        if src.suffix.lower() == ".zip":
            try:
                with zipfile.ZipFile(src) as zf:
                    for member in zf.infolist():
                        base = Path(member.filename).name
                        if member.is_dir() or base.startswith(".") or not base.lower().endswith(AUDIO_EXTS):
                            continue
                        with zf.open(member) as fin, (dest / _safe_model_slug(base)).open("wb") as fout:
                            shutil.copyfileobj(fin, fout, 1 << 20)
                        added += 1
            except zipfile.BadZipFile:
                continue
        elif src.suffix.lower() in AUDIO_EXTS:
            shutil.copyfile(src, dest / _safe_model_slug(src.name))
            added += 1
    _drop_cache("datasets")
    if not added:
        return gr.skip(), _status("No audio files were found in the upload.", "warn")
    return gr.update(choices=_list_datasets(), value=str(dest)), _dataset_summary(str(dest))


@_user_action
def refresh_datasets(current: str):
    _drop_cache("datasets")
    choices = _list_datasets()
    return gr.update(choices=choices, value=current if current else None)


def pretrain_ui(sample_rate: Any, vocoder: str, current: str):
    try:
        sr = int(sample_rate)
    except (TypeError, ValueError):
        sr = 32000
    choices = _pretrain_choices(sr, vocoder)
    if current not in choices:
        default = NR_DEFAULTS.get("pretrained", "Applio default")
        current = default if default in choices else "Applio default"
    return gr.update(choices=choices, value=current), gr.update(visible=current == "Custom files")


def model_names_update(current: str = ""):
    return gr.update(choices=_list_models(), value=current or None)


# ==============================================================================
# CONVERT
# ==============================================================================
_CORE: dict[str, Any] = {"mod": None, "err": ""}
_CORE_LOCK = threading.Lock()
_RECENT: list[dict[str, Any]] = []
_RECENT_LOCK = threading.Lock()

FREE_VOICES = [
    ("Male · American · expressive narration", "MaleSpeakingTest-1_931b5ffd.wav"),
    ("Male · American · conversational voiceover", "MaleSpeakingTest-2_c2e6e7fe.wav"),
    ("Male · American · casual dialogue", "MaleSpeakingTest-3_d78e8233.wav"),
    ("Male · British · narration", "BritishMaleSpeakingTest-1_2999a353.wav"),
    ("Male · British · conversational", "BritishMaleSpeakingTest-2_1fb17a4d.wav"),
    ("Male · British · crisp dialogue", "BritishMaleSpeakingTest-3_2789303a.wav"),
    ("Female · American · calm professional", "FemaleSpeakingTest-1_bb3d674f.wav"),
    ("Female · American · clear narration", "FemaleSpeakingTest-2_d1823132.wav"),
    ("Female · American · friendly assistant", "FemaleSpeakingTest-3_458bd4fc.wav"),
    ("Female · British · clear neutral", "BritishFemaleSpeakingTest-1_7daa9878.wav"),
    ("Female · British · studio stereo", "BritishFemaleSpeakingTest-2_68728009.wav"),
    ("Female · British · storytelling", "BritishFemaleSpeakingTest-3_b45b8188.wav"),
]
F0_INFER = ["rmvpe", "fcpe", "crepe", "swift", "hybrid[rmvpe+fcpe]", "hybrid[crepe+rmvpe]"]
EMBEDDERS = ["contentvec", "spin", "spin-v2", "chinese-hubert-base", "japanese-hubert-base", "korean-hubert-base"]


def _core() -> Any:
    with _CORE_LOCK:
        if _CORE["mod"] is None:
            try:
                import core as mod
            except Exception as exc:
                _CORE["err"] = str(exc)
                raise gr.Error(f"Applio's core.py could not be loaded: {exc}")
            _CORE["mod"] = mod
        return _CORE["mod"]


def _warm_core() -> None:
    try:
        _core()
    except Exception:
        pass


def _call_core(fn_name: str, **kwargs: Any) -> Any:
    fn = getattr(_core(), fn_name, None)
    if fn is None:
        raise gr.Error(f"This Applio version has no {fn_name}. Update Applio and restart.")
    params = inspect.signature(fn).parameters
    if not any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values()):
        kwargs = {k: v for k, v in kwargs.items() if k in params}
    return fn(**kwargs)


def _free_voice_path(fname: str) -> Path | None:
    for base in (FREE_DIR, AUDIO_DIR):
        p = base / fname
        if p.is_file() and p.stat().st_size > 1024:
            return p
    return None


def free_voice_choices() -> list[tuple[str, str]]:
    return [(title, fname) for title, fname in FREE_VOICES if _free_voice_path(fname)]


@_user_action
def pick_free_voice(fname: str):
    p = _free_voice_path(fname or "")
    if not p:
        return gr.skip()
    return str(p)


def _tts_voices() -> list[tuple[str, str]]:
    def load() -> list[tuple[str, str]]:
        data = _read_json(Path(now_dir) / "rvc" / "lib" / "tools" / "tts_voices.json", []) or []
        out = []
        for v in data:
            if isinstance(v, dict) and v.get("ShortName"):
                g = v.get("Gender") or ""
                out.append((f"{v['ShortName']} ({g})" if g else v["ShortName"], v["ShortName"]))
        if not out:
            out = [(n, n) for n in ("en-US-AndrewNeural", "en-US-AriaNeural", "en-US-GuyNeural", "en-US-JennyNeural", "en-GB-RyanNeural", "en-GB-SoniaNeural")]
        return sorted(out, key=lambda x: (not x[1].startswith("en-"), x[1]))
    return _cached("tts", 3600, load)


def _pth_meta(path: Path) -> dict[str, Any]:
    try:
        key = ("pthmeta", str(path), path.stat().st_mtime)
    except OSError:
        return {"error": "File not found."}

    def read() -> dict[str, Any]:
        try:
            import torch
        except Exception as exc:
            return {"error": f"PyTorch is not available: {exc}"}
        try:
            try:
                ckpt = torch.load(str(path), map_location="cpu", weights_only=True, mmap=True)
            except TypeError:
                ckpt = torch.load(str(path), map_location="cpu", weights_only=True)
        except Exception as exc:
            return {"error": f"This file could not be read safely (it may contain extra Python objects or be damaged): {str(exc)[:240]}"}
        if not isinstance(ckpt, dict):
            return {"error": "This is not an RVC voice model."}
        weight = ckpt.get("weight") if isinstance(ckpt.get("weight"), dict) else (ckpt.get("model") if isinstance(ckpt.get("model"), dict) else {})
        params = 0
        dtype = ""
        finite = True
        for t in weight.values():
            if hasattr(t, "numel"):
                params += int(t.numel())
                dtype = dtype or str(getattr(t, "dtype", "")).replace("torch.", "")
        try:
            sample = [t for t in list(weight.values())[:6] if hasattr(t, "float")]
            finite = all(bool(torch.isfinite(t.float()).all()) for t in sample)
        except Exception:
            pass
        info = {k: ckpt.get(k) for k in ("model_name", "epoch", "step", "sr", "f0", "version", "vocoder", "embedder_model", "author", "creation_date", "dataset_length", "speakers_id", "model_hash", "info")}
        info.update({"params": params, "dtype": dtype, "finite": finite, "is_training_ckpt": "optimizer" in ckpt or "iteration" in ckpt})
        return info
    return _cached(key, 3600, read)


def _inspect_generator_weights(model_name: str) -> dict[str, Any]:
    raw = (model_name or "").strip()
    if not raw:
        return {"checked": False, "healthy": True, "summary": "No model selected"}
    for cand in dict.fromkeys((raw, _safe_model_slug(raw))):
        weights = _weights_on_disk(cand)
        if not weights:
            continue
        latest = weights[-1]
        if not _is_valid_torch_file(latest, 4096):
            return {"checked": True, "healthy": False, "summary": f"{latest.name} is damaged or truncated"}
        meta = _pth_meta(latest)
        if meta.get("error"):
            return {"checked": True, "healthy": False, "summary": f"{latest.name}: {meta['error']}"}
        if not meta.get("finite", True):
            return {"checked": True, "healthy": False, "summary": f"{latest.name} contains NaN or infinite weights"}
        return {"checked": True, "healthy": True, "summary": f"{latest.name} loads cleanly"}
    return {"checked": False, "healthy": True, "summary": "No saved voice file yet"}


@_user_action
def on_voice_pick(pth: str, auto_flag: bool):
    idx_upd: Any = gr.skip()
    emb_upd: Any = gr.skip()
    if pth and auto_flag:
        idx_upd = gr.update(choices=_index_choices(), value=_match_index(pth))
    if pth:
        meta = _pth_meta(_abs(pth))
        emb = str(meta.get("embedder_model") or "")
        if emb in EMBEDDERS:
            emb_upd = gr.update(value=emb)
    return idx_upd, emb_upd


@_user_action
def refresh_voices(pth: str, idx: str):
    _drop_cache("weights", "indexes")
    wc = _weight_choices()
    ic = _index_choices()
    wv = pth if pth in {v for _, v in wc} else None
    iv = idx if idx in {v for _, v in ic} else None
    return gr.update(choices=wc, value=wv), gr.update(choices=ic, value=iv)


def fresh_voice_lists():
    _drop_cache("weights", "indexes")
    return gr.update(choices=_weight_choices(), value=None), gr.update(choices=_index_choices(), value=None)


def _remember(out: Path, model_label: str, source: str) -> None:
    with _RECENT_LOCK:
        _RECENT.insert(0, {"path": str(out), "model": model_label, "source": source, "ts": time.time()})
        del _RECENT[12:]


def recent_html() -> str:
    with _RECENT_LOCK:
        items = [r for r in _RECENT if Path(r["path"]).is_file()]
    if not items:
        return '<div class="nr-empty">Your conversions from this session will be listed here.</div>'
    rows = []
    for r in items:
        p = Path(r["path"])
        url = _file_url(p)
        rows.append(
            '<div class="nr-item"><div class="nr-item-main">'
            f'<div class="nr-item-title">{_esc(p.name)}</div>'
            f'<div class="nr-item-sub">{_esc(r["model"])} · from {_esc(r["source"])} · <span data-nr-clock="{r["ts"]:.0f}">just now</span></div></div>'
            f'<audio controls preload="none" src="{url}"></audio>'
            f'<div class="nr-links"><a class="nr-link" href="{url}" download="{_esc(p.name)}">Download</a></div></div>'
        )
    return f'<div class="nr-list" data-nr-now="{time.time():.3f}">' + "".join(rows) + "</div>"


CONVERT_KEYS = [
    "pitch", "f0_method", "index_rate", "protect", "volume", "autotune", "autotune_strength", "proposed", "proposed_hz",
    "cleanup", "cleanup_strength", "export_format", "embedder", "formant", "formant_q", "formant_t",
]


def _infer_one(src: Path, pth_p: Path, idx_p: Path | None, s: dict[str, Any], out: Path) -> Path:
    res = _call_core(
        "run_infer_script",
        pitch=int(s["pitch"]), index_rate=float(s["index_rate"]), volume_envelope=float(s["volume"]), protect=float(s["protect"]),
        f0_method=str(s["f0_method"]), input_path=str(src), output_path=str(out), pth_path=str(pth_p), index_path=str(idx_p or ""),
        f0_autotune=bool(s["autotune"]), f0_autotune_strength=float(s["autotune_strength"]), proposed_pitch=bool(s["proposed"]),
        proposed_pitch_threshold=float(s["proposed_hz"]), export_format=str(s["export_format"]), embedder_model=str(s["embedder"]),
        embedder_model_custom=None, formant_shifting=bool(s["formant"]), formant_qfrency=float(s["formant_q"]),
        formant_timbre=float(s["formant_t"]), sid=0, cleanup_mode=str(s["cleanup"]).lower(), cleanup_strength=float(s["cleanup_strength"]),
    )
    final = Path(res[1]) if isinstance(res, tuple) and len(res) > 1 and res[1] else out.with_suffix("." + str(s["export_format"]).lower())
    if not final.is_file():
        raise gr.Error("The conversion finished without writing an output file. Check the console for the reason.")
    return final


def _resolve_voice(pth: str, index: str) -> tuple[Path, Path | None, str]:
    if not pth:
        raise gr.Error("Pick a voice model (.pth) first.")
    pth_p = _abs(pth)
    if not pth_p.is_file():
        raise gr.Error("That voice model file no longer exists. Press the refresh button.")
    idx_p = _abs(index) if index else None
    if idx_p is not None and not idx_p.is_file():
        raise gr.Error("That index file no longer exists. Press the refresh button.")
    return pth_p, idx_p, _weight_label(pth_p)


def convert_action(mode: str, pth: str, index: str, audio: Any, tts_text: str, tts_voice: str, tts_rate: float, *vals: Any):
    s = dict(zip(CONVERT_KEYS, vals))
    pth_p, idx_p, label = _resolve_voice(pth, index)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    tag = _safe_model_slug(label.split(" · ")[0])[:40]
    stamp = time.strftime("%Y%m%d-%H%M%S")
    t0 = time.time()
    if mode == "Text to speech":
        text = str(tts_text or "").strip()
        if not text:
            raise gr.Error("Type something to speak first.")
        tts_tmp = OUTPUT_DIR / f"tts_{stamp}.wav"
        out = OUTPUT_DIR / f"{tag}_tts_{stamp}.wav"
        res = _call_core(
            "run_tts_script", tts_file="", tts_text=text, tts_voice=str(tts_voice or "en-US-AndrewNeural"), tts_rate=int(tts_rate or 0),
            pitch=int(s["pitch"]), index_rate=float(s["index_rate"]), volume_envelope=float(s["volume"]), protect=float(s["protect"]),
            f0_method=str(s["f0_method"]), output_tts_path=str(tts_tmp), output_rvc_path=str(out), pth_path=str(pth_p),
            index_path=str(idx_p or ""), f0_autotune=bool(s["autotune"]), f0_autotune_strength=float(s["autotune_strength"]),
            proposed_pitch=bool(s["proposed"]), proposed_pitch_threshold=float(s["proposed_hz"]), export_format=str(s["export_format"]),
            embedder_model=str(s["embedder"]), embedder_model_custom=None, sid=0, formant_shifting=bool(s["formant"]),
            formant_qfrency=float(s["formant_q"]), formant_timbre=float(s["formant_t"]), cleanup_mode=str(s["cleanup"]).lower(),
            cleanup_strength=float(s["cleanup_strength"]),
        )
        final = Path(res[1]) if isinstance(res, tuple) and len(res) > 1 and res[1] else out.with_suffix("." + str(s["export_format"]).lower())
        tts_tmp.unlink(missing_ok=True)
        if not final.is_file():
            raise gr.Error("Text to speech failed. Edge TTS needs internet access; check the console for details.")
        source = "text to speech"
    else:
        if not audio:
            raise gr.Error("Upload or record a clip, or pick a free test voice.")
        src = Path(str(audio))
        out = OUTPUT_DIR / f"{_safe_model_slug(src.stem)[:40]}_{tag}_{stamp}.wav"
        final = _infer_one(src, pth_p, idx_p, s, out)
        source = src.name
    _remember(final, label, source)
    took = time.time() - t0
    return str(final), _status(f"Done in {took:.1f}s with <b>{_esc(label)}</b>{' + index' if idx_p else ' (no index)'}.", "ok"), recent_html()


def batch_action(files: Any, pth: str, index: str, *vals: Any, progress=gr.Progress()):
    s = dict(zip(CONVERT_KEYS, vals))
    files = [f for f in (files if isinstance(files, list) else [files]) if f]
    if not files:
        raise gr.Error("Add one or more audio files to convert.")
    pth_p, idx_p, label = _resolve_voice(pth, index)
    tag = _safe_model_slug(label.split(" · ")[0])[:40]
    stamp = time.strftime("%Y%m%d-%H%M%S")
    out_dir = OUTPUT_DIR / f"batch_{tag}_{stamp}"
    out_dir.mkdir(parents=True, exist_ok=True)
    done: list[Path] = []
    failed: list[str] = []
    for i, f in enumerate(files):
        src = Path(str(f if isinstance(f, str) else getattr(f, "name", "")))
        progress(i / len(files), desc=f"Converting {i + 1} of {len(files)}: {src.name}")
        try:
            done.append(_infer_one(src, pth_p, idx_p, s, out_dir / f"{_safe_model_slug(src.stem)[:60]}_{tag}.wav"))
        except Exception as exc:
            failed.append(f"{src.name}: {str(exc)[:120]}")
    if not done:
        raise gr.Error("None of the files could be converted. " + "; ".join(failed[:3]))
    zip_p = EXPORT_DIR / f"{out_dir.name}.zip"
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_p, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in done:
            zf.write(p, p.name)
    for p in done:
        _remember(p, label, "batch")
    items = "".join(
        f'<div class="nr-item"><div class="nr-item-main"><div class="nr-item-title">{_esc(p.name)}</div></div>'
        f'<audio controls preload="none" src="{_file_url(p)}"></audio>'
        f'<div class="nr-links"><a class="nr-link" href="{_file_url(p)}" download="{_esc(p.name)}">Download</a></div></div>'
        for p in done
    )
    fail_h = _status("Skipped: " + _esc("; ".join(failed)), "warn") if failed else ""
    head = (f'<div class="nr-item"><div class="nr-item-main"><div class="nr-item-title">{len(done)} converted file(s)</div>'
            f'<div class="nr-item-sub">{_esc(label)}</div></div><div class="nr-links">'
            f'<a class="nr-link primary" href="{_file_url(zip_p)}" download="{_esc(zip_p.name)}">Download all (.zip)</a></div></div>')
    return f'<div class="nr-list">{head}{items}</div>{fail_h}', recent_html()


# ==============================================================================
# MODELS
# ==============================================================================
def _model_row(name: str) -> dict[str, Any]:
    mdir = LOGS_DIR / name
    weights = _weights_on_disk(name)
    others = [p for p in mdir.glob("*.pth") if _is_inference_pth(p) and p not in weights]
    index = mdir / f"{name}.index"
    if not index.is_file():
        idx = [p for p in mdir.glob("*.index") if not p.name.lower().startswith("trained")]
        index = idx[0] if idx else None
    size = 0
    newest = 0.0
    for p in mdir.rglob("*"):
        try:
            if p.is_file():
                st = p.stat()
                size += st.st_size
                newest = max(newest, st.st_mtime)
        except OSError:
            continue
    m = _PTH_EPOCH_RE.search(weights[-1].name) if weights else None
    return {"name": name, "weights": weights + others, "latest_epoch": int(m.group(1)) if m else None, "index": index, "size": size,
            "mtime": newest, "has_ckpt": any(mdir.glob("G_*.pth"))}


def models_table_html() -> str:
    names = _list_models()
    if not names:
        return '<div class="nr-empty">No models yet. Train one on the Train tab or import a .pth/.zip below.</div>'
    rows = []
    for n in names:
        r = _model_row(n)
        latest = f"epoch {r['latest_epoch']}" if r["latest_epoch"] else ("no epoch info" if r["weights"] else "none yet")
        idx = '<span class="nr-badge hot">yes</span>' if r["index"] else '<span class="nr-badge">no</span>'
        rows.append(f'<tr><td><b style="color:var(--nr-text)">{_esc(n)}</b></td><td>{len(r["weights"])}</td><td>{_esc(latest)}</td>'
                    f'<td>{idx}</td><td>{_fmt_bytes(r["size"])}</td><td><span data-nr-clock="{r["mtime"]:.0f}">-</span></td></tr>')
    return (f'<table class="nr-table" data-nr-now="{time.time():.3f}"><thead><tr><th>Model</th><th>Voice files</th><th>Latest</th><th>Index</th><th>Size</th><th>Updated</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table>')


@_user_action
def model_files_html(name: str) -> str:
    if not name or not (LOGS_DIR / name).is_dir():
        return '<div class="nr-empty">Pick a model to see its files.</div>'
    r = _model_row(name)
    items = []
    if r["index"]:
        p = r["index"]
        items.append(f'<div class="nr-item"><div class="nr-item-main"><div class="nr-item-title">{_esc(p.name)}</div>'
                     f'<div class="nr-item-sub">Index · {_fmt_bytes(p.stat().st_size)}</div></div>'
                     f'<div class="nr-links"><a class="nr-link" href="{_file_url(p)}" download="{_esc(p.name)}">Download</a></div></div>')
    for p in reversed(r["weights"]):
        items.append(f'<div class="nr-item"><div class="nr-item-main"><div class="nr-item-title">{_esc(p.name)}</div>'
                     f'<div class="nr-item-sub">{_esc(_weight_label(p))} · {_fmt_bytes(p.stat().st_size)}</div></div>'
                     f'<div class="nr-links"><a class="nr-link" href="{_file_url(p)}" download="{_esc(p.name)}">Download</a></div></div>')
    if not items:
        items.append('<div class="nr-empty">This model has no voice files or index yet.</div>')
    note = '<div class="nr-note">Resume checkpoints (G_ and D_ files) stay on disk for continuing training and are not listed.</div>' if r["has_ckpt"] else ""
    return f'<div class="nr-list nr-scroll">{"".join(items)}</div>{note}'


@_user_action
def export_zip_action(name: str):
    if not name or not (LOGS_DIR / name).is_dir():
        raise gr.Error("Pick a model first.")
    r = _model_row(name)
    if not r["weights"]:
        raise gr.Error("This model has no voice files to export yet.")
    best = r["weights"][-1]
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    zip_p = EXPORT_DIR / f"{name}.zip"
    with zipfile.ZipFile(zip_p, "w", zipfile.ZIP_STORED) as zf:
        zf.write(best, best.name)
        if r["index"]:
            zf.write(r["index"], r["index"].name)
    return _status(f'Packed <b>{_esc(best.name)}</b>{" + index" if r["index"] else ""} ({_fmt_bytes(zip_p.stat().st_size)}). '
                   f'<a class="nr-link primary" style="margin-left:8px" href="{_file_url(zip_p)}" download="{_esc(zip_p.name)}">Download {_esc(zip_p.name)}</a>', "ok")


@_user_action
def import_model_action(files: Any, name: str):
    files = [f for f in (files if isinstance(files, list) else [files]) if f]
    if not files:
        raise gr.Error("Choose a .pth, .index or .zip file to import.")
    paths = [Path(str(f if isinstance(f, str) else getattr(f, "name", ""))) for f in files]
    guess = next((p.stem for p in paths if p.suffix.lower() in (".pth", ".zip")), paths[0].stem)
    target = _safe_model_slug(str(name or "").strip() or re.sub(r"_\d+e(_\d+s)?$", "", guess))
    dest = LOGS_DIR / target
    dest.mkdir(parents=True, exist_ok=True)
    added = []
    for p in paths:
        ext = p.suffix.lower()
        if ext in (".pth", ".index"):
            shutil.copyfile(p, dest / p.name)
            added.append(p.name)
        elif ext == ".zip":
            try:
                with zipfile.ZipFile(p) as zf:
                    for member in zf.infolist():
                        base = Path(member.filename).name
                        if member.is_dir() or not base.lower().endswith((".pth", ".index")):
                            continue
                        with zf.open(member) as fin, (dest / base).open("wb") as fout:
                            shutil.copyfileobj(fin, fout, 1 << 20)
                        added.append(base)
            except zipfile.BadZipFile:
                continue
    _drop_cache("weights", "indexes")
    if not added:
        raise gr.Error("No .pth or .index files were found in the upload.")
    gr.Info(f"Imported {len(added)} file(s) into {target}")
    return _status(f"Imported {len(added)} file(s) into <b>{_esc(target)}</b>: {_esc(', '.join(added))}", "ok"), models_table_html(), gr.update(choices=_list_models(), value=target)


@_user_action
def download_link_action(url: str, progress=gr.Progress()):
    url = str(url or "").strip()
    if not url.startswith(("http://", "https://")):
        raise gr.Error("Paste a full link (Hugging Face, Google Drive, or a direct .zip/.pth URL).")
    progress(0.1, desc="Downloading with Applio")
    before = set(_list_models())
    try:
        res = subprocess.run([PY, "-u", "core.py", "download", "--model-link", url], cwd=now_dir, capture_output=True, text=True,
                             timeout=3600, env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        out = (res.stdout or "") + (res.stderr or "")
    except subprocess.TimeoutExpired:
        raise gr.Error("The download took longer than an hour and was stopped.")
    _drop_cache("weights", "indexes")
    new = sorted(set(_list_models()) - before)
    ok = "successfully" in out and res.returncode == 0
    tail = _esc("\n".join(_clean_log_lines(out, 6)))
    if not ok:
        return _status(f"Download failed.<br><code style='white-space:pre-wrap'>{tail}</code>", "bad"), models_table_html(), gr.skip()
    gr.Info("Model downloaded")
    where = f" into <b>{_esc(', '.join(new))}</b>" if new else ""
    return _status(f"Downloaded{where}. It is now available on the Convert tab.", "ok"), models_table_html(), gr.update(choices=_list_models(), value=new[0] if new else None)


@_user_action
def delete_model_action(name: str, confirm: bool):
    if not name or not (LOGS_DIR / name).is_dir():
        raise gr.Error("Pick a model to delete.")
    if not confirm:
        raise gr.Error("Tick the confirmation box first. Deleting cannot be undone.")
    job = _job()
    if job.get("alive") and job.get("model_name") == name:
        raise gr.Error("This model is training right now. Stop the job first.")
    shutil.rmtree(LOGS_DIR / name, ignore_errors=True)
    _drop_cache()
    gr.Info(f"Deleted {name}")
    return _status(f"Deleted <b>{_esc(name)}</b>.", "warn"), models_table_html(), gr.update(choices=_list_models(), value=None), False


@_user_action
def inspect_action(pth: str) -> str:
    if not pth:
        return '<div class="nr-empty">Pick a voice file to inspect.</div>'
    p = _abs(pth)
    meta = _pth_meta(p)
    if meta.get("error"):
        return _status(_esc(meta["error"]), "bad")
    sr = meta.get("sr")
    sr_txt = f"{int(sr) // 1000}k" if isinstance(sr, int) or (isinstance(sr, str) and sr.isdigit()) else (str(sr) if sr else "-")
    cells = [
        ("Model name", meta.get("model_name") or "-"), ("Epoch", meta.get("epoch") or "-"),
        ("Steps", f"{int(meta['step']):,}" if isinstance(meta.get("step"), int) else "-"), ("Sample rate", sr_txt),
        ("Version", meta.get("version") or "-"), ("Vocoder", meta.get("vocoder") or "HiFi-GAN"),
        ("Pitch guidance", "yes" if meta.get("f0") in (1, True, "1") else ("no" if meta.get("f0") in (0, False, "0") else "-")),
        ("Embedder", meta.get("embedder_model") or "contentvec (assumed)"), ("Author", meta.get("author") or "-"),
        ("Created", str(meta.get("creation_date") or "-")[:19].replace("T", " ")),
        ("Dataset length", f"{float(meta['dataset_length']):.0f}s" if isinstance(meta.get("dataset_length"), (int, float)) else "-"),
        ("Parameters", f"{meta.get('params', 0) / 1e6:.1f}M · {meta.get('dtype') or '-'}"), ("File size", _fmt_bytes(p.stat().st_size)),
        ("Weights look healthy", "yes" if meta.get("finite") else "NaN/Inf found"),
    ]
    grid = "".join(_stat(k, _esc(v)) for k, v in cells)
    warn = _status("This is a training checkpoint (G_ file), not an inference export.", "warn") if meta.get("is_training_ckpt") else ""
    return f'<div class="nr-kv">{grid}</div>{warn}'


@_user_action
def blend_action(name: str, a: str, b: str, ratio: float):
    name = _safe_model_slug(str(name or "").strip()) if str(name or "").strip() else ""
    if not name:
        raise gr.Error("Name the blended model.")
    if not a or not b:
        raise gr.Error("Pick two voice models to blend.")
    if a == b:
        raise gr.Error("Pick two different voice models.")
    res = _call_core("run_model_blender_script", model_name=name, pth_path_1=str(_abs(a)), pth_path_2=str(_abs(b)), ratio=float(ratio))
    out = Path(res[1]) if isinstance(res, tuple) and len(res) > 1 and res[1] else LOGS_DIR / f"{name}.pth"
    if not out.is_file():
        return _status(f"Blending failed: {_esc(res[0] if isinstance(res, tuple) else res)}", "bad"), gr.skip()
    dest_dir = LOGS_DIR / name
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / f"{name}.pth"
    if out.resolve() != dest.resolve():
        shutil.move(str(out), dest)
    _drop_cache("weights", "indexes")
    gr.Info(f"Blended model saved as {name}")
    return _status(f"Saved <b>{_esc(name)}</b> ({float(ratio):.2f} / {1 - float(ratio):.2f}). Pick it on the Convert tab.", "ok"), models_table_html()


def pretrain_library_html() -> str:
    files = _custom_pretrain_files()
    if not files:
        return '<div class="nr-empty">No custom pretrained weights downloaded yet. They are fetched automatically when training starts.</div>'
    rows = "".join(f'<tr><td>{_esc(Path(f).parent.parent.name if Path(f).parent.name.endswith("k") else Path(f).parent.name)}</td>'
                   f'<td>{_esc(Path(f).name)}</td><td>{_fmt_bytes(_abs(f).stat().st_size)}</td></tr>' for f in files)
    return f'<table class="nr-table"><thead><tr><th>Set</th><th>File</th><th>Size</th></tr></thead><tbody>{rows}</tbody></table>'


@_user_action
def download_pretrain_action(name: str, sample_rate: Any, progress=gr.Progress()):
    try:
        sr = int(sample_rate)
    except (TypeError, ValueError):
        sr = 32000
    src = _pretrain_sources(sr, "HiFi-GAN").get(str(name or ""))
    if not src:
        raise gr.Error(f"{name} has no {sr // 1000}k weights.")
    for i, role in enumerate(("G", "D")):
        dst = _existing_pretrain(_pretrain_dest(name, sr, src[role]))
        progress(0.1 + 0.45 * i, desc=f"Downloading {name} {role}")
        if not _rn_download(f"{name} {role}", src[role], dst):
            raise gr.Error(f"Could not download the {role} file for {name}.")
    gr.Info(f"{name} {sr // 1000}k is ready")
    return _status(f"<b>{_esc(name)}</b> {sr // 1000}k is downloaded. Select it under Pretrained on the Train tab.", "ok"), pretrain_library_html()


def catalog_names(sample_rate: Any) -> Any:
    try:
        sr = int(sample_rate)
    except (TypeError, ValueError):
        sr = 32000
    names = list(_pretrain_sources(sr, "HiFi-GAN"))
    return gr.update(choices=names, value=names[0] if names else None)


# ==============================================================================
# DIAGNOSTICS ENGINE - measured data only
#   * per-step TensorBoard scalars read straight from logs/<model>/events.out.tfevents.*
#   * saved checkpoints on disk (<model>_<N>e_<S>s.pth)
#   * trainer stdout (epoch/step pairs + lowest_value)
#   * real dataset audio measurements (loudness, noise floor, clipping, bandwidth, outliers)
#   * per-epoch listening feedback stored beside the model
# Nothing here estimates a metric that was not logged: missing data is reported as missing.
# ==============================================================================
import bisect
import struct
import threading

NRD_MIN_POINTS = 6            # fewer per-epoch loss points than this -> no statistical verdict
NRD_MIN_EPOCHS_VERDICT = 10   # fewer completed epochs than this -> "too early to judge"
NRD_REL_FLOOR = 0.005         # two checkpoints closer than 0.5% mel are never "different"
NRD_REBOUND_REL = 0.01        # tail must sit >= 1% (and > 3 SE) above the minimum to count as rebound
NRD_GAIN_LEFT_PCT = 5.0       # a new low must beat the previous one by >= 5% of the total mel improvement
NRD_T_CRIT = 2.5              # |t| needed to call a tail trend real
NRD_GAN_D_DROP = 0.08         # D loss must fall >= 8% over the tail window ...
NRD_GAN_G_RISE = 0.03         # ... while G total rises >= 3% ...
NRD_GAN_G_ADV_RISE = 0.08     # ... or G adversarial rises >= 8% to count as D winning
NRD_SPIKE_FACTOR = 1.5        # grad spike: > 1.5x rolling median ...
NRD_SPIKE_Z = 4.0             # ... and > 4 robust sigmas
NRD_MEL_CLAMP = 75.0          # trainer clamps logged mel at 75 -> saturated
NRD_SMALL_DATASET_MIN = 10.0  # minutes of audio around which memorization becomes the main risk
NRD_SMALL_RAMP = 5.0          # the pick leans from the middle (15 min and up) to the earliest (5 min and less)
NRD_AVG_WINDOW = 50           # Applio's loss_avg_50 / grad_avg_50 tags average the last 50 batches
NRD_PICK_MIN_SAMPLES = 2 * NRD_MIN_POINTS  # an averaged tag needs this many samples to be preferred
NRD_SLICE_OVERLAP_S = 0.3     # Applio's Automatic slicing overlap, and NoRegretsRVC's Simple default

NRD_TAGS: dict[str, tuple[str, ...]] = {
    "mel": ("loss_avg_50/g/mel", "loss/g/mel", "loss_avg_50/g/mel_ms", "loss/g/mel_ms"),
    "kl": ("loss_avg_50/g/kl", "loss/g/kl"),
    "fm": ("loss_avg_50/g/fm", "loss/g/fm"),
    "g_total": ("loss_avg_50/g/total", "loss/g/total"),
    "g_adv": ("loss_avg_50/g/adv", "loss/g/adv"),
    "d_total": ("loss_avg_50/d/adv", "loss/d/adv", "loss_avg_50/d/total", "loss/d/total"),
    "grad_g": ("grad_avg_50/norm_g", "grad/norm_g"),
    "grad_d": ("grad_avg_50/norm_d", "grad/norm_d"),
}
NRD_TAG_REGEX: dict[str, str] = {
    "mel": r"(?:^|[/_])mel(?:_ms|_loss)?$",
    "kl": r"(?:^|[/_])kl(?:_loss)?$",
    "fm": r"(?:^|[/_])fm(?:_loss)?$",
    "g_total": r"(?:^|/)loss[/_]g[/_]total$|(?:^|[/_])gen(?:erator)?_loss$",
    "g_adv": r"(?:^|/)loss[/_]g[/_]adv$",
    "d_total": r"(?:^|/)loss[/_]d[/_](?:total|adv)$|(?:^|[/_])disc(?:riminator)?_loss$",
    "grad_g": r"grad.*norm_?g$",
    "grad_d": r"grad.*norm_?d$",
}
NRD_LABELS = {
    "mel": "Mel Reconstruction",
    "kl": "KL Divergence",
    "fm": "Feature Matching",
    "g_total": "Generator Total",
    "g_adv": "Generator Adversarial",
    "d_total": "Discriminator Loss",
    "grad_g": "Generator Grad Norm",
    "grad_d": "Discriminator Grad Norm",
}
NRD_INLINE_KEYS = {
    "mel": ("mel", "loss_mel", "mel_loss", "loss/g/mel"),
    "kl": ("kl", "kl_loss", "loss_kl", "loss/g/kl"),
    "fm": ("fm", "fm_loss", "loss_fm", "loss/g/fm"),
    "g_total": ("g_total", "gen_loss", "loss_gen_all", "loss/g/total"),
    "g_adv": ("g_adv", "loss_gen", "adv_loss", "loss/g/adv"),
    "d_total": ("d_total", "disc_loss", "loss_disc", "loss/d/adv", "loss/d/total"),
    "grad_g": ("grad_norm_g", "grad_norm", "grad/norm_g"),
    "grad_d": ("grad_norm_d", "grad/norm_d"),
}


# ------------------------------------------------------------------------------
# Pure-python TensorBoard event reader (no tensorboard / protobuf dependency)
# ------------------------------------------------------------------------------
def _nrd_pb_varint(buf: bytes, pos: int) -> tuple[int, int]:
    result = 0
    shift = 0
    while True:
        b = buf[pos]
        pos += 1
        result |= (b & 0x7F) << shift
        if not b & 0x80:
            return result, pos
        shift += 7
        if shift > 70:
            raise ValueError("varint too long")


def _nrd_pb_fields(buf: bytes):
    pos = 0
    end = len(buf)
    while pos < end:
        key, pos = _nrd_pb_varint(buf, pos)
        fno, wt = key >> 3, key & 7
        if wt == 0:
            val, pos = _nrd_pb_varint(buf, pos)
        elif wt == 1:
            val = buf[pos:pos + 8]
            pos += 8
        elif wt == 2:
            ln, pos = _nrd_pb_varint(buf, pos)
            val = buf[pos:pos + ln]
            pos += ln
        elif wt == 5:
            val = buf[pos:pos + 4]
            pos += 4
        else:
            raise ValueError("unsupported wire type")
        yield fno, wt, val


def _nrd_tensor_scalar(buf: bytes) -> float | None:
    dtype = None
    content = None
    fval = None
    for f, w, v in _nrd_pb_fields(buf):
        if f == 1 and w == 0:
            dtype = v
        elif f == 4 and w == 2:
            content = v
        elif f == 5:
            if w == 2 and len(v) >= 4:
                fval = struct.unpack("<f", v[:4])[0]
            elif w == 5 and len(v) == 4:
                fval = struct.unpack("<f", v)[0]
        elif f == 6:
            if w == 2 and len(v) >= 8:
                fval = struct.unpack("<d", v[:8])[0]
            elif w == 1 and len(v) == 8:
                fval = struct.unpack("<d", v)[0]
    if fval is not None:
        return float(fval)
    if content:
        if dtype == 1 and len(content) >= 4:
            return float(struct.unpack("<f", content[:4])[0])
        if dtype == 2 and len(content) >= 8:
            return float(struct.unpack("<d", content[:8])[0])
    return None


def _nrd_parse_event(data: bytes) -> tuple[float, int, list[tuple[str, float]]]:
    wall = 0.0
    step = 0
    summary = None
    for fno, wt, val in _nrd_pb_fields(data):
        if fno == 1 and wt == 1:
            wall = struct.unpack("<d", val)[0]
        elif fno == 2 and wt == 0:
            step = int(val)
        elif fno == 5 and wt == 2:
            summary = val
    out: list[tuple[str, float]] = []
    if summary:
        for fno, wt, val in _nrd_pb_fields(summary):
            if fno != 1 or wt != 2:
                continue
            tag = None
            sval = None
            for f2, w2, v2 in _nrd_pb_fields(val):
                if f2 == 1 and w2 == 2:
                    tag = v2.decode("utf-8", errors="replace")
                elif f2 == 2 and w2 == 5 and len(v2) == 4:
                    sval = struct.unpack("<f", v2)[0]
                elif f2 == 8 and w2 == 2 and sval is None:
                    sval = _nrd_tensor_scalar(v2)
            if tag is not None and sval is not None:
                out.append((tag, float(sval)))
    return wall, step, out


def _nrd_read_event_file(path: Path, offset: int) -> tuple[list[tuple[int, float, str, float]], int]:
    rows: list[tuple[int, float, str, float]] = []
    try:
        with open(path, "rb") as fh:
            fh.seek(offset)
            data = fh.read()
    except OSError:
        return rows, offset
    pos = 0
    total = len(data)
    while pos + 12 <= total:
        (ln,) = struct.unpack_from("<Q", data, pos)
        end = pos + 12 + ln + 4
        if ln > (1 << 26) or end > total:
            break  # partial trailing record (file still being written) or corruption: retry next refresh
        rec = data[pos + 12:pos + 12 + ln]
        pos = end
        try:
            wall, step, vals = _nrd_parse_event(rec)
        except Exception:
            continue
        for tag, v in vals:
            rows.append((step, wall, tag, v))
    return rows, offset + pos


_NRD_TB_CACHE: dict[str, dict[str, Any]] = {}
_NRD_TB_LOCK = threading.Lock()


def _nrd_load_scalars(model_dir: Path) -> tuple[dict[str, list[tuple[int, float]]], int]:
    """Return ({tag: [(step, value), ...]}, number_of_event_files). Incremental: only new bytes are parsed."""
    files: list[Path] = []
    try:
        files = sorted((p for p in model_dir.rglob("events.out.tfevents.*") if p.is_file()), key=lambda p: (p.stat().st_mtime, p.name))
    except OSError:
        files = []
    merged: dict[str, dict[int, tuple[float, float]]] = {}
    for fp in files:
        key = str(fp)
        try:
            size = fp.stat().st_size
        except OSError:
            continue
        with _NRD_TB_LOCK:
            ent = _NRD_TB_CACHE.get(key)
            if ent is None or size < ent["offset"]:
                ent = {"offset": 0, "rows": []}
            if size > ent["offset"]:
                new_rows, new_off = _nrd_read_event_file(fp, ent["offset"])
                ent["rows"].extend(new_rows)
                ent["offset"] = new_off
            _NRD_TB_CACHE[key] = ent
            rows = list(ent["rows"])
        for step, wall, tag, val in rows:
            bucket = merged.setdefault(tag, {})
            cur = bucket.get(step)
            if cur is None or wall >= cur[0]:
                bucket[step] = (wall, val)
    out = {tag: sorted((s, wv[1]) for s, wv in d.items()) for tag, d in merged.items()}
    return out, len(files)


def _nrd_pick_series(scalars: dict[str, list[tuple[int, float]]]) -> tuple[dict[str, list[tuple[int, float]]], dict[str, str]]:
    picked: dict[str, list[tuple[int, float]]] = {}
    tag_map: dict[str, str] = {}
    for key, exact in NRD_TAGS.items():
        have = [t for t in exact if scalars.get(t)]
        tag = next((t for t in have if len(scalars[t]) >= NRD_PICK_MIN_SAMPLES), None)
        if tag is None and have:
            tag = max(have, key=lambda t: len(scalars[t]))
        if tag is None:
            rx = re.compile(NRD_TAG_REGEX[key], re.IGNORECASE)
            tag = next((t for t in sorted(scalars) if scalars[t] and rx.search(t) and "/val" not in t.lower()), None)
        if tag is not None:
            picked[key] = scalars[tag]
            tag_map[key] = tag
    return picked, tag_map


# ------------------------------------------------------------------------------
# stdout / checkpoint discovery
# ------------------------------------------------------------------------------
_NRD_EPOCH_LINE_RE = re.compile(r"epoch=(\d+)\s*\|\s*step=(\d+)", re.IGNORECASE)
_NRD_LOWEST_RE = re.compile(r"lowest_value=([0-9.]+)(?:\s*\(epoch\s+(\d+)(?:\s+and\s+step\s+(\d+))?\))?", re.IGNORECASE)
_NRD_SPEED_RE = re.compile(r"training_speed=(\d+):(\d{2}):(\d{2})", re.IGNORECASE)
_NRD_CKPT_RE = re.compile(r"_(\d+)e(?:_(\d+)s)?(_best_epoch)?\.pth$", re.IGNORECASE)
_NRD_RESUME_RE = re.compile(r"^(?:[GD]_\d+|f0[GD]\d+k?)\.pth$", re.IGNORECASE)


def _nrd_inline_metric(line: str, names: tuple[str, ...]) -> float | None:
    for nm in names:
        m = re.search(r"(?:^|[\s|,])" + re.escape(nm) + r"\s*[=:]\s*(-?[0-9]+(?:\.[0-9]+)?(?:e-?[0-9]+)?)", line, re.IGNORECASE)
        if m:
            try:
                return float(m.group(1))
            except ValueError:
                return None
    return None


def _nrd_parse_stdout(text: str) -> list[dict[str, Any]]:
    """Epoch summary lines only (progress-bar lines are skipped). Later duplicates of an epoch win (resumed runs)."""
    if not text:
        return []
    raw = text
    try:
        nb = json.loads(text)
        if isinstance(nb, dict) and isinstance(nb.get("cells"), list):
            chunks: list[str] = []
            for cell in nb["cells"]:
                for out in cell.get("outputs", []):
                    val = out.get("text")
                    if isinstance(val, list):
                        chunks.append("".join(str(x) for x in val))
                    elif isinstance(val, str):
                        chunks.append(val)
            if chunks:
                raw = "\n".join(chunks)
    except Exception:
        pass
    by_epoch: dict[int, dict[str, Any]] = {}
    for ln in _collapse_cr_text(raw).splitlines():
        m = _NRD_EPOCH_LINE_RE.search(ln)
        if not m or "%|" in ln:
            continue
        lm = _NRD_LOWEST_RE.search(ln)
        sm = _NRD_SPEED_RE.search(ln)
        inline = {k: _nrd_inline_metric(ln, names) for k, names in NRD_INLINE_KEYS.items()}
        if not lm and not sm and all(v is None for v in inline.values()):
            continue
        ep = int(m.group(1))
        by_epoch[ep] = {
            "epoch": ep,
            "step": int(m.group(2)),
            "speed_sec": (int(sm.group(1)) * 3600 + int(sm.group(2)) * 60 + int(sm.group(3))) if sm else None,
            "lowest": float(lm.group(1)) if lm else None,
            "lowest_epoch": int(lm.group(2)) if (lm and lm.group(2)) else None,
            "lowest_step": int(lm.group(3)) if (lm and lm.group(3)) else None,
            "inline": {k: v for k, v in inline.items() if v is not None},
        }
    return [by_epoch[k] for k in sorted(by_epoch)]


def _nrd_read_stdout_file(path: Path, max_bytes: int = 24 * 1024 * 1024) -> str:
    try:
        size = path.stat().st_size
        if size <= 0:
            return ""
        with path.open("rb") as fh:
            if size > max_bytes:
                fh.seek(size - max_bytes)
            raw = fh.read()
        text = raw.decode("utf-8", errors="replace")
        if size > max_bytes and "\n" in text:
            text = text.split("\n", 1)[1]
        return text
    except OSError:
        return ""


def _nrd_list_checkpoints(model_dir: Path | None) -> list[dict[str, Any]]:
    """Exported inference checkpoints actually present on disk, one per epoch (G_/D_ resume states excluded)."""
    if model_dir is None or not model_dir.is_dir():
        return []
    by_epoch: dict[int, dict[str, Any]] = {}
    try:
        entries = list(model_dir.glob("*.pth"))
    except OSError:
        return []
    for p in entries:
        if _NRD_RESUME_RE.match(p.name):
            continue
        m = _NRD_CKPT_RE.search(p.name)
        if not m:
            continue
        try:
            if not p.is_file() or p.stat().st_size < 4096:
                continue
        except OSError:
            continue
        ep = int(m.group(1))
        rec = {
            "epoch": ep,
            "step": int(m.group(2)) if m.group(2) else None,
            "name": p.name,
            "path": str(p),
            "exists": True,
            "best_flag": bool(m.group(3)),
        }
        prev = by_epoch.get(ep)
        if prev is None or (prev["best_flag"] and not rec["best_flag"]):
            by_epoch[ep] = rec
    return [by_epoch[k] for k in sorted(by_epoch)]


def _nrd_make_epoch_mapper(pairs: dict[int, int]):
    """steps -> fractional epoch using real (epoch, step) pairs from the log and checkpoint names."""
    items = sorted((s, e) for e, s in pairs.items() if s and e)
    if not items:
        return None
    steps = [0] + [s for s, _ in items]
    eps = [0] + [e for _, e in items]
    for i in range(1, len(steps)):
        if steps[i] <= steps[i - 1]:
            steps[i] = steps[i - 1] + 1
            eps[i] = max(eps[i], eps[i - 1])

    def mapper(step: float) -> float:
        if step <= 0:
            return 0.0
        i = bisect.bisect_left(steps, step)
        if i >= len(steps):
            d_s = steps[-1] - steps[-2]
            d_e = eps[-1] - eps[-2]
            return eps[-1] + (step - steps[-1]) * (d_e / d_s if d_s > 0 else 0.0)
        if steps[i] == step:
            return float(eps[i])
        d_s = steps[i] - steps[i - 1]
        return eps[i - 1] + (step - steps[i - 1]) * ((eps[i] - eps[i - 1]) / d_s if d_s > 0 else 0.0)

    return mapper


# ------------------------------------------------------------------------------
# statistics helpers
# ------------------------------------------------------------------------------
def _nrd_mean(v: list[float]) -> float:
    return sum(v) / len(v)


def _nrd_median(v: list[float]) -> float:
    s = sorted(v)
    n = len(s)
    return s[n // 2] if n % 2 else 0.5 * (s[n // 2 - 1] + s[n // 2])


def _nrd_robust_sigma(v: list[float]) -> float:
    if len(v) < 3:
        return 0.0
    m = _nrd_median(v)
    return 1.4826 * _nrd_median([abs(x - m) for x in v])


def _nrd_ols(xs: list[float], ys: list[float]) -> tuple[float, float, float]:
    """slope, intercept, t-stat of the slope."""
    n = len(xs)
    if n < 3:
        return 0.0, (ys[0] if ys else 0.0), 0.0
    mx = _nrd_mean(xs)
    my = _nrd_mean(ys)
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx <= 0:
        return 0.0, my, 0.0
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    icpt = my - slope * mx
    ss = sum((y - (icpt + slope * x)) ** 2 for x, y in zip(xs, ys))
    se2 = (ss / (n - 2)) / sxx
    if se2 <= 1e-18:
        return slope, icpt, (math.copysign(99.0, slope) if abs(slope) > 1e-12 else 0.0)
    return slope, icpt, slope / math.sqrt(se2)


def _nrd_interp(xs: list[float], ys: list[float], x: float) -> float:
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    i = bisect.bisect_left(xs, x)
    if xs[i] == x:
        return ys[i]
    f = (x - xs[i - 1]) / (xs[i] - xs[i - 1])
    return ys[i - 1] + f * (ys[i] - ys[i - 1])


def _nrd_smooth(ys: list[float]) -> tuple[list[float], float, float, int]:
    """Centered moving average. Returns (smooth, sigma_per_epoch, se_of_smooth, window)."""
    n = len(ys)
    h = 0 if n < 5 else max(1, min(4, n // 12))
    sm = [_nrd_mean(ys[max(0, i - h):i + h + 1]) for i in range(n)]
    w = 2 * h + 1
    if n >= 6:
        diffs = [ys[i + 1] - ys[i] for i in range(n - 1)]
        sigma = _nrd_robust_sigma(diffs) / math.sqrt(2.0)
    else:
        sigma = 0.0
    return sm, sigma, sigma / math.sqrt(w), w


def _nrd_bucket_epochs(samples: list[tuple[int, float]], mapper, max_epoch: int) -> tuple[list[tuple[int, float, int]], int, int]:
    """TensorBoard samples -> per-epoch means. Returns ([(epoch, mean, n)], nonfinite_count, saturated_count)."""
    buckets: dict[int, list[float]] = {}
    bad = 0
    sat = 0
    for step, v in samples:
        if not math.isfinite(v):
            bad += 1
            continue
        ep = int(math.ceil(mapper(step) - 1e-9))
        if ep < 1 or ep > max_epoch:
            continue
        if v >= NRD_MEL_CLAMP:
            sat += 1
        buckets.setdefault(ep, []).append(v)
    return [(e, _nrd_mean(vs), len(vs)) for e, vs in sorted(buckets.items())], bad, sat


def _nrd_trend(epochs: list[int], vals: list[float], window: int) -> dict[str, float] | None:
    """Linear trend over the last `window` per-epoch points: relative change (fit end vs fit start) and t-stat."""
    if len(vals) < max(4, window // 2):
        return None
    xs = [float(e) for e in epochs[-window:]]
    ys = vals[-window:]
    if len(xs) < 4:
        return None
    slope, icpt, t = _nrd_ols(xs, ys)
    y0 = icpt + slope * xs[0]
    y1 = icpt + slope * xs[-1]
    base = abs(y0) if abs(y0) > 1e-9 else 1e-9
    return {"rel": (y1 - y0) / base, "t": t, "start": y0, "end": y1}


# ------------------------------------------------------------------------------
# Dataset audio profiler - measures the real sliced clips the model trains on
# ------------------------------------------------------------------------------
NRD_DS_SAMPLE_CLIPS = 240
NRD_DS_BW_DROP_DB = 70.0     # bandwidth = highest frequency within 70 dB of the speech-band level
NRD_DS_CLIP_LEVEL = 0.999
NRD_DS_PROFILE_VERSION = 3
_NRD_SLICE_NAME_RE = re.compile(r"^(.+)_(\d+)$")


def _nrd_wav_header(path: Path) -> dict[str, Any] | None:
    try:
        with open(path, "rb") as fh:
            head = fh.read(4096)
        fsize = path.stat().st_size
    except OSError:
        return None
    if len(head) < 44 or head[:4] != b"RIFF" or head[8:12] != b"WAVE":
        return None
    pos = 12
    fmt = None
    sub_tag = None
    data_size = None
    data_off = 0
    while pos + 8 <= len(head):
        cid = head[pos:pos + 4]
        size = struct.unpack_from("<I", head, pos + 4)[0]
        if cid == b"fmt " and pos + 24 <= len(head):
            fmt = struct.unpack_from("<HHIIHH", head, pos + 8)
            if fmt[0] == 0xFFFE and size >= 26 and pos + 34 <= len(head):
                sub_tag = struct.unpack_from("<H", head, pos + 32)[0]
        elif cid == b"data":
            data_off = pos + 8
            data_size = size if (size and pos + 8 + size <= fsize) else max(0, fsize - (pos + 8))
            break
        pos += 8 + size + (size & 1)
    if not fmt or data_size is None:
        return None
    tag, ch, sr, _br, _ba, bits = fmt
    if ch <= 0 or sr <= 0 or bits <= 0:
        return None
    return {"sr": int(sr), "channels": int(ch), "bits": int(bits), "tag": int(sub_tag if sub_tag is not None else tag),
            "seconds": data_size / (ch * (bits / 8.0)) / sr, "offset": data_off, "frames": int(data_size // max(1, ch * bits // 8))}


def _nrd_read_frames(path: Path, hdr: dict[str, Any], start: int, count: int):
    import numpy as np

    dt = {(3, 32): "<f4", (3, 64): "<f8", (1, 16): "<i2", (1, 32): "<i4"}.get((hdr["tag"], hdr["bits"]))
    if dt is None or count <= 0 or start < 0:
        return None
    fb = hdr["channels"] * hdr["bits"] // 8
    try:
        with open(path, "rb") as fh:
            fh.seek(hdr["offset"] + start * fb)
            raw = fh.read(count * fb)
    except OSError:
        return None
    a = np.frombuffer(raw[: (len(raw) // fb) * fb], dtype=dt).astype(np.float64)
    if hdr["channels"] > 1:
        a = a.reshape(-1, hdr["channels"]).mean(axis=1)
    return a


def _nrd_slice_overlaps(sdir: Path, heads: dict[str, dict[str, Any]], cut: str, overlap_hint: float) -> tuple[float, int, int, int]:
    import numpy as np

    groups: dict[str, list[tuple[int, str]]] = {}
    for name in heads:
        m = _NRD_SLICE_NAME_RE.match(Path(name).stem)
        if m:
            groups.setdefault(m.group(1), []).append((int(m.group(2)), name))
        else:
            groups.setdefault(Path(name).stem, []).append((0, name))
    if cut == "Skip":
        return 0.0, 0, 0, len(groups)
    cands_s = []
    for v in (overlap_hint, NRD_SLICE_OVERLAP_S, 0.2, 0.4, 0.5, 0.1):
        if v and v > 0 and round(v, 3) not in cands_s:
            cands_s.append(round(v, 3))
    tol = 2
    total = 0.0
    matched = 0
    pairs = 0
    for items in groups.values():
        items.sort()
        for (ia, na), (ib, nb) in zip(items, items[1:]):
            if ib != ia + 1:
                continue
            ha, hb = heads[na], heads[nb]
            if ha["sr"] != hb["sr"]:
                continue
            pairs += 1
            sr = ha["sr"]
            lens = [int(round(sr * c)) for c in cands_s]
            want = max(lens) + tol
            ta = _nrd_read_frames(sdir / na, ha, max(0, ha["frames"] - want), want)
            hb_ = _nrd_read_frames(sdir / nb, hb, 0, want)
            if ta is None or hb_ is None:
                if cut == "Simple":
                    total += overlap_hint or NRD_SLICE_OVERLAP_S
                    matched += 1
                continue
            hit = 0
            for L in lens:
                for off in (0, -1, 1, -2, 2):
                    n = L + off
                    if n < 64 or n > ta.size or n > hb_.size:
                        continue
                    x = ta[-n:]
                    y = hb_[:n]
                    ex = float(np.dot(x, x))
                    ey = float(np.dot(y, y))
                    if ex < 1e-12 * n and ey < 1e-12 * n:
                        hit = n if cut == "Simple" else 0
                        break
                    if ex > 0 and ey > 0 and float(np.dot(x, y)) / math.sqrt(ex * ey) > 0.995:
                        hit = n
                        break
                if hit:
                    break
            if hit:
                total += hit / float(sr)
                matched += 1
    return total, matched, pairs, len(groups)


def _nrd_load_wav(path: Path):
    import numpy as np

    data = None
    sr = 0
    try:
        import soundfile as sf  # type: ignore

        data, sr = sf.read(str(path), dtype="float32", always_2d=False)
    except Exception:
        data = None
    if data is None:
        try:
            from scipy.io import wavfile  # type: ignore

            sr, raw = wavfile.read(str(path))
            if raw.dtype.kind == "i":
                data = raw.astype(np.float32) / float(np.iinfo(raw.dtype).max + 1)
            elif raw.dtype.kind == "u":
                data = (raw.astype(np.float32) - 128.0) / 128.0
            else:
                data = raw.astype(np.float32)
        except Exception:
            return None, 0
    data = np.asarray(data, dtype=np.float32)
    if data.ndim > 1:
        data = data.mean(axis=1)
    return data, int(sr)


def _nrd_analyze_clip(x, sr: int, band_edges):
    import numpy as np

    n = int(x.size)
    frame = max(256, int(sr * 0.025))
    nfr = n // frame
    if nfr < 6:
        return None
    x = np.nan_to_num(x, nan=0.0, posinf=0.0, neginf=0.0)
    fr = x[: nfr * frame].reshape(nfr, frame).astype(np.float64)
    rms = np.sqrt(np.mean(fr * fr, axis=1))
    db = 20.0 * np.log10(rms + 1e-9)
    p10, p50, p90 = (float(v) for v in np.percentile(db, [10, 50, 90]))
    nfft = 2048
    spec = None
    if n >= nfft * 2:
        hop = nfft // 2
        nst = 1 + (n - nfft) // hop
        idx = np.arange(nfft)[None, :] + hop * np.arange(nst)[:, None]
        seg = x[idx].astype(np.float64) * np.hanning(nfft)[None, :]
        pw = np.abs(np.fft.rfft(seg, axis=1)) ** 2
        lvl = pw.sum(axis=1)
        active = lvl >= np.median(lvl)
        spec = pw[active].mean(axis=0) if active.any() else pw.mean(axis=0)
    shape = None
    if spec is not None:
        freqs = np.fft.rfftfreq(nfft, 1.0 / sr)
        bands = []
        for lo, hi in zip(band_edges[:-1], band_edges[1:]):
            sel = (freqs >= lo) & (freqs < hi)
            bands.append(10.0 * np.log10(float(spec[sel].mean()) + 1e-18) if sel.any() else -180.0)
        b = np.asarray(bands)
        shape = b - b.mean()
    return {
        "seconds": n / float(sr),
        "peak_db": 20.0 * math.log10(float(np.max(np.abs(x))) + 1e-9),
        "clip_ratio": float(np.mean(np.abs(x) >= NRD_DS_CLIP_LEVEL)),
        "dc": float(np.mean(x)),
        "p10": p10,
        "p50": p50,
        "p90": p90,
        "spec": spec,
        "shape": shape,
    }


def _nrd_status(val: float, ok_if, watch_if) -> str:
    return "ok" if ok_if(val) else ("watch" if watch_if(val) else "bad")


def _nrd_profile_dataset(model_dir: Path | None, model_sr: int = 0, force: bool = False) -> dict[str, Any] | None:
    """Measure the real dataset. Cached on disk keyed by (file count, bytes, newest mtime)."""
    if model_dir is None or not model_dir.is_dir():
        return None
    sdir = model_dir / "sliced_audios"
    if not sdir.is_dir():
        return None
    try:
        wavs = sorted((p for p in sdir.iterdir() if p.is_file() and p.suffix.lower() == ".wav"), key=lambda p: p.name)
    except OSError:
        return None
    if not wavs:
        return None
    sig = [len(wavs), 0, 0.0]
    for p in wavs:
        try:
            st_ = p.stat()
            sig[1] += st_.st_size
            sig[2] = max(sig[2], st_.st_mtime)
        except OSError:
            pass
    args = {}
    try:
        args = json.loads((model_dir / "nr_train.args.json").read_text(encoding="utf-8")) or {}
    except Exception:
        args = {}
    cut = str(args.get("cut") or "")
    try:
        overlap_hint = float(args.get("overlap_len") or NRD_SLICE_OVERLAP_S)
    except (TypeError, ValueError):
        overlap_hint = NRD_SLICE_OVERLAP_S
    sig_s = f"{sig[0]}:{sig[1]}:{int(sig[2])}:{int(model_sr)}:{cut}:{overlap_hint:g}"
    cache_p = model_dir / "nr_dataset_profile.json"
    if not force and cache_p.is_file():
        try:
            cached = json.loads(cache_p.read_text(encoding="utf-8"))
            if cached.get("signature") == sig_s and cached.get("version") == NRD_DS_PROFILE_VERSION:
                return cached
        except Exception:
            pass
    try:
        import numpy as np
    except Exception:
        return {"ok": False, "error": "numpy unavailable", "clips": len(wavs)}

    durations: list[float] = []
    heads: dict[str, dict[str, Any]] = {}
    file_sr = 0
    for p in wavs:
        h = _nrd_wav_header(p)
        if h:
            durations.append(h["seconds"])
            heads[p.name] = h
            file_sr = file_sr or h["sr"]
    slice_sum_s = sum(durations)
    try:
        overlap_s, ov_matched, ov_pairs, n_sources = _nrd_slice_overlaps(sdir, heads, cut, overlap_hint)
    except Exception:
        n_sources = len({p.stem.rsplit("_", 1)[0] for p in wavs})
        ov_pairs = max(0, len(durations) - n_sources)
        ov_matched = 0 if cut == "Skip" else ov_pairs
        overlap_s = overlap_hint * ov_matched
    total_s = max(0.0, slice_sum_s - overlap_s)
    total_min = total_s / 60.0 if durations else 0.0
    source_s = None
    try:
        info = json.loads((model_dir / "model_info.json").read_text(encoding="utf-8"))
        source_s = float(info.get("total_seconds")) if info.get("total_seconds") is not None else None
    except Exception:
        source_s = None
    step_i = max(1, len(wavs) // NRD_DS_SAMPLE_CLIPS)
    sample = wavs[::step_i][:NRD_DS_SAMPLE_CLIPS]

    sr_use = file_sr or model_sr or 32000
    nyq = sr_use / 2.0
    band_edges = np.geomspace(60.0, nyq * 0.999, 33)
    clips: list[dict[str, Any]] = []
    spec_sum = None
    spec_n = 0
    for p in sample:
        x, sr_x = _nrd_load_wav(p)
        if x is None or x.size < 1024 or sr_x <= 0:
            continue
        if sr_x != sr_use:
            continue
        res = _nrd_analyze_clip(x, sr_x, band_edges)
        if res is None:
            continue
        res["name"] = p.name
        if res["spec"] is not None:
            spec_sum = res["spec"] if spec_sum is None else spec_sum + res["spec"]
            spec_n += 1
        clips.append(res)
    if len(clips) < 3:
        return {"ok": False, "error": "too few readable clips", "clips": len(wavs), "signature": sig_s, "version": NRD_DS_PROFILE_VERSION}

    p10s = [c["p10"] for c in clips]
    p90s = [c["p90"] for c in clips]
    snrs = [c["p90"] - c["p10"] for c in clips]
    noise_floor = _nrd_median(p10s)
    snr_med = _nrd_median(snrs)
    level_sd = math.sqrt(sum((v - _nrd_mean(p90s)) ** 2 for v in p90s) / len(p90s))
    clipped_clips = sum(1 for c in clips if c["clip_ratio"] > 0.001)
    clip_pct = 100.0 * clipped_clips / len(clips)
    dc_med = _nrd_median([abs(c["dc"]) for c in clips])
    silent = sum(1 for c in clips if c["p90"] < -45.0)

    bw_hz = None
    if spec_sum is not None and spec_n > 0:
        freqs = np.fft.rfftfreq(2048, 1.0 / sr_use)
        mean_db = 10.0 * np.log10(spec_sum / spec_n + 1e-18)
        k = 5
        sm_db = np.convolve(mean_db, np.ones(k) / k, mode="same")
        ref_sel = (freqs >= 300.0) & (freqs <= 3400.0)
        ref_db = float(np.mean(sm_db[ref_sel])) if ref_sel.any() else float(np.max(sm_db))
        above = np.where(sm_db >= ref_db - NRD_DS_BW_DROP_DB)[0]
        bw_hz = float(freqs[above[-1]]) if above.size else 0.0

    shapes = [c["shape"] for c in clips if c["shape"] is not None]
    outliers: list[dict[str, Any]] = []
    if len(shapes) >= 8:
        med_shape = np.median(np.vstack(shapes), axis=0)
        dists = [float(np.sqrt(np.mean((s_ - med_shape) ** 2))) for s_ in shapes]
        d_med = _nrd_median(dists)
        d_sig = max(_nrd_robust_sigma(dists), 0.25)
        names = [c["name"] for c in clips if c["shape"] is not None]
        for nm, d in zip(names, dists):
            z = (d - d_med) / d_sig
            if z > 3.5:
                outliers.append({"name": nm, "z": round(z, 1), "dev_db": round(d, 1)})
        outliers.sort(key=lambda o: -o["z"])
    out_pct = 100.0 * len(outliers) / max(1, len(shapes)) if shapes else 0.0

    short_pct = 100.0 * sum(1 for d in durations if d < 1.0) / max(1, len(durations)) if durations else 0.0
    med_len = _nrd_median(durations) if durations else 0.0
    nyq_model = (model_sr or sr_use) / 2.0

    checks: list[dict[str, Any]] = []
    dur_detail = f"Unique audio in the slices: {overlap_s:.0f}s of overlap between {ov_matched} neighbouring slice pair(s) is counted once."
    if cut == "Skip":
        dur_detail = "Slicing was skipped, so every clip counts in full."
    if source_s:
        dur_detail += f" Your source files total {source_s / 60.0:.1f} min including silence."
    dur_detail += f" Under {NRD_SMALL_DATASET_MIN:.0f} min the voice is memorized quickly, so the pick leans toward earlier checkpoints."
    checks.append({
        "id": "duration", "label": "Total Audio",
        "value": f"{total_min:.1f} min · {len(wavs)} clips",
        "status": _nrd_status(total_min, lambda v: v >= NRD_SMALL_DATASET_MIN, lambda v: v >= NRD_SMALL_DATASET_MIN * 0.5),
        "detail": dur_detail,
    })
    checks.append({
        "id": "clip_len", "label": "Clip Length",
        "value": f"median {med_len:.1f}s · {short_pct:.0f}% under 1s",
        "status": _nrd_status(short_pct, lambda v: v <= 10, lambda v: v <= 25),
        "detail": "Very short clips carry little phrasing context.",
    })
    checks.append({
        "id": "noise", "label": "Noise Floor",
        "value": f"{noise_floor:.0f} dBFS",
        "status": _nrd_status(noise_floor, lambda v: v <= -50, lambda v: v <= -40),
        "detail": "Quietest 10% of 25 ms frames per clip (median over clips). Higher = more background noise gets learned.",
    })
    checks.append({
        "id": "snr", "label": "Level Spread (SNR proxy)",
        "value": f"{snr_med:.0f} dB",
        "status": _nrd_status(snr_med, lambda v: v >= 35, lambda v: v >= 25),
        "detail": "Loud (p90) minus quiet (p10) frame level inside each clip.",
    })
    checks.append({
        "id": "clipping", "label": "Clipping",
        "value": f"{clipped_clips}/{len(clips)} clips ({clip_pct:.0f}%)",
        "status": _nrd_status(clip_pct, lambda v: v <= 2, lambda v: v <= 10),
        "detail": "Clips with >0.1% of samples at full scale; distortion becomes part of the voice.",
    })
    checks.append({
        "id": "consistency", "label": "Loudness Consistency",
        "value": f"±{level_sd:.1f} dB across clips",
        "status": _nrd_status(level_sd, lambda v: v <= 4, lambda v: v <= 7),
        "detail": "Spread of clip speech level; large spread suggests mixed recording conditions.",
    })
    if bw_hz is not None:
        ratio = bw_hz / nyq_model if nyq_model > 0 else 1.0
        checks.append({
            "id": "bandwidth", "label": "Bandwidth",
            "value": f"{bw_hz / 1000.0:.1f} kHz of {nyq_model / 1000.0:.0f} kHz",
            "status": _nrd_status(ratio, lambda v: v >= 0.7, lambda v: v >= 0.45),
            "detail": "Highest frequency within 70 dB of the speech band. The model cannot learn detail the data lacks.",
        })
    checks.append({
        "id": "outliers", "label": "Mismatched Clips",
        "value": f"{len(outliers)} of {len(shapes)} sampled ({out_pct:.0f}%)",
        "status": _nrd_status(out_pct, lambda v: v <= 3, lambda v: v <= 10),
        "detail": "Clips whose long-term spectrum deviates strongly from the rest (different mic/room/noise).",
    })
    if dc_med > 0.01 or silent > 0:
        checks.append({
            "id": "hygiene", "label": "DC Offset / Near-Silent",
            "value": f"DC {dc_med:.3f} · {silent} near-silent clips",
            "status": "watch",
            "detail": "Remove near-silent clips and DC offset before training.",
        })

    bad_n = sum(1 for c in checks if c["status"] == "bad")
    watch_n = sum(1 for c in checks if c["status"] == "watch")
    quality = "poor" if bad_n >= 2 else ("fair" if (bad_n == 1 or watch_n >= 3) else "good")
    result = {
        "ok": True, "version": NRD_DS_PROFILE_VERSION, "signature": sig_s,
        "clips": len(wavs), "analyzed": len(clips), "total_minutes": round(total_min, 2),
        "slice_minutes": round(slice_sum_s / 60.0, 2), "overlap_seconds": round(overlap_s, 2), "overlap_pairs": ov_matched,
        "pair_candidates": ov_pairs, "sources": n_sources, "cut": cut or "unknown",
        "source_minutes": round(source_s / 60.0, 2) if source_s else None,
        "median_clip_sec": round(med_len, 2), "sample_rate": sr_use,
        "noise_floor_db": round(noise_floor, 1), "snr_db": round(snr_med, 1),
        "clip_pct": round(clip_pct, 1), "level_sd_db": round(level_sd, 2), "bandwidth_hz": round(bw_hz, 0) if bw_hz is not None else None,
        "outlier_pct": round(out_pct, 1), "outliers": outliers[:12],
        "checks": checks, "bad": bad_n, "watch": watch_n, "quality": quality,
        "small_dataset": total_min < NRD_SMALL_DATASET_MIN,
        "mismatch_sr": bool(model_sr and file_sr and model_sr != file_sr),
    }
    try:
        cache_p.write_text(json.dumps(result), encoding="utf-8")
    except OSError:
        pass
    return result


# ------------------------------------------------------------------------------
# Core analysis (pure: takes already-loaded data, returns a plain dict)
# ------------------------------------------------------------------------------
def _nrd_fmt(v: float | None, nd: int = 3) -> str:
    return "-" if v is None else f"{v:.{nd}f}"


def _nrd_empty_zone(reason: str, ds_summary: str, mode: str = "none") -> dict[str, Any]:
    return {
        "confidence": "untrained", "mode": mode, "verdict": "untrained",
        "verdict_title": "Waiting for Training Data", "verdict_guidance": reason,
        "best_epoch": None, "best_checkpoint": None, "candidate_epochs": [], "window": None,
        "onset_epoch": None, "best_mel": None, "min_mel": None, "epochs_completed": 0, "epochs_analyzed": 0,
        "gain_left_pct": None, "gain_window": 0, "checks": [], "instability_failed": 0, "instability_total": 0,
        "metrics": [], "ranked_checkpoints": [], "reasons": [], "warnings": [], "curve": None, "secondary": {},
        "source_label": "", "dataset_summary": ds_summary, "summary": reason, "conflicts": [],
    }


def _nrd_hinge_onset(ep, raw, sm, delta, tw):
    """Estimate where a rise began: best continuous flat-then-linear-rise fit over the plateau region."""
    n = len(ep)
    smin = min(sm)
    i0 = next((i for i in range(n) if sm[i] <= smin + delta), 0)
    i0 = max(0, min(i0, n - 12))
    xs = [float(x) for x in ep[i0:]]
    ys = raw[i0:]
    fallback = ep[max(0, n - tw)]
    if len(xs) < 12:
        return fallback
    best = None
    for c in range(3, len(xs) - 4):
        h = [max(0.0, x - xs[c]) for x in xs]
        slope, icpt, _t = _nrd_ols(h, ys)
        if slope <= 0:
            continue
        sse = sum((y - (icpt + slope * hh)) ** 2 for y, hh in zip(ys, h))
        if best is None or sse < best[0]:
            best = (sse, int(xs[c]))
    return best[1] if best else fallback


def _nrd_last_improving(sm: list[float], sigma: float, h: int, win: int, total_drop: float) -> int:
    n = len(sm)
    if total_drop <= 0 or win < 1 or n <= win:
        return 0
    se_in = sigma / math.sqrt(2 * h + 1)
    best = math.inf
    last = 0
    for t in range(win, n):
        best = min(best, sm[t - win])
        gain = best - sm[t]
        se_t = sigma / math.sqrt(min(t, h) + min(n - 1 - t, h) + 1)
        if gain > 0 and 100.0 * gain / total_drop >= NRD_GAIN_LEFT_PCT and gain > 2.0 * math.sqrt(se_in ** 2 + se_t ** 2):
            last = t
    return last


def _nrd_fit_stop(ep: list[int], raw: list[float], thr: float, patience: int, span: int) -> int | None:
    n = len(ep)
    if n < 12 or thr <= 0:
        return None
    xs = [float(e) for e in ep]
    my = _nrd_mean(raw)
    sst = sum((y - my) ** 2 for y in raw)
    if sst <= 0:
        return None
    taus = [2.0 * (1.12 ** k) for k in range(60)]
    best = None
    for tau in taus:
        xe = [math.exp(-e / tau) for e in xs]
        b, a, _t = _nrd_ols(xe, raw)
        if b <= 0:
            continue
        sse = sum((y - (a + b * x)) ** 2 for y, x in zip(raw, xe))
        if best is None or sse < best[0]:
            best = (sse, tau, b)
    if best is None:
        return None
    sse, tau, b = best
    if tau in (taus[0], taus[-1]) or tau > 4.0 * max(xs[-1], 10.0) or 1.0 - sse / sst < 0.8:
        return None
    g = b * (math.exp(min(max(span, 1) / tau, 50.0)) - 1.0)
    e_last = tau * math.log(g / thr) if g > thr else xs[-1]
    return int(round(max(e_last, xs[-1]) + patience))


def _nrd_small_lean(minutes: float | None) -> float:
    if minutes is None:
        return 0.0
    return max(0.0, min(1.0, (NRD_SMALL_DATASET_MIN + NRD_SMALL_RAMP - float(minutes)) / (2.0 * NRD_SMALL_RAMP)))


def _nrd_gain_text(win_span: int, e_before: int, best_before: float, last: float, gain: float, pct: float, noise: float) -> str:
    head = f"Last {win_span} epochs against the best point before them (e{e_before}, smoothed mel {best_before:.3f}): "
    if gain <= 0:
        return head + f"no new low - the latest smoothed mel {last:.3f} is {-gain:.3f} higher - plateau."
    p_txt = f"gain {pct:.1f}% of the total improvement ({'passes' if pct >= NRD_GAIN_LEFT_PCT else 'below'} {NRD_GAIN_LEFT_PCT:.0f}%)"
    n_txt = f"the drop of {gain:.3f} is {'beyond' if gain > noise else 'within'} noise ({noise:.3f})"
    if pct >= NRD_GAIN_LEFT_PCT and gain > noise:
        return head + f"{p_txt} and {n_txt} - still improving."
    joiner = ", but " if (pct >= NRD_GAIN_LEFT_PCT) != (gain > noise) else " and "
    return head + p_txt + joiner + n_txt + " - plateau."


def _nrd_analyze(
    *,
    scalars: dict[str, list[tuple[int, float]]] | None,
    stdout_points: list[dict[str, Any]],
    ckpts: list[dict[str, Any]],
    save_every: int,
    total_epoch: int = 0,
    ratings: dict[int, str] | None = None,
    dataset: dict[str, Any] | None = None,
    dataset_clips: int = 0,
    weights: dict[str, Any] | None = None,
    model_slug: str = "Model",
    stop_patience: int = 0,
) -> dict[str, Any]:
    ratings = {int(k): v for k, v in (ratings or {}).items() if v in ("clean", "undertrained", "overtrained")}
    s_every = max(1, int(save_every))
    if dataset and dataset.get("ok"):
        ds_summary = f"{dataset['clips']} clips · {dataset['total_minutes']:.1f} min · median {dataset['median_clip_sec']:.1f}s"
    elif dataset_clips > 0:
        ds_summary = f"{dataset_clips} sliced clips (audio not profiled yet)"
    else:
        ds_summary = "No sliced dataset found on disk"
    small_ds = bool(dataset and dataset.get("ok") and dataset.get("small_dataset"))

    # ---- epoch bookkeeping from real artifacts --------------------------------
    pairs: dict[int, int] = {}
    for c in ckpts:
        if c.get("step"):
            pairs[int(c["epoch"])] = int(c["step"])
    for p in stdout_points:
        pairs[int(p["epoch"])] = int(p["step"])
    ep_done = max([int(p["epoch"]) for p in stdout_points] + [int(c["epoch"]) for c in ckpts] + [0])
    if ep_done <= 0:
        return _nrd_empty_zone(
            "No completed epoch found yet. Diagnostics reads real TensorBoard scalars, epoch log lines and saved checkpoints - it never guesses before training produces them.",
            ds_summary,
        )
    mapper = _nrd_make_epoch_mapper(pairs)

    # ---- per-epoch series from the best available real source -----------------
    picked, tag_map = _nrd_pick_series(scalars or {})
    series: dict[str, dict[str, Any]] = {}
    nonfinite = 0
    saturated = 0
    source = "none"
    if mapper is not None and "mel" in picked:
        source = "tensorboard"
        for key, samples in picked.items():
            rows, bad, sat = _nrd_bucket_epochs(samples, mapper, ep_done)
            if key == "mel":
                nonfinite += bad
                saturated = sat
            elif key in ("g_total", "g_adv", "d_total"):
                nonfinite += bad
            if rows:
                series[key] = {"epochs": [r[0] for r in rows], "vals": [r[1] for r in rows], "n": [r[2] for r in rows]}
    if "mel" not in series:
        inline = [p for p in stdout_points if p.get("inline", {}).get("mel") is not None]
        if len(inline) >= NRD_MIN_POINTS:
            source = "stdout"
            series = {}
            for key in NRD_INLINE_KEYS:
                pts = [(p["epoch"], p["inline"][key]) for p in stdout_points if p.get("inline", {}).get(key) is not None]
                if pts:
                    series[key] = {"epochs": [e for e, _ in pts], "vals": [v for _, v in pts], "n": [1] * len(pts)}
            tag_map = {k: "stdout" for k in series}
    mel = series.get("mel")

    # ---- candidates: real checkpoints on disk, else save-interval multiples ----
    cands: list[dict[str, Any]] = [dict(c) for c in ckpts if c["epoch"] <= ep_done]
    synthetic = False
    if not cands:
        synthetic = True
        eps = list(range(s_every, ep_done + 1, s_every)) or [ep_done]
        step_map = {e: pairs.get(e) for e in eps}
        cands = [{"epoch": e, "step": step_map.get(e), "name": f"{model_slug}_{e}e.pth", "path": "", "exists": False, "best_flag": False} for e in eps]

    # ---- LIMITED MODE: no per-epoch loss series available ----------------------
    if mel is None or len(mel["epochs"]) < NRD_MIN_POINTS:
        return _nrd_limited(stdout_points, cands, synthetic, ep_done, total_epoch, s_every, ratings, ds_summary, small_ds,
                            bool(scalars), source, tag_map, mel, dataset)

    ep = mel["epochs"]
    raw = mel["vals"]
    n_pts = len(ep)
    sm, sigma, se, w = _nrd_smooth(raw)
    delta_floor = NRD_REL_FLOOR * max(min(sm), 1e-9)
    delta = max(2.0 * se, delta_floor)
    i_min = min(range(n_pts), key=lambda i: sm[i])
    s_min = sm[i_min]
    e_min = ep[i_min]
    s_first = sm[0]
    total_drop = max(s_first - s_min, 0.0)

    # "still improving" only on a genuine new low: the latest point against the best point before the tail window
    win = max(3, min(25, int(math.ceil(0.2 * n_pts))))
    win = min(win, n_pts - 1)
    win_span = max(1, ep[-1] - ep[n_pts - 1 - win])
    h = (w - 1) // 2
    i_before = min(range(n_pts - win), key=lambda i: sm[i])
    best_before = sm[i_before]
    gain_window = best_before - sm[-1]
    se_edge = sigma / math.sqrt(h + 1)
    delta_tail = 2.0 * math.sqrt(se ** 2 + se_edge ** 2)
    gain_left_pct = max(0.0, min(100.0, 100.0 * gain_window / total_drop)) if total_drop > 0 else 0.0
    pass_pct = gain_left_pct >= NRD_GAIN_LEFT_PCT
    pass_noise = gain_window > delta_tail
    improving = pass_pct and pass_noise

    # suggested stop: the last epoch that passed the same "still improving" test, plus `patience`, so the
    # verdict and the countdown cannot disagree; a new pass pushes it back
    plan_ep = int(total_epoch) if total_epoch and int(total_epoch) > 0 else ep_done
    patience = int(stop_patience) if stop_patience and int(stop_patience) > 0 else max(3, min(25, int(math.ceil(0.2 * plan_ep))))
    i_rec = n_pts - 1 if improving else _nrd_last_improving(sm, sigma, h, win, total_drop)
    stop_anchor = ep[i_rec]
    stop_ep = stop_anchor + patience

    # ---- instability evidence (all measured) -----------------------------------
    checks: list[dict[str, Any]] = []
    # Rebound = the tail is *measurably rising* (slope t-test on raw per-epoch values, immune to the
    # downward bias of "the minimum of a noisy series") OR it settled clearly above the best level.
    k_tail = max(3, min(8, n_pts // 10))
    tail_val = _nrd_mean(sm[-k_tail:])
    rebound_amt = max(0.0, tail_val - s_min)
    level_thr = max(5.0 * se, 2.0 * NRD_REBOUND_REL * s_min)
    tw = min(n_pts, max(8, win))
    tr_mel = _nrd_trend(ep, raw, tw)
    trend_rise = bool(tr_mel and tr_mel["t"] >= 3.0 and tr_mel["rel"] >= NRD_REBOUND_REL)
    level_rise = bool(rebound_amt > level_thr and i_min < n_pts - k_tail)
    sparse_rise = False
    if n_pts < 20 and i_min < n_pts - 2:
        # too few points for slope statistics: require the last two points to both sit >3% above the best raw value
        best_raw = min(raw)
        sparse_rise = bool(raw[-1] > best_raw * 1.03 and raw[-2] > best_raw * 1.03 and raw.index(best_raw) < n_pts - 2)
    rebound = trend_rise or level_rise or sparse_rise
    rebound_pct = 100.0 * rebound_amt / max(s_min, 1e-9)
    onset_ep: int | None = None
    if rebound:
        if n_pts < 20:
            bi = raw.index(min(raw))
            onset_ep = next((ep[i] for i in range(bi + 1, n_pts) if raw[i] > raw[bi] * 1.03), ep[min(bi + 1, n_pts - 1)])
        else:
            onset_ep = _nrd_hinge_onset(ep, raw, sm, delta, tw)
    if trend_rise and tr_mel:
        rb_detail = (f"Mel is rising over the last {tw} epochs ({tr_mel['rel'] * 100:+.1f}%, t={tr_mel['t']:+.1f}); "
                     f"smoothed minimum was {s_min:.3f} at e{e_min}.")
    elif sparse_rise:
        rb_detail = f"Last two logged points are >3% above the best logged mel ({min(raw):.3f}); sparse data, low confidence."
    elif level_rise:
        rb_detail = f"Tail settled {rebound_amt:.3f} above the smoothed minimum ({s_min:.3f} at e{e_min}); threshold {level_thr:.3f}."
    else:
        rb_detail = (f"No significant rise over the last {tw} epochs"
                     + (f" (t={tr_mel['t']:+.1f})" if tr_mel else "") + f"; tail is {rebound_amt:.3f} above the minimum (threshold {level_thr:.3f}).")
    checks.append({
        "id": "rebound", "label": "Mel Rebound",
        "status": "bad" if rebound else "ok",
        "value": (f"{tr_mel['rel'] * 100:+.1f}% tail trend" if tr_mel else f"{rebound_pct:+.1f}% vs minimum"),
        "detail": rb_detail,
    })

    d_ser = series.get("d_total")
    ga_ser = series.get("g_adv")
    g_is_adv = bool(ga_ser and len(ga_ser["epochs"]) >= 8)
    g_ser = ga_ser if g_is_adv else series.get("g_total")
    g_key = "g_adv" if g_is_adv else "g_total"
    gan_bad = False
    gan_status = "na"
    gan_value = "not logged"
    gan_detail = "Needs a discriminator loss (loss/d/adv) and a generator loss (loss/g/adv, or loss/g/total) with at least 8 epochs each."
    if d_ser and g_ser and len(d_ser["epochs"]) >= 8 and len(g_ser["epochs"]) >= 8:
        gw = max(8, min(30, int(math.ceil(0.2 * len(d_ser["epochs"])))))
        td = _nrd_trend(d_ser["epochs"], d_ser["vals"], gw)
        tg = _nrd_trend(g_ser["epochs"], g_ser["vals"], gw)
        if td and tg:
            g_rise = NRD_GAN_G_ADV_RISE if g_is_adv else NRD_GAN_G_RISE
            gan_bad = bool(td["t"] <= -NRD_T_CRIT and td["rel"] <= -NRD_GAN_D_DROP and tg["t"] >= NRD_T_CRIT and tg["rel"] >= g_rise)
            gan_status = "bad" if gan_bad else "ok"
            g_lbl = "G adv" if g_is_adv else "G total"
            gan_value = f"D {td['rel'] * 100:+.1f}% · {g_lbl} {tg['rel'] * 100:+.1f}%"
            pair = f"{tag_map.get('d_total', 'D')} vs {tag_map.get(g_key, g_lbl)}"
            gan_detail = (f"Discriminator loss is falling while the generator's {'adversarial' if g_is_adv else 'total'} loss rises over the last {gw} epochs, so D is winning ({pair})."
                          if gan_bad else f"No simultaneous D fall and G rise over the last {gw} epochs ({pair}).")
    checks.append({"id": "gan", "label": "G/D Balance", "status": gan_status, "value": gan_value, "detail": gan_detail})

    spike_epochs: list[int] = []
    gr = series.get("grad_g")
    grad_status = "na"
    grad_value = "not logged"
    grad_detail = "Needs grad/norm_g scalars."
    grad_bad = False
    if gr and len(gr["epochs"]) >= 12:
        gv = gr["vals"]
        ge = gr["epochs"]
        for i in range(10, len(gv)):
            ref = gv[max(0, i - 10):i]
            med = _nrd_median(ref)
            sg = max(_nrd_robust_sigma(ref), 0.05 * abs(med), 1e-9)
            if gv[i] > NRD_SPIKE_FACTOR * med and (gv[i] - med) / sg > NRD_SPIKE_Z:
                spike_epochs.append(ge[i])
        recent = [e for e in spike_epochs if e > ge[-1] - max(10, win)]
        gtr = _nrd_trend(ge, gv, max(8, min(30, int(math.ceil(0.2 * len(gv))))))
        drift_bad = bool(gtr and gtr["t"] >= NRD_T_CRIT and gtr["rel"] >= 0.5)
        drift_watch = bool(gtr and gtr["t"] >= NRD_T_CRIT and gtr["rel"] >= 0.25)
        grad_bad = len(recent) >= 2 or drift_bad
        grad_status = "bad" if grad_bad else ("watch" if (recent or drift_watch) else "ok")
        grad_value = f"{len(spike_epochs)} spike epoch(s)" + (f" · {len(recent)} recent" if recent else "") + (f" · tail drift {gtr['rel'] * 100:+.0f}%" if gtr and drift_watch else "")
        grad_detail = (f"Generator grad norm exceeded 1.5× its rolling median by >4σ at e{', e'.join(str(x) for x in spike_epochs[-4:])}."
                       if spike_epochs else "No gradient spikes versus rolling median.")
    checks.append({"id": "grad", "label": "Gradient Stability", "status": grad_status, "value": grad_value, "detail": grad_detail})

    tail_n = max(5, win)
    sat_recent = sum(1 for e_, v_ in zip(ep[-tail_n:], raw[-tail_n:]) if v_ >= NRD_MEL_CLAMP)
    num_bad = bool(nonfinite > 0 or sat_recent > 0)
    checks.append({
        "id": "numeric", "label": "Numerical Health",
        "status": "bad" if num_bad else "ok",
        "value": f"{nonfinite} NaN/inf · {saturated} clamped",
        "detail": "Non-finite losses or mel pinned at the trainer's 75 clamp mean the run diverged." if num_bad else "All logged losses finite and unclamped.",
    })
    inst_checks = [c for c in checks if c["status"] != "na"]
    inst_failed = sum(1 for c in inst_checks if c["status"] == "bad")
    unstable = inst_failed > 0

    # ---- per-checkpoint measured values & health -------------------------------
    mel_sm_at = lambda e_: _nrd_interp([float(x) for x in ep], sm, float(e_))
    mel_out = {ep[i] for i in range(n_pts) if sigma > 0 and (raw[i] - sm[i]) > 4.0 * sigma}
    for c in cands:
        c["mel"] = mel_sm_at(c["epoch"])
        reasons_c = []
        if any(x in spike_epochs or x in mel_out for x in (c["epoch"] - 1, c["epoch"])):
            reasons_c.append("loss/grad spike at this epoch")
        if onset_ep is not None and c["epoch"] >= onset_ep:
            reasons_c.append(f"after rebound onset e{onset_ep}")
        c["flags"] = reasons_c

    # ---- listening feedback as hard constraints --------------------------------
    conflicts: list[str] = []
    over_eps = sorted(e for e, r in ratings.items() if r == "overtrained")
    under_eps = sorted(e for e, r in ratings.items() if r == "undertrained")
    clean_eps = sorted(e for e, r in ratings.items() if r == "clean")
    upper = over_eps[0] if over_eps else None
    lower = under_eps[-1] if under_eps else None
    if upper is not None and lower is not None and lower >= upper:
        conflicts.append(f"Your ratings conflict (e{lower} undertrained but e{upper} overtrained). Ignoring both for the recommendation - re-audition around these epochs.")
        upper = lower = None
    if clean_eps and upper is not None:
        bad_clean = [e for e in clean_eps if e >= upper]
        if bad_clean:
            conflicts.append(f"e{bad_clean[0]} is rated clean but a lower/equal epoch e{upper} is rated overtrained; the overtrained rating is applied.")

    def feasible(c: dict[str, Any]) -> bool:
        if upper is not None and c["epoch"] >= upper:
            return False
        if lower is not None and c["epoch"] <= lower:
            return False
        return True

    pool = [c for c in cands if not c["flags"]] or list(cands)
    pool_fb = [c for c in pool if feasible(c)]
    ear_infeasible = False
    if not pool_fb:
        ear_infeasible = True
        pool_fb = pool
    m_star = min(c["mel"] for c in pool_fb)
    band = [c for c in pool_fb if c["mel"] <= m_star + delta]
    band.sort(key=lambda c: c["epoch"])

    # ---- base verdict from measured evidence ----------------------------------
    too_early = ep_done < NRD_MIN_EPOCHS_VERDICT
    if unstable:
        base = "overtrained"
    elif too_early or improving:
        base = "undertrained"
    else:
        base = "sweet_spot"

    # ---- choose the checkpoint --------------------------------------------------
    ds_minutes = float(dataset["total_minutes"]) if (dataset and dataset.get("ok") and dataset.get("total_minutes") is not None) else None
    lean = _nrd_small_lean(ds_minutes)
    if base == "undertrained":
        pick = band[-1]
        policy = "the latest equivalent checkpoint (still improving)"
    else:
        mid = (len(band) - 1) // 2
        pick = band[int(round(mid * (1.0 - lean)))]
        if mid == 0 or lean <= 0.0:
            policy = "the middle of the equivalent window"
        elif lean >= 1.0:
            policy = f"the earliest equivalent checkpoint ({ds_minutes:.1f} min dataset)"
        else:
            policy = f"leaning early in the equivalent window ({ds_minutes:.1f} min dataset)"
    clean_in_band = [c for c in band if c["epoch"] in clean_eps]
    if clean_in_band and not ear_infeasible:
        pick = min(clean_in_band, key=lambda c: abs(c["epoch"] - pick["epoch"]))
        policy = f"you rated e{pick['epoch']} clean and it is inside the equivalent window"
    clean_outside = [e for e in clean_eps if e not in {c["epoch"] for c in band}]

    # ---- final verdict incl. listening evidence ---------------------------------
    verdict = base
    ear_note = ""
    latest_c = max(cands, key=lambda c: c["epoch"])
    if over_eps and upper is not None:
        if base != "overtrained":
            verdict = "overtrained"
            ear_note = (f"You rated e{upper} overtrained. The measured curves did not flag it - RVC overfitting often leaves "
                        "no trace in training loss - so your ears override: stay below that epoch.")
    elif ear_infeasible and over_eps:
        verdict = "overtrained"
    if under_eps and lower is not None and lower >= latest_c["epoch"] and verdict != "overtrained":
        verdict = "undertrained"
        ear_note = f"You rated e{lower} (the latest) undertrained - keep training."

    # ---- text ---------------------------------------------------------------------
    best_sm = pick["mel"]
    reasons: list[str] = []
    src_lbl = {"tensorboard": f"TensorBoard ({tag_map.get('mel')})", "stdout": "epoch log lines"}.get(source, source)
    reasons.append(f"Mel loss from {src_lbl}: {n_pts} epoch points, smoothed minimum {s_min:.3f} at e{e_min}; measurement noise ±{se:.3f} (equivalence band {delta:.3f}).")
    if band:
        reasons.append(f"{len(band)} saved checkpoint(s) are statistically equivalent to the best "
                       f"(within {delta:.3f}): e{band[0]['epoch']} to e{band[-1]['epoch']}. Chosen: e{pick['epoch']}, {policy}.")
    if clean_outside and not ear_infeasible:
        reasons.append(f"You rated {', '.join('e' + str(e) for e in clean_outside[:4])} clean, but "
                       + ("it is" if len(clean_outside) == 1 else "they are")
                       + f" outside the equivalent window (smoothed mel more than {delta:.3f} above the best saved checkpoint), so the pick stays on e{pick['epoch']}. If it sounds better to you, use it - your ears win.")
    reasons.append(_nrd_gain_text(win_span, ep[i_before], best_before, sm[-1], gain_window, gain_left_pct, delta_tail))
    if unstable:
        failing = ", ".join(c["label"] for c in inst_checks if c["status"] == "bad")
        reasons.append(f"Instability evidence: {failing}.")
    if lean > 0.0 and ds_minutes is not None and base != "undertrained":
        reasons.append(f"Dataset is {ds_minutes:.1f} min of audio, so memorization comes early: the pick leans toward the start of the equivalent window "
                       f"(the earliest at {NRD_SMALL_DATASET_MIN - NRD_SMALL_RAMP:.0f} min or less, the middle from {NRD_SMALL_DATASET_MIN + NRD_SMALL_RAMP:.0f} min).")
    if ear_note:
        reasons.append(ear_note)
    if lower is not None and not ear_infeasible:
        reasons.append(f"Restricted to checkpoints after e{lower} (rated undertrained).")
    if upper is not None and not ear_infeasible:
        reasons.append(f"Restricted to checkpoints before e{upper} (rated overtrained).")
    if ear_infeasible:
        conflicts.append("Your listening ratings exclude every saved checkpoint; the recommendation ignores them. Save checkpoints more often or audition other epochs.")

    warnings: list[str] = []
    if synthetic:
        warnings.append("No exported .pth checkpoint was found on disk; epochs listed are save-interval multiples. Enable 'Save Every Weights' to audition them.")
    if n_pts < 3 * NRD_MIN_POINTS:
        warnings.append(f"Only {n_pts} per-epoch loss points - statistical confidence is low.")
    if source == "stdout":
        warnings.append("Using sparse metrics printed in the epoch log lines (no TensorBoard scalars found).")
    if weights and not weights.get("healthy", True):
        warnings.append(str(weights.get("summary", "Checkpoint integrity problem")))
    if dataset and dataset.get("ok"):
        for chk in dataset["checks"]:
            if chk["status"] == "bad":
                warnings.append(f"Dataset: {chk['label']} - {chk['value']}. {chk['detail']}")
        if dataset.get("mismatch_sr"):
            warnings.append(f"Dataset clips are {dataset['sample_rate']} Hz but the model sample rate differs - re-run preprocessing.")

    title, guidance = {
        "undertrained": ("Still Improving - Keep Training" if not too_early else "Too Early to Judge",
                         (f"Only {ep_done} epochs logged; at least {NRD_MIN_EPOCHS_VERDICT} are needed for a verdict. Best so far: e{pick['epoch']}."
                          if too_early else
                          f"Mel made a real new low in the last {win_span} epochs ({gain_window:.3f} below the best before them, {gain_left_pct:.1f}% of the total improvement). Best so far: e{pick['epoch']} - continue"
                          + (" (the planned total epoch count has been reached; raise it)." if total_epoch and ep_done >= total_epoch else "."))),
        "sweet_spot": ("Plateau Reached - Checkpoint Window Found",
                       f"Training mel has flattened and no instability was measured. Audition e{pick['epoch']} first, then neighbours in e{band[0]['epoch']} to e{band[-1]['epoch']}."),
        "overtrained": ("Instability / Overfit Signals - Roll Back",
                        (ear_note or f"Measured instability ({', '.join(c['label'] for c in inst_checks if c['status'] == 'bad') or 'listening test'})"
                         + (f" begins around e{onset_ep}" if onset_ep else "") + f". Use e{pick['epoch']} instead of the final epoch.")),
    }[verdict]

    # ---- ranking -------------------------------------------------------------------
    band_set = {c["epoch"] for c in band}
    ranked = []
    for c in cands:
        drift = 100.0 * (c["mel"] - best_sm) / max(best_sm, 1e-9)
        if c["epoch"] == pick["epoch"]:
            tag, status = ("Best Recommended (you rated it clean)" if c["epoch"] in clean_eps else "Best Recommended"), "best"
        elif c["epoch"] in clean_eps:
            tag, status = "Confirmed Clean (your ears)", "good"
        elif c["epoch"] in over_eps:
            tag, status = "Rated Overtrained (your ears)", "risky"
        elif c["epoch"] in under_eps:
            tag, status = "Rated Undertrained (your ears)", "risky"
        elif c["flags"]:
            tag, status = "Flagged: " + c["flags"][0], "risky"
        elif c["epoch"] in band_set:
            tag, status = "Equivalent (within noise)", "good"
        elif c["epoch"] < pick["epoch"]:
            tag, status = "Earlier - mel still higher", "watch"
        else:
            tag, status = "Later - mel not better", "watch"
        ranked.append({"epoch": c["epoch"], "step": c.get("step"), "checkpoint": c["name"], "exists": bool(c.get("exists")),
                       "mel_loss": round(c["mel"], 3), "drift_pct": round(drift, 1), "tag": tag, "status": status})
    order = {"best": 0, "good": 1, "watch": 2, "risky": 3}
    ranked.sort(key=lambda r: (order.get(r["status"], 9), abs(r["epoch"] - pick["epoch"])))
    ranked = ranked[:6]

    # ---- metric table -----------------------------------------------------------------
    metrics = []
    secondary: dict[str, Any] = {}
    for key in ("mel", "kl", "fm", "g_total", "g_adv", "d_total", "grad_g", "grad_d"):
        sr_ = series.get(key)
        if not sr_ or len(sr_["epochs"]) < 4:
            metrics.append({"key": key, "label": NRD_LABELS[key], "value": "not logged", "trend": "-", "status": "na",
                            "detail": "No scalar found for this metric." if source == "tensorboard" else "Not present in epoch log lines."})
            continue
        msm, _sg, _se, _w = _nrd_smooth(sr_["vals"])
        tr = _nrd_trend(sr_["epochs"], sr_["vals"], max(8, min(30, int(math.ceil(0.2 * len(sr_["epochs"]))))))
        status = "ok"
        if tr and key in ("kl", "fm", "g_total", "grad_g", "grad_d") and tr["t"] >= NRD_T_CRIT and tr["rel"] >= NRD_GAN_G_RISE:
            status = "watch"
        if key == "mel" and rebound:
            status = "bad"
        if key in ("d_total", g_key) and gan_bad:
            status = "bad"
        if key == "grad_g" and grad_bad:
            status = "bad"
        metrics.append({
            "key": key, "label": NRD_LABELS[key], "value": f"{msm[-1]:.3f}",
            "trend": (f"{tr['rel'] * 100:+.1f}% (t={tr['t']:+.1f})" if tr else "-"),
            "status": status, "detail": f"tag {tag_map.get(key, '?')} · {len(sr_['epochs'])} epochs",
        })
        if key != "mel":
            secondary[key] = {"epochs": sr_["epochs"], "raw": sr_["vals"], "smooth": msm}

    # ---- windows -------------------------------------------------------------------------
    first_in_band_ep = None
    for i in range(n_pts):
        if sm[i] <= s_min + delta:
            first_in_band_ep = ep[i]
            break
    under_end = None
    if first_in_band_ep is not None and first_in_band_ep > ep[0]:
        under_end = max(e for e in ep if e < first_in_band_ep)
    win_lo = band[0]["epoch"] if band else pick["epoch"]
    win_hi = band[-1]["epoch"] if band else pick["epoch"]

    return {
        "confidence": "observed", "mode": "full", "source": source,
        "verdict": verdict, "verdict_title": title, "verdict_guidance": guidance,
        "best_epoch": pick["epoch"],
        "best_checkpoint": {"epoch": pick["epoch"], "step": pick.get("step"), "name": pick["name"], "path": pick.get("path") or "", "exists": bool(pick.get("exists"))},
        "candidate_epochs": [c["epoch"] for c in band],
        "window": {"min": win_lo, "max": win_hi}, "onset_epoch": onset_ep,
        "best_mel": round(best_sm, 4), "min_mel": round(s_min, 4), "min_mel_epoch": e_min,
        "epochs_completed": ep_done, "epochs_analyzed": n_pts,
        "gain_left_pct": round(gain_left_pct, 1), "gain_window": win_span, "improving": improving,
        "stop": {"epoch": stop_ep, "anchor": stop_anchor, "patience": patience, "early": too_early,
                 "fit": _nrd_fit_stop(ep, raw, max(NRD_GAIN_LEFT_PCT / 100.0 * total_drop, delta_tail), patience, win_span) if improving else None,
                 "now": bool(verdict == "overtrained" or ep_done >= stop_ep),
                 "why": ("overtrained" if verdict == "overtrained" else ("plateau" if ep_done >= stop_ep else ""))},
        "checks": checks, "instability_failed": inst_failed, "instability_total": len(inst_checks),
        "metrics": metrics, "ranked_checkpoints": ranked, "reasons": reasons, "warnings": warnings, "conflicts": conflicts,
        "curve": {"epochs": ep, "raw": raw, "smooth": sm, "delta": delta, "se": se, "under_end": under_end,
                  "cand_epochs": [c["epoch"] for c in cands], "i_min": i_min},
        "secondary": secondary, "tag_map": tag_map,
        "source_label": f"{src_lbl} · {n_pts} epoch points",
        "dataset_summary": ds_summary,
        "summary": f"Smoothed mel minimum {s_min:.3f} at e{e_min}; recommended e{pick['epoch']} (mel {best_sm:.3f}).",
        "sigma": sigma, "policy": policy,
    }


def _nrd_limited(stdout_points, cands, synthetic, ep_done, total_epoch, s_every, ratings, ds_summary, small_ds,
                 had_scalars, source, tag_map, mel, dataset) -> dict[str, Any]:
    lows = [p for p in stdout_points if p.get("lowest") is not None]
    reasons = []
    warnings = []
    if had_scalars and mel is None:
        warnings.append("TensorBoard files were found but contain no mel-loss scalar (loss/g/mel) that can be mapped to epochs.")
    elif mel is not None:
        warnings.append(f"Only {len(mel['epochs'])} per-epoch mel points (need {NRD_MIN_POINTS}).")
    warnings.append("No per-epoch loss curve available: overfitting CANNOT be detected in this mode - only plateau length.")
    if not lows:
        z = _nrd_empty_zone("Epoch lines were found but they carry no loss information, and no TensorBoard mel scalars are available.", ds_summary, "limited")
        z["epochs_completed"] = ep_done
        z["warnings"] = warnings
        return z
    last = lows[-1]
    best_ep_tr = int(last.get("lowest_epoch") or last["epoch"])
    plateau_len = ep_done - best_ep_tr
    stall = max(10, int(round(0.15 * ep_done)))
    pick = min(cands, key=lambda c: (abs(c["epoch"] - best_ep_tr), c["epoch"]))
    over_eps = sorted(e for e, r in ratings.items() if r == "overtrained")
    if over_eps:
        earlier = [c for c in cands if c["epoch"] < over_eps[0]]
        if earlier:
            pick = min(earlier, key=lambda c: abs(c["epoch"] - best_ep_tr))
    if ep_done < NRD_MIN_EPOCHS_VERDICT:
        verdict, title = "undertrained", "Too Early to Judge"
        guidance = f"Only {ep_done} epochs logged. Best-so-far tracked by the trainer: e{best_ep_tr}."
    elif plateau_len < stall:
        verdict, title = "undertrained", "Still Setting New Lows - Keep Training"
        guidance = f"The trainer's running-lowest loss was last improved at e{best_ep_tr}, only {plateau_len} epochs ago."
    else:
        verdict, title = "sweet_spot", "Loss Stalled - Pick the Trainer's Best Epoch"
        guidance = (f"The trainer's running-lowest loss has not improved for {plateau_len} epochs (since e{best_ep_tr}). "
                    f"Audition e{pick['epoch']}; without a per-epoch curve, overfitting past that point cannot be ruled out.")
    if over_eps:
        verdict, title = "overtrained", "Rated Overtrained by You - Roll Back"
        guidance = f"You rated e{over_eps[0]} overtrained; recommending an earlier checkpoint e{pick['epoch']}."
    reasons.append(f"Trainer's lowest_value was last improved at e{best_ep_tr} (value {last['lowest']:.3f}); {plateau_len} epochs since.")
    reasons.append(f"Stall threshold used: {stall} epochs (15% of {ep_done}, minimum 10).")
    if synthetic:
        warnings.append("No exported .pth checkpoint was found on disk; epochs listed are save-interval multiples.")
    ranked = []
    for c in sorted(cands, key=lambda c: (abs(c["epoch"] - best_ep_tr), c["epoch"]))[:6]:
        is_best = c["epoch"] == pick["epoch"]
        ranked.append({"epoch": c["epoch"], "step": c.get("step"), "checkpoint": c["name"], "exists": bool(c.get("exists")),
                       "mel_loss": None, "drift_pct": None,
                       "tag": "Best Recommended" if is_best else f"{abs(c['epoch'] - best_ep_tr)} ep from trainer best",
                       "status": "best" if is_best else "watch"})
    series_lo = [(p["epoch"], p["lowest"]) for p in lows]
    z = _nrd_empty_zone(guidance, ds_summary, "limited")
    z.update({
        "confidence": "observed", "verdict": verdict, "verdict_title": title, "verdict_guidance": guidance,
        "best_epoch": pick["epoch"], "best_checkpoint": {"epoch": pick["epoch"], "step": pick.get("step"), "name": pick["name"], "path": pick.get("path") or "", "exists": bool(pick.get("exists"))},
        "candidate_epochs": [pick["epoch"]], "window": {"min": pick["epoch"], "max": pick["epoch"]},
        "epochs_completed": ep_done, "epochs_analyzed": len(series_lo),
        "reasons": reasons, "warnings": warnings, "ranked_checkpoints": ranked,
        "metrics": [{"key": "lowest", "label": "Trainer Running-Lowest Loss", "value": f"{last['lowest']:.3f}", "trend": f"best at e{best_ep_tr}",
                     "status": "ok", "detail": "Cumulative minimum - it can never rise, so it cannot show overfitting."}],
        "curve": {"epochs": [e for e, _ in series_lo], "raw": [v for _, v in series_lo], "smooth": [v for _, v in series_lo],
                  "delta": 0.0, "se": 0.0, "under_end": None, "cand_epochs": [c["epoch"] for c in cands], "i_min": len(series_lo) - 1, "limited": True},
        "source_label": f"trainer log only · {len(series_lo)} lowest_value lines",
        "summary": guidance, "policy": "trainer lowest_value", "tag_map": tag_map,
    })
    return z


# ------------------------------------------------------------------------------
# Orchestration (file system) + persisted per-epoch listening feedback
# ------------------------------------------------------------------------------
def _nrd_model_dir(model_name: str) -> Path | None:
    raw = (model_name or "").strip()
    if not raw:
        return None
    for cand in (raw, _safe_model_slug(raw)):
        d = Path(now_dir) / "logs" / cand
        if d.is_dir():
            return d
    return None


def _nrd_feedback_load(model_name: str) -> dict[int, str]:
    mdir = _nrd_model_dir(model_name)
    if mdir is None:
        return {}
    try:
        raw = json.loads((mdir / "nr_diag_feedback.json").read_text(encoding="utf-8"))
        return {int(k): str(v) for k, v in raw.get("ratings", {}).items() if str(v) in ("clean", "undertrained", "overtrained")}
    except Exception:
        return {}


def _nrd_feedback_save(model_name: str, ratings: dict[int, str]) -> None:
    mdir = _nrd_model_dir(model_name)
    if mdir is None:
        return
    try:
        (mdir / "nr_diag_feedback.json").write_text(json.dumps({"ratings": {str(k): v for k, v in sorted(ratings.items())}}), encoding="utf-8")
    except OSError:
        pass


def _nrd_stdout_text(model_name: str) -> str:
    cands: list[Path] = []
    if model_name.strip():
        cands.append(_train_log_path(model_name))
    try:
        if ACTIVE_TRAIN_META.is_file():
            lp = json.loads(ACTIVE_TRAIN_META.read_text(encoding="utf-8")).get("log_path", "")
            if lp:
                cands.append(Path(lp))
    except Exception:
        pass
    for p in cands:
        if p.is_file():
            txt = _nrd_read_stdout_file(p)
            if txt:
                return txt
    return ""


def _nrd_run(
    model_name: str,
    save_every: int,
    total_epoch: int,
    sr: int,
    ratings: dict[int, str] | None = None,
    external_log: str = "",
    force_profile: bool = False,
    stop_patience: int = 0,
) -> dict[str, Any]:
    mdir = _nrd_model_dir(model_name)
    slug = _safe_model_slug(model_name) if model_name.strip() else "Model"
    external = bool(external_log.strip())
    if external:
        points = _nrd_parse_stdout(external_log)
        zone = _nrd_analyze(scalars=None, stdout_points=points, ckpts=[], save_every=save_every, total_epoch=total_epoch,
                            ratings=ratings, dataset=None, dataset_clips=0, weights=None, model_slug=slug, stop_patience=stop_patience)
        zone["meta"] = {"external": True, "event_files": 0, "tags": [], "ckpts": 0, "stdout_epochs": len(points)}
        return zone
    scalars, n_files = _nrd_load_scalars(mdir) if mdir else ({}, 0)
    points = _nrd_parse_stdout(_nrd_stdout_text(model_name))
    ckpts = _nrd_list_checkpoints(mdir)
    dataset = _nrd_profile_dataset(mdir, sr, force=force_profile) if mdir else None
    try:
        weights = _inspect_generator_weights(model_name) if model_name.strip() else None
    except Exception:
        weights = None
    clips = _dataset_slice_count(model_name) if model_name.strip() else 0
    zone = _nrd_analyze(scalars=scalars, stdout_points=points, ckpts=ckpts, save_every=save_every, total_epoch=total_epoch,
                        ratings=ratings, dataset=dataset, dataset_clips=clips, weights=weights, model_slug=slug, stop_patience=stop_patience)
    zone["dataset"] = dataset
    zone["meta"] = {"external": False, "event_files": n_files, "tags": sorted(scalars)[:40], "n_tags": len(scalars),
                    "ckpts": len(ckpts), "stdout_epochs": len(points)}
    return zone


def _nrd_chart_svg(title: str, epochs: list[int], raw: list[float], smooth: list[float], best: int | None = None,
                   win: dict[str, int] | None = None, onset: int | None = None, cands: list[int] | None = None,
                   raw_label: str = "per-epoch mean", color: str = "#E51923") -> str:
    if len(epochs) < 2:
        return ""
    W, H, PL, PR, PT, PB = 720, 220, 48, 18, 26, 26
    pw, ph = W - PL - PR, H - PT - PB
    x0, x1 = float(epochs[0]), float(max(epochs[-1], epochs[0] + 1))
    allv = [v for v in raw + smooth if math.isfinite(v)]
    lo, hi = min(allv), max(allv)
    pad = max((hi - lo) * 0.08, 1e-6)
    lo -= pad
    hi += pad
    tx = lambda e: PL + (min(x1, max(x0, float(e))) - x0) / (x1 - x0) * pw
    ty = lambda v: PT + (1.0 - (v - lo) / (hi - lo)) * ph
    parts = []
    if win:
        parts.append(f'<rect x="{tx(win["min"]):.1f}" y="{PT}" width="{max(6.0, tx(win["max"]) - tx(win["min"])):.1f}" height="{ph}" fill="#10B981" fill-opacity="0.14"/>')
    if onset is not None:
        parts.append(f'<rect x="{tx(onset):.1f}" y="{PT}" width="{max(0.0, PL + pw - tx(onset)):.1f}" height="{ph}" fill="#991B1B" fill-opacity="0.25"/>')
    for r in (0.0, 0.25, 0.5, 0.75, 1.0):
        gy = PT + ph * r
        gv = hi - (hi - lo) * r
        parts.append(f'<line x1="{PL}" y1="{gy:.1f}" x2="{W - PR}" y2="{gy:.1f}" stroke="#47161D" stroke-dasharray="3 3"/>'
                     f'<text x="{PL - 6}" y="{gy + 4:.1f}" text-anchor="end" fill="#C89EA4" font-size="10" font-family="JetBrains Mono, monospace">{gv:.2f}</text>')
    for e_, v_ in zip(epochs, raw):
        if math.isfinite(v_):
            parts.append(f'<circle cx="{tx(e_):.1f}" cy="{ty(v_):.1f}" r="2" fill="{color}" fill-opacity="0.35"><title>e{e_} · {v_:.3f}</title></circle>')
    pts = " ".join(f"{tx(e_):.1f},{ty(v_):.1f}" for e_, v_ in zip(epochs, smooth) if math.isfinite(v_))
    parts.append(f'<polyline fill="none" stroke="{color}" stroke-width="2.4" stroke-linejoin="round" points="{pts}"/>')
    for c in (cands or []):
        if x0 <= c <= x1:
            parts.append(f'<line x1="{tx(c):.1f}" y1="{PT + ph}" x2="{tx(c):.1f}" y2="{PT + ph + 5}" stroke="#DFBFC3"/>')
    if best is not None:
        bx = tx(best)
        anchor = "end" if bx > W - PR - 40 else ("start" if bx < PL + 40 else "middle")
        parts.append(f'<line x1="{bx:.1f}" y1="{PT}" x2="{bx:.1f}" y2="{PT + ph}" stroke="#FF2B35" stroke-width="1.5" stroke-dasharray="4 3"/>'
                     f'<text x="{bx:.1f}" y="{PT - 8}" text-anchor="{anchor}" fill="#FDF7F7" font-size="11" font-family="JetBrains Mono, monospace">Best e{best}</text>')
    for e_, anchor in ((epochs[0], "start"), (epochs[len(epochs) // 2], "middle"), (epochs[-1], "end")):
        parts.append(f'<text x="{tx(e_):.1f}" y="{H - 6}" text-anchor="{anchor}" fill="#C89EA4" font-size="10" font-family="JetBrains Mono, monospace">e{e_}</text>')
    legend = f"dots = {raw_label} · line = smoothed" + (" · green = equivalent window" if win else "") + (" · red = after rebound onset" if onset is not None else "")
    return (f'<div style="background:#0B0304;border:1px solid #3A1319;border-radius:10px;padding:12px">'
            f'<div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:6px;margin-bottom:6px">'
            f'<span style="font-size:13px;font-weight:600;color:#FDF7F7">{html.escape(title)}</span>'
            f'<span style="font-family:JetBrains Mono,monospace;font-size:11px;color:#C89EA4">{html.escape(legend)}</span></div>'
            f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto">{"".join(parts)}</svg></div>')
# __NRD_ENGINE_END__


# ==============================================================================
# DIAGNOSTICS UI LAYER
# ==============================================================================
_DIAG_LAST: dict[str, Any] = {}
_RATING_CHOICES = [("Sounds clean", "clean"), ("Still undertrained", "undertrained"), ("Overtrained / artifacts", "overtrained"), ("Clear my rating", "clear")]


def _model_train_params(model: str) -> tuple[int, int, int]:
    mdir = LOGS_DIR / model
    args = _read_json(mdir / "nr_train.args.json", {}) or {}
    total = int(args.get("total_epoch") or 0)
    sev = int(args.get("save_every_epoch") or 0)
    cfg = _read_json(mdir / "config.json", {}) or {}
    sr = 0
    try:
        sr = int((cfg.get("data") or {}).get("sample_rate") or 0)
    except (TypeError, ValueError, AttributeError):
        sr = 0
    eps = sorted({int(m.group(1)) for p in _weights_on_disk(model) for m in [_PTH_EPOCH_RE.search(p.name)] if m})
    if not sev and len(eps) >= 2:
        sev = eps[0]
        for a, b in zip(eps, eps[1:]):
            sev = math.gcd(sev, b - a)
    if not total:
        total = max(eps) if eps else 200
    return max(1, sev or 5), max(1, total), sr or 32000


def _verdict_cls(v: str) -> str:
    return {"overtrained": "bad", "undertrained": "warn"}.get(v, "ok")


def _metric_cell(item: dict[str, Any]) -> str:
    col = {"ok": "var(--nr-ok)", "good": "var(--nr-ok)", "watch": "var(--nr-warn)", "warn": "var(--nr-warn)", "bad": "var(--nr-bad)"}.get(str(item.get("status")), "var(--nr-muted)")
    trend = f' <span class="nr-badge">{_esc(item["trend"])}</span>' if item.get("trend") else ""
    return (f'<div class="nr-stat"><div class="nr-stat-k" style="display:flex;justify-content:space-between;gap:6px">{_esc(item.get("label", ""))}'
            f'<span style="width:7px;height:7px;border-radius:99px;background:{col};display:inline-block;margin-top:3px"></span></div>'
            f'<div class="nr-stat-v" style="font-size:15px">{_esc(item.get("value", ""))}{trend}</div>'
            f'<div class="nr-stat-s" style="white-space:normal">{_esc(item.get("detail", ""))}</div></div>')


def _diag_html(model: str, zone: dict[str, Any], sec_key: str | None) -> str:
    meta = zone.get("meta", {})
    src_bits = [
        "pasted log" if meta.get("external") else f"{meta.get('event_files', 0)} TensorBoard file(s)",
        f"{meta.get('stdout_epochs', 0)} epoch log line(s)", f"{meta.get('ckpts', 0)} saved voice file(s)", f"mode: {zone.get('mode', 'none')}",
    ]
    parts = [f'<div class="nr-note" style="font-family:var(--nr-mono);margin-bottom:8px">Data: {_esc(" · ".join(src_bits))}</div>']
    if zone.get("confidence") == "untrained":
        parts.append(f'<div class="nr-verdict"><div class="nr-verdict-t">Waiting for training data</div><div class="nr-verdict-d">{_esc(zone.get("verdict_guidance", ""))}</div></div>')
        parts += [f'<div class="nr-reason w">⚠ {_esc(w)}</div>' for w in zone.get("warnings", [])]
        return "".join(parts)
    vk = str(zone.get("verdict", "sweet_spot"))
    parts.append(f'<div class="nr-verdict {_verdict_cls(vk)}"><div class="nr-verdict-t">{_esc(zone.get("verdict_title", ""))}</div>'
                 f'<div class="nr-verdict-d">{_esc(zone.get("verdict_guidance", ""))}</div></div>')
    if zone.get("mode") == "limited":
        parts.append(_status("Limited mode: no per-epoch loss curve was found, so overfitting cannot be detected. TensorBoard event files in logs/&lt;model&gt; enable the full analysis.", "warn"))
    for c in zone.get("conflicts", []):
        parts.append(_status(_esc(c), "warn"))
    bc = zone.get("best_checkpoint") or {}
    best_link = ""
    if bc.get("exists") and bc.get("path"):
        best_link = f'<a class="nr-link" href="{_file_url(bc["path"])}" download="{_esc(bc.get("name", ""))}">Download</a>'
    win = zone.get("window") or {}
    onset = zone.get("onset_epoch")
    cands = " ".join(f'<span class="nr-badge{" hot" if e == zone.get("best_epoch") else ""}">e{e}</span>' for e in (zone.get("candidate_epochs") or [])[:10])
    best_mel = zone.get("best_mel")
    parts.append(
        '<div class="nr-card" style="margin-top:12px;padding:14px !important">'
        '<div style="display:flex;justify-content:space-between;gap:14px;flex-wrap:wrap;align-items:flex-start">'
        f'<div><div class="nr-stat-k">Recommended epoch</div><div class="nr-big">Epoch {_esc(zone.get("best_epoch"))}</div>'
        f'<div class="nr-note" style="font-family:var(--nr-mono)">{_esc(bc.get("name", ""))} · {"on disk" if bc.get("exists") else "file not on disk"}'
        f'{(" · smoothed mel " + _nrd_fmt(best_mel)) if best_mel is not None else ""}</div></div>'
        f'<div style="display:flex;flex-direction:column;gap:6px;align-items:flex-end"><div class="nr-links">{best_link}</div>'
        f'<div class="nr-note">Also worth a listen: {cands or "-"}</div></div></div>'
        '<div class="nr-stats" style="grid-template-columns:repeat(3,minmax(0,1fr));margin-top:12px">'
        + _stat("Lowest smoothed mel", _esc(_nrd_fmt(zone.get("min_mel"))), f"epoch {zone.get('min_mel_epoch')}" if zone.get("min_mel_epoch") else "per-epoch mel unavailable")
        + _stat("Equivalent window", f"e{_esc(win.get('min', '-'))} to e{_esc(win.get('max', '-'))}", "within measurement noise")
        + _stat("Instability onset", f"~e{onset}" if onset else "none", "mel started rising" if onset else "no rebound measured")
        + '</div>'
        + "".join(f'<div class="nr-reason">• {_esc(r)}</div>' for r in zone.get("reasons", []))
        + "".join(f'<div class="nr-reason w">⚠ {_esc(w)}</div>' for w in zone.get("warnings", []))
        + '</div>'
    )
    gain = zone.get("gain_left_pct")
    i_fail, i_tot = int(zone.get("instability_failed", 0)), int(zone.get("instability_total", 0))
    gauges = []
    if gain is not None:
        gauges.append(_stat(f"New low, last {zone.get('gain_window', 0)} epochs", f"{gain:.1f}%",
                            "of the total improvement; it must pass 5% and beat the noise" + (" (it does)" if zone.get("improving") else ""), "wrap"))
    st = zone.get("stop")
    if st:
        done_ep = int(zone.get("epochs_completed") or 0)
        if st.get("why") == "overtrained":
            gauges.append(_stat("Suggested stop", "Now", "instability measured, or an epoch rated overtrained", "wrap"))
        elif done_ep >= int(st["epoch"]):
            gauges.append(_stat("Suggested stop", f"e{st['epoch']}", f"reached: the Still improving test last passed at e{st['anchor']}, plus {st['patience']} epochs of patience", "wrap"))
        else:
            fit = f" · curve fit (rough) ~e{int(st['fit'])}" if st.get("fit") else ""
            gauges.append(_stat("Suggested stop", f"~e{st['epoch']}", f"{int(st['epoch']) - done_ep} epochs away; a new real gain pushes it back{fit}", "wrap"))
    if i_tot:
        gauges.append(_stat("Instability checks failing", f"{i_fail} of {i_tot}", "GAN balance, gradient and loss spikes", "wrap"))
    if gauges:
        parts.append(f'<div class="nr-stats" style="margin-top:10px;grid-template-columns:repeat({min(3, len(gauges))},minmax(0,1fr))">{"".join(gauges)}</div>')
    cv = zone.get("curve")
    if cv:
        svg = _nrd_chart_svg("Mel loss per epoch" if not cv.get("limited") else "Trainer running-lowest loss (cannot show overfitting)",
                             cv["epochs"], cv["raw"], cv["smooth"], best=zone.get("best_epoch"), win=zone.get("window"),
                             onset=zone.get("onset_epoch"), cands=cv.get("cand_epochs"))
        if svg:
            parts.append(f'<div class="nr-subhead">Loss curve</div>{svg}')
    sec = zone.get("secondary") or {}
    if sec:
        key = sec_key if sec_key in sec else next(iter(sec))
        sd = sec[key]
        svg2 = _nrd_chart_svg(NRD_LABELS.get(key, key), sd["epochs"], sd["raw"], sd["smooth"], best=zone.get("best_epoch"), onset=zone.get("onset_epoch"), color="#F59E0B")
        if svg2:
            parts.append(f'<div style="margin-top:8px">{svg2}</div>')
    if zone.get("checks"):
        parts.append('<div class="nr-subhead">Instability checks</div><div class="nr-stats">' + "".join(_metric_cell(c) for c in zone["checks"]) + "</div>")
    if zone.get("metrics"):
        parts.append('<div class="nr-subhead">Logged metrics</div><div class="nr-stats">' + "".join(_metric_cell(m) for m in zone["metrics"]) + "</div>")
    ranked = zone.get("ranked_checkpoints") or []
    if ranked:
        mdir = _nrd_model_dir(model)
        rows = []
        for i, rk in enumerate(ranked, 1):
            p = (mdir / rk["checkpoint"]) if mdir else None
            link = f'<a class="nr-link" href="{_file_url(p)}" download="{_esc(p.name)}">Download</a>' if p is not None and p.is_file() else '<span class="nr-note">not on disk</span>'
            mel = f"{float(rk['mel_loss']):.3f}" if rk.get("mel_loss") is not None else "-"
            drift = f"{float(rk['drift_pct']):+.1f}%" if rk.get("drift_pct") is not None else ""
            rows.append(f'<tr><td><b style="color:var(--nr-text)">#{i}</b> e{rk["epoch"]}</td><td>{_esc(rk.get("tag", ""))}</td><td style="font-family:var(--nr-mono)">{mel} {drift}</td><td>{link}</td></tr>')
        parts.append('<div class="nr-subhead">Checkpoints ranked</div><table class="nr-table"><thead><tr><th>Epoch</th><th>Assessment</th><th>Mel vs best</th><th></th></tr></thead><tbody>'
                     + "".join(rows) + "</tbody></table>")
    ds = zone.get("dataset")
    parts.append('<div class="nr-subhead">Dataset audio profile</div>')
    if ds and ds.get("ok"):
        qcol = {"good": "var(--nr-ok)", "fair": "var(--nr-warn)", "poor": "var(--nr-bad)"}.get(ds.get("quality"), "var(--nr-muted)")
        parts.append(f'<div class="nr-note" style="margin-bottom:6px">Overall: <b style="color:{qcol}">{_esc(str(ds.get("quality", "")).upper())}</b> · '
                     f'{ds.get("bad", 0)} failing · {ds.get("watch", 0)} to watch · {ds.get("analyzed", 0)} of {ds.get("clips", 0)} clips analysed</div>')
        parts.append('<div class="nr-stats">' + "".join(_metric_cell(c) for c in ds.get("checks", [])) + "</div>")
        if ds.get("outliers"):
            parts.append('<details style="margin-top:8px"><summary class="nr-note" style="cursor:pointer">Noisy or mismatched clips</summary>'
                         + "".join(f'<div class="nr-note" style="font-family:var(--nr-mono)">{_esc(o["name"])} · {o["dev_db"]} dB from the dataset average</div>' for o in ds["outliers"])
                         + "</details>")
    else:
        msg = ds.get("error") if ds and ds.get("error") else "No sliced dataset audio found. Run Preprocess first."
        parts.append(f'<div class="nr-note">{_esc(msg)}</div>')
    return "".join(parts)


@_user_action
def diagnostics_action(model: str, pasted: str, sec_key: str | None, force_profile: bool = False, keep_epoch: int | None = None):
    model = str(model or "").strip()
    pasted = str(pasted or "")
    if not model and not pasted.strip():
        return ('<div class="nr-empty">Pick a model and press Analyze. Diagnostics reads TensorBoard events, the training log, saved checkpoints and your dataset slices.</div>',
                gr.update(choices=[], value=None, visible=False), gr.update(choices=[], value=None), "", gr.update(visible=False))
    sev, total, sr = _model_train_params(model) if model else (5, 200, 32000)
    ratings = _nrd_feedback_load(model) if model else {}
    try:
        zone = _nrd_run(model, sev, total, sr, ratings, pasted, force_profile=force_profile, stop_patience=_nr_settings()["stop_patience"])
    except Exception as exc:
        return (_status(f"Diagnostics could not read this model's training data: {_esc(exc)}", "bad"), gr.update(visible=False),
                gr.update(choices=[], value=None), "", gr.update(visible=False))
    _DIAG_LAST.update({"model": model, "zone": zone})
    sec = zone.get("secondary") or {}
    key = sec_key if sec_key in sec else (next(iter(sec)) if sec else None)
    sec_upd = gr.update(choices=[(NRD_LABELS.get(k, k), k) for k in sec], value=key, visible=bool(sec))
    ranked = zone.get("ranked_checkpoints") or []
    eps = sorted({int(r["epoch"]) for r in ranked} | set(ratings) | ({int(keep_epoch)} if keep_epoch is not None else set()))
    best = zone.get("best_epoch")
    if keep_epoch is not None and int(keep_epoch) in eps:
        rate_val = int(keep_epoch)
    else:
        rate_val = best if best in eps else (eps[0] if eps else None)
    rate_upd = gr.update(choices=[(f"Epoch {e}" + (" (recommended)" if e == best else ""), e) for e in eps], value=rate_val)
    rated = " ".join(f'<span class="nr-badge">e{e}: {_esc(r)}</span>' for e, r in sorted(ratings.items()))
    rated_h = f'<div class="nr-note">Your ratings: {rated}</div>' if ratings else '<div class="nr-note">No ratings yet. Rating epochs after listening makes the recommendation respect your ears.</div>'
    bc = zone.get("best_checkpoint") or {}
    open_upd = gr.update(visible=bool(bc.get("exists") and bc.get("path")))
    return _diag_html(model, zone, key), sec_upd, rate_upd, rated_h, open_upd


@_user_action
def diag_secondary(sec_key: str):
    zone = _DIAG_LAST.get("zone")
    if not zone:
        return gr.skip()
    return _diag_html(_DIAG_LAST.get("model", ""), zone, sec_key)


@_user_action
def rate_epoch_action(model: str, epoch: Any, rating: str, pasted: str, sec_key: str | None):
    if not model:
        raise gr.Error("Pick a model first.")
    if epoch in (None, ""):
        raise gr.Error("Pick an epoch to rate.")
    ratings = dict(_nrd_feedback_load(model))
    if rating == "clear":
        ratings.pop(int(epoch), None)
    elif rating in ("clean", "undertrained", "overtrained"):
        ratings[int(epoch)] = rating
    else:
        raise gr.Error("Choose how that epoch sounded.")
    _nrd_feedback_save(model, ratings)
    gr.Info(f"Epoch {int(epoch)}: rating cleared" if rating == "clear" else f"Epoch {int(epoch)} rated {rating}")
    return (*diagnostics_action(model, pasted, sec_key, keep_epoch=int(epoch)), gr.update(value=None))


@_user_action
def open_best_in_convert():
    zone = _DIAG_LAST.get("zone") or {}
    bc = zone.get("best_checkpoint") or {}
    if not bc.get("path") or not Path(bc["path"]).is_file():
        raise gr.Error("The recommended checkpoint is not on disk.")
    _drop_cache("weights", "indexes")
    rel = _rel(Path(bc["path"]))
    return (gr.update(choices=_weight_choices(), value=rel), gr.update(choices=_index_choices(), value=_match_index(rel)), gr.Tabs(selected="convert"))


# ==============================================================================
# SETTINGS, UPDATES, RUNTIME INFO
# ==============================================================================
def settings_values():
    cfg = _applio_cfg()
    hr = cfg["rmvpe_high_register"]
    author = str(cfg.get("model_author") or "")
    st = _nr_settings()
    return (cfg.get("precision", "fp16"), "" if author == "None" else author, hr["enabled"], hr["mode"], hr["f0_ceil"], st["auto_index"],
            st["studio_off"], st["studio_off_min"])


@_user_action
def save_settings_action(precision: str, author: str, hr_on: bool, hr_mode: str, hr_ceil: float, auto_index: bool, studio_off: bool = True,
                         studio_off_min: float = 15):
    author = re.sub(r"[\r\n\t]", " ", str(author or "")).strip()[:64]
    _save_applio_cfg({
        "precision": precision if precision in ("fp16", "bf16", "fp32") else "fp16",
        "model_author": author or "None",
        "rmvpe_high_register": {"enabled": bool(hr_on), "mode": hr_mode if hr_mode in ("true_pitch", "fold") else "true_pitch", "f0_ceil": float(max(1000, min(2000, hr_ceil or 1250)))},
    })
    try:
        off_min = max(5, min(120, int(float(studio_off_min or 15))))
    except (TypeError, ValueError):
        off_min = 15
    _save_nr_settings({"auto_index": bool(auto_index), "studio_off": bool(studio_off), "studio_off_min": off_min})
    gr.Info("Settings saved")
    return _status("Saved. Training settings apply to the next run; conversion settings apply immediately.", "ok"), bool(auto_index)


def _fetch_remote(name: str) -> tuple[int, str]:
    req = urllib.request.Request(f"{RAW_BASE}/{name}?t={int(time.time())}", headers={"User-Agent": "NoRegretsRVC", "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        txt = resp.read().decode("utf-8", errors="replace")
    m = re.search(r"NR_BUILD_REV\s*=\s*(\d+)", txt)
    return (int(m.group(1)) if m else 0), txt


@_user_action
def check_updates_action():
    try:
        rev, _ = _fetch_remote("app.py")
    except Exception as exc:
        return _status(f"Could not reach GitHub: {_esc(exc)}", "warn"), gr.update(visible=False)
    if rev > NR_BUILD_REV:
        return _status(f"Build <b>{rev}</b> is available (you have {NR_BUILD_REV}).", "ok"), gr.update(visible=True)
    return _status(f"You are on the latest build ({NR_BUILD_REV}).", "ok"), gr.update(visible=False)


def _schedule_restart() -> bool:
    if "1" not in (os.environ.get("NR_SUPERVISOR"), os.environ.get("NR_KAGGLE_SUPERVISOR")):
        return False
    RESTART_FLAG.write_text("1", encoding="utf-8")
    threading.Timer(1.2, lambda: os._exit(0)).start()
    return True


def _restart_hint() -> str:
    if PLATFORM == "lightning":
        return "Reload this page in about 20 seconds. Lightning Port and Ngrok links stay the same; with Gradio Share, a new link appears in the notebook."
    return "With a Gradio share link, a new link appears in the Kaggle notebook output in about 20 seconds."


@_user_action
def apply_update_action():
    fetched: dict[str, str] = {}
    try:
        for name, marker in (("app.py", "CRIMSON_CSS"), ("gradio_theme.py", "build_crimson_theme"), ("noregrets_turbo.py", "def apply(")):
            rev, txt = _fetch_remote(name)
            compile(txt, name, "exec")
            if marker not in txt:
                raise ValueError(f"{name} looks incomplete")
            fetched[name] = txt
    except Exception as exc:
        return _status(f"Update aborted, nothing was changed: {_esc(exc)}", "bad")
    new_rev = int(re.search(r"NR_BUILD_REV\s*=\s*(\d+)", fetched["app.py"]).group(1))
    if new_rev <= NR_BUILD_REV:
        return _status("Already up to date.", "ok")
    for name, txt in fetched.items():
        cur = Path(now_dir) / name
        if cur.is_file():
            shutil.copyfile(cur, NR_STATE_DIR / f"{name}.bak")
        cur.write_text(txt, encoding="utf-8")
    if _schedule_restart():
        return _status(f"Updated to build {new_rev}. Restarting now. {_restart_hint()}", "ok")
    return _status(f"Updated to build {new_rev}. Restart the WebUI to load it.", "ok")


@_user_action
def restart_action():
    if _schedule_restart():
        return _status(f"Restarting. {_restart_hint()}", "warn")
    return _status("Restart is only available when the WebUI was started from a NoRegretsRVC notebook (Kaggle or Lightning AI).", "warn")


@_user_action
def clear_outputs_action():
    freed = 0
    for base in (OUTPUT_DIR, EXPORT_DIR):
        if base.is_dir():
            for p in base.rglob("*"):
                try:
                    if p.is_file():
                        freed += p.stat().st_size
                except OSError:
                    pass
            shutil.rmtree(base, ignore_errors=True)
    with _RECENT_LOCK:
        _RECENT.clear()
    return _status(f"Removed converted audio and export zips ({_fmt_bytes(freed)} freed).", "ok"), recent_html()


def runtime_html() -> str:
    gpus = _gpu_list()
    gpu_rows = "".join(f'<tr><td>GPU {g["index"]}</td><td>{_esc(g["name"])}</td><td>{g["used_mb"] / 1024:.1f} / {g["total_mb"] / 1024:.1f} GB</td><td>{g["util"]:.0f}%</td></tr>' for g in gpus)
    if not gpu_rows:
        gpu_rows = '<tr><td colspan="4">No NVIDIA GPU detected. Training needs a GPU accelerator.</td></tr>'
    applio_ver = (_read_json(ASSETS_DIR / "config_template.json", {}) or {}).get("version", "unknown")
    torch_ver = sys.modules["torch"].__version__ if "torch" in sys.modules else "not loaded yet"
    rows = [("NoRegretsRVC", f"Beta {APP_VERSION} · build {NR_BUILD_REV}"), ("Platform", PLATFORM_NAME), ("Gradio", gr.__version__), ("Applio", applio_ver),
            ("PyTorch", torch_ver), ("Python", sys.version.split()[0]), ("Disk", _disk_line())]
    info = "".join(f"<tr><td>{_esc(k)}</td><td colspan='3'>{_esc(v)}</td></tr>" for k, v in rows)
    return f'<table class="nr-table"><tbody>{info}{gpu_rows}</tbody></table>'


def topbar_html(chip: str = "", stamp: bool = True) -> str:
    if LOGO_PATH.is_file():
        logo = f'<img class="nr-logo" src="{_file_url(LOGO_PATH)}" alt="">'
    else:
        logo = '<div class="nr-logo nr-logo-fallback">NR</div>'
    now_attr = f' data-nr-now="{time.time():.3f}"' if stamp else ""
    return (
        f'<div class="nr-topbar"{now_attr}><div class="nr-brand">{logo}<div>'
        f'<div class="nr-wordmark">NoRegrets<b>RVC</b></div><div class="nr-sub">Voice model studio · Beta {APP_VERSION}</div></div></div>'
        f'<div class="nr-top-right"><span class="nr-chip"><span class="nr-dot{" ok" if _gpu_list() else " warn"}"></span>{_esc(_gpu_summary())}</span>'
        f'{chip}'
        f'<a class="nr-chip" href="{REPO_URL}" target="_blank" rel="noopener">GitHub</a></div></div>'
    )


# ==============================================================================
# INTERFACE
# ==============================================================================
def H(value: str = "", **kw: Any) -> gr.HTML:
    kw.setdefault("padding", False)
    return gr.HTML(value, js_on_load=None, apply_default_css=False, **kw)


def card(**kw: Any) -> gr.Column:
    return gr.Column(variant="panel", elem_classes=["nr-card"] + list(kw.pop("elem_classes", [])), **kw)


@_user_action
def convert_dispatch(mode: str, pth: str, index: str, audio: Any, tts_text: str, tts_voice: str, tts_rate: float, files: Any, *vals: Any, progress=gr.Progress()):
    if mode == "Batch":
        out_html, rec = batch_action(files, pth, index, *vals, progress=progress)
        return gr.skip(), _status("Batch finished. Files are listed below.", "ok"), out_html, rec
    out, status, rec = convert_action(mode, pth, index, audio, tts_text, tts_voice, tts_rate, *vals)
    return out, status, "", rec


@_user_action
def on_load():
    job = _job()
    _drop_cache("weights", "indexes", "datasets")
    mon, top, sig = poll_monitor(None)
    active = job.get("model_name") if job.get("alive") else None
    models = _list_models()
    d = _ui_defaults()
    if active:
        sr = int(job.get("sample_rate") or d["sample_rate"])
        voc = str(job.get("vocoder") or d["vocoder"])
        pre_upd, custom_upd = pretrain_ui(sr, voc, str(job.get("pretrained") or d["pretrained"]))
        form = (sr, voc, int(job.get("total_epoch") or d["total_epoch"]), int(job.get("save_every_epoch") or d["save_every_epoch"]),
                int(job.get("batch_size") or d["batch_size"]))
    else:
        pre_upd, custom_upd = pretrain_ui(d["sample_rate"], d["vocoder"], d["pretrained"])
        form = (gr.skip(),) * 5
    return (
        mon, top, sig,
        gr.update(choices=models, value=active),
        gr.update(choices=_list_datasets(), value=job.get("dataset") if active and job.get("dataset") else None),
        gr.update(choices=_weight_choices(), value=None),
        gr.update(choices=_index_choices(), value=None),
        gr.update(choices=free_voice_choices(), value=None),
        _nr_settings()["auto_index"],
        *form, pre_upd, custom_upd,
    )


@_user_action
def on_models_tab():
    _drop_cache("weights", "indexes")
    models = _list_models()
    wc = _weight_choices()
    return (models_table_html(), gr.update(choices=models), gr.update(choices=models), gr.update(choices=wc),
            gr.update(choices=wc), gr.update(choices=wc), pretrain_library_html())


@_user_action
def on_diag_tab(current: str):
    models = _list_models()
    job = _job()
    pick = current if current in models else (job.get("model_name") if job.get("model_name") in models else None)
    return gr.update(choices=models, value=pick)


def build_ui() -> gr.Blocks:
    d = _ui_defaults()
    cpu = max(1, min(64, os.cpu_count() or 1))
    wave = gr.WaveformOptions(waveform_color="#57202A", waveform_progress_color="#E51923")
    with gr.Blocks(title="NoRegretsRVC", analytics_enabled=False) as demo:
        mon_sig = gr.State("")
        auto_idx = gr.State(False)
        topbar = H(topbar_html(_status_chip_html({}), stamp=False))

        with gr.Tabs(elem_classes="nr-tabs", selected="train") as tabs:
            # ---------------------------------------------------------------- TRAIN
            with gr.Tab("Train", id="train"):
                H('<div class="nr-page-intro">Train a voice in three steps. Jobs run in the background, so you can close this page and come back later.</div>')
                with gr.Row(equal_height=False):
                    with gr.Column(scale=7, min_width=380):
                        with card():
                            H(_head(1, "Name and dataset", _ptext("Pick a folder of recordings from /kaggle/input or upload them.",
                                                                  "Pick a folder of recordings from your Studio files (drag one into the file browser) or upload them.",
                                                                  "Pick a folder of recordings from assets/datasets or upload them.")
                                      + " 10 to 30 minutes of clean, dry speech gives the best results."))
                            tr_model = gr.Dropdown(label="Model name", choices=[], value=None, allow_custom_value=True, filterable=True,
                                                   info="Type a new name, or pick an existing model to keep training it.")
                            with gr.Row(equal_height=False, elem_classes="nr-inline"):
                                tr_dataset = gr.Dropdown(label="Dataset folder", choices=[], value=None, allow_custom_value=True, filterable=True, scale=8)
                                tr_ds_refresh = gr.Button("↻", elem_classes="nr-icon-btn", scale=0, min_width=46)
                            tr_upload = gr.File(label="Or upload audio files / a .zip", file_count="multiple", file_types=["audio", ".zip"], height=150)
                            tr_ds_info = H("")
                        with card():
                            H(_head(2, "Training settings", _ptext("The defaults suit most voices on Kaggle's T4 GPUs.",
                                                                    "The defaults suit most voices on a single Lightning GPU (T4, L4 or bigger).",
                                                                    "The defaults suit most voices.")))
                            with gr.Row():
                                tr_sr = gr.Radio(label="Sample rate", choices=[("32k", 32000), ("40k", 40000), ("48k", 48000)], value=int(d["sample_rate"]))
                                tr_voc = gr.Dropdown(label="Vocoder", choices=["HiFi-GAN", "MRF HiFi-GAN", "RefineGAN"], value=d["vocoder"])
                            with gr.Row():
                                tr_epochs = gr.Slider(label="Epochs", minimum=10, maximum=2000, step=10, value=int(d["total_epoch"]))
                                tr_save = gr.Slider(label="Save every N epochs", minimum=1, maximum=100, step=1, value=int(d["save_every_epoch"]))
                            with gr.Row():
                                tr_bs = gr.Slider(label="Batch size (per GPU)", minimum=1, maximum=32, step=1, value=int(d["batch_size"]))
                                tr_pre = gr.Dropdown(label="Pretrained base", choices=list(dict.fromkeys(["Applio default", d["pretrained"]])), value=d["pretrained"])
                            with gr.Row(visible=False) as tr_custom_row:
                                tr_cg = gr.Dropdown(label="Custom G (file or link)", choices=[], allow_custom_value=True, filterable=True)
                                tr_cd = gr.Dropdown(label="Custom D (file or link)", choices=[], allow_custom_value=True, filterable=True)
                            with gr.Accordion("Advanced", open=False, elem_classes="nr-acc"):
                                with gr.Row():
                                    tr_f0 = gr.Dropdown(label="Pitch extraction", choices=["rmvpe", "crepe", "fcpe"], value=d["f0_method"])
                                    tr_emb = gr.Dropdown(label="Embedder", choices=EMBEDDERS, value=d["embedder"])
                                with gr.Row():
                                    tr_cut = gr.Dropdown(label="Audio slicing", choices=["Automatic", "Simple", "Skip"], value=d["cut_preprocess"])
                                    tr_norm = gr.Dropdown(label="Volume normalization (peak)", choices=[("Off (recommended)", "none"), ("Per file", "pre"), ("Per slice", "post")], value=d["normalization"],
                                                          info="Applio's peak normalization, not loudness (LUFS). Only worth it if your files were recorded at very different volumes; per slice also lifts quiet slices and their noise.")
                                with gr.Row():
                                    tr_chunk = gr.Slider(label="Slice length (s)", minimum=0.5, maximum=5.0, step=0.5, value=float(d["chunk_len"]))
                                    tr_overlap = gr.Slider(label="Slice overlap (s)", minimum=0.0, maximum=0.4, step=0.1, value=float(d["overlap_len"]))
                                with gr.Row():
                                    tr_mutes = gr.Slider(label="Silent reference files", minimum=0, maximum=10, step=1, value=int(d["include_mutes"]))
                                    tr_idx_algo = gr.Radio(label="Index algorithm", choices=["Auto", "Faiss", "KMeans"], value=d["index_algorithm"])
                                with gr.Row():
                                    tr_cores = gr.Slider(label="CPU cores", minimum=1, maximum=cpu, step=1, value=cpu)
                                    tr_gpu = gr.Textbox(label="GPUs", value=_default_gpu_arg(), info=_ptext("0 uses one GPU, 0-1 uses both Kaggle T4s.",
                                                                                                   "0 uses the first GPU, 0-1 uses the first two.",
                                                                                                   "0 uses the first GPU, 0-1 uses the first two."))
                                tr_effects = gr.Checkbox(label="High-pass filter while slicing (removes low rumble)", value=bool(d["process_effects"]))
                                tr_sol = gr.Checkbox(label=_ptext("Keep only the latest resume checkpoint (strongly recommended on Kaggle's 20 GB disk)",
                                                                 "Keep only the latest resume checkpoint (recommended, saves Studio storage)",
                                                                 "Keep only the latest resume checkpoint (recommended, saves disk space)"), value=bool(d["save_only_latest"]))
                                tr_cache = gr.Checkbox(label="Cache the dataset in GPU memory (faster, small datasets only)", value=bool(d["cache_data_in_gpu"]))
                                tr_ckpt = gr.Checkbox(label="Gradient checkpointing (less VRAM, slower)", value=bool(d["checkpointing"]))
                                tr_fresh = gr.Checkbox(label="Start over: delete this model's previous checkpoints first", value=False)
                        with card():
                            H(_head(3, "Run", "Start training runs every step in order: preprocess, extract features, train, then build the index."))
                            with gr.Row():
                                tr_start = gr.Button("Start training", variant="primary", scale=3)
                                tr_stop = gr.Button("Stop", variant="stop", scale=1)
                            with gr.Row(equal_height=False):
                                tr_autostop = gr.Checkbox(label="Stop automatically at the suggested stop point", value=False, scale=3,
                                                          info="Off by default. Stops once mel has gone the patience without a real gain (the Still improving test), keeps every checkpoint and builds the index.")
                                tr_patience = gr.Slider(label="Patience (epochs, 0 = auto)", minimum=0, maximum=100, step=1, value=0, scale=2,
                                                        info="Auto is 20% of the planned epochs, between 3 and 25.")
                            with gr.Accordion("Run a single step", open=False, elem_classes="nr-acc"):
                                with gr.Row(elem_classes="nr-btn-row"):
                                    tr_b_pre = gr.Button("1 · Preprocess", size="sm")
                                    tr_b_ext = gr.Button("2 · Extract features", size="sm")
                                    tr_b_tr = gr.Button("3 · Train only", size="sm")
                                    tr_b_idx = gr.Button("4 · Build index", size="sm")
                                    tr_b_idx_stop = gr.Button("Stop index build", size="sm", variant="stop")
                                H('<div class="nr-note">Build index works while training runs, once feature extraction has finished. It has its own slot, so stopping training does not stop it and the other way round. Training only and resumed runs keep the existing index.</div>')
                            tr_status = H("")
                    with gr.Column(scale=5, min_width=340, elem_classes="nr-sticky"):
                        with card():
                            tr_monitor = H(_monitor_html({}))

            # -------------------------------------------------------------- CONVERT
            with gr.Tab("Convert", id="convert"):
                H('<div class="nr-page-intro">Turn any recording or text into your trained voice. Nothing is pre-selected: choose the voice file and index you want each time.</div>')
                with gr.Row(equal_height=False):
                    with gr.Column(scale=7, min_width=380):
                        with card():
                            H(_head(1, "Voice"))
                            with gr.Row(equal_height=False, elem_classes="nr-inline"):
                                cv_pth = gr.Dropdown(label="Voice model (.pth)", choices=[], value=None, filterable=True, scale=6)
                                cv_idx = gr.Dropdown(label="Index (.index)", choices=[], value=None, filterable=True, scale=5)
                                cv_refresh = gr.Button("↻", elem_classes="nr-icon-btn", scale=0, min_width=46)
                        with card():
                            H(_head(2, "Input"))
                            cv_mode = gr.Radio(choices=["Audio", "Text to speech", "Batch"], value="Audio", show_label=False)
                            with gr.Column(visible=True, elem_classes="nr-flat") as cv_audio_box:
                                cv_audio = gr.Audio(label="Audio to convert", sources=["upload", "microphone"], type="filepath", waveform_options=wave)
                                cv_free = gr.Dropdown(label="Or try a free test voice", choices=[], value=None)
                            with gr.Column(visible=False, elem_classes="nr-flat") as cv_tts_box:
                                cv_text = gr.Textbox(label="Text", lines=4, max_lines=12, placeholder="Type what the voice should say...")
                                with gr.Row():
                                    cv_tts_voice = gr.Dropdown(label="Speaker (Edge TTS, needs internet)", choices=_tts_voices(), value="en-US-AndrewNeural", filterable=True, allow_custom_value=True)
                                    cv_tts_rate = gr.Slider(label="Speaking speed (%)", minimum=-100, maximum=100, step=5, value=0)
                            with gr.Column(visible=False, elem_classes="nr-flat") as cv_batch_box:
                                cv_files = gr.File(label="Audio files to convert", file_count="multiple", file_types=["audio"], height=120)
                        with card():
                            H(_head(3, "Settings"))
                            with gr.Row():
                                cv_pitch = gr.Slider(label="Pitch (semitones)", minimum=-24, maximum=24, step=1, value=0, info="+12 for a male to female voice, -12 for female to male.")
                                cv_index_rate = gr.Slider(label="Index strength", minimum=0, maximum=1, step=0.05, value=0.5, info="Higher copies more of the model's accent and timbre.")
                            with gr.Row():
                                cv_f0 = gr.Dropdown(label="Pitch extraction", choices=F0_INFER, value="rmvpe")
                                cv_fmt = gr.Dropdown(label="Output format", choices=["WAV", "MP3", "FLAC", "OGG", "M4A"], value="WAV")
                            with gr.Accordion("More settings", open=False, elem_classes="nr-acc"):
                                with gr.Row():
                                    cv_protect = gr.Slider(label="Protect consonants and breaths", minimum=0, maximum=0.5, step=0.01, value=0.33, info="Lower protects more; 0.5 turns it off.")
                                    cv_volume = gr.Slider(label="Volume envelope", minimum=0, maximum=1, step=0.05, value=1.0, info="1 keeps the voice model's own loudness. Lower values follow the input's loudness contour, 0 copies it fully.")
                                with gr.Row():
                                    cv_clean = gr.Radio(label="Noise cleanup", choices=[("Off", "off"), ("Light", "light"), ("Speech", "speech")], value="off")
                                    cv_clean_s = gr.Slider(label="Cleanup strength", minimum=1, maximum=30, step=1, value=12)
                                with gr.Row():
                                    cv_auto = gr.Checkbox(label="Autotune", value=False)
                                    cv_auto_s = gr.Slider(label="Autotune strength", minimum=0, maximum=1, step=0.05, value=1.0)
                                with gr.Row():
                                    cv_prop = gr.Checkbox(label="Auto pitch: move the input into the model's range", value=False)
                                    cv_prop_hz = gr.Slider(label="Model's typical pitch (Hz)", minimum=50, maximum=1200, step=5, value=155, info="About 155 for male voices, 255 for female voices.")
                                with gr.Row():
                                    cv_emb = gr.Dropdown(label="Embedder (filled in from the model when known)", choices=EMBEDDERS, value="contentvec")
                                    cv_form = gr.Checkbox(label="Formant shifting", value=False)
                                with gr.Row():
                                    cv_form_q = gr.Slider(label="Formant quefrency", minimum=0, maximum=16, step=0.1, value=1.0)
                                    cv_form_t = gr.Slider(label="Formant timbre", minimum=0, maximum=16, step=0.1, value=1.0)
                            cv_go = gr.Button("Convert", variant="primary", size="lg")
                    with gr.Column(scale=5, min_width=340, elem_classes="nr-sticky"):
                        with card():
                            H(_head("", "Result"))
                            cv_out = gr.Audio(label="Converted audio", type="filepath", interactive=False, waveform_options=wave)
                            cv_status = H("")
                            cv_batch_out = H("")
                        with card():
                            H(_head("", "Recent conversions"))
                            cv_recent = H(recent_html())

            # --------------------------------------------------------------- MODELS
            with gr.Tab("Models", id="models") as models_tab:
                H('<div class="nr-page-intro">Download what you trained, bring in models from elsewhere, blend voices and manage pretrained bases. Downloads stream straight from disk.</div>')
                with gr.Row(equal_height=False):
                    with gr.Column(scale=7, min_width=380):
                        with card():
                            with gr.Row(equal_height=False, elem_classes="nr-headrow"):
                                H(_head("", "Your models"))
                                md_refresh = gr.Button("↻ Refresh", size="sm", scale=0, min_width=110)
                            md_table = H('<div class="nr-empty">Loading...</div>')
                        with card():
                            H(_head("", "Files and export", "Every saved epoch, the index, and a one-click zip of the latest voice + index."))
                            with gr.Row(equal_height=False, elem_classes="nr-inline"):
                                md_model = gr.Dropdown(label="Model", choices=[], value=None, filterable=True, scale=4)
                                md_export = gr.Button("Export .zip", variant="primary", scale=1, min_width=130)
                            md_export_status = H("")
                            md_files = H('<div class="nr-empty">Pick a model to see its files.</div>')
                        with card():
                            H(_head("", "Inspect a voice file", "Reads the model's own metadata safely (no code inside the file is ever run)."))
                            md_inspect = gr.Dropdown(label="Voice file", choices=[], value=None, filterable=True)
                            md_inspect_out = H("")
                        with card():
                            H(_head("", "Delete a model", "Removes the model's whole folder: every epoch, the index and the training log."))
                            del_model = gr.Dropdown(label="Model", choices=[], value=None)
                            del_confirm = gr.Checkbox(label="I understand this permanently deletes the model folder", value=False)
                            del_go = gr.Button("Delete", variant="stop")
                            del_status = H("")
                    with gr.Column(scale=5, min_width=340):
                        with card():
                            H(_head("", "Import a model"))
                            md_up = gr.File(label=".pth, .index or .zip", file_count="multiple", file_types=[".pth", ".index", ".zip"], height=150)
                            with gr.Row(equal_height=False, elem_classes="nr-inline"):
                                md_up_name = gr.Textbox(label="Save as (optional)", placeholder="Model name", scale=3)
                                md_up_go = gr.Button("Import", scale=1, min_width=100)
                            md_link = gr.Textbox(label="Or download from a link", placeholder="Hugging Face, Google Drive or a direct .zip/.pth URL")
                            md_link_go = gr.Button("Download")
                            md_import_status = H("")
                        with card():
                            H(_head("", "Voice blender", "Mix two voice models of the same sample rate into a new one."))
                            bl_name = gr.Textbox(label="New model name", placeholder="Blend name")
                            bl_a = gr.Dropdown(label="Voice A", choices=[], value=None, filterable=True)
                            bl_b = gr.Dropdown(label="Voice B", choices=[], value=None, filterable=True)
                            bl_ratio = gr.Slider(label="Share of voice A", minimum=0, maximum=1, step=0.05, value=0.5)
                            bl_go = gr.Button("Blend")
                            bl_status = H("")
                        with card():
                            H(_head("", "Pretrained bases", "Downloaded automatically when training starts; grab them early here if you like."))
                            with gr.Row():
                                pt_sr = gr.Radio(label="Sample rate", choices=[("32k", 32000), ("40k", 40000), ("48k", 48000)], value=32000)
                            pt_name = gr.Dropdown(label="Pretrained", choices=[], value=None)
                            pt_go = gr.Button("Download")
                            pt_status = H("")
                            pt_lib = H("")

            # ---------------------------------------------------------- DIAGNOSTICS
            with gr.Tab("Diagnostics", id="diagnostics") as diag_tab:
                H('<div class="nr-page-intro">Find the best epoch to keep. Diagnostics uses only measured data: TensorBoard losses, the training log, saved checkpoints, your dataset audio and your own listening ratings.</div>')
                with card():
                    with gr.Row(equal_height=False, elem_classes="nr-inline"):
                        dg_model = gr.Dropdown(label="Model", choices=[], value=None, filterable=True, scale=4)
                        dg_go = gr.Button("Analyze", variant="primary", scale=1, min_width=120)
                        dg_reprofile = gr.Button("Re-measure dataset", scale=1, min_width=160)
                    with gr.Accordion("Analyze a pasted training log instead", open=False, elem_classes="nr-acc"):
                        dg_paste = gr.Textbox(label="Training log", lines=6, max_lines=14, placeholder="Paste Applio training output here (lines with epoch=, step=, lowest_value=)")
                with gr.Row(equal_height=False):
                    with gr.Column(scale=8, min_width=420):
                        with card():
                            dg_sec = gr.Dropdown(label="Second chart", choices=[], value=None, visible=False)
                            dg_out = H('<div class="nr-empty">Pick a model and press Analyze.</div>')
                    with gr.Column(scale=4, min_width=300, elem_classes="nr-sticky"):
                        with card():
                            H(_head("", "Rate what you hear", "Convert a short clip with an epoch, listen, then tell Diagnostics how it sounded."))
                            dg_rate_ep = gr.Dropdown(label="Epoch", choices=[], value=None)
                            dg_rate = gr.Radio(label="It sounded", choices=_RATING_CHOICES, value=None)
                            dg_rate_go = gr.Button("Save rating")
                            dg_rated = H("")
                            dg_open = gr.Button("Use the recommended epoch in Convert", variant="primary", visible=False)

            # ------------------------------------------------------------- SETTINGS
            with gr.Tab("Settings", id="settings") as settings_tab:
                p, author, hr_on, hr_mode, hr_ceil, a_idx, s_off, s_off_min = settings_values()
                H('<div class="nr-page-intro">' + _ptext("Preferences are stored on the notebook disk, so they survive WebUI restarts and updates.",
                                                         "Preferences are stored in your Studio, so they survive WebUI restarts, updates and Studio restarts.",
                                                         "Preferences are stored on disk, so they survive WebUI restarts and updates.") + '</div>')
                with gr.Row(equal_height=False):
                    with gr.Column(scale=6, min_width=380):
                        with card():
                            H(_head("", "Training", "Written to Applio's settings file, so training actually uses them."))
                            st_prec = gr.Radio(label="Training precision", choices=[("FP16 (T4 and P100)", "fp16"), ("BF16 (A100, L4 and newer)", "bf16"), ("FP32 (slowest, most stable)", "fp32")], value=p,
                                               info="BF16 runs fall back to FP16 by themselves on GPUs without native BF16, such as the T4.")
                            st_author = gr.Textbox(label="Model author", value=author, placeholder="Your name or handle, stored inside exported .pth files")
                        with card():
                            H(_head("", "High-pitched voices", "Helps RMVPE track very high voices (singing, children, falsetto). Applies to new feature extractions and conversions."))
                            st_hr_on = gr.Checkbox(label="Extend RMVPE's high register", value=hr_on)
                            with gr.Row():
                                st_hr_mode = gr.Radio(label="Mode", choices=[("Track true pitch", "true_pitch"), ("Fold octave errors", "fold")], value=hr_mode)
                                st_hr_ceil = gr.Slider(label="Upper limit (Hz)", minimum=1000, maximum=2000, step=10, value=hr_ceil)
                        with card():
                            H(_head("", "Convert"))
                            st_auto_idx = gr.Checkbox(label="When I pick a voice model, also pick its matching index", value=a_idx)
                        with card(visible=PLATFORM == "lightning"):
                            H(_head("", "Lightning credits", "An open WebUI keeps the Studio awake, and an awake GPU Studio uses credits. "
                                    "NoRegretsRVC can turn the Studio off for you when nothing is running and nobody is using the WebUI. "
                                    "It waits the time below after a job ends, or an hour if no job has run yet."
                                    + ("" if _studio_off_ready() else " This only works when the WebUI was started from the NoRegretsRVC Lightning notebook.")))
                            st_off = gr.Checkbox(label="Turn the Studio off when it is left idle", value=s_off)
                            st_off_min = gr.Slider(label="Minutes to wait after a job ends", minimum=5, maximum=120, step=5, value=s_off_min)
                        st_save = gr.Button("Save settings", variant="primary")
                        st_status = H("")
                    with gr.Column(scale=5, min_width=340):
                        with card():
                            H(_head("", "Updates", f"Running Beta {APP_VERSION}, build {NR_BUILD_REV}."))
                            with gr.Row():
                                up_check = gr.Button("Check for updates")
                                up_restart = gr.Button("Restart WebUI")
                            up_apply = gr.Button("Install update and restart", variant="primary", visible=False)
                            up_status = H("")
                        with card():
                            H(_head("", "Storage"))
                            st_clear = gr.Button("Delete converted audio and export zips")
                            st_clear_status = H("")
                        with card():
                            with gr.Row(equal_height=False, elem_classes="nr-headrow"):
                                H(_head("", "Runtime"))
                                st_info_refresh = gr.Button("↻", elem_classes="nr-icon-btn", scale=0, min_width=46)
                            st_info = H("")

        timer = gr.Timer(2.0)

        # ------------------------------------------------------------------ EVENTS
        train_inputs = [tr_model, tr_dataset, tr_sr, tr_voc, tr_epochs, tr_bs, tr_save, tr_pre, tr_cg, tr_cd, tr_f0, tr_emb, tr_cores, tr_gpu,
                        tr_cut, tr_chunk, tr_overlap, tr_norm, tr_effects, tr_mutes, tr_idx_algo, tr_sol, tr_cache, tr_ckpt, tr_fresh]
        job_outputs = [tr_status, tr_monitor, topbar, mon_sig]
        tr_b_idx.click(index_job_action, inputs=[tr_model, tr_idx_algo], outputs=job_outputs, show_progress="hidden", concurrency_id="jobs", concurrency_limit=1)
        tr_b_idx_stop.click(stop_index_action, outputs=job_outputs, show_progress="minimal", show_progress_on=[tr_status], concurrency_id="jobs", concurrency_limit=1)
        tr_autostop.input(save_autostop_action, inputs=[tr_autostop, tr_patience], show_progress="hidden")
        tr_patience.release(save_autostop_action, inputs=[tr_autostop, tr_patience], show_progress="hidden")
        demo.load(autostop_values, outputs=[tr_autostop, tr_patience], show_progress="hidden")
        for btn, kind in ((tr_start, "all"), (tr_b_pre, "preprocess"), (tr_b_ext, "extract"), (tr_b_tr, "train")):
            btn.click(lambda *v, k=kind: start_job_action(k, *v), inputs=train_inputs, outputs=job_outputs, show_progress="hidden",
                      concurrency_id="jobs", concurrency_limit=1)
        tr_stop.click(stop_job_action, outputs=job_outputs, show_progress="minimal", show_progress_on=[tr_status], concurrency_id="jobs", concurrency_limit=1)
        timer.tick(poll_monitor, inputs=mon_sig, outputs=[tr_monitor, topbar, mon_sig], show_progress="hidden", trigger_mode="always_last")

        tr_ds_refresh.click(refresh_datasets, inputs=tr_dataset, outputs=tr_dataset, show_progress="hidden")
        tr_dataset.input(_dataset_summary, inputs=tr_dataset, outputs=tr_ds_info, show_progress="hidden", trigger_mode="always_last")
        tr_upload.upload(upload_dataset, inputs=[tr_upload, tr_model], outputs=[tr_dataset, tr_ds_info], show_progress="minimal")
        for src in (tr_sr, tr_voc):
            src.change(pretrain_ui, inputs=[tr_sr, tr_voc, tr_pre], outputs=[tr_pre, tr_custom_row], show_progress="hidden")
        tr_pre.change(lambda v: (gr.update(visible=v == "Custom files"), gr.update(choices=_custom_pretrain_files()), gr.update(choices=_custom_pretrain_files())),
                      inputs=tr_pre, outputs=[tr_custom_row, tr_cg, tr_cd], show_progress="hidden")

        cv_pth.input(on_voice_pick, inputs=[cv_pth, auto_idx], outputs=[cv_idx, cv_emb], show_progress="hidden")
        cv_refresh.click(refresh_voices, inputs=[cv_pth, cv_idx], outputs=[cv_pth, cv_idx], show_progress="hidden")
        cv_mode.change(lambda m: (gr.update(visible=m == "Audio"), gr.update(visible=m == "Text to speech"), gr.update(visible=m == "Batch")),
                       inputs=cv_mode, outputs=[cv_audio_box, cv_tts_box, cv_batch_box], show_progress="hidden")
        cv_free.input(pick_free_voice, inputs=cv_free, outputs=cv_audio, show_progress="hidden")
        convert_vals = [cv_pitch, cv_f0, cv_index_rate, cv_protect, cv_volume, cv_auto, cv_auto_s, cv_prop, cv_prop_hz, cv_clean, cv_clean_s, cv_fmt,
                        cv_emb, cv_form, cv_form_q, cv_form_t]
        cv_go.click(convert_dispatch, inputs=[cv_mode, cv_pth, cv_idx, cv_audio, cv_text, cv_tts_voice, cv_tts_rate, cv_files] + convert_vals,
                    outputs=[cv_out, cv_status, cv_batch_out, cv_recent], show_progress="full", show_progress_on=[cv_out],
                    concurrency_id="gpu", concurrency_limit=1)

        models_tab.select(on_models_tab, outputs=[md_table, md_model, del_model, md_inspect, bl_a, bl_b, pt_lib], show_progress="hidden")
        models_tab.select(catalog_names, inputs=pt_sr, outputs=pt_name, show_progress="hidden")
        md_refresh.click(on_models_tab, outputs=[md_table, md_model, del_model, md_inspect, bl_a, bl_b, pt_lib], show_progress="hidden")
        md_model.change(model_files_html, inputs=md_model, outputs=md_files, show_progress="hidden")
        md_export.click(export_zip_action, inputs=md_model, outputs=md_export_status, show_progress="minimal")
        md_inspect.change(inspect_action, inputs=md_inspect, outputs=md_inspect_out, show_progress="minimal")
        md_up_go.click(import_model_action, inputs=[md_up, md_up_name], outputs=[md_import_status, md_table, md_model], show_progress="minimal")
        md_link_go.click(download_link_action, inputs=md_link, outputs=[md_import_status, md_table, md_model], show_progress="minimal",
                         concurrency_id="net", concurrency_limit=2)
        bl_go.click(blend_action, inputs=[bl_name, bl_a, bl_b, bl_ratio], outputs=[bl_status, md_table], show_progress="minimal",
                    concurrency_id="gpu", concurrency_limit=1)
        pt_sr.change(catalog_names, inputs=pt_sr, outputs=pt_name, show_progress="hidden")
        pt_go.click(download_pretrain_action, inputs=[pt_name, pt_sr], outputs=[pt_status, pt_lib], show_progress="minimal",
                    concurrency_id="net", concurrency_limit=2)
        del_go.click(delete_model_action, inputs=[del_model, del_confirm], outputs=[del_status, md_table, del_model, del_confirm], show_progress="minimal")

        diag_outputs = [dg_out, dg_sec, dg_rate_ep, dg_rated, dg_open]
        diag_tab.select(on_diag_tab, inputs=dg_model, outputs=dg_model, show_progress="hidden")
        dg_go.click(diagnostics_action, inputs=[dg_model, dg_paste, dg_sec], outputs=diag_outputs, show_progress="minimal", show_progress_on=[dg_out])
        dg_reprofile.click(lambda m, p_, s: diagnostics_action(m, p_, s, True), inputs=[dg_model, dg_paste, dg_sec], outputs=diag_outputs,
                           show_progress="minimal", show_progress_on=[dg_out])
        dg_sec.input(diag_secondary, inputs=dg_sec, outputs=dg_out, show_progress="hidden")
        dg_rate_go.click(rate_epoch_action, inputs=[dg_model, dg_rate_ep, dg_rate, dg_paste, dg_sec], outputs=diag_outputs + [dg_rate], show_progress="minimal",
                         show_progress_on=[dg_out])
        dg_open.click(open_best_in_convert, outputs=[cv_pth, cv_idx, tabs], show_progress="hidden")

        st_save.click(save_settings_action, inputs=[st_prec, st_author, st_hr_on, st_hr_mode, st_hr_ceil, st_auto_idx, st_off, st_off_min], outputs=[st_status, auto_idx], show_progress="hidden")
        up_check.click(check_updates_action, outputs=[up_status, up_apply], show_progress="minimal")
        up_apply.click(apply_update_action, outputs=up_status, show_progress="minimal")
        up_restart.click(restart_action, outputs=up_status, show_progress="hidden")
        st_clear.click(clear_outputs_action, outputs=[st_clear_status, cv_recent], show_progress="hidden")
        settings_tab.select(runtime_html, outputs=st_info, show_progress="hidden")
        st_info_refresh.click(runtime_html, outputs=st_info, show_progress="hidden")

        demo.load(on_load, outputs=[tr_monitor, topbar, mon_sig, tr_model, tr_dataset, cv_pth, cv_idx, cv_free, auto_idx,
                                    tr_sr, tr_voc, tr_epochs, tr_save, tr_bs, tr_pre, tr_custom_row], show_progress="hidden")
        demo.load(settings_values, outputs=[st_prec, st_author, st_hr_on, st_hr_mode, st_hr_ceil, st_auto_idx, st_off, st_off_min], show_progress="hidden")
    return demo


def _launch() -> None:
    for folder in (LOGS_DIR, OUTPUT_DIR, EXPORT_DIR, DATASETS_DIR, FREE_DIR):
        folder.mkdir(parents=True, exist_ok=True)
    threading.Thread(target=_load_pretrain_catalog, daemon=True).start()
    demo = build_ui()
    demo.queue(default_concurrency_limit=4, max_size=64)
    allowed = [str(p.resolve()) for p in (LOGS_DIR, OUTPUT_DIR, EXPORT_DIR, FREE_DIR, AUDIO_DIR)]
    if LOGO_PATH.is_file():
        allowed.append(str(LOGO_PATH.resolve()))
    kw: dict[str, Any] = {
        "server_name": os.environ.get("GRADIO_SERVER_NAME", "127.0.0.1"),
        "server_port": int(os.environ.get("GRADIO_SERVER_PORT", "6969")),
        "share": os.environ.get("NR_GRADIO_SHARE", "0") == "1",
        "show_error": True,
        "inbrowser": False,
        "allowed_paths": allowed,
        "max_file_size": "2gb",
        "favicon_path": str(LOGO_PATH) if LOGO_PATH.is_file() else None,
        "theme": build_crimson_theme(),
        "css": CRIMSON_CSS,
        "head": NR_HEAD,
        "footer_links": [],
        "ssr_mode": False,
        "run_history": False,
    }
    params = inspect.signature(demo.launch).parameters
    kw = {k: v for k, v in kw.items() if k in params and v is not None}
    threading.Thread(target=_warm_core, daemon=True).start()
    threading.Thread(target=_train_watch_loop, daemon=True).start()
    print(f"NoRegretsRVC Beta {APP_VERSION} (build {NR_BUILD_REV}) on Gradio {gr.__version__}", flush=True)
    demo.launch(**kw)


if __name__ == "__main__":
    _launch()
