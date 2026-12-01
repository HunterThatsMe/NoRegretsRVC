from __future__ import annotations

NR_BUILD_REV = 2026120102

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
_NR_GRAD_CLIP_MAX = 50.0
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
    norm = raw.replace("\\", "/")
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
            norm = raw.replace("\\", "/")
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

    try:
        import numpy as np
        import scipy.io.wavfile as wavfile

        orig_wav_write = wavfile.write
        if not getattr(orig_wav_write, "_noregrets_patched", False):
            def nr_wav_write(filename: Any, rate: int, data: Any) -> Any:
                try:
                    raw_p = os.fspath(filename).replace("\\", "/")
                    if (
                        os.environ.get("NR_LOUDNESS_NORM", "0") == "1"
                        and not getattr(_LUFS_TLS, "done", False)
                        and ("/sliced_audios/" in raw_p or "/sliced_audios_16k/" in raw_p)
                        and isinstance(data, np.ndarray)
                        and data.size > 0
                    ):
                        arr = data.astype(np.float32)
                        if np.issubdtype(data.dtype, np.integer):
                            scale_i = float(np.iinfo(data.dtype).max)
                            arr = arr / max(1.0, scale_i)
                        rms = float(np.sqrt(np.mean(np.square(arr)) + 1e-12))
                        target_rms = 10.0 ** (target_lufs / 20.0)
                        if rms > 1e-5:
                            gain = min(3.5, target_rms / rms)
                            arr_n = arr * gain
                            peak = float(np.max(np.abs(arr_n)))
                            ceil = 10.0 ** (-1.0 / 20.0)
                            if peak > ceil:
                                arr_n = arr_n * (ceil / peak)
                            if np.issubdtype(data.dtype, np.integer):
                                max_i = float(np.iinfo(data.dtype).max)
                                min_i = float(np.iinfo(data.dtype).min)
                                data = np.clip(np.round(arr_n * max_i), min_i, max_i).astype(data.dtype)
                            else:
                                data = arr_n.astype(data.dtype)
                except Exception:
                    pass
                finally:
                    _LUFS_TLS.done = False
                return orig_wav_write(filename, rate, data)

            nr_wav_write._noregrets_patched = True  # type: ignore[attr-defined]
            wavfile.write = nr_wav_write  # type: ignore[assignment]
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


def _patch_grad_clip_and_faiss() -> None:
    try:
        clip_cap = max(10.0, min(150.0, float(os.environ.get("NR_GRAD_CLIP_MAX", str(_NR_GRAD_CLIP_MAX)))))
    except Exception:
        clip_cap = _NR_GRAD_CLIP_MAX

    try:
        import torch

        orig_clip = torch.nn.utils.clip_grad_norm_
        if not getattr(orig_clip, "_noregrets_patched", False):
            def nr_clip_grad_norm(parameters: Any, max_norm: float, norm_type: float = 2.0, error_if_nonfinite: bool = False, foreach: Any = None) -> Any:
                eff_norm = min(float(max_norm), clip_cap) if (max_norm is not None and float(max_norm) > 0) else clip_cap
                kw: dict[str, Any] = {"norm_type": norm_type, "error_if_nonfinite": error_if_nonfinite}
                if foreach is not None:
                    kw["foreach"] = foreach
                return orig_clip(parameters, eff_norm, **kw)

            nr_clip_grad_norm._noregrets_patched = True  # type: ignore[attr-defined]
            torch.nn.utils.clip_grad_norm_ = nr_clip_grad_norm  # type: ignore[assignment]
    except Exception:
        pass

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
        _patch_grad_clip_and_faiss,
        _patch_generator_ema,
    ):
        try:
            step()
        except Exception:
            pass
