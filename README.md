# NoRegretsRVC

**Train RVC voice models on Kaggle's free T4 GPUs or in a Lightning AI Studio, with a clean, fast Gradio WebUI built on Applio.**

**Version:** Beta 0.7.0 (WebUI build 2026120910)
**Engine:** Applio 3.7.2 · **WebUI:** Gradio 6.33.0 · **Python:** 3.12

- **[Kaggle notebook](./NoRegretsRVC_Kaggle.ipynb)**: import it into Kaggle and run two cells.
- **[Lightning AI notebook](./NoRegretsRVC_LightningAI.ipynb)**: upload it to a Lightning AI Studio and run two cells.
- **[Patch notes](./PATCH_NOTES.md)**: everything that changed in 0.7.0 (and earlier releases below it).
- **[Applio](https://github.com/IAHispano/Applio)**: the training and conversion engine NoRegretsRVC runs on.

---

## Quick start

### On Kaggle

1. Download **NoRegretsRVC_Kaggle.ipynb** and import it into Kaggle (File > Import Notebook).
2. In the notebook settings, set **Accelerator** to **GPU T4 x2** and turn **Internet** on.
3. Run the setup cell. It takes a few minutes on a fresh session.
4. Run the launch cell and click **Open NoRegretsRVC** in the panel under it.
5. Train on the **Train** tab, try the voice on **Convert**, and download it from **Models**.

### On Lightning AI

1. Create a Studio and drag **NoRegretsRVC_LightningAI.ipynb** into its file browser. Drag your dataset folders in too.
2. Run the setup cell. The first run takes about 10 minutes and doesn't need a GPU, so run it on the free CPU machine.
3. Switch the Studio to a GPU (a T4 or L4 is plenty), run the launch cell and click **Open NoRegretsRVC**.
4. Train, convert and download exactly as on Kaggle. Everything stays in your Studio, so next time you only switch to a GPU and run the launch cell.

There is no WebUI password, so the link is the key: don't share it. On Kaggle, keep the notebook private and stop the session when you finish. On Lightning, NoRegretsRVC turns the Studio off by itself when it is left idle (see below).

### Which one to pick

| | Kaggle | Lightning AI |
|---|---|---|
| GPU | 2x T4, free weekly quota | one GPU per Studio on the free plan (T4, L4 and bigger), paid from credits |
| Files | reset every session, download your model before you leave | kept in the Studio: datasets, models, settings and the install |
| Setup | a few minutes every session | about 10 minutes once (on the free CPU machine), then about a minute |
| WebUI link | Gradio Share, Localtunnel, Ngrok or Horizon | Lightning Port (same link every time), Gradio Share or Ngrok |
| When you walk away | the session runs until its time limit | the Studio turns itself off when nothing is running |

---

## The WebUI

Five tabs, each laid out as a short guided flow. Advanced options stay folded away with defaults that suit Kaggle's T4s and a single Lightning GPU.

### Train

- **1. Name and dataset**: pick a folder from /kaggle/input on Kaggle or from anywhere in your Lightning Studio (found automatically), or upload audio files or a zip. The WebUI shows how many files and roughly how many minutes of audio you have.
- **2. Training settings**: sample rate, vocoder, epochs, save interval, batch size and pretrained base. Defaults: 32 kHz, HiFi-GAN, 200 epochs, save every 5, batch 2 per GPU on Kaggle (4 on a single Lightning GPU), Legacy Core 1.5 V2, fp16.
- **Advanced**: pitch extraction, embedder, slicing mode and length, volume normalization (off by default), silent reference files, index algorithm, CPU cores, GPUs, custom G and D pretrained files or links, high-pass filter, GPU dataset cache, gradient checkpointing and a clean restart.
- **3. Run**: Start training runs preprocess, feature extraction, training and the index build in order. Single steps can also be run on their own.
- **Build index any time**: once feature extraction has finished, Build index runs in its own slot, even while training. Stopping one never stops the other, and the old index stays usable until the new one is ready.
- **Suggested stop**: the monitor reads the mel curve while you train and shows when it stopped making real gains (the same test as Still improving). An optional switch (off by default) stops training there by itself and then builds the index.
- **Background jobs**: training runs in its own process, so it keeps going when you close the browser tab, when the WebUI restarts, or when the tunnel drops. Reopen the link and the monitor picks it back up.
- **Live monitor**: current step, epoch progress bar, finish time in your own local time with a live countdown, the suggested stop point with its own countdown, time per epoch, best smoothed mel loss, saved models, and a cleaned log you can copy.
- **BF16 safety net**: if Settings say BF16 but the training GPU has no native BF16 (a T4, for example), that run trains in FP16 instead and the log says why.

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

Training precision, model author, an extended RMVPE range for very high voices, the auto-index option, the Lightning credit guard (Lightning only), in-app updates from GitHub (with automatic rollback if a new build fails to start), a WebUI restart, storage cleanup and runtime details, including which platform it runs on. Settings are saved next to the WebUI, so they survive restarts and updates (and on Lightning, Studio restarts too).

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

## The Lightning AI notebook

**Setup cell**

- Installs everything into your Studio's persistent storage: Applio and your models in **NoRegretsRVC_app**, and the Python 3.12 environment (with its own Python and package cache) in the hidden **.noregretsrvc** folder. A Studio restart or a machine switch keeps all of it.
- Works without a GPU, so the long first install can run on the free CPU machine instead of using GPU credits.
- Installs ffmpeg, PortAudio and fuser through sudo when the Studio is missing them.
- Never deletes a folder it didn't create: if a NoRegretsRVC_app folder exists that isn't an Applio checkout, it stops and asks you to rename it.
- Picks the newest WebUI build from GitHub, the build already installed, and any NoRegretsRVC folder you uploaded to the Studio, so a rerun never downgrades an in-app update.

**Launch cell**

- Link choice at the top: **Lightning Port** (default; the same link every time, through Lightning's own port feature), **Gradio Share** or **Ngrok**. Ngrok reads its token from the cell or from an environment variable named NGROK_TOKEN.
- The same live panel as on Kaggle, plus a countdown when the Studio is about to turn itself off and a note when the Studio has no GPU.
- Restarts the WebUI after in-app updates and recovers automatically if it crashes.

**Credit guard**

A running WebUI keeps a Studio awake, and an awake GPU Studio uses credits. When nothing is running and nobody is using the WebUI, NoRegretsRVC turns the Studio off for you: 15 minutes after a training or index job ends, or after an hour if no job ran. Any action in the WebUI pushes it back, it never fires while a job runs, and you can change the wait or switch it off in **Settings > Lightning credits**. The Studio starts again on the CPU machine, so switch it back to a GPU before you train. If a run was cut short, **3 · Train only** carries on from the last saved checkpoint.

---

## Safety

- **No encoded payloads.** The notebooks and WebUI contain no base64 blobs and no obfuscated code. Everything is plain source you can read.
- **Local binding.** On Kaggle the WebUI listens on 127.0.0.1 and is reachable only through the tunnel you pick. On Lightning with Lightning Port it listens inside the Studio so Lightning's port link can reach it; with Gradio Share or Ngrok it stays on 127.0.0.1.
- **No password.** Anyone with the link can open the WebUI, so treat it like a key.
- Keep a Kaggle notebook private and stop the session after downloading your model.
