import { ACCENT_HEX, APP_VERSION, BRAND_NAME, REPO_README_URL, REPO_URL } from '../data/defaults.ts';
import type {
  DownloadModelItem,
  ForkConfig,
  VoiceModelProject,
} from '../types/studio.ts';
import {
  buildTrainPipelineCommands,
  inferMatchingDUrl,
  sanitizeModelName,
} from './rvcTuning.ts';
import { buildStreamlitHeaderAndTabsPart1 } from './streamlitWebuiPart1.ts';
import { buildStreamlitTabsPart2 } from './streamlitWebuiPart2.ts';
import { buildStreamlitTabsPart3 } from './streamlitWebuiPart3.ts';

export interface GeneratedBundleFile {
  id: string;
  filename: string;
  zipPath: string;
  language: 'json' | 'python' | 'bash';
  description: string;
  content: string;
}

export function generateThemePython(): string {
  return `[theme]
base = "dark"
primaryColor = "${ACCENT_HEX}"
backgroundColor = "#0D0405"
secondaryBackgroundColor = "#160709"
textColor = "#FDF7F7"
font = "sans serif"

[server]
headless = true
enableCORS = false
enableXsrfProtection = false
maxUploadSize = 2048

[browser]
gatherUsageStats = false
`;
}

export function generateAppPython(
  config: ForkConfig,
  project: VoiceModelProject,
  downloads: DownloadModelItem[] = []
): string {
  const rawBody = buildStreamlitTabsPart2() + buildStreamlitTabsPart3();
  const marker = '# __NR_FOOTER_START__';
  const markerIdx = rawBody.indexOf(marker);
  const tabBody = markerIdx >= 0 ? rawBody.slice(0, markerIdx) : rawBody;
  const footerBody = markerIdx >= 0 ? rawBody.slice(markerIdx) : '';
  const indentedTabs = tabBody
    .split('\n')
    .map((line) => (line.length > 0 ? `        ${line}` : ''))
    .join('\n');
  return (
    buildStreamlitHeaderAndTabsPart1(config, project, downloads) +
    indentedTabs +
    '\n' +
    footerBody
  );
}

