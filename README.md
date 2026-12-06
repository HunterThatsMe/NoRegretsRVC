# NoRegretsRVC

**An RVC v2 voice-model training studio and Applio-based Kaggle workflow builder.**

**Current version:** Beta **0.4.0**  
**Gradio WebUI build revision:** `2026120502`

NoRegretsRVC combines voice-model configuration, dataset preparation, feature extraction, training, inference, model management, diagnostics, and Kaggle deployment in one crimson-themed project. Beta 0.4.0 migrates the Kaggle WebUI from Streamlit to **Gradio** while retaining the established NoRegretsRVC workspaces and training tools.

- **[Kaggle notebook](./NoRegretsRVC_Kaggle.ipynb)** — ready-to-import Kaggle workflow.
- **[Repository](https://github.com/HunterThatsMe/NoRegretsRVC)** — application source, notebook, generated runtime, and assets.
- **[Applio](https://github.com/IAHispano/Applio)** — upstream RVC project used by the Kaggle runtime.

---

## Overview

NoRegretsRVC has two connected parts:

1. **Web studio** — a React and TypeScript workspace for configuring voice-model projects, editing deployment settings, inspecting training information, and generating the Kaggle workflow.
2. **Kaggle runtime** — an Applio-based environment that performs dataset preprocessing, feature extraction, training, inference, model blending, TTS, and export.

The active Kaggle WebUI is built with **Gradio**. The repository includes the web studio, notebook generator, prebuilt Kaggle notebook, Gradio application and theme, and runtime optimization hooks.

NoRegretsRVC does **not** bundle a complete standalone Applio installation, pretrained weights, or ready-made voice models. The Kaggle workflow obtains the upstream runtime and required dependencies during setup. Actual training and conversion require that runtime and a suitable Kaggle session.

Running the local React/Express development server does not itself provide the Kaggle GPU training environment.

## Quick start

1. Open **[NoRegretsRVC_Kaggle.ipynb](./NoRegretsRVC_Kaggle.ipynb)**.
2. Import it into Kaggle and configure the notebook's accelerator and internet access as required by the workflow.
3. Run the setup cell, then the launch cell. The notebook prepares the Applio-based environment and starts the NoRegretsRVC Gradio WebUI.
4. Open the `*.gradio.live` link shown in the Kaggle Live Monitor. **Gradio Share is the default connection method.**
5. Select a dataset from `/kaggle/input`, complete the training workflow, and export the resulting `.pth` model and `.index` file.

Localtunnel, Horizon, Ngrok, and Kaggle Inline remain available as alternative connection modes in the notebook.

Keep your Kaggle notebook private when it contains private datasets or credentials. Stop the Kaggle session after exporting the files you need.

---

# Features

## 1. Training workspace

The Kaggle WebUI provides five training steps: Model Setup, Prepare Dataset, Feature Extraction, Train Model, and Export Model. The web studio provides the corresponding project configuration and workflow-generation controls.

### Step 1 — Model settings

Configure the project and training environment:

- Model name and output/checkpoint paths.
- Sample rate: 32 kHz, 40 kHz, or 48 kHz.
- Vocoder selection supported by the selected runtime.
- CPU allocation and GPU device selection.
- Dual-T4 configuration, with `0-1` as the default two-GPU selection.
- Existing checkpoint folders for continuing a previous training run.

The workspace also displays GPU information, effective batch allocation, and a T4-aware VRAM estimate.

### Step 2 — Prepare dataset

- Recursively discover datasets under `/kaggle/input` and select between multiple detected datasets.
- Optionally create a model-specific dataset folder and upload source recordings.
- Choose Automatic, Simple, or Skip audio cutting.
- Configure chunk length and overlap for slicing recordings.
- Optionally truncate silence and apply noise filtering.
- Loudness normalization is enabled by default with a target of **−23 LUFS**.

The loudness pipeline uses K-weighted measurement with absolute and relative gating, following the ITU-R BS.1770 approach. It also checks estimated true peak and applies peak control to help prevent clipping.

The Gradio runtime accepts uploads up to **2048 MB**. Samples also supports importing recordings by local filesystem path or direct audio URL.

### Step 3 — Extract features

- Pitch extraction: RMVPE by default, with other supported extractors such as FCPE and CREPE available in the Kaggle runtime. The web studio also exposes Swift-F0 where supported by the workflow.
- Speaker embeddings: ContentVec by default, with SPIN and supported HuBERT variants available depending on the runtime.
- Optional silent training files for negative-reference slices.

Preprocessing and feature extraction provide progress feedback and output logs.

### Step 4 — Train model

- Batch size: 1–64 (default 2).
- Save every epoch: 1–100 (default 5).
- Total epochs: 1–10,000 (default 200).
- Index algorithm: Auto, FAISS, or KMeans.
- FP16 precision by default, with FP32 available in Settings.
- Optimizer and Mel-loss options are represented in the web studio project settings and generated training configuration.

Additional controls include Lossless Turbo Training, Save Only Latest, Save Every Weights, pretrained weights, Custom Pretrains, Fresh Training, GPU dataset caching, checkpointing, and shutdown-after-finish. Custom generator/discriminator pretrains can be supplied through local files, URLs, ZIP archives, or Hugging Face repositories.

### Step 5 — Export model

Export the trained `.pth` inference model and the `.index` retrieval file when one has been generated. The Kaggle interface includes checkpoint selection, matched index selection, refresh controls, and separate download actions. A final-checkpoint rescue option is also available when the expected inference model has not yet been exported.

### Training defaults and runtime behavior

- FP16 is the default for Kaggle T4 training to reduce memory use and improve throughput. FP32 remains available.
- Lossless Turbo Training includes Multi-Scale Mel analysis at FFT sizes 512, 1024, and 2048, plus generator EMA with a 0.999 decay.
- Gradient clipping is not applied by the current NoRegretsRVC runtime patch. Gradient-norm values may still appear in training logs and diagnostics as monitoring information.
- Dual-T4 allocation and effective-batch information are displayed in the training workspace.
- Preflight checks verify that required sliced audio, extracted features, and training file lists exist before training proceeds.
- The web studio includes an estimated-finish display with remaining time, local finish time/day, smoothed training speed, and an ETA confidence estimate.
- The Kaggle Live Monitor reports training progress, saved checkpoints, and training state in place.

---

## 2. Samples — voice conversion and inference

Convert individual recordings or a queue of audio clips using a selected RVC model.

- Select a `.pth` checkpoint and matching `.index` file; refresh available models and indexes or unload the selected model.
- Add multiple files to a conversion queue or select a folder for batch conversion.
- Upload WAV, MP3, FLAC, OGG, or M4A files, or import audio by local path/direct URL.
- Load reference clips from Free Samples.
- Master Pitch: −32 to +32 semitones, with quick transpose controls at −12, −5, 0, +5, and +12.
- Voice Similarity / Index Rate: 0.00–1.00 (default 0.75).
- Advanced controls include volume envelope, voiceless-consonant protection, speaker ID, pitch/embedder overrides, autotune, Proposed Pitch, split audio, audio cleanup, and formant shifting.
- Convert one clip or the full queue, set per-clip overrides, apply shared settings to all clips, and re-convert individual clips.
- Preview, download, or discard generated audio from Recent Generated Samples.

**Dataset-calibrated Proposed Pitch** estimates a target F0 from the selected model's sliced training dataset, using a **155 Hz fallback** when a suitable dataset target cannot be determined. Suggestions are grouped in Advanced Settings and can be applied directly to the pitch control.

Generated sample filenames omit Epoch and Step suffixes while preserving the file extension and version numbers.

## 3. Models Manager

- Download models from Hugging Face, Pixeldrain, or Google Drive links.
- Upload `.pth`, `.index`, and `.zip` files into the Kaggle runtime.
- Inspect uploaded checkpoint metadata, including sample rate, vocoder, epoch, steps, and architecture information where available.
- Browse supported pretrained families, including Legacy Core 1.5 V2, Titan, Snowie, KLM, Ov2Super, and Rin_E3, where compatible weights are available.
- Legacy Core 1.5 V2 includes a generator/discriminator download workflow.
- Custom pretrain discovery supports local files, direct links, ZIP bundles, and Hugging Face repositories.

Pretrained files are downloaded when needed; they are not bundled as model weights in this repository.

## 4. Voice Blender

Combine two compatible checkpoints by selecting Model A and Model B, choosing an output name and target sample rate, and setting the blend ratio. Run the blend and export the merged checkpoint. The Blend Ratio control has a synchronized numeric input for exact values.

## 5. TTS Studio

Generate speech with Edge-TTS and optionally convert the generated speech to an RVC voice. Select a base TTS voice, enter text, adjust speed and pitch, select a target RVC `.pth` model and optional `.index`, and configure index rate and consonant protection. Preview and download synthesized output.

## 6. Free Samples

The project includes **12 dry 32 kHz WAV reference clips**: six male and six female recordings, including US and British English voices and speaking styles. Each clip includes transcript and clip information. Filter by All, Male, or Female; preview clips; load them into Samples individually or as a group; or export the full set as a ZIP archive.

## 7. Diagnostics and training analysis

Diagnostics is a **measured-data best-epoch finder**. It recommends a saved checkpoint only from data your run actually produced, and anything that was not logged is reported as missing rather than estimated.

- **TensorBoard scalars** — per-step Mel loss, KL, feature matching, generator/discriminator totals and gradient norms are read directly from `logs/<model>/events.out.tfevents.*` (pure-Python reader, no TensorBoard install required) and reduced to per-epoch statistics.
- **Statistical verdict** — *Undertrained*, *Sweet spot* or *Overtrained*, based on tail trends, rebound above the minimum, remaining Mel gain, GAN balance and gradient spikes, with a list of the reasons behind the recommendation and a set of instability checks.
- **Checkpoints on disk** — recommended and equivalent epochs are matched to real `<model>_<N>e_<S>s.pth` files, ranked with 1-click **Load in Samples**.
- **Dataset audio profile** — loudness, noise floor, clipping, bandwidth and mismatched/noisy clip outliers are measured from your sliced clips (with a Re-analyze action).
- **Listening tests** — rate any epoch as clean, undertrained or overtrained; ratings are saved beside the model (`nr_diag_feedback.json`) and act as hard constraints on the recommendation.
- **Charts and limits** — Mel-loss chart with equivalent window and instability onset, a selectable secondary metric chart, and a clearly labelled *limited* mode when only trainer stdout is available (overfitting cannot be detected there). Notebook/log/text import is still supported.

Gradient norm is a diagnostic metric; it does not mean gradient clipping is enabled.

## 8. Application settings

General settings include file-list filtering, RMVPE high-register correction, optional Discord Rich Presence, language selection (including Arabic/RTL), GitHub version/build checks, and update/restart controls.

Training settings include model-author metadata, FP16/FP32 precision, Kaggle tunnel selection, optional random WebUI authentication, isolated Python setup using `uv`, ONNX GPU verification, Lossless Turbo Training, and custom Applio repository/runtime options.

---

# Kaggle integration

## Gradio WebUI migration

Beta 0.4.0 migrates the Kaggle WebUI from **Streamlit to Gradio**. Training, Models, Samples, Free Samples, Diagnostics, Voice Blender, TTS, and Settings remain available in the generated Kaggle interface.

The 0.4.0 notebook launches `app.py` and uses `gradio_theme.py` for the crimson interface. The old Streamlit WebUI and Streamlit notebook are not part of the active 0.4.0 workflow.

## Prebuilt notebook and generated workflow

`NoRegretsRVC_Kaggle.ipynb` provisions the Applio-based Kaggle environment, installs dependencies, deploys the Gradio WebUI, and starts the Live Monitor. The generated workflow retrieves the upstream Applio runtime and stages the NoRegretsRVC application files into the Kaggle session.

## Tunnel options

| Mode | Description |
|---|---|
| **Gradio Share** | Default. Creates a native `*.gradio.live` share link. |
| **Localtunnel** | Optional `loca.lt` connection. |
| **Horizon** | Optional Horizon connection using a configured Horizon ID. |
| **Ngrok** | Optional `pyngrok` connection using an authentication token. |
| **Kaggle Inline** | Runs the WebUI inside the Kaggle session without an external tunnel. |

Gradio Share removes the need to use Localtunnel by default and avoids Localtunnel's IP-confirmation step. Alternative modes remain available in the notebook. The notebook generates a random 24-byte WebUI password and displays the credentials in the Live Monitor. Keep the notebook private and do not share its authentication details.

## Clean Kaggle Live Monitor

The setup flow silences routine APT and npm installation output, including package-count, funding, and update notices. Previous cell output is cleared before the in-place HTML Live Monitor is displayed. The monitor reports epoch progress, training speed, ETA, saved checkpoints, training state, and connection details without flooding the notebook output.

## Upload, playback, and download reliability

The Gradio runtime supports uploads up to **2048 MB**. Samples also supports local-path and direct-URL import. Gradio audio and file components provide the active interface for previewing queued source clips, converted clips, Free Samples, recent outputs, and TTS output, as well as downloading models and generated files.

The older Streamlit-specific upload fragments and rerun-based download buttons were superseded by the Gradio migration. The 0.4.0 Gradio package should not be described as using the previous Streamlit `/_nr_media` and `/_nr_download` workaround.

## Training ETA and scroll stability

- ETA state is cached between epoch transitions and checkpoint-save pauses so the estimate does not unnecessarily disappear.
- The Gradio theme disables smooth scrolling and browser scroll anchoring to reduce unexpected page movement.
- The active interface uses Gradio event updates instead of the previous Streamlit polling-fragment approach.

## Natural file sorting

Checkpoints sort by numerical Epoch and Step values rather than alphabetically. Index files and sample lists also use natural numerical sorting, keeping values such as 10, 20, 100, and 200 in the expected order.

## Pitch calibration and manual controls

Proposed Pitch estimates target F0 from the selected model's sliced training dataset, with a 155 Hz fallback. Suggestions are grouped in Advanced Settings and can be applied to the pitch slider and numeric input. Master Pitch, per-clip Pitch Override, and Voice Blender Blend Ratio have synchronized numeric inputs.

## Filenames and layout

Generated sample names omit Epoch/Step suffixes such as `_120e`, `_2400s`, and `_120e_2400s` while preserving extensions and version numbers. Headers, button rows, model cards, ratio controls, and spacing were reorganized across Samples, Free Samples, Voice Blender, and Settings to improve alignment and prevent clipped controls.

## Turbo runtime optimizations

The generated runtime includes supported AdamW `foreach` execution, CUDA/cuDNN tuning, efficient zero-gradient handling, DataLoader worker/pinned-memory/prefetch tuning, guarded dataset RAM caching, asynchronous resume-checkpoint saves, synchronous atomic inference exports, reduced TensorBoard image/figure overhead, FAISS parameter tuning, Multi-Scale Mel, and generator EMA. These hooks may depend on the selected configuration and installed upstream components.

## Audio processing

Dataset loudness normalization uses K-weighted gated LUFS measurement with a **−23 LUFS** target and true-peak checking. The web studio also provides browser-side Web Audio cleanup for audio preparation and preview. These features do not replace the RVC model's own inference settings.

## Runtime checks and resource estimates

The Kaggle workflow includes dataset/feature preflight checks, final model-export recovery, isolated Python environment installation with `uv`, Python 3.12 and CUDA 12.8 setup, ONNX GPU verification, local port cleanup, loopback WebUI binding, and build-revision checks. The web studio estimates T4 VRAM pressure, effective batch allocation, working-disk use, and whether a run may fit within a Kaggle session. Estimates are not guarantees.

---

# Technology stack

| Layer | Technologies |
|---|---|
| Web studio | React 19, TypeScript, Vite 8, Tailwind CSS 4 |
| UI and motion | Lucide React, Motion |
| Web server | Express 4, TSX |
| Studio audio/visuals | Web Audio API, HTML audio, SVG charts |
| Kaggle WebUI | Gradio |
| Training runtime | Applio RVC, PyTorch, CUDA |
| Runtime support | Python 3.12, `uv`, ONNX Runtime GPU |
| Voice tools | Edge-TTS, RMVPE, FCPE, Swift-F0, CREPE, ContentVec, SPIN, supported HuBERT variants |
| Retrieval index | FAISS and KMeans options |
| Kaggle networking | Gradio Share, Localtunnel, Horizon, Ngrok, Kaggle Inline |

---

# Local development

The React/Express web studio can be run locally for interface development. A local web session does not replace the Kaggle GPU runtime.

```bash
npm install
npm run dev
```

Useful scripts:

```bash
npm run lint     # TypeScript checks
npm run build    # Production frontend build
npm run preview  # Preview the production frontend
npm start        # Start the Express server
```

---

# Project structure

```text
NoRegretsRVC/
├── NoRegretsRVC_Kaggle.ipynb  # Gradio Kaggle notebook
├── app.py                     # Gradio Kaggle WebUI
├── gradio_theme.py            # Crimson Gradio theme and CSS
├── noregrets_turbo.py         # Kaggle runtime optimization hooks
├── run_commands.sh            # Runtime launch commands
├── tests/                     # Diagnostics engine unit tests
├── server.ts                  # Express server and download/update routes
├── index.html                 # Web application entry HTML
├── package.json               # Scripts and dependencies
├── assets/                    # Runtime and notebook assets
├── public/                    # Downloadable runtime bundle and sample audio
└── src/
    ├── App.tsx                # Web studio shell and navigation
    ├── components/            # Workspace views and reusable UI
    ├── data/                  # Defaults, sample catalog, and translations
    ├── types/                 # Application and training types
    └── utils/                 # Gradio notebook generation, DSP, diagnostics, and tuning
```

---

# Changelog

## Beta 0.4.0 — December 5, 2026

### Diagnostics

- Replaced the Diagnostics analyzer with a **measured-data engine**: per-epoch statistics from TensorBoard event files, saved checkpoints, trainer stdout, and real dataset-audio measurements. Nothing is estimated when it was not logged.
- Added per-epoch listening tests that constrain the recommendation, ranked checkpoint audition with Load in Samples, a secondary-metric chart, instability checks, and a dataset audio profile.
- Removed the previous heuristic scoring (risk percentages, dataset-match estimates, and sound-feedback weighting).
- Added `tests/test_diagnostics_engine.py` (`python3 -m unittest tests.test_diagnostics_engine -v`).

### Kaggle WebUI migration and sharing

- Migrated the Kaggle WebUI from **Streamlit to Gradio**, retaining the established NoRegretsRVC workspaces and training/inference features.
- Added native **Gradio Share** (`*.gradio.live`) as the default connection method.
- Kept Localtunnel, Horizon, Ngrok, and Kaggle Inline as alternative connection modes.
- Silenced routine APT/npm setup output and cleared previous cell output before displaying the Live Monitor.

### Upload, playback, and downloads

- Updated Kaggle uploads and configured a **2048 MB** upload limit.
- Added local filesystem path and direct URL import as alternatives for adding audio to Samples.
- The Gradio interface uses its audio/file components for playback and file downloads throughout Samples, Free Samples, TTS, Training Export, Models, and Voice Blender.

### Training, pitch, and file handling

- Improved ETA persistence between epoch transitions and checkpoint saves.
- Disabled smooth scrolling and browser scroll anchoring to reduce unwanted page movement.
- Added natural numerical sorting for checkpoints, index files, and sample lists.
- Added dataset-calibrated Proposed Pitch using the trained model's sliced dataset, with a 155 Hz fallback.
- Moved pitch suggestions into Advanced Settings and synchronized manual numeric inputs with Master Pitch, per-clip Pitch Override, and Voice Blender Blend Ratio.
- Cleaned generated sample filenames by removing Epoch/Step suffixes while retaining extensions and version numbers.
- Reworked alignment and spacing across Samples, Free Samples, Voice Blender, and Settings.

## Beta 0.3.0 — retained baseline feature set

Beta 0.4.0 retains the established 0.3.0 capabilities, including:

- Five-step Kaggle training workflow with dataset preparation, feature extraction, training, and model export.
- Dataset auto-discovery, multiple dataset selection, audio slicing, silence controls, noise filtering, and −23 LUFS loudness normalization.
- FP16 default precision with FP32 available, Dual-T4 support, Lossless Turbo Training, Multi-Scale Mel, generator EMA, checkpoint controls, and custom pretrains.
- Voice conversion with queued clips, batch processing, pitch and index controls, advanced inference settings, and output management.
- Models Manager, pretrained model downloads, Voice Blender, and Edge-TTS Studio.
- Twelve built-in Free Samples (six male and six female US/British recordings).
- Diagnostics, checkpoint recommendations, training analysis, language settings, update checks, and Kaggle runtime configuration.
- Runtime preflight validation, resource estimates, audio cleanup, and training progress monitoring.

---

# Upstream projects and licensing

NoRegretsRVC is built around the [Applio](https://github.com/IAHispano/Applio) RVC ecosystem and integrates third-party tools for pitch extraction, embeddings, indexing, speech generation, audio processing, and Kaggle networking.

NoRegretsRVC does not claim ownership of upstream components or pretrained model weights. Review the licenses and notices for Applio and each third-party dependency before redistributing a modified runtime, notebook, or bundled asset. Model usage and redistribution rights may also depend on the source of the selected weights and training data.
