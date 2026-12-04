# NoRegretsRVC

**An RVC v2 voice-model training studio and Applio-based Kaggle workflow builder.**

**Current version:** Beta **0.3.0**  
**Kaggle runtime build revision:** `2026120402`

NoRegretsRVC brings model configuration, dataset preparation, feature extraction, training controls, voice conversion, model management, diagnostics, and Kaggle deployment into one crimson-themed workspace.

- **[Kaggle notebook](./NoRegretsRVC_Kaggle.ipynb)** — the ready-to-import Dual-T4 workflow.
- **[Repository](https://github.com/HunterThatsMe/NoRegretsRVC)** — application source, generated runtime, and project files.
- **[Applio](https://github.com/IAHispano/Applio)** — the upstream RVC project used by the Kaggle runtime.

---

## Overview

NoRegretsRVC has two connected parts:

1. **The web studio** provides the interface for configuring voice-model projects, preparing deployment settings, and generating the Kaggle workflow.
2. **The Kaggle runtime** provisions an Applio-based environment and runs the actual preprocessing, feature extraction, training, inference, and export tasks.

The repository includes the web application, notebook generator, prebuilt Kaggle notebook, generated Streamlit WebUI, and runtime optimization hooks. It does **not** bundle a complete standalone Applio installation, pretrained weights, or ready-made voice models. Actual training and conversion require the generated Kaggle workflow and its runtime dependencies.

The web studio is a configuration and workflow platform; running its local development server does not itself provide the Kaggle GPU training environment.

## Quick start

1. Download or open **[NoRegretsRVC_Kaggle.ipynb](./NoRegretsRVC_Kaggle.ipynb)**.
2. Import the notebook into Kaggle and configure the notebook's accelerator and internet settings as required by the workflow.
3. Run the setup and launch cells. The notebook prepares the Applio-based runtime and starts the NoRegretsRVC WebUI.
4. Open the WebUI link printed by the notebook's live monitor. The default tunnel is Localtunnel; other tunnel modes are available in Training Settings.
5. Select a dataset from `/kaggle/input`, complete the training steps, and export the resulting `.pth` model and `.index` file.

Keep your Kaggle notebook private when it contains private datasets or credentials. Stop the Kaggle session after exporting the files you need.

---

# Features

## 1. Training workspace

The training workflow is organized into four configuration steps in the studio. The generated Kaggle WebUI also provides **Step 5 — Export Model**.

### Step 1 — Model settings

Configure the project and training environment:

- **Model name** and output/checkpoint paths.
- **Sample rate:** 32 kHz, 40 kHz, or 48 kHz.
- **Vocoder:** HiFi-GAN, MRF HiFi-GAN, or RefineGAN.
- **CPU allocation:** 1–4 cores.
- **GPU allocation:** CUDA device selection, with `0-1` as the default Dual-T4 selection.
- **Existing checkpoint folders** for continuing a previous training run.

The workspace also displays the selected model configuration and a T4-aware VRAM estimate.

### Step 2 — Prepare dataset

Prepare recordings before feature extraction:

- **Dataset discovery:** recursively scans `/kaggle/input` and supports selecting between multiple detected datasets.
- **Dataset Creator:** optionally uploads raw recordings into `assets/datasets/<model_name>` in the Kaggle workspace.
- **Audio cutting:** `Automatic`, `Simple`, or `Skip`.
- **Chunk length:** 0.5–5.0 seconds (3.0 seconds by default).
- **Overlap:** 0.0–0.4 seconds (0.3 seconds by default).
- **Silence truncation:** optional, with a configurable 50–3000 ms duration.
- **Noise filtering:** optional and disabled by default.
- **Loudness normalization:** enabled by default, with a default target of **−23 LUFS**.

The current loudness pipeline uses K-weighted loudness measurement with absolute and relative gating, following the ITU-R BS.1770 approach. It also checks estimated true peak and applies peak control to help prevent clipping. This replaces the older simple loudness-normalization behavior.

### Step 3 — Extract features

Configure the feature extractors used by the model:

- **Pitch extraction:** RMVPE (default), FCPE, Swift-F0, or CREPE.
- **Speaker embeddings:** ContentVec (default), SPIN, or Chinese HuBERT Base.
- **Silent training files:** optional negative-reference slices, configurable from 0–10.

Preprocessing and feature extraction show progress feedback in the workspace.

### Step 4 — Train model

Configure and launch the training run:

- **Batch size:** 1–64 (default 2).
- **Save every epoch:** 1–100 (default 5).
- **Total epochs:** 1–10,000 (default 200).
- **Index algorithm:** Auto, FAISS, or KMeans.
- **Training precision:** FP16 by default, with FP32 available in Settings.
- **Optimizer:** AdamW by default, with supported optimizer choices exposed by the runtime.

Additional training controls include:

- **Lossless Turbo Training**.
- **Save Only Latest** and **Save Every Weights**.
- **Pretrained** weights and **Custom Pretrains**.
- **Fresh Training**.
- **Cache Dataset in GPU**.
- **Checkpointing**.
- **Shutdown after finishing**.
- Custom generator/discriminator pretrain paths, URLs, ZIP archives, and Hugging Face repositories.

The standard Applio pretrained weights are enabled by default unless custom pretrained weights or a different supported base is selected.

### Step 5 — Export model (Kaggle WebUI)

After training, export the inference files:

- `.pth` — the trained voice model.
- `.index` — the retrieval index, when generated.

The Kaggle runtime includes a final-checkpoint export rescue path for cases where the expected inference model has not yet been written at the end of training.

### Training defaults and current runtime behavior

- **FP16 is the default** for Kaggle T4 training to reduce memory use and improve throughput. FP32 remains available for runs that require it.
- The current turbo training path includes **Multi-Scale Mel** analysis at FFT sizes 512, 1024, and 2048, plus **generator EMA** with a 0.999 decay.
- **Gradient clipping is not applied** by the current NoRegretsRVC runtime patch. Gradient-norm values may still appear in logs and diagnostics as monitoring information.
- Dual-T4 allocation and effective-batch information are displayed in the training workspace. The actual batch behavior depends on the selected GPU configuration and generated runtime settings.
- Preflight checks verify that required preprocessing and feature files exist before training proceeds, including sliced audio, extracted feature arrays, and the training file list.
- The training workspace includes an estimated-finish display with remaining time, local finish time/day, smoothed training speed, and an ETA confidence estimate.

---

## 2. Samples — voice conversion and inference

The Samples workspace converts individual recordings or a queue of audio clips using a selected RVC model.

### Model selection

- Select a `.pth` checkpoint and its matching `.index` file.
- Refresh available models and indexes.
- Unload the currently selected voice.

### Audio input

- Add multiple files to a conversion queue or select a folder for batch conversion.
- Upload WAV, MP3, FLAC, OGG, or M4A files.
- Load reference clips from the Free Samples workspace.
- Preview queued recordings before conversion.

### Pitch and similarity

- **Master Pitch:** −32 to +32 semitones.
- Quick transpose controls: −12, −5, 0, +5, and +12.
- **Voice Similarity / Index Rate:** 0.00–1.00 (default 0.75).

### Advanced conversion settings

- Volume envelope control.
- Protect voiceless consonants.
- Speaker ID and optional pitch/embedder overrides.
- Autotune, proposed pitch, and split-audio options.
- Optional denoising with adjustable reduction strength.
- Formant preservation and shaping controls.
- Output folder and WAV, MP3, or FLAC export options.

### Queue and output management

- Convert one clip or convert the full queue.
- Override pitch and index settings per clip.
- Apply the shared Step 3 settings to all queued clips.
- Re-convert individual clips after changing their settings.
- Preview, download, or discard generated audio from Recent Generated Samples.

---

## 3. Models Manager

Manage voice checkpoints, indexes, and pretrained model files.

- Download model files from **Hugging Face**, **Pixeldrain**, or **Google Drive** links.
- Upload or drag-and-drop `.pth`, `.index`, and `.zip` files into the Kaggle runtime.
- Refresh the available models and indexes.
- Browse supported pretrained families, including **Legacy Core 1.5 V2**, **Titan**, **Snowie**, **KLM**, **Ov2Super**, and **Rin_E3**, where compatible weights are available.
- Legacy Core 1.5 V2 includes a generator/discriminator download workflow that can be used with Custom Pretrains.
- Custom pretrain discovery supports local files, direct links, ZIP bundles, and Hugging Face repositories.

Pretrained files are downloaded when needed; they are not bundled as model weights in this repository.

---

## 4. Voice Blender

Combine two compatible model checkpoints through a three-step workflow:

1. Select Model A and Model B using the model picker or file paths.
2. Choose an output name, target sample rate (32 kHz, 40 kHz, or 48 kHz), and blend ratio.
3. Run the blend and export the merged checkpoint or ZIP bundle.

The workspace also displays the generated blend command for inspection.

---

## 5. TTS Studio

Generate speech with Edge-TTS and optionally convert the generated speech to an RVC voice.

- Select a base Edge-TTS voice.
- Enter the text to speak.
- Adjust speech speed and pitch.
- Select the target RVC `.pth` model and optional `.index` file.
- Configure index rate and consonant protection.
- Generate speech and pass it through the selected voice-conversion model.

The Kaggle WebUI can synchronize the available Edge-TTS voice catalog.

---

## 6. Free Samples

The project now includes **12 dry 32 kHz WAV reference clips**:

- **6 male** recordings.
- **6 female** recordings.
- A mix of US and British English voices and speaking styles.
- Individual transcripts and clip information.
- Gender filters for All, Male, and Female.

Use the samples to test conversion without uploading a separate reference recording. Clips can be previewed, loaded individually into Samples, loaded as a group, or exported together as a ZIP archive.

---

## 7. Diagnostics and training analysis

Analyze training logs and available live metrics to help evaluate model progress.

The diagnostics workspace can display or derive:

- Mel reconstruction loss.
- KL divergence.
- Feature-matching loss.
- Generator/discriminator balance.
- Gradient-norm stability.
- Dataset alignment/match estimates.
- Dataset saturation and effective training steps.
- Tail-drift indicators.

Additional tools include:

- Undertraining and overtraining risk estimates.
- A recommended checkpoint/epoch and ranked checkpoint table.
- Mel-loss charts with the recommended epoch and overtraining regions.
- Model sound-feedback labels.
- Import support for training notebooks, logs, and text files.
- Kaggle actions for loading recommended checkpoints into Samples.

Gradient norm is treated as a diagnostic metric; it is not evidence that gradient clipping is enabled.

---

## 8. Application settings

Settings are split into General and Training sections.

### General

- File-list filtering.
- RMVPE high-register correction and F0 ceiling controls.
- Optional Discord Rich Presence.
- UI language selection, including Arabic and right-to-left layout support.
- GitHub version/build checks.
- WebUI update and restart controls.
- Applio restart control in the Kaggle runtime.

### Training and Kaggle runtime

- Model-author metadata embedded into exported checkpoints.
- FP16 or FP32 precision selection.
- Kaggle tunnel selection and related credentials.
- Optional random WebUI authentication.
- Isolated Python environment setup using `uv`.
- ONNX GPU verification.
- Lossless Turbo Training toggle.
- Custom Applio repository URL and runtime options.

---

# Kaggle integration

## Prebuilt notebook and generated workflow

The repository includes `NoRegretsRVC_Kaggle.ipynb` and a generator that can assemble the notebook and its companion runtime files. The notebook provisions the Applio-based Kaggle environment, installs the required dependencies, deploys the NoRegretsRVC Streamlit WebUI, and starts the live monitor.

The generated runtime uses the upstream Applio repository and places its working copy in the Kaggle session. NoRegretsRVC supplies the configuration, notebook launcher, WebUI, and additional runtime hooks.

## Tunnel options

Choose the connection method in Training Settings:

| Mode | Description |
|---|---|
| **Localtunnel** | Default option. Uses `loca.lt` and does not require an account token. |
| **Horizon** | Uses the Horizon service and the configured Horizon ID. |
| **Ngrok** | Uses `pyngrok` and an Ngrok authentication token. |
| **Kaggle Inline** | Runs the WebUI on `127.0.0.1:6969` inside the Kaggle session without an external tunnel. |

The notebook's live monitor prints the connection details for the selected mode. Random WebUI credentials can be generated to protect the Streamlit interface.

## Live training monitor

The final notebook cell provides a live monitor without repeatedly pushing the notebook output down the page.

It displays:

- Epoch progress and completion percentage.
- Training speed and estimated time remaining.
- Saved-checkpoint indicators.
- Training stopped, resumed, and completed states.
- WebUI and local access links.
- Guards against reporting success when no training epochs actually completed.

## Turbo runtime optimizations

The generated runtime includes optional performance and I/O optimizations intended to reduce overhead during Kaggle sessions:

- **Optimizer and CUDA tuning:** supported AdamW `foreach` execution, CUDA/cuDNN tuning, and efficient zero-gradient handling.
- **DataLoader tuning:** conservative worker limits, pinned memory, persistent workers, and prefetching when supported.
- **RAM caching:** caches eligible dataset audio/features in system memory, with a per-process cache limit and a minimum free-memory guard.
- **Checkpoint I/O:** resume checkpoints can be written asynchronously; final inference exports are written synchronously and atomically.
- **TensorBoard overhead reduction:** avoids expensive image and figure logging inside the epoch loop.
- **FAISS tuning:** adjusts supported index-search parameters such as `nprobe`.
- **Training additions:** Multi-Scale Mel (512/1024/2048) and generator EMA (0.999) are included in the current turbo path.

These hooks are applied by the generated runtime and may depend on the selected configuration and installed upstream components. Gradient clipping has been removed from the current runtime patch.

## Audio processing

Two separate audio-processing paths are available:

- **Dataset loudness normalization:** K-weighted gated LUFS measurement using the current −23 LUFS target, with true-peak checking and peak control.
- **Browser-side cleanup:** Web Audio API processing for preview/inference preparation, including high-pass filtering, noise-floor estimation, and an adjustable soft-knee downward expander.

The browser-side cleanup controls do not replace dataset preprocessing or the RVC model's own inference settings.

## Runtime checks and reliability

The Kaggle workflow includes:

- Dataset and feature preflight checks before training.
- Automatic model export recovery when required.
- Isolated Python environment installation with `uv`.
- Python 3.12 and CUDA 12.8 runtime setup.
- ONNX GPU availability verification.
- Local port cleanup and loopback WebUI binding.
- Build-revision checks to avoid replacing a newer installed runtime with an older repository build.
- GitHub-based version and update checks.

## Resource estimation

The Training workspace includes estimates and warnings for:

- T4 VRAM pressure and suggested batch sizes.
- Effective batch allocation across selected GPUs.
- Kaggle working-disk usage.
- Whether an estimated run may fit within the Kaggle session limit.

These values are estimates, not guarantees. Actual runtime and memory use depend on the dataset, model architecture, batch size, extractors, and Kaggle session conditions.

---

# Technology stack

| Layer | Technologies |
|---|---|
| Web studio | React 19, TypeScript, Vite 8, Tailwind CSS 4 |
| UI and motion | Lucide React, Motion |
| Web server | Express 4, TSX |
| Audio and visualization | Web Audio API, HTML audio, SVG charts |
| Kaggle interface | Streamlit |
| Training runtime | Applio RVC, PyTorch, CUDA |
| Runtime support | Python 3.12, `uv`, ONNX Runtime GPU |
| Voice tools | Edge-TTS, RMVPE, FCPE, Swift-F0, CREPE, ContentVec, SPIN, Chinese HuBERT |
| Retrieval index | FAISS and KMeans options |
| Kaggle networking | Localtunnel, Horizon, Ngrok, or Kaggle Inline |

---

# Local development

The React/Express studio can be run locally for interface development. A local web session does not replace the Kaggle GPU runtime.

```bash
npm install
npm run dev
```

Useful project scripts:

```bash
npm run lint     # TypeScript checks
npm run build    # Production frontend build
npm start        # Start the server
```

---

# Project structure

```text
NoRegretsRVC/
├── NoRegretsRVC_Kaggle.ipynb  # Ready-to-import Kaggle notebook
├── app.py                     # Gradio compatibility launcher
├── streamlit_app.py           # Generated Kaggle Streamlit WebUI
├── noregrets_turbo.py         # Kaggle runtime optimization hooks
├── run_commands.sh            # Runtime launch commands
├── server.ts                  # Express server and download/update routes
├── index.html                 # Web application entry HTML
├── package.json               # Scripts and dependencies
├── metadata.json              # Application metadata
├── assets/                    # Runtime and notebook assets
├── public/                    # Public web assets and sample audio
└── src/
    ├── App.tsx                # Studio shell and navigation
    ├── components/            # Workspace views and reusable UI
    ├── data/                  # Defaults, sample catalog, and translations
    ├── types/                 # Application and training types
    └── utils/                 # Notebook generation, DSP, diagnostics, and tuning
```

---

# Changelog

## Beta 0.3.0 — December 4, 2026

- Switched the default training precision to **FP16**, while keeping FP32 selectable.
- Removed gradient-clipping logic and its UI/diagnostic references from the current runtime path. Gradient-norm monitoring remains available.
- Reworked loudness normalization around **ITU-R BS.1770-style K-weighting and gated LUFS measurement**, with true-peak checking and peak control. The default target is **−23 LUFS**, and dataset loudness normalization is enabled by default.
- Expanded Free Samples from six to **twelve** reference clips, including US and British English recordings.
- Added or updated Kaggle connection modes for **Localtunnel, Horizon, Ngrok, and Kaggle Inline**.
- Added visible progress feedback for dataset preprocessing and feature extraction.
- Updated conversion, settings, and workspace layouts for improved responsiveness and usability.
- Refreshed the generated Kaggle notebook, Streamlit WebUI, runtime hooks, and build-revision handling.

---

# Upstream projects and licensing

NoRegretsRVC is built around the [Applio](https://github.com/IAHispano/Applio) RVC ecosystem and integrates third-party tools for pitch extraction, embeddings, indexing, speech generation, audio processing, and Kaggle networking.

NoRegretsRVC does not claim ownership of upstream components or pretrained model weights. Review the licenses and notices for Applio and each third-party dependency before redistributing a modified runtime, notebook, or bundled asset. Model usage and redistribution rights may also depend on the source of the selected weights and training data.