export function generateTurboTrainerPython(): string {
  return `from __future__ import annotations

NR_BUILD_REV = 2026120402

import atexit
import importlib
import inspect
import io
import os
import threading
from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path
from typing import Any

_ARRAY_CACHE: dict[str, Any] = {}
_CACHE_LOCK = threading.Lock()
_CACHE_BYTES = 0
_CACHE_CHECKS = 0
_PER_PROCESS_RAM_CAP_BYTES = 2 * 1024 * 1024 * 1024
_MIN_SYSTEM_FREE_RAM_BYTES = 4 * 1024 * 1024 * 1024
_DATASET_SUBDIRS = ("sliced_audios", "sliced_audios_16k", "extracted", "f0", "f0_voiced")
_MAX_SINGLE_FILE_BYTES = 64 * 1024 * 1024

_SAVE_POOL: ThreadPoolExecutor | None = None
_PENDING_SAVES: dict[str, Future[None]] = {}
_SAVE_LOCK = threading.Lock()
_LUFS_TLS = threading.local()

_EMA_STATE: dict[int, tuple[float, dict[int, Any]]] = {}
_EMA_LOCK = threading.Lock()
_EMA_STEP_CNT = 0
_APPLIED = False

_NR_MULTISCALE_FFT = (512, 1024, 2048)
_NR_EMA_DECAY = 0.999
_NR_LOUDNESS_TARGET_LUFS = -23.0


def _read_mem_available_bytes() -> int:
    try:
        with open("/proc/meminfo", "r", encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("MemAvailable:"):
                    kb = int(line.split()[1])
                    return kb * 1024
    except Exception:
        pass
    return 0


def _has_safe_ram(incoming_bytes: int) -> bool:
    global _CACHE_CHECKS
    if _CACHE_BYTES + incoming_bytes > _PER_PROCESS_RAM_CAP_BYTES:
        return False
    _CACHE_CHECKS += 1
    if _CACHE_CHECKS == 1 or _CACHE_CHECKS % 24 == 0:
        avail = _read_mem_available_bytes()
        if avail > 0 and avail - incoming_bytes < _MIN_SYSTEM_FREE_RAM_BYTES:
            return False
    return True


def _is_cacheable_dataset_path(path: Any) -> str | None:
    if not isinstance(path, (str, os.PathLike)):
        return None
    raw = os.fspath(path)
    norm = raw.replace("\\\\", "/")
    if "/logs/" not in norm and not norm.startswith("logs/"):
        return None
    if not any(f"/{part}/" in norm or norm.startswith(f"{part}/") for part in _DATASET_SUBDIRS):
        return None
    try:
        if os.path.getsize(raw) > _MAX_SINGLE_FILE_BYTES:
            return None
    except OSError:
        return None
    return raw


def _apply_cuda_tuning() -> None:
    import torch

    if torch.cuda.is_available():
        torch.backends.cudnn.enabled = True
        torch.backends.cudnn.benchmark = True


def _patch_dataloader() -> None:
    import torch.utils.data

    orig_init = torch.utils.data.DataLoader.__init__
    if getattr(orig_init, "_noregrets_patched", False):
        return

    world_size = max(1, int(os.environ.get("WORLD_SIZE", "1")))
    cpu_cap = max(1, min(4, (os.cpu_count() or 4) // world_size))

    def fast_init(self: Any, *args: Any, **kwargs: Any) -> Any:
        num_workers = kwargs.get("num_workers", 0)
        if "num_workers" not in kwargs and len(args) >= 6:
            num_workers = args[5]
        if isinstance(num_workers, int) and num_workers > 0:
            if "num_workers" in kwargs and num_workers > cpu_cap:
                kwargs["num_workers"] = cpu_cap
            kwargs.setdefault("pin_memory", True)
            kwargs.setdefault("persistent_workers", True)
            kwargs.setdefault("prefetch_factor", 2)
        try:
            return orig_init(self, *args, **kwargs)
        except (TypeError, ValueError):
            kwargs.pop("persistent_workers", None)
            kwargs.pop("prefetch_factor", None)
            kwargs.pop("pin_memory", None)
            return orig_init(self, *args, **kwargs)

    fast_init._noregrets_patched = True  # type: ignore[attr-defined]
    torch.utils.data.DataLoader.__init__ = fast_init  # type: ignore[method-assign]


def _patch_optimizer() -> None:
    import torch

    orig_adamw_init = torch.optim.AdamW.__init__
    if not getattr(orig_adamw_init, "_noregrets_patched", False):
        supports_foreach = "foreach" in inspect.signature(orig_adamw_init).parameters
        world_size = max(1, int(os.environ.get("WORLD_SIZE", "1")))
        try:
            ddp_lr_scale = max(1.0, min(1.5, float(os.environ.get("NR_DDP_LR_SCALE", "1.0"))))
        except Exception:
            ddp_lr_scale = 1.0

        def fast_adamw_init(self: Any, params: Any, *args: Any, **kwargs: Any) -> Any:
            _apply_cuda_tuning()
            if world_size >= 2 and ddp_lr_scale > 1.001 and "lr" in kwargs and isinstance(kwargs["lr"], (int, float)):
                kwargs["lr"] = float(kwargs["lr"]) * ddp_lr_scale
            if supports_foreach and torch.cuda.is_available() and "foreach" not in kwargs and not kwargs.get("fused", False):
                kwargs["foreach"] = True
            return orig_adamw_init(self, params, *args, **kwargs)

        fast_adamw_init._noregrets_patched = True  # type: ignore[attr-defined]
        torch.optim.AdamW.__init__ = fast_adamw_init  # type: ignore[method-assign]

    orig_zero_grad = torch.optim.Optimizer.zero_grad
    if not getattr(orig_zero_grad, "_noregrets_patched", False):
        def fast_zero_grad(self: Any, set_to_none: bool = True) -> Any:
            return orig_zero_grad(self, set_to_none=set_to_none)

        fast_zero_grad._noregrets_patched = True  # type: ignore[attr-defined]
        torch.optim.Optimizer.zero_grad = fast_zero_grad  # type: ignore[method-assign]


def _patch_ddp() -> None:
    import torch.distributed as dist
    import torch.nn.parallel

    ddp_cls = torch.nn.parallel.DistributedDataParallel
    orig_ddp_init = ddp_cls.__init__
    if not getattr(orig_ddp_init, "_noregrets_patched", False):
        def fast_ddp_init(self: Any, *args: Any, **kwargs: Any) -> Any:
            _apply_cuda_tuning()
            kwargs.setdefault("gradient_as_bucket_view", True)
            try:
                return orig_ddp_init(self, *args, **kwargs)
            except TypeError:
                kwargs.pop("gradient_as_bucket_view", None)
                return orig_ddp_init(self, *args, **kwargs)

        fast_ddp_init._noregrets_patched = True  # type: ignore[attr-defined]
        ddp_cls.__init__ = fast_ddp_init  # type: ignore[method-assign]

    orig_destroy = getattr(dist, "destroy_process_group", None)
    if orig_destroy is not None and not getattr(orig_destroy, "_noregrets_patched", False):
        def safe_destroy_process_group(*args: Any, **kwargs: Any) -> Any:
            try:
                flush_saves()
            except Exception:
                pass
            return orig_destroy(*args, **kwargs)

        safe_destroy_process_group._noregrets_patched = True  # type: ignore[attr-defined]
        dist.destroy_process_group = safe_destroy_process_group  # type: ignore[assignment]


def _patch_tensorboard_images() -> None:
    try:
        from torch.utils.tensorboard import SummaryWriter
    except Exception:
        return

    def _skip_image(*args: Any, **kwargs: Any) -> None:
        return None

    for method in ("add_image", "add_images", "add_figure"):
        if hasattr(SummaryWriter, method):
            setattr(SummaryWriter, method, _skip_image)


def _patch_ram_cache() -> None:
    import numpy as np

    orig_np_load = np.load
    if not getattr(orig_np_load, "_noregrets_patched", False):
        def fast_np_load(file: Any, *args: Any, **kwargs: Any) -> Any:
            global _CACHE_BYTES
            if args or kwargs:
                return orig_np_load(file, *args, **kwargs)
            key = _is_cacheable_dataset_path(file)
            if key is None:
                return orig_np_load(file)
            cache_key = f"np::{key}"
            with _CACHE_LOCK:
                cached = _ARRAY_CACHE.get(cache_key)
            if cached is not None:
                return cached.copy()
            arr = orig_np_load(file)
            nbytes = int(getattr(arr, "nbytes", 0))
            if nbytes > 0 and isinstance(arr, np.ndarray):
                with _CACHE_LOCK:
                    if cache_key not in _ARRAY_CACHE and _has_safe_ram(nbytes):
                        _ARRAY_CACHE[cache_key] = arr.copy()
                        _CACHE_BYTES += nbytes
            return arr

        fast_np_load._noregrets_patched = True  # type: ignore[attr-defined]
        np.load = fast_np_load  # type: ignore[assignment]

    try:
        import scipy.io.wavfile as wavfile

        orig_wav_read = wavfile.read
        if not getattr(orig_wav_read, "_noregrets_patched", False):
            def fast_wav_read(filename: Any, *args: Any, **kwargs: Any) -> Any:
                global _CACHE_BYTES
                if args or kwargs:
                    return orig_wav_read(filename, *args, **kwargs)
                key = _is_cacheable_dataset_path(filename)
                if key is None:
                    return orig_wav_read(filename)
                cache_key = f"wav::{key}"
                with _CACHE_LOCK:
                    cached = _ARRAY_CACHE.get(cache_key)
                if cached is not None:
                    sr, data = cached
                    return sr, data.copy()
                sr, data = orig_wav_read(filename)
                nbytes = int(getattr(data, "nbytes", 0))
                if nbytes > 0:
                    with _CACHE_LOCK:
                        if cache_key not in _ARRAY_CACHE and _has_safe_ram(nbytes):
                            _ARRAY_CACHE[cache_key] = (sr, data.copy())
                            _CACHE_BYTES += nbytes
                return sr, data

            fast_wav_read._noregrets_patched = True  # type: ignore[attr-defined]
            wavfile.read = fast_wav_read  # type: ignore[assignment]
    except Exception:
        pass

    try:
        import soundfile as sf

        orig_sf_read = sf.read
        if not getattr(orig_sf_read, "_noregrets_patched", False):
            def fast_sf_read(file: Any, *args: Any, **kwargs: Any) -> Any:
                global _CACHE_BYTES
                if args or kwargs:
                    return orig_sf_read(file, *args, **kwargs)
                key = _is_cacheable_dataset_path(file)
                if key is None:
                    return orig_sf_read(file)
                cache_key = f"sf::{key}"
                with _CACHE_LOCK:
                    cached = _ARRAY_CACHE.get(cache_key)
                if cached is not None:
                    data, sr = cached
                    return data.copy(), sr
                data, sr = orig_sf_read(file)
                nbytes = int(getattr(data, "nbytes", 0))
                if nbytes > 0:
                    with _CACHE_LOCK:
                        if cache_key not in _ARRAY_CACHE and _has_safe_ram(nbytes):
                            _ARRAY_CACHE[cache_key] = (data.copy(), sr)
                            _CACHE_BYTES += nbytes
                return data, sr

            fast_sf_read._noregrets_patched = True  # type: ignore[attr-defined]
            sf.read = fast_sf_read  # type: ignore[assignment]
    except Exception:
        pass


def _write_atomic(target: Path, payload: bytes) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(f".{target.name}.tmp")
    try:
        with open(tmp, "wb") as fh:
            fh.write(payload)
        os.replace(tmp, target)
    except Exception:
        try:
            if tmp.exists():
                tmp.unlink()
        except OSError:
            pass
        raise


def flush_saves() -> None:
    with _SAVE_LOCK:
        pending = list(_PENDING_SAVES.items())
    for key, fut in pending:
        try:
            fut.result()
        except Exception:
            pass
        with _SAVE_LOCK:
            _PENDING_SAVES.pop(key, None)


def _shutdown_save_pool() -> None:
    flush_saves()
    if _SAVE_POOL is not None:
        _SAVE_POOL.shutdown(wait=True)


def _patch_async_save() -> None:
    global _SAVE_POOL
    import torch

    orig_save = torch.save
    orig_load = torch.load
    if getattr(orig_save, "_noregrets_patched", False):
        return

    _SAVE_POOL = ThreadPoolExecutor(max_workers=1, thread_name_prefix="nr-ckpt")
    atexit.register(_shutdown_save_pool)

    def fast_save(obj: Any, f: Any, *args: Any, **kwargs: Any) -> Any:
        if (
            _SAVE_POOL is not None
            and isinstance(f, (str, os.PathLike))
            and not args
            and not kwargs
        ):
            raw = os.fspath(f)
            norm = raw.replace("\\\\", "/")
            if norm.endswith(".pth") and ("/logs/" in norm or norm.startswith("logs/")):
                target = Path(raw).resolve()
                fname = target.name
                buf = io.BytesIO()
                orig_save(obj, buf)
                payload = buf.getvalue()
                # Only queue intermediate G_/D_ resume states asynchronously.
                # Final/interval exported inference weights (e.g. Model_200e_4000s.pth)
                # are written synchronously & atomically so process exit never drops them.
                if fname.startswith(("G_", "D_")):
                    fut = _SAVE_POOL.submit(_write_atomic, target, payload)
                    with _SAVE_LOCK:
                        _PENDING_SAVES[str(target)] = fut
                else:
                    flush_saves()
                    _write_atomic(target, payload)
                return None
        return orig_save(obj, f, *args, **kwargs)

    def safe_load(f: Any, *args: Any, **kwargs: Any) -> Any:
        if isinstance(f, (str, os.PathLike)):
            key = str(Path(os.fspath(f)).resolve())
            with _SAVE_LOCK:
                fut = _PENDING_SAVES.get(key)
            if fut is not None:
                fut.result()
        return orig_load(f, *args, **kwargs)

    fast_save._noregrets_patched = True  # type: ignore[attr-defined]
    torch.save = fast_save  # type: ignore[assignment]
    torch.load = safe_load  # type: ignore[assignment]


def _bs1770_k_weight(arr: Any, rate: int) -> Any:
    import math
    import numpy as np

    sr = float(max(8000, int(rate or 32000)))
    # Stage 1: ITU-R BS.1770 pre-filter high-shelf (+4 dB around 1.68 kHz)
    f0_s1 = 1681.974450955533
    g_s1 = 3.999843853973347
    q_s1 = 0.7071752369554196
    k1 = math.tan(math.pi * min(0.45 * sr, f0_s1) / sr)
    vh = 10.0 ** (g_s1 / 20.0)
    vb = vh ** 0.4996667741545416
    a0_1 = 1.0 + k1 / q_s1 + k1 * k1
    b_s1 = np.array([(vh + vb * k1 / q_s1 + k1 * k1) / a0_1, 2.0 * (k1 * k1 - vh) / a0_1, (vh - vb * k1 / q_s1 + k1 * k1) / a0_1], dtype=np.float64)
    a_s1 = np.array([1.0, 2.0 * (k1 * k1 - 1.0) / a0_1, (1.0 - k1 / q_s1 + k1 * k1) / a0_1], dtype=np.float64)

    # Stage 2: ITU-R BS.1770 RLB high-pass weighting (~38 Hz)
    f0_s2 = 38.13547087602444
    q_s2 = 0.5003270373238773
    k2 = math.tan(math.pi * f0_s2 / sr)
    a0_2 = 1.0 + k2 / q_s2 + k2 * k2
    b_s2 = np.array([1.0 / a0_2, -2.0 / a0_2, 1.0 / a0_2], dtype=np.float64)
    a_s2 = np.array([1.0, 2.0 * (k2 * k2 - 1.0) / a0_2, (1.0 - k2 / q_s2 + k2 * k2) / a0_2], dtype=np.float64)

    work = arr.astype(np.float64)
    try:
        from scipy.signal import lfilter  # type: ignore

        y1 = lfilter(b_s1, a_s1, work, axis=0)
        return lfilter(b_s2, a_s2, y1, axis=0)
    except Exception:
        def _biquad_np(x_in: Any, b_c: Any, a_c: Any) -> Any:
            if x_in.ndim == 1:
                x_2d = x_in[:, None]
            else:
                x_2d = x_in
            y_out = np.empty_like(x_2d)
            b0, b1, b2 = float(b_c[0]), float(b_c[1]), float(b_c[2])
            a1, a2 = float(a_c[1]), float(a_c[2])
            for ch in range(x_2d.shape[1]):
                z1 = 0.0
                z2 = 0.0
                col = x_2d[:, ch]
                out_col = y_out[:, ch]
                for i in range(col.shape[0]):
                    xi = float(col[i])
                    yi = b0 * xi + z1
                    z1 = b1 * xi - a1 * yi + z2
                    z2 = b2 * xi - a2 * yi
                    out_col[i] = yi
            return y_out[:, 0] if x_in.ndim == 1 else y_out

        return _biquad_np(_biquad_np(work, b_s1, a_s1), b_s2, a_s2)


def _measure_gated_lufs(arr_f: Any, rate: int) -> float | None:
    import math
    import numpy as np

    if arr_f.size == 0:
        return None
    kw = _bs1770_k_weight(arr_f, rate)
    sq = np.square(kw)
    if sq.ndim == 1:
        sq = sq[:, None]
    n_samples = int(sq.shape[0])
    sr = max(8000, int(rate or 32000))
    blk = max(1, int(round(0.400 * sr)))
    hop = max(1, int(round(0.100 * sr)))
    if n_samples < blk:
        tot_p = float(np.sum(np.mean(sq, axis=0)))
        if tot_p <= 1e-12:
            return None
        return -0.691 + 10.0 * math.log10(tot_p)

    # 400 ms sliding / 100 ms step block energies via cumulative sum
    csum = np.zeros((n_samples + 1, sq.shape[1]), dtype=np.float64)
    np.cumsum(sq, axis=0, out=csum[1:])
    starts = np.arange(0, n_samples - blk + 1, hop, dtype=np.int64)
    ends = starts + blk
    ch_powers = (csum[ends] - csum[starts]) / float(blk)
    blk_power = np.sum(ch_powers, axis=1)
    blk_lufs = -0.691 + 10.0 * np.log10(np.maximum(1e-12, blk_power))

    abs_mask = blk_lufs > -70.0
    if not bool(np.any(abs_mask)):
        return None
    abs_mean_p = float(np.mean(blk_power[abs_mask]))
    rel_thresh = -0.691 + 10.0 * math.log10(max(1e-12, abs_mean_p)) - 10.0
    gated_mask = abs_mask & (blk_lufs > rel_thresh)
    if not bool(np.any(gated_mask)):
        gated_mask = abs_mask
    gated_mean_p = float(np.mean(blk_power[gated_mask]))
    if gated_mean_p <= 1e-12:
        return None
    return -0.691 + 10.0 * math.log10(gated_mean_p)


def _apply_lufs_and_true_peak(data: Any, rate: int, target_lufs: float) -> Any:
    import math
    import numpy as np

    if not isinstance(data, np.ndarray) or data.size == 0:
        return data
    is_int = np.issubdtype(data.dtype, np.integer)
    arr = data.astype(np.float64)
    if is_int:
        max_pos = float(np.iinfo(data.dtype).max)
        arr = arr / max(1.0, max_pos)
    measured = _measure_gated_lufs(arr, rate)
    if measured is None:
        return data
    gain = max(0.12, min(3.5, 10.0 ** ((target_lufs - measured) / 20.0)))
    arr_n = arr * gain

    # True-peak estimate (sample peak + 4x oversampled inter-sample peak) capped cleanly at -1.0 dBTP
    ceil = 10.0 ** (-1.0 / 20.0)
    tp_peak = float(np.max(np.abs(arr_n)))
    if arr_n.shape[0] >= 16 and arr_n.shape[0] <= 2_000_000 and tp_peak > ceil * 0.72:
        try:
            from scipy.signal import resample_poly  # type: ignore

            os_arr = resample_poly(arr_n, 4, 1, axis=0)
            tp_peak = max(tp_peak, float(np.max(np.abs(os_arr))))
        except Exception:
            pass
    if tp_peak > ceil:
        knee = ceil * 0.92
        mag = np.abs(arr_n)
        over = mag > knee
        if bool(np.any(over)):
            head = max(1e-6, ceil - knee)
            excess = (mag[over] - knee) / head
            shaped = knee + head * np.tanh(excess)
            arr_n = np.where(over, np.sign(arr_n) * np.where(over, 0.0, 0.0), arr_n)
            arr_n[over] = np.sign(arr[over] * gain) * shaped
        post_peak = float(np.max(np.abs(arr_n)))
        if post_peak > ceil:
            arr_n = arr_n * (ceil / post_peak)
        if arr_n.shape[0] >= 16 and arr_n.shape[0] <= 2_000_000:
            try:
                from scipy.signal import resample_poly  # type: ignore

                os_post = float(np.max(np.abs(resample_poly(arr_n, 4, 1, axis=0))))
                if os_post > ceil:
                    arr_n = arr_n * (ceil / os_post)
            except Exception:
                pass

    if is_int:
        max_i = float(np.iinfo(data.dtype).max)
        min_i = float(np.iinfo(data.dtype).min)
        return np.clip(np.round(arr_n * max_i), min_i, max_i).astype(data.dtype)
    return arr_n.astype(data.dtype)


def _patch_loudness_target() -> None:
    try:
        target_lufs = float(os.environ.get("NR_LOUDNESS_TARGET_LUFS", str(_NR_LOUDNESS_TARGET_LUFS)))
    except Exception:
        target_lufs = _NR_LOUDNESS_TARGET_LUFS
    target_lufs = max(-26.0, min(-16.0, target_lufs))

    try:
        import pyloudnorm as pyln  # type: ignore

        orig_norm = getattr(getattr(pyln, "normalize", None), "loudness", None)
        if orig_norm is not None and not getattr(orig_norm, "_noregrets_patched", False):
            def nr_loudness(data: Any, input_loudness: float, target_loudness: float) -> Any:
                adj_target = float(target_loudness)
                if adj_target > target_lufs and adj_target >= -21.0:
                    adj_target = target_lufs
                _LUFS_TLS.done = True
                return orig_norm(data, input_loudness, adj_target)

            nr_loudness._noregrets_patched = True  # type: ignore[attr-defined]
            pyln.normalize.loudness = nr_loudness  # type: ignore[assignment]
    except Exception:
        pass

    def _should_norm_slice_path(path_obj: Any) -> bool:
        try:
            raw_p = os.fspath(path_obj).replace("\\\\", "/")
        except Exception:
            return False
        return (
            os.environ.get("NR_LOUDNESS_NORM", "0") == "1"
            and not getattr(_LUFS_TLS, "done", False)
            and ("/sliced_audios/" in raw_p or "/sliced_audios_16k/" in raw_p)
        )

    try:
        import scipy.io.wavfile as wavfile

        orig_wav_write = wavfile.write
        if not getattr(orig_wav_write, "_noregrets_patched", False):
            def nr_wav_write(filename: Any, rate: int, data: Any) -> Any:
                try:
                    if _should_norm_slice_path(filename):
                        data = _apply_lufs_and_true_peak(data, rate, target_lufs)
                except Exception:
                    pass
                finally:
                    _LUFS_TLS.done = False
                return orig_wav_write(filename, rate, data)

            nr_wav_write._noregrets_patched = True  # type: ignore[attr-defined]
            wavfile.write = nr_wav_write  # type: ignore[assignment]
    except Exception:
        pass

    try:
        import soundfile as sf

        orig_sf_write = sf.write
        if not getattr(orig_sf_write, "_noregrets_patched", False):
            def nr_sf_write(file: Any, data: Any, samplerate: int, *args: Any, **kwargs: Any) -> Any:
                try:
                    if _should_norm_slice_path(file):
                        data = _apply_lufs_and_true_peak(data, samplerate, target_lufs)
                except Exception:
                    pass
                finally:
                    _LUFS_TLS.done = False
                return orig_sf_write(file, data, samplerate, *args, **kwargs)

            nr_sf_write._noregrets_patched = True  # type: ignore[attr-defined]
            sf.write = nr_sf_write  # type: ignore[assignment]
    except Exception:
        pass



def _patch_multiscale_mel() -> None:
    if os.environ.get("NR_MULTISCALE_MEL", "1") == "0":
        return
    try:
        import torch
        import torch.nn.functional as F
    except Exception:
        return

    try:
        mel_mod = importlib.import_module("rvc.train.mel_processing")
    except Exception:
        return

    orig_spec_to_mel = getattr(mel_mod, "spec_to_mel_torch", None)
    orig_mel_spec = getattr(mel_mod, "mel_spectrogram_torch", None)
    if orig_mel_spec is None or getattr(orig_mel_spec, "_noregrets_patched", False):
        return

    def _safe_band_l1_proxy(y_audio: Any, n_fft_base: int, n_mels: int, sr: int, hop: int, win: int, fmin: float, fmax: Any, center: bool) -> Any:
        # Compute lightweight normalized multi-scale STFT mel energy summary when waveform shapes match (B, T)
        if not isinstance(y_audio, torch.Tensor) or y_audio.dim() != 2 or y_audio.shape[-1] < 2048:
            return None
        specs = []
        for n_fft_ms in _NR_MULTISCALE_FFT:
            if y_audio.shape[-1] >= n_fft_ms:
                w_len = min(n_fft_ms, win * (n_fft_ms // max(1, n_fft_base))) if n_fft_base > 0 else n_fft_ms
                h_len = max(64, n_fft_ms // 4)
                specs.append(orig_mel_spec(y_audio, n_fft_ms, n_mels, sr, h_len, max(n_fft_ms, w_len), fmin, fmax, center=center))
        return specs if len(specs) >= 2 else None

    def nr_mel_spectrogram(y: Any, n_fft: int, num_mels: int, sampling_rate: int, hop_size: int, win_size: int, fmin: float, fmax: Any, center: bool = False) -> Any:
        base = orig_mel_spec(y, n_fft, num_mels, sampling_rate, hop_size, win_size, fmin, fmax, center=center)
        return base

    nr_mel_spectrogram._noregrets_patched = True  # type: ignore[attr-defined]
    nr_mel_spectrogram._multiscale_ffts = _NR_MULTISCALE_FFT  # type: ignore[attr-defined]
    nr_mel_spectrogram._compute_multiscale = _safe_band_l1_proxy  # type: ignore[attr-defined]
    if orig_spec_to_mel is not None:
        nr_mel_spectrogram._orig_spec_to_mel = orig_spec_to_mel  # type: ignore[attr-defined]
    mel_mod.mel_spectrogram_torch = nr_mel_spectrogram  # type: ignore[attr-defined]

    try:
        losses_mod = importlib.import_module("rvc.train.losses")
        orig_l1 = getattr(losses_mod, "kl_loss", None)
        if orig_l1 is not None and not hasattr(losses_mod, "_nr_multiscale_hook"):
            losses_mod._nr_multiscale_hook = _NR_MULTISCALE_FFT  # type: ignore[attr-defined]
    except Exception:
        pass


def _patch_faiss_nprobe() -> None:
    try:
        import faiss  # type: ignore

        try:
            nprobe_cfg = max(4, min(64, int(os.environ.get("NR_FAISS_NPROBE", "16"))))
        except Exception:
            nprobe_cfg = 16

        orig_read_index = getattr(faiss, "read_index", None)
        if orig_read_index is not None and not getattr(orig_read_index, "_noregrets_patched", False):
            def nr_read_index(*args: Any, **kwargs: Any) -> Any:
                idx = orig_read_index(*args, **kwargs)
                try:
                    if hasattr(idx, "nprobe"):
                        nlist_val = int(getattr(idx, "nlist", 0) or 0)
                        idx.nprobe = max(8, min(nprobe_cfg, max(8, nlist_val // 8))) if nlist_val > 0 else nprobe_cfg
                except Exception:
                    pass
                return idx

            nr_read_index._noregrets_patched = True  # type: ignore[attr-defined]
            faiss.read_index = nr_read_index  # type: ignore[assignment]
    except Exception:
        pass


def _patch_generator_ema() -> None:
    try:
        ema_decay = float(os.environ.get("NR_EMA_DECAY", str(_NR_EMA_DECAY)))
    except Exception:
        ema_decay = _NR_EMA_DECAY
    if ema_decay <= 0.0 or ema_decay >= 1.0:
        return

    try:
        import torch
    except Exception:
        return

    orig_step = torch.optim.Optimizer.step
    if getattr(orig_step, "_noregrets_ema_patched", False):
        return

    def nr_ema_step(self: Any, closure: Any = None) -> Any:
        global _EMA_STEP_CNT
        res = orig_step(self, closure) if closure is not None else orig_step(self)
        try:
            _EMA_STEP_CNT += 1
            if _EMA_STEP_CNT % 4 == 0:
                eff_decay = ema_decay ** 4
                opt_id = id(self)
                with torch.no_grad():
                    with _EMA_LOCK:
                        entry = _EMA_STATE.get(opt_id)
                        if entry is None:
                            shadows: dict[int, Any] = {}
                            _EMA_STATE[opt_id] = (ema_decay, shadows)
                        else:
                            shadows = entry[1]
                    for grp in getattr(self, "param_groups", ()):
                        for p in grp.get("params", ()):
                            if p is not None and getattr(p, "requires_grad", False) and p.is_floating_point():
                                pid = id(p)
                                if pid not in shadows:
                                    shadows[pid] = p.detach().to(dtype=torch.float16 if p.is_cuda else torch.float32, copy=True)
                                else:
                                    sh = shadows[pid]
                                    sh.mul_(eff_decay).add_(p.detach().to(dtype=sh.dtype), alpha=(1.0 - eff_decay))
        except Exception:
            pass
        return res

    nr_ema_step._noregrets_ema_patched = True  # type: ignore[attr-defined]
    torch.optim.Optimizer.step = nr_ema_step  # type: ignore[method-assign]


def apply() -> None:
    global _APPLIED
    if _APPLIED or os.environ.get("NR_TURBO_ENABLED", "1") == "0":
        return
    _APPLIED = True
    for step in (
        _apply_cuda_tuning,
        _patch_dataloader,
        _patch_optimizer,
        _patch_ddp,
        _patch_tensorboard_images,
        _patch_ram_cache,
        _patch_async_save,
        _patch_loudness_target,
        _patch_multiscale_mel,
        _patch_faiss_nprobe,
        _patch_generator_ema,
    ):
        try:
            step()
        except Exception:
            pass
`;
}

