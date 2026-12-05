# NoRegretsRVC

**An RVC v2 voice-model training studio and Applio-based Kaggle workflow builder.**

**Current version:** Beta **0.4.0**  
**Gradio WebUI build revision:** \`2026120502\`

NoRegretsRVC combines voice-model configuration, dataset preparation, feature extraction, training, inference, model management, diagnostics, and Kaggle deployment in one crimson-themed project. The Kaggle WebUI has been migrated from Streamlit to **Gradio** while retaining the established NoRegretsRVC workflow and tools.

- **[Kaggle notebook](./NoRegretsRVC_Kaggle.ipynb)** — ready-to-import Kaggle workflow.
- **[Repository](https://github.com/HunterThatsMe/NoRegretsRVC)** — application source, notebook, generated runtime, and assets.
- **[Applio](https://github.com/IAHispano/Applio)** — upstream RVC project used by the Kaggle runtime.

---

## Overview

NoRegretsRVC has two connected parts:

1. **Web studio** — a React and TypeScript workspace for configuring voice-model projects, editing deployment settings, inspecting training information, and generating the Kaggle workflow.
2. **Kaggle runtime** — an Applio-based environment that performs dataset preprocessing, feature extraction, training, inference, model blending, TTS, and export.

The current Kaggle WebUI is built with **Gradio**. The repository includes the web studio, notebook generator, prebuilt Kaggle notebook, Gradio application and theme, and runtime optimization hooks.

NoRegretsRVC does **not** bundle a complete standalone Applio installation, pretrained weights, or ready-made voice models. The Kaggle workflow obtains the upstream runtime and required dependencies during setup. Actual training and conversion require that runtime and a suitable Kaggle session.

Running the local React/Express development server does not itself provide the Kaggle GPU training environment.

## Quick start

1. Open **[NoRegretsRVC_Kaggle.ipynb](./NoRegretsRVC_Kaggle.ipynb)**.
2. Import it into Kaggle and configure the notebook's accelerator and internet access as required by the workflow.
3. Run the setup cell, then the launch cell. The notebook prepares the Applio-based environment and starts the NoRegretsRVC Gradio WebUI.
4. Open the \`*.gradio.live\` link shown in the Kaggle Live Monitor. **Gradio Share is the default connection mode.**
5. Select a dataset from \`/kaggle/input\`, complete the training workflow, and export the resulting \`.pth\` model and \`.index\` file.

Other connection modes are available in the notebook: Localtunnel, Horizon, Ngrok, and Kaggle Inline.

Keep your Kaggle notebook private when it contains private datasets or credentials. Stop the Kaggle session after exporting the files you need.

---

# Features

## 1. Training workspace

The training workflow contains five steps in the Kaggle WebUI: Model Setup, Prepare Dataset, Feature Extraction, Train Model, and Export Model. The web studio provides the corresponding project configuration and workflow-generation controls.

### Step 1 — Model settings

Configure the project and training environment:

- **Model name** and output/checkpoint paths.
- **Sample rate:** 32 kHz, 40 kHz, or 48 kHz.
- **Vocoder:** HiFi-GAN or RefineGAN in the current Kaggle interface.
- **CPU allocation** and **GPU device selection**.
- **Dual-T4 configuration:** the default GPU selection is \`0-1\` when using a two-GPU Kaggle session.
- **Existing checkpoint folders** for continuing a previous training run.

The workspace also displays GPU information, effective batch allocation, and a T4-aware VRAM estimate.

### Step 2 — Prepare dataset

Prepare recordings before feature extraction:

- **Dataset discovery:** scans \`/kaggle/input\` recursively and supports selecting between multiple detected datasets.
- **Dataset Creator:** upload raw recordings into the Kaggle workspace and save them into a model-specific dataset folder.
- **Audio cutting:** \`Automatic\`, \`Simple\`, or \`Skip\`.
- **Chunk length** and **overlap** controls for slicing recordings.
- **Silence truncation:** optional, with a configurable silence-duration setting.
- **Noise filtering:** optional and disabled by default.
- **Loudness normalization:** enabled by default, with a target of **−23 LUFS**.

The loudness pipeline uses K-weighted loudness measurement with absolute and relative gating, following the ITU-R BS.1770 approach. It also checks estimated true peak and applies peak control to help prevent clipping.

Dataset uploads accept common audio formats, including WAV, MP3, FLAC, OGG, and M4A. The Gradio runtime supports uploads up to **2048 MB**.

### Step 3 — Extract features

Configure the feature extractors used by the model:

- **Pitch extraction:** RMVPE by default, with other supported extractors such as FCPE and CREPE available in the Kaggle interface. The web studio also exposes Swift-F0 where supported by the selected workflow.
- **Speaker embeddings:** ContentVec by default, with SPIN and supported HuBERT variants available depending on the runtime.
- **Silent training files:** optional negative-reference slices for training.

Preprocessing and feature extraction provide progress feedback and output logs.

### Step 4 — Train model

Configure and launch the training run:

- **Batch size:** 1–64 (default 2).
- **Save every epoch:** 1–100 (default 5).
- **Total epochs:** 1–10,000 (default 200).
- **Index algorithm:** Auto, FAISS, or KMeans.
- **Training precision:** FP16 by default, with FP32 available in Settings.
- **Optimizer and Mel-loss configuration** are represented in the web studio's project settings and generated training configuration.

Additional training controls include:

- **Lossless Turbo Training**.
- **Save Only Latest** and **Save Every Weights**.
- **Pretrained** weights and **Custom Pretrains**.
- **Fresh Training**.
- **Cache Dataset in GPU**.
- **Checkpointing**.
- **Shutdown after finishing**.
- Custom generator/discriminator pretrain paths, uploads, URLs, ZIP archives, and Hugging Face repositories.

The standard Applio pretrained weights are enabled by default unless custom pretrained weights or another supported base is selected. Legacy Core 1.5 V2 and other supported pretrained families can be managed through Models.

### Step 5 — Export model

After training, export the inference files:

- \`.pth\` — the trained voice model.
- \`.index\` — the retrieval index, when generated.

The Kaggle interface includes checkpoint selection, matched index selection, refresh controls, and separate download actions. A final-checkpoint rescue option is also available when the expected inference model has not yet been exported.

### Training defaults and runtime behavior

- **FP16 is the default** for Kaggle T4 training to reduce memory use and improve throughput. FP32 remains available for runs that require full 32-bit precision.
- The Lossless Turbo Training path includes **Multi-Scale Mel** analysis at FFT sizes 512, 1024, and 2048, plus **generator EMA** with a 0.999 decay.
- **Gradient clipping is not applied** by the current NoRegretsRVC runtime patch. Gradient-norm values may still appear in training logs and diagnostics as monitoring information.
- Dual-T4 allocation and effective-batch information are displayed in the training workspace. Actual batch behavior depends on the selected GPU configuration and generated runtime settings.
- Preflight checks verify that required preprocessing and feature files exist before training proceeds, including sliced audio, extracted feature arrays, and the training file list.
- The training workspace includes an estimated-finish display with remaining time, local finish time/day, smoothed training speed, and an ETA confidence estimate.
- The Gradio Live Monitor reports training progress, saved checkpoints, and training state without relying on a scrolling notebook-output log.

---

## 2. Samples — voice conversion and inference

The Samples workspace converts individual recordings or a queue of audio clips using a selected RVC model.

### Model selection

- Select a \`.pth\` checkpoint and its matching \`.index\` file.
- Refresh available models and indexes.
- Unload the currently selected model.

### Audio input

- Add multiple files to a conversion queue or select a folder for batch conversion.
- Upload WAV, MP3, FLAC, OGG, or M4A files.
- Import audio by **local path or direct audio URL**.
- Select existing recordings from the audio library.
- Load reference clips from Free Samples.

### Pitch and similarity

- **Master Pitch:** −32 to +32 semitones.
- Quick transpose controls: −12, −5, 0, +5, and +12.
- **Voice Similarity / Index Rate:** 0.00–1.00 (default 0.75).
- A synchronized manual numeric input is available for exact pitch values.

### Advanced conversion settings

- Volume envelope control.
- Protect voiceless consonants.
- Speaker ID and optional pitch/embedder overrides.
- Autotune, dataset-calibrated Proposed Pitch, and split-audio options.
- Optional audio cleanup with adjustable reduction strength.
- Formant shifting and shaping controls.
- Output directory and WAV, MP3, or FLAC export options.

Proposed Pitch can analyze the selected model's sliced training dataset to calibrate a target F0. A **155 Hz fallback** is used when a suitable dataset target cannot be determined. Pitch suggestions are grouped in Advanced Settings and can be applied directly to the corresponding pitch control.

### Queue and output management

- Convert one clip or convert the full queue.
- Override pitch and index settings per clip.
- Apply shared Step 3 settings to all queued clips.
- Re-convert individual clips after changing their settings.
- Preview, download, or discard generated audio from Recent Generated Samples.
- Generated sample filenames omit training Epoch and Step suffixes while preserving file extensions and version numbers.

---

## 3. Models Manager

Manage downloaded voices, indexes, and pretrained model files.

- Download model files from **Hugging Face**, **Pixeldrain**, or **Google Drive** links.
- Upload or drag-and-drop \`.pth\`, \`.index\`, and \`.zip\` files into the Kaggle runtime.
- Inspect uploaded checkpoint metadata, including serialized sample rate, vocoder, epoch, steps, and architecture information.
- Refresh available models and indexes.
- Browse supported pretrained families, including **Legacy Core 1.5 V2**, **Titan**, **Snowie**, **KLM**, **Ov2Super**, and **Rin_E3**, where compatible weights are available.
- Legacy Core 1.5 V2 includes a generator/discriminator download workflow.
- Custom pretrain discovery supports local files, direct links, ZIP bundles, and Hugging Face repositories.

Pretrained files are downloaded when needed; they are not bundled as model weights in this repository.

---

## 4. Voice Blender

Combine two compatible model checkpoints through a three-step workflow:

1. Select Model A and Model B using the model picker, file upload, or filesystem paths.
2. Choose an output name, target sample rate (32 kHz, 40 kHz, or 48 kHz), and blend ratio.
3. Run the blend and export the merged checkpoint.

The Blend Ratio slider has a synchronized numeric input for entering an exact value. The workspace also displays the generated blend command for inspection.

---

## 5. TTS Studio

Generate speech with Edge-TTS and optionally convert the generated speech to an RVC voice.

- Select a base Edge-TTS voice.
- Enter the text to speak.
- Adjust speech speed and pitch.
- Select the target RVC \`.pth\` model and optional \`.index\` file.
- Configure index rate and consonant protection.
- Generate speech and pass it through the selected voice-conversion model.
- Preview and download synthesized output.

The Kaggle WebUI can synchronize the available Edge-TTS voice catalog.

---

## 6. Free Samples

The project includes **12 dry 32 kHz WAV reference clips**:

- **6 male** recordings.
- **6 female** recordings.
- A mix of US and British English voices and speaking styles.
- Individual transcripts and clip information.
- Filters for All, Male, and Female.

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
- Actions for loading recommended checkpoints into Samples.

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
- Isolated Python environment setup using \`uv\`.
- ONNX GPU verification.
- Lossless Turbo Training toggle.
- Custom Applio repository URL and runtime options.

---

# Kaggle integration

## Gradio WebUI migration

Beta 0.4.0 migrates the Kaggle WebUI from **Streamlit to Gradio**. The Training, Models, Samples, Free Samples, Diagnostics, Voice Blender, TTS, and Settings workspaces remain available in the generated Kaggle interface.

The migration retains the existing NoRegretsRVC training and inference workflow while replacing the Streamlit-based Kaggle interface with a Gradio application and matching crimson theme. The 0.4.0 notebook launches \`app.py\`; it does not use the older Streamlit WebUI as its active interface.

## Prebuilt notebook and generated workflow

The repository includes \`NoRegretsRVC_Kaggle.ipynb\` and generator modules that assemble the notebook and companion runtime files. The notebook provisions the Applio-based Kaggle environment, installs the required dependencies, deploys the NoRegretsRVC Gradio WebUI, and starts the Live Monitor.

The generated runtime uses the upstream Applio repository and places its working copy in the Kaggle session. NoRegretsRVC supplies the configuration, notebook launcher, Gradio WebUI, theme, and additional runtime hooks.

## Tunnel options

Choose the connection method in the notebook's launch cell:

| Mode | Description |
|---|---|
| **Gradio Share** | Default option. Creates a native \`*.gradio.live\` share link. |
| **Localtunnel** | Optional \`loca.lt\` connection. |
| **Horizon** | Optional Horizon connection using the configured Horizon ID. |
| **Ngrok** | Optional \`pyngrok\` connection using an Ngrok authentication token. |
| **Kaggle Inline** | Runs the WebUI inside the Kaggle session without an external tunnel. |

Gradio Share removes the need to use Localtunnel by default and avoids its IP-confirmation step. The other connection modes remain available as alternatives.

The notebook generates a random 24-byte WebUI password and displays the credentials in the Kaggle Live Monitor. Keep the notebook private and do not share its authentication details.

## Clean Kaggle Live Monitor

The notebook's setup and launch flow suppresses routine APT and npm installation output, including package-count, funding, and update notices. Previous cell output is cleared before the in-place HTML Live Monitor is displayed.

The monitor reports:

- Epoch progress and completion percentage.
- Training speed and estimated time remaining.
- Saved-checkpoint indicators.
- Training started, stopped, resumed, and completed states.
- Gradio Share and local access links.
- Relevant runtime errors without flooding the notebook with unrelated installation output.

The monitor updates in place to avoid repeatedly pushing the notebook output down the page.

## Upload, playback, and download reliability

Beta 0.4.0 updates the Kaggle file-handling workflow:

- The Gradio runtime accepts uploads up to **2048 MB**.
- Samples supports importing recordings by local filesystem path or direct audio URL as alternatives to browser upload.
- Audio preview is available for queued source clips, converted clips, Free Samples, recent generated samples, and TTS output.
- Model export provides separate \`.pth\` and \`.index\` download controls.
- Download controls are available for model files, Free Samples archives, and Voice Blender output.

The current Gradio application uses Gradio audio and file components for its active interface. Streamlit-specific upload fragments and rerun-based download controls are not part of the 0.4.0 Kaggle UI.

## Training ETA and scroll stability

- ETA information is retained across epoch transitions and checkpoint-save pauses so the estimate does not unnecessarily disappear between updates.
- The Gradio theme disables smooth scrolling and browser scroll anchoring to reduce unexpected page movement.
- The interface uses Gradio's live event updates rather than the previous Streamlit polling-fragment approach.

## Natural file sorting

Checkpoint lists use numerical Epoch and Step values rather than alphabetical filename ordering. This keeps checkpoints in the expected lowest-to-highest order (for example, 10e, 20e, 100e, 200e). Index files and sample lists also use natural numerical sorting.

## Pitch calibration and manual controls

- Proposed Pitch estimates a target F0 from the selected model's sliced training dataset.
- A **155 Hz fallback** is used when a dataset-derived target is unavailable.
- Pitch suggestions are grouped under Advanced Settings and can be applied directly to the pitch slider and numeric input.
- Master Pitch and per-clip Pitch Override have synchronized numeric inputs.
- Voice Blender Blend Ratio also has a synchronized numeric input.

## Filenames and layout

- Generated sample names omit Epoch and Step suffixes such as \`_120e\`, \`_2400s\`, and \`_120e_2400s\), while preserving the extension and version numbers.
- Headers, action rows, model cards, ratio controls, and spacing were reorganized across Samples, Free Samples, Voice Blender, and Settings to improve alignment and prevent clipped controls.

## Turbo runtime optimizations

The generated runtime includes performance and I/O optimizations intended to reduce overhead during Kaggle sessions:

- **Optimizer and CUDA tuning:** supported AdamW \`foreach\` execution, CUDA/cuDNN tuning, and efficient zero-gradient handling.
- **DataLoader tuning:** conservative worker limits, pinned memory, persistent workers, and prefetching when supported.
- **RAM caching:** caches eligible dataset audio/features in system memory, with a per-process cache limit and a minimum free-memory guard.
- **Checkpoint I/O:** resume checkpoints can be written asynchronously; final inference exports are written synchronously and atomically.
- **TensorBoard overhead reduction:** avoids expensive image and figure logging inside the epoch loop.
- **FAISS tuning:** adjusts supported index-search parameters such as \`nprobe\`.
- **Training additions:** Multi-Scale Mel (512/1024/2048) and generator EMA (0.999) are included in the Lossless Turbo Training path.

These hooks are applied by the generated runtime and may depend on the selected configuration and installed upstream components. Gradient clipping is not applied by the current runtime patch.

## Audio processing

Two separate audio-processing paths are available:

- **Dataset loudness normalization:** K-weighted gated LUFS measurement using the **−23 LUFS** target, with true-peak checking and peak control.
- **Audio cleanup:** browser-side Web Audio processing in the web studio and optional post-processing controls in the Kaggle inference interface.

These controls do not replace dataset preprocessing or the RVC model's own inference settings.

## Runtime checks and reliability

The Kaggle workflow includes:

- Dataset and feature preflight checks before training.
- Automatic model export recovery when required.
- Isolated Python environment installation with \`uv\`.
- Python 3.12 and CUDA 12.8 runtime setup.
- ONNX GPU availability verification.
- Local port cleanup and loopback WebUI binding.
- Build-revision checks to avoid replacing a newer installed runtime with an older repository build.
- GitHub-based version and update checks.

## Resource estimation

The web studio's Training workspace includes estimates and warnings for:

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
| Web-studio audio and visualization | Web Audio API, HTML audio, SVG charts |
| Kaggle WebUI | Gradio |
| Training runtime | Applio RVC, PyTorch, CUDA |
| Runtime support | Python 3.12, \`uv\`, ONNX Runtime GPU |
| Voice tools | Edge-TTS, RMVPE, FCPE, CREPE, ContentVec, SPIN, supported HuBERT variants |
| Retrieval index | FAISS and KMeans options |
| Kaggle networking | Gradio Share, Localtunnel, Horizon, Ngrok, or Kaggle Inline |

---

# Local development

The React/Express web studio can be run locally for interface development. A local web session does not replace the Kaggle GPU runtime.

\`\`\`bash
npm install
npm run dev
\`\`\`

Useful project scripts:

\`\`\`bash
npm run lint     # TypeScript checks
npm run build    # Production frontend build
npm run preview  # Preview the production frontend
npm start        # Start the Express server
\`\`\`

---

# Project structure

\`\`\`text
NoRegretsRVC/
├── NoRegretsRVC_Kaggle.ipynb  # Ready-to-import Kaggle notebook
├── app.py                     # Gradio Kaggle WebUI
├── gradio_theme.py            # Crimson Gradio theme and CSS
├── noregrets_turbo.py         # Kaggle runtime optimization hooks
├── run_commands.sh            # Runtime launch commands
├── server.ts                  # Express server and download/update routes
├── index.html                 # Web application entry HTML
├── package.json               # Scripts and dependencies
├── metadata.json              # Application metadata
├── assets/                    # Runtime and notebook assets
├── public/                    # Public web assets, archive, and sample audio
└── src/
    ├── App.tsx                # Web studio shell and navigation
    ├── components/            # Workspace views and reusable UI
    ├── data/                  # Defaults, sample catalog, and translations
    ├── types/                 # Application and training types
    └── utils/
        ├── gradioWebuiPart1.ts
        ├── gradioWebuiPart2.ts
        ├── gradioWebuiPart3.ts
        └── other generators, DSP, diagnostics, tuning, and tests
\`\`\`

---

# Environment variables

The web studio's \`.env.example\` documents:

- \`GEMINI_API_KEY\` — used only for Gemini-backed functionality where configured.
- \`APP_URL\` — public base URL for the hosted web studio.

These variables are separate from the Kaggle notebook's runtime setup. Do not commit populated environment files, API keys, credentials, or private tokens.

---

# Changelog

## Beta 0.4.0 — December 5, 2026

### Kaggle WebUI migration and sharing

- Migrated the Kaggle WebUI from **Streamlit to Gradio**, retaining the existing NoRegretsRVC workspaces and training/inference features.
- Added native **Gradio Share** (\`*.gradio.live\`) as the default connection method.
- Kept Localtunnel, Horizon, Ngrok, and Kaggle Inline available as alternative connection modes.
- Suppressed routine APT/npm setup output and cleared previous cell output before displaying the Live Monitor.

### Upload, playback, and downloads

- Reworked the Kaggle upload workflow and increased the supported upload limit to **2048 MB**.
- Added local filesystem path and direct URL import as alternatives for adding audio to Samples.
- Updated audio preview and file-download handling throughout Samples, Free Samples, TTS, Training Export, Models, and Voice Blender for the Gradio runtime.

### Training, pitch, and file handling

- Improved ETA persistence between epoch transitions and checkpoint saves.
- Disabled smooth scrolling and browser scroll anchoring to reduce unwanted page movement.
- Added natural numerical sorting for checkpoints, index files, and sample lists.
- Added dataset-calibrated Proposed Pitch using the trained model's sliced dataset, with a 155 Hz fallback.
- Moved pitch suggestions into Advanced Settings and synchronized the manual numeric controls with Master Pitch, per-clip Pitch Override, and Voice Blender Blend Ratio.
- Cleaned generated sample filenames by removing Epoch/Step suffixes while retaining extensions and version numbers.
- Reworked alignment and spacing across Samples, Free Samples, Voice Blender, and Settings.

## Beta 0.3.0 — baseline feature set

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
