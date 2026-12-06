import { LEGACY_CORE_PRETRAIN_NAME, REPO_URL } from '../data/defaults';
import { ForkConfig, VoiceModelProject } from '../types/studio';

export function buildGradioTabsPart2(
  _config: ForkConfig,
  project: VoiceModelProject
): string {
  return `
        # ======================================================================
        # TAB 1: TRAINING (5-STEP APPLIO-SMOOTH PIPELINE)
        # ======================================================================
        with _gr_tab(_tr("Training"), "tab_training") as tab_training:
            with gr.Column(elem_classes=["nr-panel-wrap"]):
                gr.HTML(_page_header_html("Training", "Configure model hyperparameters, preprocess audio datasets, extract features, and run training."))

                with gr.Accordion("Active Model & VRAM Info (Live Dual T4 Calculation)", open=False):
                    tr_gpu_banner = gr.HTML(_gpu_banner_html(str(_NR_STATE["nr_gpu_num"]), int(_NR_STATE["nr_batch_size"]), str(_NR_STATE["nr_sr"]), str(_NR_STATE["nr_precision"]).lower() == "fp16"))
                    tr_gpu_info = gr.Textbox(
                        label="Detected Hardware",
                        value=_gpu_info_lines(str(_NR_STATE["nr_gpu_num"])),
                        interactive=False,
                        lines=2,
                        elem_classes=["nr-log-box"],
                    )

                # --- STEP 1: MODEL SETUP ---
                with gr.Column(elem_classes=["nr-card"]):
                    gr.HTML(_step_head_html(1, "Model Setup", "Define model identity, sampling rate, and hardware targets."))
                    with gr.Row():
                        tr_model_name = gr.Textbox(
                            label="Model Name",
                            value=_NR_STATE["nr_model_name"],
                            placeholder="Enter model name (leave blank or type unique name)",
                            **_gr_kw(gr.Textbox.__init__, elem_id="nr_tr_model_name"),
                        )
                        tr_sr = gr.Dropdown(
                            label="Sampling Rate",
                            choices=["32000", "40000", "48000"],
                            value=str(_NR_STATE["nr_sr"]),
                        )
                    tr_vocoder = gr.Dropdown(
                        label="Vocoder",
                        choices=["HiFi-GAN", "RefineGAN"],
                        value=str(_NR_STATE["nr_vocoder"]),
                    )
                    with gr.Accordion("Advanced Settings", open=False):
                        with gr.Row():
                            tr_cpu_cores = gr.Slider(
                                label="CPU Cores",
                                minimum=1,
                                maximum=16,
                                step=1,
                                value=int(_NR_STATE["nr_cpu_cores"]),
                            )
                            tr_gpu_num = gr.Textbox(
                                label="GPU Number(s)",
                                value=str(_NR_STATE["nr_gpu_num"]),
                                placeholder="0-1 or 0 or -",
                            )

                # --- STEP 2: DATASET & PREPROCESSING ---
                with gr.Column(elem_classes=["nr-card"]):
                    gr.HTML(_step_head_html(2, "Dataset & Preprocessing", "Load /kaggle/input datasets, cut audio cleanly, and normalize loudness to -23 LUFS."))
                    _ds_list_init = _list_datasets()
                    _ds_cur_init = str(_NR_STATE.get("nr_dataset_path") or "")
                    _ds_choices_init = list(dict.fromkeys(([ _ds_cur_init ] if _ds_cur_init else []) + _ds_list_init))
                    with gr.Row():
                        tr_ds_path = gr.Dropdown(
                            label="Dataset Path",
                            choices=_ds_choices_init,
                            value=_ds_cur_init if _ds_cur_init else None,
                            allow_custom_value=True,
                            scale=4,
                        )
                        tr_ds_refresh_btn = gr.Button("↻ Refresh Datasets", variant="secondary", scale=1)
                    tr_ds_status_md = gr.HTML(
                        f'<div class="nr-info-box" style="margin-bottom:8px">{"Detected " + str(len(_ds_list_init)) + " dataset folder(s) ready." if _ds_list_init else "No dataset detected yet — type or upload one below."}</div>'
                    )
                    with gr.Accordion("Optional: Dataset Creator (Upload Audio Clips)", open=False):
                        tr_ds_files = gr.File(label="Upload WAV / MP3 / FLAC / OGG / M4A", file_count="multiple", file_types=["audio"])
                        tr_ds_save_btn = gr.Button("Save Uploaded Dataset Files", variant="secondary")
                    with gr.Accordion("Advanced Settings", open=False):
                        with gr.Row():
                            tr_cutting = gr.Dropdown(label="Audio Cutting", choices=["Automatic", "Simple", "Skip"], value=${JSON.stringify(project.audioCutting)})
                            tr_chunk_len = gr.Slider(label="Chunk Length (sec)", minimum=1.0, maximum=10.0, step=0.1, value=${project.chunkLengthSec})
                            tr_overlap_len = gr.Slider(label="Overlap Length (sec)", minimum=0.0, maximum=2.0, step=0.05, value=${project.overlapLengthSec})
                        with gr.Row():
                            tr_trunc_sil = gr.Checkbox(label="Truncate Silence", value=${project.truncateSilenceEnabled ? 'True' : 'False'})
                            tr_sil_ms = gr.Slider(label="Max Silence (ms)", minimum=100, maximum=3000, step=50, value=${project.silenceDurationMs})
                            tr_noise_filter = gr.Checkbox(label="Filter Noise", value=${project.noiseFilter ? 'True' : 'False'})
                            tr_loud_norm = gr.Checkbox(label="Loudness Norm (-23 LUFS, On by default)", value=${project.loudnessNorm ? 'True' : 'False'})
                    tr_prep_btn = gr.Button(_tr("Preprocess Dataset"), variant="primary")
                    tr_prep_prog = gr.HTML(_progress_html("preprocess", str(_NR_STATE["nr_model_name"])))
                    tr_prep_log = gr.Textbox(label="Preprocess Output", value=str(_NR_STATE["nr_prep_log"]), lines=5, interactive=False, elem_classes=["nr-log-box"])
                    with gr.Accordion("Step 2 CLI Preview", open=False):
                        tr_prep_cli = gr.Markdown("")

                # --- STEP 3: FEATURE EXTRACTION ---
                with gr.Column(elem_classes=["nr-card"]):
                    gr.HTML(_step_head_html(3, "Feature Extraction", "Extract F0 pitch contours and speaker embeddings."))
                    with gr.Row():
                        tr_f0 = gr.Dropdown(label="Pitch Extractor (F0)", choices=["rmvpe", "crepe", "crepe-tiny", "fcpe"], value=str(project_f0 := ${JSON.stringify(project.pitchExtractor)}))
                        tr_emb = gr.Dropdown(label="Embedder Model", choices=["contentvec", "spin", "spin-v2", "chinese-hubert-base", "japanese-hubert-base", "korean-hubert-base", "custom"], value=${JSON.stringify(project.embedder)})
                        tr_silent_files = gr.Number(label="Silent Training Files", value=${project.silentTrainingFiles}, minimum=0, maximum=50, step=1, precision=0)
                    tr_ext_btn = gr.Button(_tr("Extract Features"), variant="primary")
                    tr_ext_prog = gr.HTML(_progress_html("extract", str(_NR_STATE["nr_model_name"])))
                    tr_ext_log = gr.Textbox(label="Feature Extraction Output", value=str(_NR_STATE["nr_ext_log"]), lines=5, interactive=False, elem_classes=["nr-log-box"])
                    with gr.Accordion("Step 3 CLI Preview", open=False):
                        tr_ext_cli = gr.Markdown("")

                # --- STEP 4: TRAIN MODEL ---
                with gr.Column(elem_classes=["nr-card"]):
                    gr.HTML(_step_head_html(4, "Train Model", "Configure epochs, batch size, and custom pretrains, then start training."))
                    with gr.Row():
                        tr_batch_size = gr.Slider(label="Batch Size", minimum=1, maximum=64, step=1, value=int(_NR_STATE["nr_batch_size"]))
                        tr_save_every = gr.Slider(label="Save Every Epoch", minimum=1, maximum=100, step=1, value=int(_NR_STATE["nr_save_every"]))
                        tr_total_epoch = gr.Slider(label="Total Epoch", minimum=1, maximum=10000, step=1, value=int(_NR_STATE["nr_total_epoch"]))
                    with gr.Accordion("Advanced Settings", open=False):
                        with gr.Row():
                            tr_turbo_chk = gr.Checkbox(label="Lossless Turbo Training (Multi-Scale Mel + EMA 0.999)", value=bool(_NR_STATE["nr_turbo_training"]))
                            tr_save_latest = gr.Checkbox(label="Save Only Latest", value=${project.saveOnlyLatest ? 'True' : 'False'})
                            tr_save_weights = gr.Checkbox(label="Save Every Weights", value=${project.saveEveryWeights ? 'True' : 'False'})
                        with gr.Row():
                            tr_pretrained = gr.Checkbox(label="Pretrained", value=${project.pretrained ? 'True' : 'False'})
                            tr_fresh_cleanup = gr.Checkbox(label="Fresh Training (Clean Old Logs)", value=${project.freshTraining ? 'True' : 'False'})
                            tr_cache_gpu = gr.Checkbox(label="Cache Dataset in GPU", value=${project.cacheDatasetGpu ? 'True' : 'False'})
                        with gr.Row():
                            tr_checkpointing = gr.Checkbox(label="Checkpointing", value=${project.checkpointing ? 'True' : 'False'})
                            tr_shutdown = gr.Checkbox(label="Shutdown After Finish", value=${project.shutdownAfterFinish ? 'True' : 'False'})
                            tr_index_algo = gr.Dropdown(label="Index Algorithm", choices=["Auto", "Faiss", "KMeans"], value=${JSON.stringify(project.indexAlgorithm || 'Auto')})
                        tr_custom_pre = gr.Checkbox(label="Custom Pretrained", value=bool(_NR_STATE["nr_custom_pre"]))
                        with gr.Column(visible=bool(_NR_STATE["nr_custom_pre"])) as tr_cp_grp:
                            with gr.Row():
                                tr_cp_g_up = gr.File(label="Upload Custom G (.pth)", file_types=[".pth"])
                                tr_cp_d_up = gr.File(label="Upload Custom D (.pth)", file_types=[".pth"])
                            with gr.Row():
                                tr_cp_g_inp = gr.Textbox(label="Custom G Pretrained Path / URL", value=str(_NR_STATE["nr_custom_g"]), placeholder="Path or Hugging Face /resolve/ G_*.pth URL")
                                tr_cp_d_inp = gr.Textbox(label="Custom D Pretrained Path / URL", value=str(_NR_STATE["nr_custom_d"]), placeholder="Auto-filled from G URL or enter D_*.pth path")

                    tr_terms = gr.Checkbox(label="I agree to the terms of use (ethical voice cloning & dataset ownership)", value=True)
                    with gr.Row():
                        tr_start_btn = gr.Button(_tr("Start Training"), variant="primary")
                        tr_stop_btn = gr.Button(_tr("Stop Training"), variant="secondary")
                        tr_idx_btn = gr.Button(_tr("Generate Index"), variant="secondary")
                    tr_trn_eta_html = gr.HTML(_compute_live_training_html(str(_NR_STATE["nr_model_name"]), int(_NR_STATE["nr_total_epoch"]), int(_NR_STATE["nr_save_every"])))
                    tr_idx_prog = gr.HTML(_progress_html("index", str(_NR_STATE["nr_model_name"])))
                    tr_trn_log = gr.Textbox(label="Training Output", value=str(_NR_STATE["nr_trn_log"]), lines=9, interactive=False, elem_classes=["nr-log-box"])
                    with gr.Row():
                        tr_rescue_btn = gr.Button("Rescue Latest Generator G_*.pth -> Export .pth", variant="secondary")
                    with gr.Accordion("Step 4 Training & Index CLI Preview", open=False):
                        tr_trn_cli = gr.Markdown("")

                # --- STEP 5: EXPORT MODEL ---
                with gr.Column(elem_classes=["nr-card"]):
                    gr.HTML(_step_head_html(5, "Export Model", "Select trained .pth checkpoints (lowest to highest epoch) and matched .index files for instant download."))
                    _init_exp_pths = _list_pth_files("")
                    _init_exp_idxs = _list_index_files("")
                    _def_epth = _init_exp_pths[-1] if _init_exp_pths else None
                    _def_eidx = _match_index(_def_epth or "", _init_exp_idxs) or (_init_exp_idxs[0] if _init_exp_idxs else None)
                    with gr.Row():
                        tr_exp_pth = gr.Dropdown(label="Select Trained .pth", choices=_init_exp_pths, value=_def_epth, scale=3)
                        tr_exp_idx = gr.Dropdown(label="Select Matched .index", choices=_init_exp_idxs, value=_def_eidx, scale=3)
                        tr_exp_ref_btn = gr.Button("↻ Refresh", variant="secondary", scale=1)
                    with gr.Row():
                        tr_exp_dl_pth = _gr_dl_btn("Download .pth Checkpoint", variant="primary", value=(str(Path(now_dir) / _def_epth) if _def_epth and (Path(now_dir) / _def_epth).is_file() else None))
                        tr_exp_dl_idx = _gr_dl_btn("Download .index File", variant="secondary", value=(str(Path(now_dir) / _def_eidx) if _def_eidx and (Path(now_dir) / _def_eidx).is_file() else None))

        # ======================================================================
        # TAB 2: MODELS (DOWNLOAD, UPLOAD, WEIGHTS INSPECTOR, PRETRAINS)
        # ======================================================================
        with _gr_tab(_tr("Models"), "tab_models") as tab_models:
            with gr.Column(elem_classes=["nr-panel-wrap"]):
                gr.HTML(_page_header_html("Models", "Download voice packs by URL, upload local .pth/.index/.zip checkpoints, inspect binary weights, or fetch custom pretrains."))

                with gr.Column(elem_classes=["nr-card"]):
                    gr.HTML(_step_head_html(1, "Download Model", "Paste a Hugging Face, Pixeldrain, Google Drive, or ZIP URL to install directly into logs/."))
                    with gr.Row():
                        md_url = gr.Textbox(label="Model URL (.zip / .pth / Hugging Face)", placeholder="https://huggingface.co/.../model.zip", scale=4)
                        md_dl_btn = gr.Button(_tr("Download Model"), variant="primary", scale=1)
                    md_dl_log = gr.Textbox(label="Download Output", value=str(_NR_STATE["nr_dl_log"]), lines=4, interactive=False, elem_classes=["nr-log-box"])

                with gr.Column(elem_classes=["nr-card"]):
                    gr.HTML(_step_head_html(2, "Upload Local Model & Inspector", "Upload .pth, .index, or .zip archives (validated PyTorch binary headers) and inspect internal model metadata."))
                    md_up_files = gr.File(label="Upload .pth / .index / .zip", file_count="multiple", file_types=[".pth", ".index", ".zip"])
                    md_up_btn = gr.Button("Install Uploaded Model Files", variant="primary")
                    md_up_log = gr.Textbox(label="Upload Status", value="", lines=3, interactive=False, elem_classes=["nr-log-box"])
                    with gr.Accordion("Uploaded Model Info Inspector (Filename-Agnostic Weight Inspection)", open=False):
                        with gr.Row():
                            md_insp_sel = gr.Dropdown(label="Select Model Checkpoint (.pth)", choices=_list_pth_files(""), value=(_list_pth_files("")[-1] if _list_pth_files("") else None), scale=4)
                            md_insp_ref_btn = gr.Button("↻ Inspect", variant="secondary", scale=1)
                        md_insp_html = gr.HTML('<div class="nr-info-box">Select any .pth checkpoint above to inspect its internal serialized sample rate, vocoder, epoch, steps, and architecture tags.</div>')

                with gr.Column(elem_classes=["nr-card"]):
                    gr.HTML(_step_head_html(3, "Download Pretrained Models", "Fetch official Applio pretrains, Legacy Core 1.5 V2 (default 32k), or custom G/D Hugging Face repos."))
                    with gr.Row():
                        md_pre_arch = gr.Dropdown(
                            label="Pretrained Architecture",
                            choices=[${JSON.stringify(LEGACY_CORE_PRETRAIN_NAME)}, "Titan", "Snowie", "KLM", "Ov2Super", "Rin_E3", "Custom URL / HF Repo / ZIP"],
                            value=${JSON.stringify(LEGACY_CORE_PRETRAIN_NAME)},
                        )
                        md_pre_sr = gr.Dropdown(label="Pretrained Sample Rate", choices=["32k", "40k", "48k"], value="32k")
                    with gr.Column(visible=False) as md_pre_custom_grp:
                        with gr.Row():
                            md_pre_g_url = gr.Textbox(label="Custom G URL / HF Repo URL / Pretrain ZIP URL", placeholder="https://huggingface.co/owner/repo or resolve/.../G_2333.pth")
                            md_pre_d_url = gr.Textbox(label="Custom D URL (auto-paired if left blank)", placeholder="Optional matching D_*.pth URL")
                    md_pre_btn = gr.Button("Download Pretrained Weights", variant="primary")
                    md_pre_prog = gr.HTML(_progress_html("pretrained", "pretrained weights"))
                    md_pre_log = gr.Textbox(label="Pretrained Download Output", value=str(_NR_STATE.get("nr_pre_log_text") or ""), lines=4, interactive=False, elem_classes=["nr-log-box"])

                with gr.Column(elem_classes=["nr-card"]):
                    gr.HTML(_info_head_html("≣", "Boot Manifest & Installed Checkpoints", "Active pre-boot URLs and checkpoints synced for quick Kaggle recovery."))
                    md_manifest_html = gr.HTML("")

        # ======================================================================
        # TAB 3: SAMPLES (0-FLICKER PERSISTENT QUEUE + PROPOSED PITCH + OUTPUTS)
        # ======================================================================
        with _gr_tab(_tr("Samples"), "tab_samples") as tab_samples:
            with gr.Column(elem_classes=["nr-panel-wrap"]):
                gr.HTML(_page_header_html("Samples", "Convert speech or singing clips with per-clip pitch overrides, dataset-calibrated Proposed Pitch, and instant inline playback."))

                def _build_samples_summary_html(pth_sel: str = "", idx_sel: str = "") -> str:
                    with _STATE_LOCK:
                        q_len = len(_NR_STATE.get("nr_sample_queue", []))
                        f0_v = str(_NR_STATE.get("nr_def_f0", "rmvpe"))
                        fmt_v = str(_NR_STATE.get("nr_def_fmt", "WAV"))
                        p_val = pth_sel or str(_NR_STATE.get("nr_inf_pth", ""))
                        i_val = idx_sel or str(_NR_STATE.get("nr_inf_idx", ""))
                    p_lbl = Path(p_val).name if p_val else "None Selected"
                    i_lbl = Path(i_val).name if i_val else "None / Optional"
                    return (
                        f'<div class="nr-summary-bar">'
                        f'<div class="nr-summary-cell"><div class="nr-metric-k">Voice Model</div><div class="nr-metric-v">{html.escape(p_lbl)}</div></div>'
                        f'<div class="nr-summary-cell"><div class="nr-metric-k">Matched Index</div><div class="nr-metric-v">{html.escape(i_lbl)}</div></div>'
                        f'<div class="nr-summary-cell"><div class="nr-metric-k">Queued Clips</div><div class="nr-metric-v">{q_len} / 16</div></div>'
                        f'<div class="nr-summary-cell"><div class="nr-metric-k">F0 / Format</div><div class="nr-metric-v">{html.escape(f0_v)} · {html.escape(fmt_v)}</div></div>'
                        f'</div>'
                    )

                smp_summary_md = gr.HTML(_build_samples_summary_html())

                # --- STEP 1: VOICE MODEL ---
                with gr.Column(elem_classes=["nr-card"]):
                    gr.HTML(_step_head_html(1, "Voice Model", "Pick your .pth checkpoint (sorted lowest to highest epoch) and auto-matched .index."))
                    _init_pths = _list_pth_files("")
                    _init_idxs = _list_index_files("")
                    _cur_pth = str(_NR_STATE.get("nr_inf_pth") or "")
                    if not _cur_pth and _init_pths:
                        _cur_pth = _init_pths[-1]
                        _NR_STATE["nr_inf_pth"] = _cur_pth
                    _cur_idx = str(_NR_STATE.get("nr_inf_idx") or "")
                    if not _cur_idx and _cur_pth:
                        _cur_idx = _match_index(_cur_pth, _init_idxs)
                        _NR_STATE["nr_inf_idx"] = _cur_idx
                    with gr.Row():
                        smp_pth_dd = gr.Dropdown(label="Voice Model (.pth)", choices=_init_pths, value=_cur_pth if _cur_pth in _init_pths else None, allow_custom_value=True, scale=3)
                        smp_idx_dd = gr.Dropdown(label="Index File (.index)", choices=[""] + _init_idxs, value=_cur_idx if _cur_idx in _init_idxs else "", allow_custom_value=True, scale=3)
                    with gr.Row():
                        smp_refresh_models_btn = gr.Button("↻ Refresh Models & Indexes", variant="secondary")
                        smp_unload_btn = gr.Button("Unload Model Selection", variant="secondary")

                # --- STEP 2: AUDIO CLIPS ---
                with gr.Column(elem_classes=["nr-card"]):
                    gr.HTML(_step_head_html(2, "Audio Queue", "Upload clips, paste URLs, pick existing assets, or quick-add free dry 32k speaking voices."))
                    smp_mode_rad = gr.Radio(label="Conversion Mode", choices=["Audio Files", "Batch"], value="Audio Files")
                    with gr.Column(visible=True) as smp_files_mode_grp:
                        smp_up_files = gr.File(label="Upload Audio File(s) (.wav / .mp3 / .flac / .ogg / .m4a)", file_count="multiple", file_types=["audio"])
                        with gr.Row():
                            smp_url_inp = gr.Textbox(label="Import Local Path or Direct Audio URL", placeholder="assets/audios/clip.wav or https://.../sample.wav", scale=4)
                            smp_url_btn = gr.Button("Add Path / URL", variant="secondary", scale=1)
                        _init_auds = _list_audio_inputs()
                        with gr.Row():
                            smp_lib_dd = gr.Dropdown(label="Pick Existing Audio from Library", choices=_init_auds, value=None, allow_custom_value=True, scale=4)
                            smp_lib_add_btn = gr.Button("Add Picked Clip", variant="secondary", scale=1)
                    with gr.Column(visible=False) as smp_batch_mode_grp:
                        with gr.Row():
                            smp_batch_dir = gr.Textbox(label="Batch Input Folder Path", value="assets/audios", placeholder="assets/audios", scale=4)
                            smp_batch_btn = gr.Button("Queue Folder Clips", variant="secondary", scale=1)

                    _fs_pick_choices = [(f"{s['title']} ({s['style']} · {s['durationLabel']})", s["id"]) for s in FREE_SAMPLES_CATALOG]
                    with gr.Accordion("Quick-Add Built-in Free Test Voice (12 Dry 32k Clips)", open=False):
                        with gr.Row():
                            smp_fs_pick_dd = gr.Dropdown(label="Select Built-in Test Voice", choices=_fs_pick_choices, value=_fs_pick_choices[0][1], scale=3)
                            smp_fs_add_one_btn = gr.Button("Add Selected Voice", variant="secondary", scale=1)
                            smp_fs_add_all_btn = gr.Button("Add All 12 Voices", variant="secondary", scale=1)

                    gr.HTML('<div class="nr-subhead">Queued Clips (Up to 16 Persistent Zero-Flicker Slots)</div>')
                    MAX_QUEUE_SLOTS = 16
                    clip_groups: list[Any] = []
                    clip_headers: list[Any] = []
                    clip_conv_btns: list[Any] = []
                    clip_del_btns: list[Any] = []
                    clip_src_audios: list[Any] = []
                    clip_pitch_sl: list[Any] = []
                    clip_pitch_nm: list[Any] = []
                    clip_pp_btns: list[Any] = []
                    clip_pp_mds: list[Any] = []
                    clip_idx_rates: list[Any] = []
                    clip_mod_dds: list[Any] = []
                    clip_idx_dds: list[Any] = []
                    clip_fmt_dds: list[Any] = []
                    clip_prots: list[Any] = []
                    clip_envs: list[Any] = []
                    clip_ats: list[Any] = []
                    clip_sps: list[Any] = []
                    clip_rst_btns: list[Any] = []
                    clip_out_audios: list[Any] = []
                    clip_out_dls: list[Any] = []

                    for _qi in range(MAX_QUEUE_SLOTS):
                        with gr.Column(visible=False, elem_classes=["nr-subcard"]) as _cg:
                            with gr.Row():
                                _ch = gr.HTML("")
                                _c_conv = gr.Button("Convert Clip", variant="primary", scale=1)
                                _c_del = gr.Button("Discard", variant="secondary", scale=1)
                            _c_src = gr.Audio(label="Source Audio", type="filepath", interactive=False)
                            with gr.Accordion("Override pitch, index, model & advanced (optional)", open=False):
                                with gr.Row():
                                    _cp_sl = gr.Slider(label="Clip Pitch Override (Semitones)", minimum=-32.0, maximum=32.0, step=0.1, value=0.0, scale=3)
                                    _cp_nm = gr.Number(label="Type Manual Pitch", minimum=-32.0, maximum=32.0, step=0.1, value=0.0, scale=1)
                                with gr.Row():
                                    _c_pp_btn = gr.Button("Apply Proposed Pitch (Per-Clip)", variant="secondary", scale=1)
                                    _c_pp_md = gr.HTML("", scale=2)
                                with gr.Row():
                                    _c_ir = gr.Slider(label="Override Index Rate", minimum=0.0, maximum=1.0, step=0.01, value=0.75)
                                    _c_prot = gr.Slider(label="Override Protect", minimum=0.0, maximum=0.5, step=0.01, value=0.5)
                                    _c_env = gr.Slider(label="Override Volume Envelope", minimum=0.0, maximum=1.0, step=0.01, value=1.0)
                                with gr.Row():
                                    _c_mod = gr.Dropdown(label="Override Model (blank = Step 1)", choices=[""] + _init_pths, value="", allow_custom_value=True)
                                    _c_idx = gr.Dropdown(label="Override Index (blank = Step 1)", choices=[""] + _init_idxs, value="", allow_custom_value=True)
                                    _c_fmt = gr.Dropdown(label="Format", choices=["WAV", "MP3", "FLAC"], value="WAV")
                                with gr.Row():
                                    _c_at = gr.Checkbox(label="F0 Autotune", value=False)
                                    _c_sp = gr.Checkbox(label="Split Audio", value=False)
                                    _c_rst = gr.Button("Follow Step 3 Defaults", variant="secondary")
                            _c_out_aud = gr.Audio(label="Converted Clip Preview", type="filepath", interactive=False, visible=False)
                            _c_out_dl = _gr_dl_btn("Download Converted Clip", variant="secondary", visible=False)
                        clip_groups.append(_cg)
                        clip_headers.append(_ch)
                        clip_conv_btns.append(_c_conv)
                        clip_del_btns.append(_c_del)
                        clip_src_audios.append(_c_src)
                        clip_pitch_sl.append(_cp_sl)
                        clip_pitch_nm.append(_cp_nm)
                        clip_pp_btns.append(_c_pp_btn)
                        clip_pp_mds.append(_c_pp_md)
                        clip_idx_rates.append(_c_ir)
                        clip_mod_dds.append(_c_mod)
                        clip_idx_dds.append(_c_idx)
                        clip_fmt_dds.append(_c_fmt)
                        clip_prots.append(_c_prot)
                        clip_envs.append(_c_env)
                        clip_ats.append(_c_at)
                        clip_sps.append(_c_sp)
                        clip_rst_btns.append(_c_rst)
                        clip_out_audios.append(_c_out_aud)
                        clip_out_dls.append(_c_out_dl)

                # --- STEP 3: PITCH & SETTINGS ---
                with gr.Column(elem_classes=["nr-card"]):
                    gr.HTML(_step_head_html(3, "Pitch & Settings", "Tune master pitch, type exact semitone decimals, and configure RVC inference parameters."))
                    with gr.Row():
                        smp_pitch_sl = gr.Slider(label="Master Pitch (Semitones)", minimum=-32.0, maximum=32.0, step=0.1, value=float(_NR_STATE.get("nr_def_pitch", 0.0)), scale=3)
                        smp_pitch_nm = gr.Number(label="Manual Pitch Entry", minimum=-32.0, maximum=32.0, step=0.1, value=float(_NR_STATE.get("nr_def_pitch", 0.0)), scale=1)
                    with gr.Row():
                        smp_p_m12 = gr.Button("-12 (Octave Down)", variant="secondary")
                        smp_p_m5 = gr.Button("-5", variant="secondary")
                        smp_p_0 = gr.Button("0 (Unchanged)", variant="secondary")
                        smp_p_p5 = gr.Button("+5", variant="secondary")
                        smp_p_p12 = gr.Button("+12 (Octave Up)", variant="secondary")
                    smp_idx_rate = gr.Slider(label="Voice Similarity (Index Rate)", minimum=0.0, maximum=1.0, step=0.01, value=float(_NR_STATE.get("nr_def_idx_rate", 0.75)))

                    with gr.Accordion("Advanced Settings", open=False):
                        gr.HTML('<div class="nr-subhead">Voice Matching &amp; Envelope</div>')
                        with gr.Row():
                            smp_vol_env = gr.Slider(label="Volume Envelope", minimum=0.0, maximum=1.0, step=0.01, value=float(_NR_STATE.get("nr_def_vol_env", 1.0)))
                            smp_protect = gr.Slider(label="Protect Voiceless Consonants", minimum=0.0, maximum=0.5, step=0.01, value=float(_NR_STATE.get("nr_def_protect", 0.5)))
                            smp_sid = gr.Number(label="Speaker ID (SID)", minimum=0, maximum=100, step=1, value=int(_NR_STATE.get("nr_def_sid", 0)), precision=0)
                        with gr.Row():
                            smp_f0 = gr.Dropdown(label="Pitch Extractor (F0)", choices=["rmvpe", "crepe", "crepe-tiny", "fcpe"], value=str(_NR_STATE.get("nr_def_f0", "rmvpe")))
                            smp_emb = gr.Dropdown(label="Embedder Model", choices=["contentvec", "spin", "spin-v2", "chinese-hubert-base", "japanese-hubert-base", "korean-hubert-base", "custom"], value=str(_NR_STATE.get("nr_def_emb", "contentvec")))
                            smp_fmt = gr.Dropdown(label="Export Format", choices=["WAV", "MP3", "FLAC"], value=str(_NR_STATE.get("nr_def_fmt", "WAV")))

                        gr.HTML('<div class="nr-subhead">Pitch Calibration &amp; Proposed Pitch</div>')
                        with gr.Row():
                            smp_at = gr.Checkbox(label="F0 Autotune", value=bool(_NR_STATE.get("nr_def_autotune", False)))
                            smp_pp = gr.Checkbox(label="Proposed Pitch (Dataset-Calibrated Auto Shift)", value=bool(_NR_STATE.get("nr_def_proposed", False)))
                            smp_split = gr.Checkbox(label="Split Audio (Long Clips)", value=bool(_NR_STATE.get("nr_def_split", False)))
                        with gr.Row():
                            smp_pp_btn = gr.Button("Apply Proposed Pitch", variant="secondary", scale=1)
                            smp_pp_md = gr.HTML('<div class="nr-info-box">Analyzes your queued audio + active model dataset F0 to recommend exact semitones.</div>', scale=2)

                        gr.HTML('<div class="nr-subhead">Audio Cleanup &amp; Formant Shifting</div>')
                        with gr.Row():
                            smp_clean = gr.Checkbox(label="Audio Cleanup (Post-Process)", value=bool(_NR_STATE.get("nr_def_clean", False)))
                            smp_clean_db = gr.Slider(label="Cleanup Strength (dB)", minimum=1, maximum=30, step=1, value=int(_NR_STATE.get("nr_def_clean_db", 12)))
                        with gr.Row():
                            smp_formant = gr.Checkbox(label="Formant Shifting", value=bool(_NR_STATE.get("nr_def_formant", False)))
                            smp_qf = gr.Slider(label="Quefrency", minimum=0.0, maximum=16.0, step=0.1, value=float(_NR_STATE.get("nr_def_qf", 1.0)))
                            smp_timbre = gr.Slider(label="Timbre", minimum=0.0, maximum=16.0, step=0.1, value=float(_NR_STATE.get("nr_def_timbre", 1.0)))
                        smp_out_dir = gr.Textbox(label="Output Directory", value="assets/audios/converted", placeholder="assets/audios/converted")

                # --- STEP 4: CONVERT & OUTPUT ---
                with gr.Column(elem_classes=["nr-card"]):
                    gr.HTML(_step_head_html(4, "Convert & Output", "Run inference across your queued clips and play or download clean outputs."))
                    with gr.Row():
                        smp_conv_all_btn = gr.Button(_tr("Convert"), variant="primary", scale=2)
                        smp_clear_out_btn = gr.Button("Clear Saved Outputs", variant="secondary", scale=1)
                    smp_log = gr.Textbox(label="Inference Output", value=str(_NR_STATE.get("nr_inf_log") or ""), lines=4, interactive=False, elem_classes=["nr-log-box"])

                    gr.HTML('<div class="nr-subhead">Recent Generated Samples (Clean Model-Sample Names, Dots Preserved)</div>')
                    MAX_SAVED_SLOTS = 12
                    sav_groups: list[Any] = []
                    sav_headers: list[Any] = []
                    sav_audios: list[Any] = []
                    sav_dls: list[Any] = []
                    for _si in range(MAX_SAVED_SLOTS):
                        with gr.Column(visible=False, elem_classes=["nr-subcard"]) as _sg:
                            _sh = gr.HTML("")
                            with gr.Row():
                                _sa = gr.Audio(label="Playback", type="filepath", interactive=False, scale=4)
                                _sd = _gr_dl_btn("Download", variant="secondary", scale=1)
                        sav_groups.append(_sg)
                        sav_headers.append(_sh)
                        sav_audios.append(_sa)
                        sav_dls.append(_sd)

                    with gr.Accordion("View Generated core.py CLI Command", open=False):
                        smp_cli_md = gr.Markdown("")
`;
}