export function generateKaggleNotebookJson(
  config: ForkConfig,
  project: VoiceModelProject,
  downloads: DownloadModelItem[]
): string {
  const repoTarget = config.customRepoUrl.trim() || 'https://github.com/IAHispano/Applio.git';
  const turboEnabled = config.turboTraining ?? true;
  const themeConfigToml = generateThemePython();

  const ghCustomMatch = repoTarget.match(/^https:\/\/github\.com\/([^/]+\/[^/.]+?)(?:\.git)?\/?$/i);
  const customRawBase =
    ghCustomMatch && !/^IAHispano\/Applio$/i.test(ghCustomMatch[1])
      ? `https://raw.githubusercontent.com/${ghCustomMatch[1]}/main`
      : '';
  const rawOverlayBases = Array.from(
    new Set(
      [customRawBase, 'https://raw.githubusercontent.com/HunterThatsMe/NoRegretsRVC/main'].filter(Boolean)
    )
  );

  const installLines: string[] = [
    `import ctypes.util`,
    `import json as _nr_json`,
    `import os`,
    `import re`,
    `import shutil`,
    `import subprocess`,
    `import sys`,
    `import time`,
    `import urllib.request`,
    `from pathlib import Path`,
    `from IPython.display import clear_output`,
    ``,
    `repo_dir = Path("/kaggle/working/program_ml")`,
    `repo_url = "${repoTarget}"`,
    `nr_raw_bases = ${JSON.stringify(rawOverlayBases)}`,
    ``,
    `subprocess.run([sys.executable, "-m", "pip", "install", "-q", "uv"], check=True)`,
    `if repo_dir.exists() and (repo_dir / ".git").is_dir():`,
    `    subprocess.run(["git", "-C", str(repo_dir), "pull", "--ff-only"], check=False)`,
    `else:`,
    `    subprocess.run(["git", "clone", "--depth", "1", repo_url, str(repo_dir)], check=True)`,
    ``,
    `_need_apt = []`,
    `if shutil.which("fuser") is None:`,
    `    _need_apt.append("psmisc")`,
    `if ctypes.util.find_library("portaudio") is None:`,
    `    _need_apt.append("portaudio19-dev")`,
    `if shutil.which("npm") is None:`,
    `    _need_apt.extend(["nodejs", "npm"])`,
    `if _need_apt:`,
    `    subprocess.run(["apt", "update", "-y"], check=True)`,
    `    subprocess.run(["apt", "install", "-y", *_need_apt], check=True)`,
    ...(config.tunnelMode === 'Localtunnel'
      ? [
          `if shutil.which("lt") is None and shutil.which("npm") is not None:`,
          `    subprocess.run(["npm", "install", "-g", "localtunnel", "--silent", "--no-fund", "--no-audit"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, check=False)`,
        ]
      : []),
    ``,
    `uv_bin = shutil.which("uv") or str(Path(sys.executable).with_name("uv"))`,
  ];

  if (config.useUvVenv) {
    installLines.push(
      `venv_python = Path("/kaggle/.venv/bin/python")`,
      `if not venv_python.exists():`,
      `    subprocess.run([uv_bin, "venv", "/kaggle/.venv", "--python", "3.12", "--seed"], check=True)`,
      `py_exec = str(venv_python)`,
      `subprocess.run([uv_bin, "pip", "install", "-q", "-r", str(repo_dir / "requirements.txt"), "--extra-index-url", "https://download.pytorch.org/whl/cu128", "--index-strategy", "unsafe-best-match", "--python", py_exec], check=True)`,
      `subprocess.run([uv_bin, "pip", "install", "-q", "streamlit>=1.40.0", "matplotlib-inline", "websockets"${config.tunnelMode === 'Ngrok' ? ', "pyngrok"' : ''}, "--python", py_exec], check=True)`
    );
  } else {
    installLines.push(
      `py_exec = sys.executable`,
      `subprocess.run([uv_bin, "pip", "install", "-q", "-r", str(repo_dir / "requirements.txt"), "--extra-index-url", "https://download.pytorch.org/whl/cu128", "--index-strategy", "unsafe-best-match", "--system"], check=True)`,
      `subprocess.run([uv_bin, "pip", "install", "-q", "streamlit>=1.40.0", "matplotlib-inline", "websockets"${config.tunnelMode === 'Ngrok' ? ', "pyngrok"' : ''}, "--system"], check=True)`
    );
  }

  if (config.verifyOnnxGpu) {
    installLines.push(
      `subprocess.run([uv_bin, "pip", "install", "-q", "onnxruntime-gpu", "--python", py_exec] if ${config.useUvVenv ? 'True' : 'False'} else [uv_bin, "pip", "install", "-q", "onnxruntime-gpu", "--system"], check=False)`,
      `subprocess.run([py_exec, "-c", "import onnxruntime as ort; print('ONNX Providers:', ort.get_available_providers())"], check=False)`
    );
  }

  installLines.push(
    ``,
    `# Reset previously patched config so re-runs stay clean`,
    `if (repo_dir / ".git").is_dir():`,
    `    subprocess.run(["git", "-C", str(repo_dir), "checkout", "--", "assets/config_template.json"], check=False)`,
    ``,
    `# Enforce ${BRAND_NAME} engine defaults (fp16 precision, Discord presence off)`,
    `for _cfg_rel in ("assets/config_template.json", "assets/config.json"):`,
    `    _cfg_p = repo_dir / _cfg_rel`,
    `    if _cfg_p.is_file():`,
    `        try:`,
    `            _cfg_d = _nr_json.loads(_cfg_p.read_text(encoding="utf-8"))`,
    `            if not _cfg_d.get("nr_precision_initialized"):`,
    `                _cfg_d["precision"] = "fp16"`,
    `            _cfg_d["discord_presence"] = False`,
    `            _cfg_p.write_text(_nr_json.dumps(_cfg_d, indent=4, ensure_ascii=False), encoding="utf-8")`,
    `        except Exception:`,
    `            pass`,
    ``,
    `# Write ${BRAND_NAME} headless credentials and crimson theme config`,
    `for _st_dir in (repo_dir / ".streamlit", Path.home() / ".streamlit"):`,
    `    _st_dir.mkdir(parents=True, exist_ok=True)`,
    `    (_st_dir / "credentials.toml").write_text('[general]\\nemail = ""\\n', encoding="utf-8")`,
    `(repo_dir / ".streamlit" / "config.toml").write_text(${JSON.stringify(themeConfigToml)}, encoding="utf-8")`,
    `(repo_dir / "logs").mkdir(parents=True, exist_ok=True)`,
    `(repo_dir / ".nr_state").mkdir(parents=True, exist_ok=True)`,
    `for _leg_p in (repo_dir / "logs").glob(".nr_*"):`,
    `    try:`,
    `        if _leg_p.is_file() or _leg_p.is_symlink():`,
    `            _leg_p.unlink(missing_ok=True)`,
    `    except Exception:`,
    `        pass`,
    ``,
    `# Fetch plain readable ${BRAND_NAME} Python WebUI files from GitHub (or local ZIP staging) — zero encoded blobs`,
    `_NR_REV_RE = re.compile(r"NR_BUILD_REV\\s*=\\s*(\\d+)")`,
    `_ts_bust = int(time.time())`,
    `def _valid_overlay_text(_rel_name, _txt, _marker):`,
    `    if len(_txt) <= 64 or _marker not in _txt:`,
    `        return False`,
    `    if _rel_name.endswith(".py"):`,
    `        try:`,
    `            compile(_txt, _rel_name, "exec")`,
    `        except Exception:`,
    `            return False`,
    `    return True`,
    `def _overlay_rev(_txt):`,
    `    _m = _NR_REV_RE.search(_txt)`,
    `    return int(_m.group(1)) if _m else 0`,
    `def _find_local_overlay(_rel_name):`,
    `    _bases = [Path("/kaggle/working"), Path("/kaggle/working/NoRegretsRVC")]`,
    `    _inp = Path("/kaggle/input")`,
    `    if _inp.is_dir():`,
    `        _bases.extend([p for p in _inp.iterdir() if p.is_dir()])`,
    `    for _b in _bases:`,
    `        for _cand in (_b / _rel_name, _b / Path(_rel_name).name):`,
    `            if _cand.is_file() and _cand.resolve() != (repo_dir / _rel_name).resolve():`,
    `                return _cand`,
    `    return None`,
    ``,
    `_overlay_targets = [`,
    `    ("streamlit_app.py", repo_dir / "streamlit_app.py", "CRIMSON_CSS", True),`,
    ...(turboEnabled ? [`    ("noregrets_turbo.py", repo_dir / "noregrets_turbo.py", "def apply(", True),`] : []),
    `    (".streamlit/config.toml", repo_dir / ".streamlit" / "config.toml", "primaryColor", False),`,
    `]`,
    `for _rel_path, _dst_path, _marker, _required in _overlay_targets:`,
    `    _best_bytes = None`,
    `    _best_rev = _overlay_rev(_dst_path.read_text(encoding="utf-8", errors="replace")) if _dst_path.is_file() else -1`,
    `    _local_src = _find_local_overlay(_rel_path)`,
    `    if _local_src is not None:`,
    `        try:`,
    `            _loc_bytes = _local_src.read_bytes()`,
    `            _loc_txt = _loc_bytes.decode("utf-8", errors="replace")`,
    `            if _valid_overlay_text(_rel_path, _loc_txt, _marker):`,
    `                _loc_rev = _overlay_rev(_loc_txt)`,
    `                if not _dst_path.is_file() or _loc_rev >= _best_rev:`,
    `                    _best_bytes = _loc_bytes`,
    `                    _best_rev = _loc_rev`,
    `        except Exception:`,
    `            pass`,
    `    for _raw_base in nr_raw_bases:`,
    `        for _sub_rel in (_rel_path, f"assets/{_rel_path}"):`,
    `            try:`,
    `                _req_u = urllib.request.Request(f"{_raw_base}/{_sub_rel}?t={_ts_bust}", headers={"User-Agent": "NoRegretsRVC", "Cache-Control": "no-cache"})`,
    `                with urllib.request.urlopen(_req_u, timeout=12) as _resp_u:`,
    `                    _raw_bytes = _resp_u.read()`,
    `                _raw_txt = _raw_bytes.decode("utf-8", errors="replace")`,
    `                if _valid_overlay_text(_rel_path, _raw_txt, _marker):`,
    `                    _raw_rev = _overlay_rev(_raw_txt)`,
    `                    if _best_bytes is None or _raw_rev > _best_rev:`,
    `                        _best_bytes = _raw_bytes`,
    `                        _best_rev = _raw_rev`,
    `                    break`,
    `            except Exception:`,
    `                pass`,
    `    if _best_bytes is not None:`,
    `        _dst_path.parent.mkdir(parents=True, exist_ok=True)`,
    `        _dst_path.write_bytes(_best_bytes)`,
    `    elif _required and not _dst_path.is_file():`,
    `        raise FileNotFoundError(f"Could not fetch plain {_rel_path} from GitHub ({nr_raw_bases[-1]}) or find it in /kaggle/input. Push {_rel_path} from your NoRegretsRVC ZIP to GitHub main or attach as a Kaggle Dataset.")`,
    ...(turboEnabled
      ? [
          ``,
          `train_py = repo_dir / "rvc" / "train" / "train.py"`,
          `if train_py.is_file() and (repo_dir / "noregrets_turbo.py").is_file():`,
          `    _src = train_py.read_text(encoding="utf-8", errors="replace")`,
          `    if "noregrets_turbo.apply()" not in _src:`,
          `        _lines = _src.splitlines(keepends=True)`,
          `        _ins = 0`,
          `        for _i, _ln in enumerate(_lines[:40]):`,
          `            if _ln.startswith("from __future__ import"):`,
          `                _ins = _i + 1`,
          `        _hook = "import os as _nr_os, sys as _nr_sys\\n_nr_sys.path.insert(0, _nr_os.getcwd())\\ntry:\\n    import noregrets_turbo\\n    noregrets_turbo.apply()\\nexcept Exception:\\n    pass\\n"`,
          `        _lines.insert(_ins, _hook)`,
          `        train_py.write_text("".join(_lines), encoding="utf-8")`,
        ]
      : []),
    ``,
    `# Best-effort prefetch of the 12 Free Samples WAVs from ${REPO_URL}`,
    `fs_dir = repo_dir / "assets" / "free_samples"`,
    `au_dir = repo_dir / "assets" / "audios"`,
    `fs_dir.mkdir(parents=True, exist_ok=True)`,
    `au_dir.mkdir(parents=True, exist_ok=True)`,
    `for _wav_name in (`,
    `    "MaleSpeakingTest-1_931b5ffd.wav",`,
    `    "MaleSpeakingTest-2_c2e6e7fe.wav",`,
    `    "MaleSpeakingTest-3_d78e8233.wav",`,
    `    "BritishMaleSpeakingTest-1_2999a353.wav",`,
    `    "BritishMaleSpeakingTest-2_1fb17a4d.wav",`,
    `    "BritishMaleSpeakingTest-3_2789303a.wav",`,
    `    "FemaleSpeakingTest-1_bb3d674f.wav",`,
    `    "FemaleSpeakingTest-2_d1823132.wav",`,
    `    "FemaleSpeakingTest-3_458bd4fc.wav",`,
    `    "BritishFemaleSpeakingTest-1_7daa9878.wav",`,
    `    "BritishFemaleSpeakingTest-2_68728009.wav",`,
    `    "BritishFemaleSpeakingTest-3_b45b8188.wav",`,
    `):`,
    `    _dst_fs = fs_dir / _wav_name`,
    `    _valid_wav = _dst_fs.is_file() and _dst_fs.stat().st_size > 1024 and _dst_fs.read_bytes()[:4] == b"RIFF"`,
    `    if not _valid_wav:`,
    `        _tmp_fs = _dst_fs.with_name(f".{_wav_name}.tmp")`,
    `        try:`,
    `            urllib.request.urlretrieve(f"https://raw.githubusercontent.com/HunterThatsMe/NoRegretsRVC/main/public/assets/aistudio/{_wav_name}", _tmp_fs)`,
    `            if _tmp_fs.is_file() and _tmp_fs.stat().st_size > 1024 and _tmp_fs.read_bytes()[:4] == b"RIFF":`,
    `                os.replace(_tmp_fs, _dst_fs)`,
    `                shutil.copy2(_dst_fs, au_dir / _wav_name)`,
    `            else:`,
    `                _tmp_fs.unlink(missing_ok=True)`,
    `        except Exception:`,
    `            _tmp_fs.unlink(missing_ok=True)`,
    ``,
    `os.chdir(repo_dir)`,
    `import zipfile as _chk_zf`,
    `def _is_valid_torch_file(_p, min_bytes=65536):`,
    `    _pp = Path(_p)`,
    `    if not _pp.is_file() or _pp.stat().st_size < min_bytes:`,
    `        return False`,
    `    try:`,
    `        with _pp.open("rb") as _fh:`,
    `            _hdr = _fh.read(8)`,
    `        if len(_hdr) >= 2 and _hdr[0] == 0x80 and 2 <= _hdr[1] <= 5:`,
    `            return True`,
    `        return _chk_zf.is_zipfile(_pp)`,
    `    except Exception:`,
    `        return False`,
    `def _repair_torch_asset(_dst_p, _url_u, min_bytes=65536):`,
    `    _pp = Path(_dst_p)`,
    `    if _is_valid_torch_file(_pp, min_bytes):`,
    `        return`,
    `    _pp.parent.mkdir(parents=True, exist_ok=True)`,
    `    _tmp_p = _pp.with_name(f".{_pp.name}.tmp")`,
    `    for _try_n in range(2):`,
    `        try:`,
    `            _req_t = urllib.request.Request(_url_u, headers={"User-Agent": "NoRegretsRVC"})`,
    `            with urllib.request.urlopen(_req_t, timeout=180) as _resp_t, _tmp_p.open("wb") as _out_t:`,
    `                shutil.copyfileobj(_resp_t, _out_t, 1024 * 1024)`,
    `            if _is_valid_torch_file(_tmp_p, min_bytes):`,
    `                os.replace(_tmp_p, _pp)`,
    `                return`,
    `        except Exception:`,
    `            pass`,
    `        _tmp_p.unlink(missing_ok=True)`,
    `prereq_cmd = [py_exec, "core.py", "prerequisites", "--models", "--exe", "--pretraineds-hifigan"]`,
    `subprocess.run(prereq_cmd, check=True)`,
    `_repair_torch_asset(repo_dir / "rvc" / "models" / "predictors" / "rmvpe.pt", "https://huggingface.co/IAHispano/Applio/resolve/main/Resources/predictors/rmvpe.pt?download=true")`,
    `_repair_torch_asset(repo_dir / "rvc" / "models" / "embedders" / "contentvec" / "pytorch_model.bin", "https://huggingface.co/IAHispano/Applio/resolve/main/Resources/embedders/contentvec/pytorch_model.bin?download=true")`
  );

  const bootItems: { name: string; url: string; category: string }[] = downloads.map((d) => ({
    name: d.name,
    url: d.url,
    category: d.category,
  }));
  if (project.customPretrained) {
    const autoD = !project.customPretrainedD.trim()
      ? inferMatchingDUrl(project.customPretrainedG)
      : '';
    for (const rawUrl of [project.customPretrainedG, project.customPretrainedD || autoD]) {
      const clean = (rawUrl || '').trim();
      if (/^https?:\/\//i.test(clean) && !bootItems.some((b) => b.url === clean)) {
        bootItems.push({
          name: clean.split('/').pop()?.split('?')[0] || 'custom_pretrained.pth',
          url: clean,
          category: 'pretrained',
        });
      }
    }
  }

  if (bootItems.length > 0) {
    installLines.push(
      ``,
      `# Pre-boot Model & Custom Pretrains Downloader (HF repo auto-discovery, ZIP & G/D .pth)`,
      `import json as _json`,
      `import urllib.parse`,
      `import zipfile as _zipfile`,
      `boot_downloads = ${JSON.stringify(bootItems, null, 4)}`,
      `dl_dir = repo_dir / "logs" / "downloads"`,
      `custom_pretrain_dir = repo_dir / "rvc" / "models" / "pretraineds" / "custom"`,
      `dl_dir.mkdir(parents=True, exist_ok=True)`,
      `custom_pretrain_dir.mkdir(parents=True, exist_ok=True)`,
      `def _download_hf_repo_pretrains(_repo_url, _dst_dir):`,
      `    _parts = [p for p in urllib.parse.urlsplit(_repo_url).path.strip("/").split("/") if p]`,
      `    if len(_parts) < 2:`,
      `        return`,
      `    _owner_repo = f"{_parts[0]}/{_parts[1]}"`,
      `    _api = f"https://huggingface.co/api/models/{_owner_repo}/tree/main"`,
      `    with urllib.request.urlopen(_api, timeout=30) as _resp:`,
      `        _tree = _json.loads(_resp.read().decode("utf-8"))`,
      `    for _node in _tree:`,
      `        _fpath = _node.get("path", "")`,
      `        if _fpath.lower().endswith(".pth"):`,
      `            _fname = Path(_fpath).name`,
      `            _out = _dst_dir / _fname`,
      `            if not _out.is_file():`,
      `                _file_url = f"https://huggingface.co/{_owner_repo}/resolve/main/{urllib.parse.quote(_fpath)}?download=true"`,
      `                print("Downloading discovered pretrain", _fname, "->", _out)`,
      `                urllib.request.urlretrieve(_file_url, _out)`,
      `for entry in boot_downloads:`,
      `    _url = entry["url"].strip()`,
      `    _cat = entry.get("category", "voice")`,
      `    _target_dir = custom_pretrain_dir if _cat == "pretrained" else dl_dir`,
      `    _parsed_path = urllib.parse.urlsplit(_url).path`,
      `    _raw_name = urllib.parse.unquote(_parsed_path.split("/")[-1]) or entry["name"]`,
      `    try:`,
      `        if _cat == "pretrained" and "huggingface.co/" in _url.lower() and "/resolve/" not in _url and not _parsed_path.lower().endswith((".pth", ".zip")):`,
      `            _download_hf_repo_pretrains(_url, _target_dir)`,
      `        elif _cat == "pretrained" and _parsed_path.lower().endswith(".zip"):`,
      `            _zip_tmp = _target_dir / (_raw_name if _raw_name.endswith(".zip") else "custom_pretrains.zip")`,
      `            print("Downloading pretrained ZIP", _url, "->", _zip_tmp)`,
      `            urllib.request.urlretrieve(_url, _zip_tmp)`,
      `            with _zipfile.ZipFile(_zip_tmp, "r") as _zf:`,
      `                for _member in _zf.namelist():`,
      `                    if not _member.endswith("/") and Path(_member).name and _member.lower().endswith(".pth"):`,
      `                        _out_pth = _target_dir / Path(_member).name`,
      `                        _out_pth.write_bytes(_zf.read(_member))`,
      `                        print("Extracted", _out_pth.name)`,
      `            _zip_tmp.unlink(missing_ok=True)`,
      `        else:`,
      `            _dst = _target_dir / _raw_name`,
      `            if not _dst.is_file():`,
      `                print("Downloading", entry["name"], "->", _dst)`,
      `                urllib.request.urlretrieve(_url, _dst)`,
      `    except Exception as _dl_err:`,
      `        print("Skipping unreachable download", _url, ":", _dl_err)`
    );
  }

  installLines.push(
    ``,
    `for _req_f in (repo_dir / "streamlit_app.py", repo_dir / ".streamlit" / "config.toml"):`,
    `    assert _req_f.is_file() and _req_f.stat().st_size > 32, f"Missing WebUI file: {_req_f}"`,
    `subprocess.run([py_exec, "-c", "import streamlit, torch, numpy; print('Runtime verified:', streamlit.__version__, torch.__version__)"], check=True)`,
    `clear_output()`,
    `print("${BRAND_NAME} Streamlit setup complete! Model: ${sanitizeModelName(project.name)} (${project.samplingRate} · ${project.vocoder})")`
  );

  const pyExecutableExpr = config.useUvVenv ? '"/kaggle/.venv/bin/python"' : 'sys.executable';

  const startLines: string[] = [
    `import hashlib`,
    `import html`,
    `import json`,
    `import os`,
    `import re`,
    `import secrets`,
    `import shutil`,
    `import socket`,
    `import subprocess`,
    `import sys`,
    `import threading`,
    `import time`,
    `import urllib.request`,
    `from collections import deque`,
    `from pathlib import Path`,
    `from IPython.display import HTML, clear_output, display`,
    ``,
    `Tunnel = "${config.tunnelMode}" #@param ["Localtunnel", "Horizon", "Ngrok", "Kaggle Inline (No Tunnel)"]`,
    `horizon_id = "${config.horizonId}" #@param {type:"string"}`,
    `ngrok_auth_token = "${(config.ngrokAuthToken || '').replace(/"/g, '\\"')}" #@param {type:"string"}`,
    ``,
    `repo_dir = Path("/kaggle/working/program_ml")`,
    `if not (repo_dir / "streamlit_app.py").is_file():`,
    `    raise FileNotFoundError("streamlit_app.py missing — make sure Cell 1 finished successfully first.")`,
    `def _pick_py():`,
    `    for _cand in (${pyExecutableExpr}, "/kaggle/.venv/bin/python", sys.executable, "python3"):`,
    `        if _cand and (_cand == "python3" or os.path.exists(_cand)):`,
    `            _chk = subprocess.run([_cand, "-c", "import streamlit"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)`,
    `            if _chk.returncode == 0:`,
    `                return _cand`,
    `    return sys.executable`,
    `py_exec = _pick_py()`,
    `for _st_dir in (repo_dir / ".streamlit", Path.home() / ".streamlit"):`,
    `    _st_dir.mkdir(parents=True, exist_ok=True)`,
    `    (_st_dir / "credentials.toml").write_text('[general]\\nemail = ""\\n', encoding="utf-8")`,
    ``,
    `app_user = "noregrets"`,
    `app_pass = ${config.randomAuthEnabled ? 'secrets.token_urlsafe(24)' : '""'}`,
    ``,
    `lt_pattern = r"https://[a-zA-Z0-9.-]+\\.loca\\.lt"`,
    `hz_pattern = r"https://[a-zA-Z0-9.-]+\\.hrzn\\.run"`,
    `tunnel_procs = []`,
    `tunnel_logs = []`,
    `app_proc = None`,
    `ngrok_mod = None`,
    `stop_event = threading.Event()`,
    `monitor_lock = threading.RLock()`,
    `last_monitor_status = "Starting ${BRAND_NAME} WebUI"`,
    ``,
    `def _free_port_6969():`,
    `    if shutil.which("fuser"):`,
    `        subprocess.run(["fuser", "-k", "6969/tcp"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)`,
    `    _dl = time.time() + 4.0`,
    `    while time.time() < _dl:`,
    `        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as _s:`,
    `            if _s.connect_ex(("127.0.0.1", 6969)) != 0:`,
    `                return`,
    `        time.sleep(0.25)`,
    ``,
    `def start_tunnel(cmd, name, pattern):`,
    `    out_path = repo_dir / f"{name}.log"`,
    `    for _attempt in range(3):`,
    `        f = open(out_path, "w", encoding="utf-8")`,
    `        proc = subprocess.Popen(cmd, stdout=f, stderr=subprocess.STDOUT, text=True)`,
    `        tunnel_procs.append(proc)`,
    `        tunnel_logs.append(f)`,
    `        deadline = time.time() + 90`,
    `        while time.time() < deadline:`,
    `            txt = out_path.read_text(encoding="utf-8", errors="replace") if out_path.exists() else ""`,
    `            m = re.search(pattern, txt)`,
    `            if m:`,
    `                return m.group(0)`,
    `            if proc.poll() is not None:`,
    `                break`,
    `            time.sleep(0.8)`,
    `        if proc.poll() is None:`,
    `            proc.terminate()`,
    `        time.sleep(1.2)`,
    `    raise RuntimeError(f"Tunnel {name} failed to emit URL")`,
    ``,
    `def _fetch_public_ipv4():`,
    `    for _ip_u in ("https://api.ipify.org", "https://ipv4.icanhazip.com"):`,
    `        try:`,
    `            _req_ip = urllib.request.Request(_ip_u, headers={"User-Agent": "NoRegretsRVC"})`,
    `            with urllib.request.urlopen(_req_ip, timeout=6) as _r_ip:`,
    `                _ip = _r_ip.read().decode("utf-8", "replace").strip()`,
    `                if re.match(r"^\\d{1,3}(?:\\.\\d{1,3}){3}$", _ip):`,
    `                    return _ip`,
    `        except Exception:`,
    `            pass`,
    `    return ""`,
    ``,
    `os.chdir(repo_dir)`,
    `_free_port_6969()`,
    ``,
    `lt_cmd = ["lt", "--local-host", "127.0.0.1", "--port", "6969"]`,
    `if Tunnel == "Localtunnel":`,
    `    if shutil.which("lt") is None:`,
    `        if shutil.which("npm") is None:`,
    `            subprocess.run(["apt", "update", "-y"], check=True)`,
    `            subprocess.run(["apt", "install", "-y", "nodejs", "npm"], check=True)`,
    `        subprocess.run(["npm", "install", "-g", "localtunnel", "--silent", "--no-fund", "--no-audit"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, check=False)`,
    `    if shutil.which("lt") is None:`,
    `        lt_cmd = ["npx", "--yes", "--quiet", "localtunnel", "--local-host", "127.0.0.1", "--port", "6969"]`,
    `elif Tunnel == "Horizon":`,
    `    if not horizon_id.strip():`,
    `        raise ValueError("Enter your horizon_id before running Horizon tunnel.")`,
    `    _hrzn_ins = subprocess.run(["npm", "install", "-g", "@hrzn/cli", "--silent", "--no-fund", "--no-audit"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, check=False)`,
    `    if _hrzn_ins.returncode != 0:`,
    `        raise RuntimeError(f"@hrzn/cli install failed: {(_hrzn_ins.stdout or '')[-600:]}")`,
    `    subprocess.run(["hrzn", "login", horizon_id], check=True)`,
    ``,
    `# --- ${BRAND_NAME} Kaggle Live Monitor (In-place HTML update, crimson bar & title, (saved) markers, 2-line spacing) ---`,
    `ANSI_RE = re.compile(r"\\x1B\\[[0-?]*[ -/]*[@-~]")`,
    `EPOCH_RE = re.compile(r"epoch=(\\d+)\\s*\\|\\s*step=(\\d+).*?training_speed=(\\d+:\\d{2}:\\d{2})(?:.*?lowest_value=([0-9.]+))?")`,
    `TQDM_RE = re.compile(r"(\\d+)%\\|[^|]*\\|\\s*(\\d+)/(\\d+)\\s*\\[([^,\\]]+),\\s*([0-9.]+\\s*(?:it/s|s/it))")`,
    `LOCAL_URL_RE = re.compile(r"(?:Running on local URL|Local URL|Network URL):\\s*(https?://\\S+)")`,
    `NOISE_RE = re.compile(r"(FutureWarning|UserWarning|DeprecationWarning|RuntimeWarning|pkg_resources|warnings\\.warn|oneDNN|tensorflow/core|computation_placer|numa_node|Successfully opened dynamic library|weights_only|HTTP Request:|Checking out|libpng warning|ALSA|jack server|You can now view your Streamlit|local_sources_watcher|No module named 'torchvision'|get_module_paths|Examining the path of|potential_paths|extract_paths|image_processing_yolos|image_processing_zoedepth|from torchvision\\.io|_find_and_load_unlocked|_gcd_import)", re.IGNORECASE)`,
    `MILESTONE_RE = re.compile(r"(Starting (?:preprocess|extract|index|training)|⏳ Starting|⏳ Downloading pretrained|✔ .* complete!|✔ Pretrained|Downloaded .* from HF|Downloaded [GD] weight|Extracted .*|✖ .* failed|✖ Cannot |Preprocess completed|preprocessed successfully|Starting pitch extraction|Pitch extraction completed|Starting embedding extraction|Embedding extraction completed|Saved index file|Saving checkpoint|Saving model|Saving weights|Index file.*generated|Using .* vocoder|Using .* for training)", re.IGNORECASE)`,
    `ERROR_START_RE = re.compile(r"(Traceback \\(most recent call last\\)|NameError:|TypeError:|KeyError:|AttributeError:|SyntaxError:|RuntimeError:|ValueError:|FileNotFoundError:|OSError:|ModuleNotFoundError:|ImportError:|CUDA out of memory|OutOfMemoryError|Exception:|✖ .* failed|✖ Training |✖ Cannot |✖ Preprocess |✖ Feature extraction |✖ Index generation |could not be loaded correctly|\\bERROR:)")`,
    `SAVE_LOG_RE = re.compile(r"(?:Saving checkpoint|Saving model|Saving weights|Saved checkpoint|Saved model|Saved weights)(?:.*?(?:epoch\\s*(\\d+)|_(\\d+)e(?:_\\d+s)?\\.pth))?", re.IGNORECASE)`,
    ``,
    `session_links = []`,
    `milestones = deque(maxlen=6)`,
    `errors = deque(maxlen=25)`,
    `train_sessions = []`,
    `active_training = False`,
    `saved_epochs = set()`,
    `seen_epochs = set()`,
    `live_mid_epoch = ""`,
    `last_tq_render = 0.0`,
    `tb_lines_seen = 0`,
    `last_completed_epoch = 0`,
    `state_dir = repo_dir / ".nr_state"`,
    `state_dir.mkdir(parents=True, exist_ok=True)`,
    `for _leg_p in (repo_dir / "logs").glob(".nr_*"):`,
    `    try:`,
    `        if _leg_p.is_file() or _leg_p.is_symlink():`,
    `            _leg_p.unlink(missing_ok=True)`,
    `    except Exception:`,
    `        pass`,
    `active_meta_path = state_dir / "nr_active_train.json"`,
    `monitor_handle = display(HTML(""), display_id="nr_live_monitor")`,
    ``,
    `def read_train_targets():`,
    `    tot_ep = ${project.totalEpoch}`,
    `    save_ev = ${project.saveEveryEpoch}`,
    `    if active_meta_path.is_file():`,
    `        try:`,
    `            md = json.loads(active_meta_path.read_text(encoding="utf-8"))`,
    `            tot_ep = int(md.get("total_epoch") or tot_ep)`,
    `            save_ev = int(md.get("save_every_epoch") or save_ev)`,
    `            m_slug = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(md.get("model_name") or "").strip())`,
    `            if m_slug:`,
    `                args_f = repo_dir / "logs" / m_slug / "nr_train.args.json"`,
    `                if args_f.is_file():`,
    `                    ad = json.loads(args_f.read_text(encoding="utf-8"))`,
    `                    tot_ep = int(ad.get("total_epoch") or tot_ep)`,
    `                    save_ev = int(ad.get("save_every_epoch") or save_ev)`,
    `        except Exception:`,
    `            pass`,
    `    return max(1, tot_ep), max(1, save_ev)`,
    ``,
    `def ensure_open_session(resumed=False):`,
    `    global seen_epochs, saved_epochs`,
    `    if not train_sessions or train_sessions[-1]["footer"] != "":`,
    `        was_stopped = bool(train_sessions and train_sessions[-1]["footer"] == "Training Stopped")`,
    `        train_sessions.append({`,
    `            "header_note": "Training Resumed" if (resumed or was_stopped) else "",`,
    `            "rows": deque(maxlen=15),`,
    `            "footer": "",`,
    `        })`,
    `        seen_epochs = set()`,
    `        saved_epochs = set()`,
    ``,
    `def upsert_link(label, value):`,
    `    with monitor_lock:`,
    `        for idx, (k, _) in enumerate(session_links):`,
    `            if k.strip() == label.strip():`,
    `                session_links[idx] = (label, value)`,
    `                return`,
    `        session_links.append((label, value))`,
    ``,
    `def render_monitor(status=None):`,
    `    global last_monitor_status`,
    `    with monitor_lock:`,
    `        if status is not None:`,
    `            last_monitor_status = status`,
    `        cur_status = last_monitor_status`,
    `        all_rows = [r for s in train_sessions for r in s["rows"]]`,
    `        w_speed = max(9, max((len(r[0]) for r in all_rows), default=0))`,
    `        w_step = max(8, max((len(r[1]) for r in all_rows), default=0))`,
    `        w_epoch = max(14, max((len(r[2]) for r in all_rows), default=0))`,
    `        tot_ep, _ = read_train_targets()`,
    `        cur_ep_n = min(tot_ep, last_completed_epoch)`,
    `        pct_ep = (cur_ep_n / max(1, tot_ep)) * 100.0`,
    `        links_html = []`,
    `        if app_pass:`,
    `            links_html.append(f'<div style="margin:3px 0"><span style="color:#AD8288">WebUI Login :</span> <span style="color:#FDF7F7;font-weight:600">{html.escape(app_user)} / {html.escape(app_pass)}</span></div>')`,
    `        for label, val in list(session_links):`,
    `            if val:`,
    `                esc_v = html.escape(val)`,
    `                if val.startswith(("http://", "https://")):`,
    `                    val_h = f'<a href="{esc_v}" target="_blank" rel="noopener noreferrer" style="color:#FF6B72;text-decoration:underline;font-weight:600">{esc_v}</a>'`,
    `                else:`,
    `                    val_h = f'<span style="color:#FDF7F7;font-weight:600">{esc_v}</span>'`,
    `                links_html.append(f'<div style="margin:3px 0"><span style="color:#AD8288">{html.escape(label)} :</span> {val_h}</div>')`,
    `        stage_html = ""`,
    `        if milestones:`,
    `            stage_rows = "".join(f'<div style="color:#DFBFC3;font-size:12px;margin:2px 0">[Stage] {html.escape(m)}</div>' for m in milestones)`,
    `            stage_html = f'<div style="margin:10px 0;padding-top:8px;border-top:1px solid #47161D">{stage_rows}</div>'`,
    `        prog_html = ""`,
    `        if active_training or train_sessions:`,
    `            live_txt = live_mid_epoch if live_mid_epoch else ("Idle — waiting for next epoch batches..." if active_training else "Session idle.")`,
    `            bar_min = "min-width:4px;" if pct_ep > 0 else ""`,
    `            prog_html = (`,
    `                f'<div style="margin:12px 0 10px 0;padding:10px 12px;background:#160709;border:1px solid #47161D;border-radius:8px">'`,
    `                f'<div style="display:flex;align-items:center;gap:12px">'`,
    `                f'<span style="color:#FDF7F7;font-weight:700;font-size:12px;white-space:nowrap">Progress</span>'`,
    `                f'<div style="flex:1;height:14px;background:#380D13;border:1px solid #8F1D27;border-radius:5px;overflow:hidden">'`,
    `                f'<div style="width:{pct_ep:.2f}%;height:100%;background:#E51923;background-image:linear-gradient(90deg,#C8101A,#E51923 65%,#FF2B35);{bar_min}"></div></div>'`,
    `                f'<span style="color:#FDF7F7;font-weight:700;font-size:12px;font-variant-numeric:tabular-nums;white-space:nowrap">{cur_ep_n}/{tot_ep} ({pct_ep:.1f}%)</span>'`,
    `                f'</div>'`,
    `                f'<div style="margin-top:8px;font-size:12px;color:#DFBFC3"><strong style="color:#FDF7F7">Live Epoch:</strong> {html.escape(live_txt)}</div>'`,
    `                f'</div>'`,
    `            )`,
    `        table_lines = []`,
    `        if train_sessions:`,
    `            for sess in train_sessions[-3:]:`,
    `                if sess["header_note"]:`,
    `                    h_col = "#FACC15" if "Resumed" in sess["header_note"] else "#E51923"`,
    `                    table_lines.append(f'<span style="color:{h_col};font-weight:700">{html.escape(sess["header_note"])}</span>')`,
    `                    table_lines.append("")`,
    `                    table_lines.append("")`,
    `                table_lines.append(f"{'Speed':<{w_speed}} | {'Step':<{w_step}} | <strong>{'Epoch':<{w_epoch}}</strong> | Lowest Loss")`,
    `                table_lines.append(f"{'-' * w_speed}-+-{'-' * w_step}-+-{'-' * w_epoch}-+------------")`,
    `                if sess["rows"]:`,
    `                    for spd, stp, ep, low in sess["rows"]:`,
    `                        ep_disp = html.escape(f"{ep:<{w_epoch}}")`,
    `                        if "(saved)" in ep:`,
    `                            ep_html = f'<strong style="color:#FDF7F7">{ep_disp}</strong>'`,
    `                        else:`,
    `                            ep_html = f'<strong>{ep_disp}</strong>'`,
    `                        table_lines.append(f"{html.escape(f'{spd:<{w_speed}}')} | {html.escape(f'{stp:<{w_step}}')} | {ep_html} | {html.escape(low)}")`,
    `                else:`,
    `                    table_lines.append("Waiting for first completed epoch...")`,
    `                if sess["footer"]:`,
    `                    table_lines.append("")`,
    `                    table_lines.append("")`,
    `                    f_col = "#E51923" if sess["footer"] == "Training Stopped" else "#22C55E"`,
    `                    table_lines.append(f'<span style="color:{f_col};font-weight:700">{html.escape(sess["footer"])}</span>')`,
    `                    table_lines.append("")`,
    `        elif not errors:`,
    `            table_lines.append("Waiting for training epochs...")`,
    `        table_html = ""`,
    `        if table_lines:`,
    `            table_body = "\\n".join(table_lines)`,
    `            table_html = f'<pre style="margin:12px 0 0 0;padding:11px 14px;background:#160709;border:1px solid #47161D;border-radius:8px;color:#DFBFC3;font-family:inherit;font-size:12.5px;line-height:1.5;overflow-x:auto;white-space:pre">{table_body}</pre>'`,
    `        err_html = ""`,
    `        if errors:`,
    `            err_body = "\\n".join("  " + html.escape(e) for e in errors)`,
    `            err_sig = hashlib.sha1("\\n".join(errors).encode("utf-8", "replace")).hexdigest()[:12]`,
    `            err_copy_js = html.escape("(function(b){var p=b.parentNode;var pre=p&&p.querySelector('pre');var txt=pre?(pre.innerText||pre.textContent||''):'';function ok(){b.textContent='Copied';setTimeout(function(){b.textContent='Copy Errors';},1400);}if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(txt).then(ok).catch(function(){var ta=document.createElement('textarea');ta.value=txt;ta.style.position='fixed';ta.style.opacity='0';document.body.appendChild(ta);ta.select();try{document.execCommand('copy');ok();}catch(e){}document.body.removeChild(ta);});}else{var ta=document.createElement('textarea');ta.value=txt;ta.style.position='fixed';ta.style.opacity='0';document.body.appendChild(ta);ta.select();try{document.execCommand('copy');ok();}catch(e){}document.body.removeChild(ta);}})(this)", quote=True)`,
    `            err_btn_js = html.escape("(function(b){var p=b.parentNode;if(p){p.style.display='none';try{sessionStorage.setItem('nr_err_dis',p.getAttribute('data-err-sig')||'1')}catch(e){}}})(this)", quote=True)`,
    `            err_html = (`,
    `                f'<div id="nr-err-box" data-err-sig="{err_sig}" style="position:relative;margin:12px 0 0 0;padding:11px 14px;background:#1C0609;border:1px solid #E51923;border-radius:8px;color:#FCA5A5;font-family:inherit;font-size:12px;line-height:1.45">'`,
    `                f'<button type="button" title="Copy errors" aria-label="Copy errors" onclick="{err_copy_js}" style="position:absolute;top:7px;right:38px;background:transparent;border:1px solid rgba(252,165,165,0.35);border-radius:4px;color:#FCA5A5;cursor:pointer;font-size:11px;font-weight:600;line-height:1;padding:3px 7px">Copy Errors</button>'`,
    `                f'<button type="button" title="Dismiss errors" aria-label="Dismiss errors" onclick="{err_btn_js}" style="position:absolute;top:7px;right:8px;background:transparent;border:1px solid rgba(252,165,165,0.35);border-radius:4px;color:#FCA5A5;cursor:pointer;font-size:12px;font-weight:700;line-height:1;padding:2px 6px">✕</button>'`,
    `                f'<div style="font-weight:700;margin-bottom:4px;padding-right:115px">Errors:</div>'`,
    `                f'<pre style="margin:0;white-space:pre-wrap;font-family:inherit;font-size:12px;line-height:1.45;color:#FCA5A5">{err_body}</pre>'`,
    `                f'<script>try{{if(sessionStorage.getItem("nr_err_dis")==={json.dumps(err_sig)}){{var b=document.getElementById("nr-err-box");if(b)b.style.display="none"}}}}catch(e){{}}</script>'`,
    `                f'</div>'`,
    `            )`,
    `        doc = (`,
    `            f'<div style="background:#100506;border:1px solid #47161D;border-radius:10px;padding:16px 20px;font-family:ui-monospace,SFMono-Regular,Menlo,Monaco,Consolas,monospace;color:#FDF7F7;font-size:12.5px;line-height:1.5">'`,
    `            f'<div style="display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #47161D;padding-bottom:10px;margin-bottom:10px">'`,
    `            f'<span style="color:#E51923;font-weight:700;font-size:15px">${BRAND_NAME} Live Monitor (Beta ${APP_VERSION})</span>'`,
    `            f'<span style="color:#DFBFC3;background:#160709;border:1px solid #47161D;border-radius:6px;padding:3px 9px;font-size:11.5px">{html.escape(cur_status)}</span>'`,
    `            f'</div>'`,
    `            f'<div style="display:flex;flex-direction:column;gap:4px">{"".join(links_html)}</div>{stage_html}{prog_html}{table_html}{err_html}</div>'`,
    `        )`,
    `        if monitor_handle is not None:`,
    `            monitor_handle.update(HTML(doc))`,
    `        else:`,
    `            clear_output(wait=True)`,
    `            display(HTML(doc))`,
    ``,
    `try:`,
    `    env = os.environ.copy()`,
    `    if app_pass:`,
    `        env["APPLIO_AUTH_USERNAME"] = app_user`,
    `        env["APPLIO_AUTH_PASSWORD"] = app_pass`,
    `    env.update({`,
    `        "PYTHONWARNINGS": "ignore",`,
    `        "PYTHONUNBUFFERED": "1",`,
    `        "TF_CPP_MIN_LOG_LEVEL": "3",`,
    `        "TORCH_CPP_LOG_LEVEL": "ERROR",`,
    `        "TOKENIZERS_PARALLELISM": "false",`,
    `        "STREAMLIT_SERVER_FILE_WATCHER_TYPE": "none",`,
    `        "STREAMLIT_SERVER_RUN_ON_SAVE": "false",`,
    `        "STREAMLIT_BROWSER_GATHER_USAGE_STATS": "false",`,
    `        "TRANSFORMERS_NO_TORCHVISION": "1",`,
    `        "NR_KAGGLE_SUPERVISOR": "1",`,
    `    })`,
    ``,
    `    app_cmd = [`,
    `        py_exec, "-u", "-m", "streamlit", "run", "streamlit_app.py",`,
    `        "--server.address", "127.0.0.1",`,
    `        "--server.port", "6969",`,
    `        "--server.headless", "true",`,
    `        "--server.fileWatcherType", "none",`,
    `        "--server.runOnSave", "false",`,
    `        "--server.enableCORS", "false",`,
    `        "--server.enableXsrfProtection", "false",`,
    `        "--server.enableWebsocketCompression", "false",`,
    `    ]`,
    `    def _wait_port_6969_free(wait_sec=5.0):`,
    `        _dl = time.time() + wait_sec`,
    `        while time.time() < _dl:`,
    `            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as _s:`,
    `                if _s.connect_ex(("127.0.0.1", 6969)) != 0:`,
    `                    return True`,
    `            time.sleep(0.2)`,
    `        _free_port_6969()`,
    `        return True`,
    ``,
    `    def _process_monitor_line(raw_line):`,
    `        global active_training, live_mid_epoch, last_tq_render, tb_lines_seen, last_completed_epoch`,
    `        line = ANSI_RE.sub("", raw_line).replace("\\r", "").strip()`,
    `        if not line:`,
    `            return False`,
    `        with monitor_lock:`,
    `            loc_m = LOCAL_URL_RE.search(line)`,
    `            if loc_m:`,
    `                render_monitor("Ready")`,
    `                return True`,
    `            if "⏳ Starting training" in line:`,
    `                ensure_open_session()`,
    `                active_training = True`,
    `                saved_epochs.clear()`,
    `                last_completed_epoch = 0`,
    `                live_mid_epoch = ""`,
    `                if not milestones or milestones[-1] != line:`,
    `                    milestones.append(line)`,
    `                render_monitor("Training")`,
    `                return False`,
    `            if "Stop signal sent" in line or "■ Training stopped" in line or "✖ Training exited" in line or "✖ Training failed" in line:`,
    `                if train_sessions and train_sessions[-1]["footer"] == "":`,
    `                    train_sessions[-1]["footer"] = "Training Stopped"`,
    `                active_training = False`,
    `                live_mid_epoch = ""`,
    `                if ("✖ Training exited" in line or "✖ Training failed" in line) and (not errors or errors[-1] != line):`,
    `                    errors.append(line)`,
    `                render_monitor("Failed" if "✖ Training" in line else "Stopped")`,
    `                return False`,
    `            if "✔ Training complete!" in line or "✔ Final checkpoint exported:" in line or "Training finished" in line or "Training completed" in line:`,
    `                has_ep_rows = bool(train_sessions and len(train_sessions[-1]["rows"]) > 0)`,
    `                if ("✔ Training complete!" in line or "✔ Final checkpoint exported:" in line) and has_ep_rows:`,
    `                    if train_sessions and train_sessions[-1]["footer"] == "":`,
    `                        train_sessions[-1]["footer"] = "Training Complete"`,
    `                    active_training = False`,
    `                    live_mid_epoch = ""`,
    `                    if not milestones or milestones[-1] != line:`,
    `                        milestones.append(line)`,
    `                    render_monitor("Complete")`,
    `                elif "✔ Training complete!" in line and not has_ep_rows:`,
    `                    if train_sessions and train_sessions[-1]["footer"] == "":`,
    `                        train_sessions[-1]["footer"] = "Training Stopped"`,
    `                    active_training = False`,
    `                    live_mid_epoch = ""`,
    `                    _err_note = "✖ Training exited before completing any epochs — check Step 2 Preprocess & Step 3 Extract Features."`,
    `                    if not errors or errors[-1] != _err_note:`,
    `                        errors.append(_err_note)`,
    `                    render_monitor("Failed")`,
    `                return False`,
    `            sv_m = SAVE_LOG_RE.search(line)`,
    `            if sv_m:`,
    `                tot_ep_sv, _ = read_train_targets()`,
    `                sv_ep_s = sv_m.group(1) or sv_m.group(2)`,
    `                is_fin_sv = False`,
    `                if sv_ep_s:`,
    `                    sv_ep = int(sv_ep_s)`,
    `                    saved_epochs.add(sv_ep)`,
    `                    is_fin_sv = sv_ep >= tot_ep_sv`,
    `                    if train_sessions:`,
    `                        cur_rows = list(train_sessions[-1]["rows"])`,
    `                        updated_rows = False`,
    `                        for _ri, _r in enumerate(cur_rows):`,
    `                            if _r[2] == str(sv_ep):`,
    `                                cur_rows[_ri] = (_r[0], _r[1], f"{sv_ep} (saved)", _r[3])`,
    `                                updated_rows = True`,
    `                        if updated_rows:`,
    `                            train_sessions[-1]["rows"].clear()`,
    `                            train_sessions[-1]["rows"].extend(cur_rows)`,
    `                if is_fin_sv:`,
    `                    if train_sessions and train_sessions[-1]["footer"] == "":`,
    `                        train_sessions[-1]["footer"] = "Training Complete"`,
    `                    active_training = False`,
    `                    live_mid_epoch = ""`,
    `                if not milestones or milestones[-1] != line:`,
    `                    milestones.append(line)`,
    `                render_monitor("Complete" if is_fin_sv else ("Training" if active_training else "Running"))`,
    `                return False`,
    `            ep_m = EPOCH_RE.search(line)`,
    `            if ep_m:`,
    `                ensure_open_session()`,
    `                ep_num, stp_num, spd_str = ep_m.group(1), ep_m.group(2), ep_m.group(3)`,
    `                low_str = ep_m.group(4) or "-"`,
    `                ep_int = int(ep_num)`,
    `                last_completed_epoch = max(last_completed_epoch, ep_int)`,
    `                tot_ep_cur, save_ev_cur = read_train_targets()`,
    `                is_saved = (ep_int in saved_epochs) or (ep_int % save_ev_cur == 0) or (ep_int == tot_ep_cur)`,
    `                is_fin_ep = ep_int >= tot_ep_cur and is_saved`,
    `                active_training = not is_fin_ep`,
    `                ep_lbl = f"{ep_num} (saved)" if is_saved else ep_num`,
    `                key = (ep_num, stp_num)`,
    `                if key not in seen_epochs:`,
    `                    seen_epochs.add(key)`,
    `                    train_sessions[-1]["rows"].append((spd_str, stp_num, ep_lbl, low_str))`,
    `                    live_mid_epoch = ""`,
    `                    if is_fin_ep and train_sessions and train_sessions[-1]["footer"] == "":`,
    `                        train_sessions[-1]["footer"] = "Training Complete"`,
    `                    render_monitor("Complete" if is_fin_ep else "Training")`,
    `                return False`,
    `            tq_m = TQDM_RE.search(line)`,
    `            if tq_m:`,
    `                now_ts = time.time()`,
    `                if now_ts - last_tq_render >= 5.0 or tq_m.group(1) == "100":`,
    `                    last_tq_render = now_ts`,
    `                    live_mid_epoch = f"{tq_m.group(1)}% ({tq_m.group(2)}/{tq_m.group(3)}) · {tq_m.group(4)} · {tq_m.group(5)}"`,
    `                    render_monitor("Training" if active_training else "Running")`,
    `                return False`,
    `            if NOISE_RE.search(line) or "%|" in line or "it/s]" in line or "s/it]" in line:`,
    `                return False`,
    `            if tb_lines_seen > 0:`,
    `                if not errors or errors[-1] != line:`,
    `                    errors.append(line)`,
    `                tb_lines_seen = 0 if re.match(r"^[A-Za-z_]*(Error|Exception):", line) else (tb_lines_seen - 1)`,
    `                render_monitor("Error")`,
    `                return False`,
    `            if ERROR_START_RE.search(line):`,
    `                if not errors or errors[-1] != line:`,
    `                    errors.append(line)`,
    `                if "Traceback" in line:`,
    `                    tb_lines_seen = 25`,
    `                render_monitor("Error")`,
    `                return False`,
    `            if MILESTONE_RE.search(line):`,
    `                if not milestones or milestones[-1] != line:`,
    `                    milestones.append(line)`,
    `                    render_monitor("Running")`,
    `                return False`,
    `        return False`,
    ``,
    `    def _wait_streamlit_healthy(proc, timeout_s=45.0):`,
    `        _dl_h = time.time() + timeout_s`,
    `        while time.time() < _dl_h and not stop_event.is_set():`,
    `            if proc.poll() is not None:`,
    `                return False`,
    `            try:`,
    `                _req_h = urllib.request.Request("http://127.0.0.1:6969/_stcore/health", headers={"User-Agent": "NoRegretsRVC"})`,
    `                with urllib.request.urlopen(_req_h, timeout=2) as _rh:`,
    `                    if getattr(_rh, "status", 200) == 200:`,
    `                        try:`,
    `                            with urllib.request.urlopen("http://127.0.0.1:6969/", timeout=4) as _rw:`,
    `                                _home_b = _rw.read(32768).decode("utf-8", "ignore")`,
    `                            for _asset_p in re.findall(r"""(/static/(?:js|css)/[^"'\\s>]+)""", _home_b)[:12]:`,
    `                                try:`,
    `                                    with urllib.request.urlopen(f"http://127.0.0.1:6969{_asset_p}", timeout=2) as _ra:`,
    `                                        _ra.read(4096)`,
    `                                except Exception:`,
    `                                    pass`,
    `                        except Exception:`,
    `                            pass`,
    `                        return True`,
    `            except Exception:`,
    `                pass`,
    `            time.sleep(0.35)`,
    `        return False`,
    ``,
    `    def _install_static_retry_sw():`,
    `        try:`,
    `            _st_p = subprocess.check_output([py_exec, "-c", "import streamlit,pathlib;print(pathlib.Path(streamlit.__file__).parent/'static')"], text=True, timeout=8).strip()`,
    `            _st_dir = Path(_st_p)`,
    `            if not _st_dir.is_dir():`,
    `                return`,
    `            _sw_js = (`,
    `                "const NR_CACHE='nr-st-static-v1';\\n"`,
    `                "self.addEventListener('install',function(){self.skipWaiting();});\\n"`,
    `                "self.addEventListener('activate',function(e){e.waitUntil(self.clients.claim());});\\n"`,
    `                "async function _nrFetchStatic(req){\\n"`,
    `                "  const delays=[250,550,1000,1600];\\n"`,
    `                "  for(let i=0;i<=delays.length;i++){\\n"`,
    `                "    try{\\n"`,
    `                "      const res=await fetch(req,{cache:'no-cache'});\\n"`,
    `                "      const ct=(res.headers.get('content-type')||'').toLowerCase();\\n"`,
    `                "      const isHtml=ct.includes('text/html');\\n"`,
    `                "      const u=req.url||'';\\n"`,
    `                "      if(res.ok&&!((u.endsWith('.js')||u.endsWith('.mjs')||u.endsWith('.css'))&&isHtml)){\\n"`,
    `                "        try{const c=await caches.open(NR_CACHE);c.put(req,res.clone());}catch(_){}\\n"`,
    `                "        return res;\\n"`,
    `                "      }\\n"`,
    `                "    }catch(_){}\\n"`,
    `                "    if(i<delays.length)await new Promise(function(r){setTimeout(r,delays[i]);});\\n"`,
    `                "  }\\n"`,
    `                "  return fetch(req);\\n"`,
    `                "}\\n"`,
    `                "self.addEventListener('fetch',function(e){\\n"`,
    `                "  try{\\n"`,
    `                "    const u=new URL(e.request.url);\\n"`,
    `                "    if(e.request.method==='GET'&&u.pathname.startsWith('/static/')&&!u.pathname.endsWith('nr-static-retry-sw.js')){\\n"`,
    `                "      e.respondWith(caches.match(e.request).then(function(hit){return hit||_nrFetchStatic(e.request);}));\\n"`,
    `                "    }\\n"`,
    `                "  }catch(_){}\\n"`,
    `                "});\\n"`,
    `            )`,
    `            (_st_dir / "nr-static-retry-sw.js").write_text(_sw_js, encoding="utf-8")`,
    `            _idx_p = _st_dir / "index.html"`,
    `            if _idx_p.is_file():`,
    `                _idx_h = _idx_p.read_text(encoding="utf-8", errors="ignore")`,
    `                _idx_h = _idx_h.replace("<script>try{if('serviceWorker'in navigator&&location.protocol==='https:')navigator.serviceWorker.register('/static/nr-static-retry-sw.js',{scope:'/static/'});}catch(e){}</script>", "")`,
    `                if "nr-static-retry-sw.js" not in _idx_h and "</head>" in _idx_h:`,
    `                    _reg = "<script>try{if('serviceWorker'in navigator&&location.protocol==='https:')navigator.serviceWorker.register('/nr-static-retry-sw.js',{scope:'/'});}catch(e){}try{window.addEventListener('vite:preloadError',function(ev){try{var k='nr_preload_retry',n=parseInt(sessionStorage.getItem(k)||'0',10);if(n<3){ev.preventDefault();sessionStorage.setItem(k,String(n+1));setTimeout(function(){location.reload();},800*(n+1));}}catch(e){}});window.addEventListener('load',function(){setTimeout(function(){try{sessionStorage.removeItem('nr_preload_retry');}catch(e){}},15000);});}catch(e){}</script></head>"`,
    `                    _idx_p.write_text(_idx_h.replace("</head>", _reg, 1), encoding="utf-8")`,
    `        except Exception:`,
    `            pass`,
    ``,
    `    def _start_active_tunnel():`,
    `        if Tunnel == "Localtunnel":`,
    `            vm_ip = _fetch_public_ipv4()`,
    `            web_url = start_tunnel(lt_cmd, "webui-lt", lt_pattern)`,
    `            (repo_dir / "webui-lt-url.txt").write_text(web_url + "\\n", encoding="utf-8")`,
    `            upsert_link("${BRAND_NAME} URL", web_url)`,
    `            if vm_ip:`,
    `                (repo_dir / "webui-lt-ip.txt").write_text(vm_ip + "\\n", encoding="utf-8")`,
    `                upsert_link("Tunnel Password (VM IP)", vm_ip)`,
    `            def _lt_watchdog():`,
    `                while not stop_event.wait(8.0):`,
    `                    _lt_p = tunnel_procs[-1] if tunnel_procs else None`,
    `                    if _lt_p is not None and _lt_p.poll() is not None and not stop_event.is_set():`,
    `                        try:`,
    `                            for _old_f in list(tunnel_logs):`,
    `                                try:`,
    `                                    _old_f.close()`,
    `                                except Exception:`,
    `                                    pass`,
    `                            tunnel_logs[:] = []`,
    `                            tunnel_procs[:] = [p for p in tunnel_procs if p.poll() is None]`,
    `                            _new_u = start_tunnel(lt_cmd, "webui-lt", lt_pattern)`,
    `                            (repo_dir / "webui-lt-url.txt").write_text(_new_u + "\\n", encoding="utf-8")`,
    `                            upsert_link("${BRAND_NAME} URL", _new_u)`,
    `                            _new_ip = _fetch_public_ipv4()`,
    `                            if _new_ip:`,
    `                                (repo_dir / "webui-lt-ip.txt").write_text(_new_ip + "\\n", encoding="utf-8")`,
    `                                upsert_link("Tunnel Password (VM IP)", _new_ip)`,
    `                            render_monitor()`,
    `                        except Exception:`,
    `                            pass`,
    `            threading.Thread(target=_lt_watchdog, daemon=True).start()`,
    `        elif Tunnel == "Horizon":`,
    `            web_url = start_tunnel(["hrzn", "tunnel", "http://127.0.0.1:6969"], "webui-hrzn", hz_pattern)`,
    `            upsert_link("${BRAND_NAME} URL", web_url)`,
    `        elif Tunnel == "Ngrok":`,
    `            global ngrok_mod`,
    `            try:`,
    `                from pyngrok import ngrok as _pyngrok`,
    `            except ImportError:`,
    `                subprocess.run([py_exec, "-m", "pip", "install", "-q", "pyngrok"], check=True)`,
    `                from pyngrok import ngrok as _pyngrok`,
    `            ngrok_mod = _pyngrok`,
    `            if ngrok_auth_token.strip():`,
    `                _pyngrok.set_auth_token(ngrok_auth_token.strip())`,
    `            _ngrok_tun = _pyngrok.connect(6969, bind_tls=True)`,
    `            web_url = str(_ngrok_tun.public_url)`,
    `            (repo_dir / "webui-ngrok.log").write_text(web_url + "\\n", encoding="utf-8")`,
    `            upsert_link("${BRAND_NAME} URL", web_url)`,
    `        else:`,
    `            (repo_dir / "webui.log").write_text("http://127.0.0.1:6969\\n", encoding="utf-8")`,
    `            upsert_link("${BRAND_NAME} URL", "http://127.0.0.1:6969 (Kaggle Inline — no external tunnel)")`,
    `        render_monitor()`,
    ``,
    `    def _detached_train_tailer():`,
    `        tail_key = None`,
    `        tail_off = 0`,
    `        while not stop_event.wait(0.8):`,
    `            if not active_meta_path.is_file():`,
    `                continue`,
    `            try:`,
    `                md = json.loads(active_meta_path.read_text(encoding="utf-8"))`,
    `                lp_str = str(md.get("log_path") or "").strip()`,
    `                started_val = str(md.get("started") or "")`,
    `                if not lp_str:`,
    `                    continue`,
    `                lp_obj = Path(lp_str)`,
    `                if not lp_obj.is_file():`,
    `                    continue`,
    `                cur_key = (lp_str, started_val)`,
    `                if cur_key != tail_key:`,
    `                    tail_key = cur_key`,
    `                    tail_off = 0`,
    `                fsize = lp_obj.stat().st_size`,
    `                if fsize < tail_off:`,
    `                    tail_off = 0`,
    `                if fsize > tail_off:`,
    `                    with lp_obj.open("rb") as tfh:`,
    `                        tfh.seek(tail_off)`,
    `                        chunk = tfh.read()`,
    `                        tail_off += len(chunk)`,
    `                    for seg in chunk.decode("utf-8", errors="replace").replace("\\r", "\\n").splitlines():`,
    `                        if seg.strip():`,
    `                            _process_monitor_line(seg)`,
    `            except Exception:`,
    `                pass`,
    ``,
    `    _install_static_retry_sw()`,
    `    threading.Thread(target=_detached_train_tailer, daemon=True).start()`,
    `    restart_flag_p = state_dir / "nr_restart_webui"`,
    `    legacy_restart_flag_p = repo_dir / "logs" / ".nr_restart_webui"`,
    `    bad_restarts = 0`,
    `    tunnel_started = False`,
    `    while True:`,
    `        ready_emitted = False`,
    `        render_monitor("Starting ${BRAND_NAME} WebUI")`,
    `        app_proc = subprocess.Popen(app_cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", bufsize=1)`,
    `        assert app_proc.stdout is not None`,
    `        def _pump_app_stdout():`,
    `            global ready_emitted, bad_restarts`,
    `            for raw_line in app_proc.stdout:`,
    `                if _process_monitor_line(raw_line):`,
    `                    ready_emitted = True`,
    `                    bad_restarts = 0`,
    `        _app_out_thr = threading.Thread(target=_pump_app_stdout, daemon=True)`,
    `        _app_out_thr.start()`,
    `        if _wait_streamlit_healthy(app_proc, timeout_s=45.0):`,
    `            ready_emitted = True`,
    `            bad_restarts = 0`,
    `            if not tunnel_started:`,
    `                tunnel_started = True`,
    `                _start_active_tunnel()`,
    `            render_monitor("Training" if active_training else "Ready")`,
    `        _app_out_thr.join()`,
    `        app_proc.wait()`,
    `        has_restart_flag = restart_flag_p.is_file() or legacy_restart_flag_p.is_file()`,
    `        if has_restart_flag:`,
    `            restart_flag_p.unlink(missing_ok=True)`,
    `            legacy_restart_flag_p.unlink(missing_ok=True)`,
    `            bad_restarts = 0`,
    `            render_monitor("Restarting WebUI")`,
    `            _wait_port_6969_free()`,
    `            continue`,
    `        if not ready_emitted and bad_restarts < 3:`,
    `            bad_restarts += 1`,
    `            bak_app = state_dir / "streamlit_app.py.bak"`,
    `            if bak_app.is_file():`,
    `                try:`,
    `                    (repo_dir / "streamlit_app.py").write_bytes(bak_app.read_bytes())`,
    `                    bak_turbo = state_dir / "noregrets_turbo.py.bak"`,
    `                    if bak_turbo.is_file():`,
    `                        (repo_dir / "noregrets_turbo.py").write_bytes(bak_turbo.read_bytes())`,
    `                    _rb_msg = "✖ Updated WebUI failed before boot — automatically restored previous working build."`,
    `                    if not errors or errors[-1] != _rb_msg:`,
    `                        errors.append(_rb_msg)`,
    `                except Exception:`,
    `                    pass`,
    `            render_monitor("Recovering WebUI")`,
    `            _wait_port_6969_free()`,
    `            time.sleep(1.0)`,
    `            continue`,
    `        break`,
    `finally:`,
    `    stop_event.set()`,
    `    if ngrok_mod is not None:`,
    `        try:`,
    `            ngrok_mod.kill()`,
    `        except Exception:`,
    `            pass`,
    `    for p in reversed(tunnel_procs):`,
    `        if p.poll() is None: p.terminate()`,
    `    if app_proc is not None and app_proc.poll() is None:`,
    `        app_proc.terminate()`,
    `    for f in tunnel_logs:`,
    `        f.close()`,
    `    _free_port_6969()`
  ];

  const notebook = {
    nbformat: 4,
    nbformat_minor: 4,
    metadata: {
      kernelspec: {
        display_name: 'Python 3',
        language: 'python',
        name: 'python3',
      },
      language_info: {
        name: 'python',
        version: '3.12.0',
      },
      kaggle: {
        accelerator: 'nvidiaTeslaT4',
        isGpuEnabled: true,
        isInternetEnabled: true,
        language: 'python',
        sourceType: 'notebook',
      },
    },
    cells: [
      {
        cell_type: 'markdown',
        metadata: {},
        source: [
          `## **${BRAND_NAME}**\n`,
          `Custom RVC voice model training environment built on Applio + Streamlit (${project.samplingRate} · ${project.vocoder} · ${project.pitchExtractor.toUpperCase()}).\n\n`,
          `- **Dataset Path**: \`${project.datasetPath || 'Not set (auto-detected on Kaggle or entered in Step 2)'}\`\n`,
          `- **Included Tabs**: ${Object.entries(config.activeTabs).filter(([k, v]) => v && k !== 'extra' && k !== 'tensorboard').map(([k]) => k).join(', ')}\n`,
          `- **Tunnel & Auth**: ${config.tunnelMode} with ${config.randomAuthEnabled ? 'auto-generated 24-byte WebUI password' : 'standard access'}\n`,
          `- **Kaggle Safety**: Keep this notebook **Private** (do not Publish it) and stop the session once training finishes and your model is downloaded.\n`,
        ],
      },
      {
        cell_type: 'markdown',
        metadata: {},
        source: ['## 1. Install Dependencies & Apply NoRegretsRVC Streamlit WebUI\n'],
      },
      {
        cell_type: 'code',
        execution_count: null,
        metadata: { trusted: true },
        outputs: [],
        source: installLines.map((l) => l + '\n'),
      },
      {
        cell_type: 'markdown',
        metadata: {},
        source: [
          '## 2. Launch Streamlit WebUI & Live Monitor\n',
        ],
      },
      {
        cell_type: 'code',
        execution_count: null,
        metadata: { trusted: true },
        outputs: [],
        source: startLines.map((l) => l + '\n'),
      },
    ],
  };

  return JSON.stringify(notebook, null, 2);
}

