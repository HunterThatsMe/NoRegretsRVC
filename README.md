# NoRegretsRVC

**Train RVC voice models on Kaggle's free T4 GPUs with a clean, fast Gradio WebUI built on Applio.**

**Version:** Beta 0.6.0 (WebUI build 2026120810)
**Engine:** Applio 3.7.2 · **WebUI:** Gradio 6.33.0 · **Python:** 3.12

- **[Kaggle notebook](./NoRegretsRVC_Kaggle.ipynb)**: import it into Kaggle and run two cells.
- **[Patch notes](./PATCH_NOTES.md)**: everything that changed in 0.6.0 (and 0.5.0 below it).
- **[Applio](https://github.com/IAHispano/Applio)**: the training and conversion engine NoRegretsRVC runs on.

---

## Quick start

1. Download **NoRegretsRVC_Kaggle.ipynb** and import it into Kaggle (File > Import Notebook).
2. In the notebook settings, set **Accelerator** to **GPU T4 x2** and turn **Internet** on.
3. Run the setup cell. It takes a few minutes on a fresh session.
4. Run the launch cell and click **Open NoRegretsRVC** in the panel under it.
5. Train on the **Train** tab, try the voice on **Convert**, and download it from **Models**.

There is no WebUI password, so the link is the key: don't share it, keep the notebook private, and stop the session when you finish.

---

## The WebUI

Five tabs, each laid out as a short guided flow. Advanced options stay folded away with defaults that suit Kaggle's T4 GPUs.

### Train

- **1. Name and dataset**: pick a folder from /kaggle/input (found automatically) or upload audio files or a zip. The WebUI shows how many files and roughly how many minutes of audio you have.
- **2. Training settings**: sample rate, vocoder, epochs, save interval, batch size and pretrained base. Defaults: 32 kHz, HiFi-GAN, 200 epochs, save every 5, batch 2, Legacy Core 1.5 V2, fp16.
- **Advanced**: pitch extraction, embedder, slicing mode and length, volume normalization (off by default), silent reference files, index algorithm, CPU cores, GPUs, custom G and D pretrained files or links, high-pass filter, GPU dataset cache, gradient checkpointing and a clean restart.
- **3. Run**: Start training runs preprocess, feature extraction, training and the index build in order. Single steps can also be run on their own.
- **Build index any time**: once feature extraction has finished, Build index runs in its own slot, even while training. Stopping one never stops the other, and the old index stays usable until the new one is ready.
- **Suggested stop**: the monitor reads the mel curve while you train and shows when it stopped making real gains (the same test as Still improving). An optional switch (off by default) stops training there by itself and then builds the index.
- **Background jobs**: training runs in its own process, so it keeps going when you close the browser tab, when the WebUI restarts, or when the tunnel drops. Reopen the link and the monitor picks it back up.
- **Live monitor**: current step, epoch progress bar, finish time in your own local time with a live countdown, the suggested stop point with its own countdown, time per epoch, best smoothed mel loss, saved models, and a cleaned log you can copy.

### Convert

- Pick a voice model and index. Nothing is pre-selected after a page refresh, and an optional setting picks the matching index for you.
- Convert an uploaded recording, one of 12 free test voices, several files at once, or typed text through Edge TTS.
- Pitch, index strength, consonant and breath protection, volume envelope, noise cleanup, autotune, auto pitch, formant shifting and output format.
- Recent conversions stay listed for replay and download.

### Models

- **Files and export**: every saved epoch, the index, and a one-click zip of the latest voice and index. Downloads stream straight from disk.
- **Inspect a voice file**: reads the model's metadata without running any code inside the file.
- **Import a model**: upload a .pth, .index or .zip, or download from a link.
- **Voice blender**: mix two voices of the same sample rate.
- **Pretrained bases**: fetch them early; training also downloads them automatically.
- **Delete a model**: removes a model folder after an explicit confirmation.

### Diagnostics

Finds the epoch worth keeping using only measured data: Applio's averaged TensorBoard losses, the training log, saved checkpoints, an analysis of your dataset audio, and your own listening ratings. It only calls a run "still improving" when the curve makes a real new low, checks the generator and discriminator balance, and counts dataset length without the overlap between slices. Convert a short clip with any epoch, rate how it sounded, and send the best epoch straight to Convert.

### Settings

Training precision, model author, an extended RMVPE range for very high voices, the auto-index option, in-app updates from GitHub (with automatic rollback if a new build fails to start), a WebUI restart, storage cleanup and runtime details. Settings are saved on the notebook disk, so they survive restarts and updates.

---

## The Kaggle notebook

**Setup cell**

- Checks for a GPU and internet access and tells you exactly what to switch on if either is missing.
- Installs Applio 3.7.2 into a Python 3.12 environment, with Gradio held at exactly 6.33.0.
- Fetches the WebUI as plain, readable source files from this repository. If you attach a Kaggle dataset containing app.py, gradio_theme.py and noregrets_turbo.py, the newest build wins.
- Downloads the base models (pretrained HiFi-GAN, RMVPE, ContentVec) and repairs them if a download was damaged.

**Launch cell**

- Tunnel choice at the top: **Gradio Share** (default, no account), **Localtunnel**, **Ngrok** or **Horizon**.
- Ngrok and Horizon read their token from the cell or from Kaggle secrets named NGROK_TOKEN and HORIZON_ID (Add-ons > Secrets), so tokens never need to be saved in the notebook.
- A live panel shows the link, training progress with time left, and any WebUI errors. It keeps showing progress even when the tunnel is down.
- Restarts the WebUI after in-app updates and recovers automatically if it crashes.

---

## Kaggle safety

- **No encoded payloads.** The notebook and WebUI contain no base64 blobs and no obfuscated code. Everything Kaggle sees is plain source you can read.
- **Local binding.** The WebUI listens on 127.0.0.1 and is reachable only through the tunnel you pick.
- **No password.** Anyone with the link can open the WebUI, so treat it like a key.
- Keep the notebook private and stop the session after downloading your model.

---

## How it compares to Applio and Ilaria RVC

NoRegretsRVC runs Applio's own training and conversion code, so output quality matches Applio. What it adds is the Kaggle workflow around it:

- Jobs that survive closing the tab, WebUI restarts and dropped tunnels.
- A finish time you can trust, shown in your local clock.
- Diagnostics that point to the best epoch from measured data instead of guesswork.
- Kaggle-safe defaults: only the latest resume checkpoint is kept on the 20 GB disk, batch sizes fit the T4, and both GPUs are used.
- A guided, five-tab layout instead of one tab per tool.

Ideas for later releases: vocal and instrumental separation before conversion, and holding back a few clips to score every checkpoint on audio the model never trained on.

---

## Project layout

- **NoRegretsRVC_Kaggle.ipynb**: the Kaggle notebook (copies in assets/ and public/).
- **app.py**: the Gradio WebUI and the background job runner.
- **gradio_theme.py**: theme, styles and the small browser script for live timers and smooth updates.
- **noregrets_turbo.py**: lossless training speedups hooked into Applio's trainer (CUDA tuning, faster data loading, fused optimizer, async checkpoint saves).
- **run_commands.sh**: the same pipeline as plain Applio commands, for use in a Kaggle terminal.
- **tests/**: Python tests for the Diagnostics engine.
- **src/, server.ts, index.html**: the optional NoRegretsRVC Studio web app (React).
- **public/assets/**: the logo and the 12 free test voices.

---

## NoRegretsRVC Studio (optional web app)

A React planning workspace with project settings, VRAM and disk estimates, command previews, free samples and a notebook download.

    npm install
    npm run dev

Checks:

    npx tsc --noEmit
    npx tsx --test src/utils/studio.test.ts
    python -m unittest tests/test_diagnostics_engine.py

The Studio does not train anything itself. Training happens in the Kaggle notebook.

---

## Credits

- [Applio](https://github.com/IAHispano/Applio) by IAHispano: the RVC engine underneath.
- Legacy Core 1.5 V2 pretrained weights are downloaded from their public Hugging Face mirror when needed. No weights or voice models are bundled here.