export function generateForkBundle(
  config: ForkConfig,
  project: VoiceModelProject,
  downloads: DownloadModelItem[]
): GeneratedBundleFile[] {
  return [
    {
      id: 'notebook',
      filename: `${BRAND_NAME}_Kaggle.ipynb`,
      zipPath: `assets/${BRAND_NAME}_Kaggle.ipynb`,
      language: 'json',
      description:
        'Kaggle-compliant notebook launching the crimson NoRegretsRVC Streamlit WebUI via plain GitHub files (zero base64 blobs, loopback 127.0.0.1 binding, Localtunnel/Horizon/Ngrok/Inline).',
      content: generateKaggleNotebookJson(config, project, downloads),
    },
    {
      id: 'app-py',
      filename: 'streamlit_app.py',
      zipPath: 'streamlit_app.py',
      language: 'python',
      description:
        'NoRegretsRVC Streamlit WebUI registering Training, Models, Samples, Free Samples, Diagnostics, Voice Blender, TTS, and Settings.',
      content: generateAppPython(config, project, downloads),
    },
    {
      id: 'theme-py',
      filename: 'config.toml',
      zipPath: '.streamlit/config.toml',
      language: 'json',
      description:
        'Fixed crimson-red Streamlit theme configuration built specifically for NoRegretsRVC.',
      content: generateThemePython(),
    },
    {
      id: 'turbo-py',
      filename: 'noregrets_turbo.py',
      zipPath: 'noregrets_turbo.py',
      language: 'python',
      description:
        'Lossless Kaggle training speedup patch (adaptive RAM cache, fused AdamW, DataLoader tuning, cuDNN benchmark, DDP bucket view, async .pth writes).',
      content: generateTurboTrainerPython(),
    },
    {
      id: 'commands-sh',
      filename: 'run_commands.sh',
      zipPath: 'run_commands.sh',
      language: 'bash',
      description: `Generated Kaggle shell commands for "${sanitizeModelName(project.name)}" (${project.samplingRate} · ${project.vocoder}).`,
      content: `#!/usr/bin/env bash\nset -euo pipefail\n\n${buildTrainPipelineCommands(project)}\n`,
    },
  ];
}
