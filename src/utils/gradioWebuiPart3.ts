import { APP_VERSION, BRAND_NAME } from '../data/defaults';
import { ForkConfig } from '../types/studio';

export function buildGradioTabsAndLaunchPart3(_config: ForkConfig): string {
  return `
        # ======================================================================
        # TAB 4: FREE SAMPLES (12 DRY 32k WAV CLIPS — ZERO-FLICKER CARDS)
        # ======================================================================
        with _gr_tab(_tr("Free Samples"), "tab_free_samples") as tab_free_samples:
            with gr.Column(elem_classes=["nr-panel-wrap"]):
                gr.HTML(_page_header_html("Free Samples", "Ready-to-use dry 32 kHz talking recordings (6 male, 6 female across US & British voices) to preview, download, or load straight into Samples.", show_readme=False))
                fs_dir = Path(now_dir) / "assets" / "free_samples"
                fs_dir.mkdir(parents=True, exist_ok=True)

                def _ensure_free_wav(sample_item: dict[str, Any]) -> Path:
                    loc = fs_dir / str(sample_item["repoWav"])
                    ok_riff = loc.is_file() and loc.stat().st_size > 1024 and loc.read_bytes()[:4] == b"RIFF"
                    if not ok_riff:
                        tmp_p = loc.with_name(f".{loc.name}.tmp")
                        for _cand_url in (
                            f"https://raw.githubusercontent.com/HunterThatsMe/NoRegretsRVC/main/public/assets/samples/{sample_item['repoWav']}",
                            f"https://raw.githubusercontent.com/HunterThatsMe/NoRegretsRVC/main/public/assets/aistudio/{sample_item['repoWav']}",
                        ):
                            try:
                                urllib.request.urlretrieve(_cand_url, tmp_p)
                                if tmp_p.is_file() and tmp_p.stat().st_size > 1024 and tmp_p.read_bytes()[:4] == b"RIFF":
                                    os.replace(tmp_p, loc)
                                    break
                            except Exception:
                                pass
                            tmp_p.unlink(missing_ok=True)
                    return loc

                def _build_all_free_zip() -> str | None:
                    wavs = [fs_dir / it["repoWav"] for it in FREE_SAMPLES_CATALOG if (fs_dir / it["repoWav"]).is_file() and (fs_dir / it["repoWav"]).read_bytes()[:4] == b"RIFF"]
                    if not wavs:
                        return None
                    zpath = fs_dir / "NoRegretsRVC_Free_Samples.zip"
                    if not zpath.is_file() or zpath.stat().st_size < 4096 or len(wavs) == len(FREE_SAMPLES_CATALOG):
                        with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as zf:
                            for wp in wavs:
                                zf.write(wp, f"NoRegretsRVC_Free_Samples/{wp.name}")
                    return str(zpath) if zpath.is_file() else None

                with gr.Row():
                    fs_load_all_btn = gr.Button(_tr("Load All 12 in Samples"), variant="primary")
                    fs_fetch_all_btn = gr.Button("Sync All 12 WAVs + Build ZIP", variant="secondary")
                    fs_zip_dl = _gr_dl_btn(_tr("Download All 12 (.zip)"), variant="secondary", value=_build_all_free_zip())

                with gr.Column(elem_classes=["nr-card"]):
                    gr.HTML('<div style="font-size:13.5px;color:#DFBFC3;margin-bottom:8px">Clean, dry 32 kHz WAV recordings (US &amp; British) with zero background music or reverb — ideal for RVC conversion tests.</div>')
                    with gr.Row():
                        fs_flt_all_btn = gr.Button("All (12)", variant="primary" if _NR_STATE.get("nr_free_gender", "All") == "All" else "secondary")
                        fs_flt_male_btn = gr.Button("Male (6)", variant="primary" if _NR_STATE.get("nr_free_gender", "All") == "Male" else "secondary")
                        fs_flt_female_btn = gr.Button("Female (6)", variant="primary" if _NR_STATE.get("nr_free_gender", "All") == "Female" else "secondary")

                fs_male_items = [x for x in FREE_SAMPLES_CATALOG if x["gender"] == "male"]
                fs_female_items = [x for x in FREE_SAMPLES_CATALOG if x["gender"] == "female"]
                fs_use_btns: list[tuple[dict[str, Any], Any]] = []
                fs_audios: list[tuple[dict[str, Any], Any]] = []
                fs_dls: list[tuple[dict[str, Any], Any]] = []

                def _render_free_group(items_grp: list[dict[str, Any]], title_g: str, sub_g: str, grp_vis: bool):
                    with gr.Column(visible=grp_vis, elem_classes=["nr-card"]) as _fg:
                        gr.HTML(f'<div class="nr-step-title">{html.escape(title_g)}</div><div class="nr-step-desc" style="margin-bottom:10px">{html.escape(sub_g)}</div>')
                        for r_idx in range(0, len(items_grp), 2):
                            with gr.Row():
                                for s_item in items_grp[r_idx:r_idx + 2]:
                                    with gr.Column(elem_classes=["nr-subcard"]):
                                        ch_lbl = html.escape(str(s_item.get("channels", "Mono")))
                                        gr.HTML(
                                            f'<div style="display:flex;justify-content:space-between;align-items:flex-start;gap:8px">'
                                            f'<div><div style="font-weight:600;font-size:15px;color:#FDF7F7">{html.escape(s_item["title"])}</div>'
                                            f'<div style="font-size:12.5px;color:#C89EA4">{html.escape(s_item["style"])} · {html.escape(s_item["durationLabel"])}</div></div>'
                                            f'<span class="nr-mono-badge">{ch_lbl} 32k WAV</span></div>'
                                            f'<div class="nr-quote-box">“{html.escape(s_item["transcript"])}”</div>'
                                        )
                                        _lw = fs_dir / str(s_item["repoWav"])
                                        _lw_ok = _lw.is_file() and _lw.stat().st_size > 1024 and _lw.read_bytes()[:4] == b"RIFF"
                                        _fa = gr.Audio(label="Preview", type="filepath", interactive=False, value=str(_lw) if _lw_ok else None)
                                        with gr.Row():
                                            _f_use = gr.Button("Use in Samples", variant="primary")
                                            _f_dl = _gr_dl_btn("Download", variant="secondary", value=str(_lw) if _lw_ok else None)
                                        fs_use_btns.append((s_item, _f_use))
                                        fs_audios.append((s_item, _fa))
                                        fs_dls.append((s_item, _f_dl))
                    return _fg

                _cur_fg = str(_NR_STATE.get("nr_free_gender", "All"))
                fs_male_grp = _render_free_group(fs_male_items, "Male Speaking Samples (6)", "Dry 32 kHz WAV recordings across narration, voiceover, and British spoken speech.", _cur_fg in ("All", "Male"))
                fs_female_grp = _render_free_group(fs_female_items, "Female Speaking Samples (6)", "Dry 32 kHz WAV recordings across calm support, clear reading, and British speech.", _cur_fg in ("All", "Female"))

        # ======================================================================
        # TAB 5: DIAGNOSTICS (MEASURED DATA ONLY: TENSORBOARD SCALARS, CHECKPOINTS, DATASET AUDIO, LISTENING TESTS)
        # ======================================================================
        with _gr_tab(_tr("Diagnostics"), "tab_diagnostics") as tab_diagnostics:
            with gr.Column(elem_classes=["nr-panel-wrap"]):
                gr.HTML(_page_header_html("Diagnostics", "Best-epoch finder driven by measured mel loss and TensorBoard scalars, your dataset audio, and per-epoch listening tests. Nothing is estimated when it was not logged."))
                with gr.Column(elem_classes=["nr-card"]):
                    with gr.Row():
                        dg_head_html = gr.HTML("", scale=4)
                        dg_refresh_btn = gr.Button("↻ Refresh Diagnostics", variant="secondary", scale=1)
                    dg_metrics_html = gr.HTML("")
                    dg_body_html = gr.HTML("")
                    dg_chart_html = gr.HTML("")
                    dg_sec_dd = gr.Dropdown(label="Compare another logged metric", choices=[], value=None, visible=False, interactive=True)
                    dg_sec_chart_html = gr.HTML("")
                    dg_checks_html = gr.HTML("")

                    dg_rk_head = gr.HTML('<div class="nr-subhead">Checkpoints — 1-Click Audition</div>', visible=False)
                    MAX_RANKED_SLOTS = 6
                    dg_rk_groups: list[Any] = []
                    dg_rk_htmls: list[Any] = []
                    dg_rk_btns: list[Any] = []
                    for _ri in range(MAX_RANKED_SLOTS):
                        with gr.Column(visible=False, elem_classes=["nr-subcard"]) as _rg:
                            with gr.Row():
                                _rh = gr.HTML("", scale=4)
                                _rb = gr.Button("Load in Samples", variant="secondary", scale=1)
                        dg_rk_groups.append(_rg)
                        dg_rk_htmls.append(_rh)
                        dg_rk_btns.append(_rb)
                    dg_ranked_state = gr.State([])

                    with gr.Column(visible=False) as dg_listen_col:
                        gr.HTML('<div class="nr-subhead">Listening test — rate a specific epoch in Samples</div>')
                        dg_rate_dd = gr.Dropdown(label="Epoch", choices=[], value=None, interactive=True)
                        with gr.Row():
                            dg_sf_clear = gr.Button("Clear rating", variant="secondary")
                            dg_sf_under = gr.Button("Undertrained (robotic / flat)", variant="secondary")
                            dg_sf_clean = gr.Button("Clean & natural", variant="secondary")
                            dg_sf_over = gr.Button("Overtrained (metallic / harsh)", variant="secondary")
                        dg_rate_html = gr.HTML("")

                    dg_dataset_html = gr.HTML("")
                    dg_reprofile_btn = gr.Button("Re-analyze dataset audio", variant="secondary", visible=False)

                    with gr.Accordion("Optional: Import External .ipynb or Training Log", open=False):
                        gr.HTML('<div style="font-size:12.5px;color:#C89EA4;margin-bottom:6px">An imported log replaces live data. Only metrics printed in the log lines can be used (no TensorBoard).</div>')
                        dg_up_file = gr.File(label="Upload .ipynb / .log / .txt", file_types=[".ipynb", ".log", ".txt"])
                        dg_clr_btn = gr.Button("Reset to Live Training Data", variant="secondary")

        # ======================================================================
        # TAB 6: VOICE BLENDER (3-STEP CHECKPOINT FUSION)
        # ======================================================================
        with _gr_tab(_tr("Voice Blender"), "tab_voice_blender") as tab_voice_blender:
            with gr.Column(elem_classes=["nr-panel-wrap"]):
                gr.HTML(_page_header_html("Voice Blender", "Merge two compatible RVC checkpoints into a single hybrid voice weights file."))
                _vb_pths = _list_pth_files("")

                with gr.Column(elem_classes=["nr-card"]):
                    gr.HTML(_step_head_html(1, "Source Models", "Load two .pth checkpoints via upload, library picker, or direct filesystem paths."))
                    with gr.Row():
                        with gr.Column(elem_classes=["nr-subcard"]):
                            gr.HTML('<div class="nr-subhead">Model A · Primary Checkpoint</div>')
                            vb_a_up = gr.File(label="Upload Model A (.pth)", file_types=[".pth"])
                            vb_a_pick = gr.Dropdown(label="Library Model A", choices=[""] + _vb_pths, value="", allow_custom_value=True)
                            vb_a_inp = gr.Textbox(label="Path to first model", placeholder="Enter logs/... path to model A")
                        with gr.Column(elem_classes=["nr-subcard"]):
                            gr.HTML('<div class="nr-subhead">Model B · Secondary Checkpoint</div>')
                            vb_b_up = gr.File(label="Upload Model B (.pth)", file_types=[".pth"])
                            vb_b_pick = gr.Dropdown(label="Library Model B", choices=[""] + _vb_pths, value="", allow_custom_value=True)
                            vb_b_inp = gr.Textbox(label="Path to second model", placeholder="Enter logs/... path to model B")

                with gr.Column(elem_classes=["nr-card"]):
                    gr.HTML(_step_head_html(2, "Blend Settings", "Define the merged checkpoint filename and weight mixing balance."))
                    with gr.Row():
                        vb_name = gr.Textbox(label="Model Name", placeholder="Enter merged model name (e.g. BlendedVoice)")
                        vb_sr = gr.Dropdown(label="Sampling Rate", choices=["32000", "40000", "48000"], value="32000")
                    with gr.Row():
                        vb_ratio_sl = gr.Slider(label="Blend Ratio (0 = Model B, 1 = Model A)", minimum=0.0, maximum=1.0, step=0.05, value=0.5, scale=3)
                        vb_ratio_nm = gr.Number(label="Exact Ratio", minimum=0.0, maximum=1.0, step=0.05, value=0.5, scale=1)
                        vb_ratio_rst = gr.Button("↺ Reset 0.5", variant="secondary", scale=1)

                with gr.Column(elem_classes=["nr-card"]):
                    gr.HTML(_step_head_html(3, "Blend & Export", "Execute the checkpoint blend and download the merged .pth file."))
                    vb_fusion_btn = gr.Button(_tr("Fusion"), variant="primary")
                    vb_log = gr.Textbox(label="Blend Output", value="The output information will be displayed here.", lines=4, interactive=False, elem_classes=["nr-log-box"])
                    with gr.Row():
                        vb_dl_btn = _gr_dl_btn(_tr("Download Model"), variant="secondary", visible=False)
                    with gr.Accordion("View Blend CLI", open=False):
                        vb_cli_md = gr.Markdown('\`\`\`bash\\npython core.py model_blend --model_name "BlendedVoice" --pth_path_1 "logs/ModelA.pth" --pth_path_2 "logs/ModelB.pth" --ratio 0.50\\n\`\`\`')

        # ======================================================================
        # TAB 7: TTS (EDGE-TTS + RVC CONVERSION)
        # ======================================================================
        with _gr_tab(_tr("TTS"), "tab_tts") as tab_tts:
            with gr.Column(elem_classes=["nr-panel-wrap"]):
                gr.HTML(_page_header_html("TTS", "Synthesize spoken dialogue with Edge-TTS and route it through your selected RVC voice checkpoint.", show_readme=False))
                _tts_pths = _list_pth_files("")
                _tts_idxs = _list_index_files("")
                _tts_voices = _load_tts_voices()

                with gr.Column(elem_classes=["nr-card"]):
                    gr.HTML(_step_head_html(1, "Voice & Script", "Choose an Edge-TTS narrator, pair your trained RVC voice model, and write the spoken script."))
                    with gr.Row():
                        tts_voice = gr.Dropdown(label="Base Edge-TTS Speaker", choices=_tts_voices, value=_tts_voices[0] if _tts_voices else "en-GB-RyanNeural")
                        tts_pth = gr.Dropdown(label="Target RVC Voice Model (Synced with Models)", choices=[""] + _tts_pths, value="", allow_custom_value=True)
                    tts_idx = gr.Dropdown(label="Index File (Optional)", choices=[""] + _tts_idxs, value="", allow_custom_value=True)
                    tts_text = gr.Textbox(label="Text to Speak", value="Welcome to NoRegretsRVC. Testing synthesized speech with your voice model.", lines=4)
                    with gr.Row():
                        tts_pitch = gr.Slider(label="Pitch Shift (Semitones)", minimum=-12.0, maximum=12.0, step=0.1, value=0.0)
                        tts_rate = gr.Slider(label="Speech Speed (%)", minimum=-50, maximum=50, step=5, value=0)
                    with gr.Row():
                        tts_idx_r = gr.Slider(label="Index Feature Ratio", minimum=0.0, maximum=1.0, step=0.05, value=0.75)
                        tts_prot = gr.Slider(label="Consonant Protect", minimum=0.0, maximum=0.5, step=0.01, value=0.5)
                    tts_run_btn = gr.Button(_tr("Convert Text-to-Speech"), variant="primary")
                    tts_log = gr.Textbox(label="TTS Output", value="", lines=3, interactive=False, elem_classes=["nr-log-box"])
                    tts_audio = gr.Audio(label="Synthesized Audio Playback", type="filepath", interactive=False, visible=False)
                    tts_dl_btn = _gr_dl_btn("Download Synthesized Audio", variant="secondary", visible=False)

        # ======================================================================
        # TAB 8: SETTINGS (GENERAL & TRAINING)
        # ======================================================================
        with _gr_tab(_tr("Settings"), "tab_settings") as tab_settings:
            with gr.Column(elem_classes=["nr-panel-wrap"]):
                gr.HTML(_page_header_html("Settings", "Customize engine preferences, training precision, and Kaggle runtime defaults.", show_readme=False))
                with gr.Row():
                    st_sub_gen_btn = gr.Button(_tr("General"), variant="primary")
                    st_sub_trn_btn = gr.Button(_tr("Training"), variant="secondary")

                _cfg_boot = _load_config()
                _rmv_boot = _cfg_boot.get("rmvpe_high_register") if isinstance(_cfg_boot.get("rmvpe_high_register"), dict) else {}

                with gr.Column(visible=True) as st_gen_grp:
                    with gr.Column(elem_classes=["nr-card"]):
                        gr.HTML(_info_head_html("⌕", "List Filtering", "Display a search bar to quickly filter long checkpoint and index dropdowns."))
                        st_lf_chk = gr.Checkbox(label="Enable model/index list filter (Automatically off by default to keep selectors clean)", value=bool(_cfg_boot.get("filter", False)))

                    with gr.Column(elem_classes=["nr-card"]):
                        gr.HTML(_info_head_html("∿", "Pitch Correction", "Prevent high-note octave flips during RMVPE F0 pitch extraction."))
                        with gr.Accordion("RMVPE high-register correction", open=False):
                            st_rmv_on = gr.Checkbox(label="Enable RMVPE high-register correction", value=bool(_rmv_boot.get("enabled", False)))
                            with gr.Row():
                                st_rmv_mode = gr.Dropdown(label="Correction mode", choices=["true_pitch", "fold"], value=str(_rmv_boot.get("mode", "true_pitch")))
                                st_rmv_ceil = gr.Slider(label="F0 ceiling (Hz)", minimum=1000, maximum=2000, step=25, value=int(_rmv_boot.get("ceiling_hz", 1450)))

                    with gr.Column(elem_classes=["nr-card"]):
                        gr.HTML(_info_head_html("◈", "Discord Integration", "Broadcast your active studio session to Discord Rich Presence."))
                        st_dc_chk = gr.Checkbox(label="Enable Discord Rich Presence", value=bool(_cfg_boot.get("discord_presence", False)))

                    with gr.Column(elem_classes=["nr-card"]):
                        gr.HTML(_info_head_html("◎", "Language", "Switches the studio interface instantaneously and sets your exported WebUI locale."))
                        _lang_choices = [(lbl, code) for code, lbl in SUPPORTED_LANGUAGES]
                        st_lang_sel = gr.Dropdown(label=_tr("Language"), choices=_lang_choices, value=str(_NR_STATE.get("nr_lang", "System Auto")))

                    with gr.Column(elem_classes=["nr-card"]):
                        gr.HTML(_info_head_html("↻", "Updates & System", f"Verifies your installed NoRegretsRVC build (Beta version {APP_VERSION}) against GitHub releases or restarts cleanly."))
                        st_ver_box = gr.Textbox(
                            label="Version & Update Status",
                            value=f"Running NoRegretsRVC Beta version {APP_VERSION} · Gradio Build Rev {NR_BUILD_REV}.",
                            lines=3,
                            interactive=False,
                            elem_classes=["nr-log-box"],
                        )
                        st_rel_html = gr.HTML("")
                        with gr.Row():
                            st_chk_upd_btn = gr.Button(_tr("Check for updates"), variant="secondary")
                            st_apply_upd_btn = gr.Button("Apply WebUI Update & Restart", variant="primary")
                            st_restart_btn = gr.Button(_tr("Restart NoRegretsRVC"), variant="secondary")

                with gr.Column(visible=False) as st_trn_grp:
                    with gr.Column(elem_classes=["nr-card"]):
                        gr.HTML(_info_head_html("✎", "Model Author", "Credit written into exported model metadata headers."))
                        st_author_inp = gr.Textbox(label="Model Author Name", value=str(_NR_STATE.get("nr_author", "None")))
                        st_author_btn = gr.Button("Set name", variant="primary")
                        st_author_out = gr.Textbox(label="Model Author Output", value="", lines=2, interactive=False, elem_classes=["nr-log-box"])

                    with gr.Column(elem_classes=["nr-card"]):
                        gr.HTML(_info_head_html("⚙", "Training Precision", "FP16 is enabled by default for faster Kaggle T4 training and lower VRAM usage; switch to FP32 for full 32-bit stability."))
                        st_prec_sel = gr.Dropdown(label="Precision", choices=["fp16", "fp32"], value=str(_NR_STATE.get("nr_precision", "fp16")))
                        st_prec_btn = gr.Button("Update precision", variant="primary")
                        st_prec_out = gr.Textbox(label="Precision Output", value="", lines=2, interactive=False, elem_classes=["nr-log-box"])

                    with gr.Column(elem_classes=["nr-card"]):
                        gr.HTML(_info_head_html("⛨", "Kaggle Tunnel & Runtime Hardening", "Active Gradio WebUI runtime, precision, Lossless Turbo mode, raw Dual T4 batch scaling, and CUDA session details."))
                        st_turbo_chk = gr.Checkbox(
                            label="Lossless Turbo Training — Always ON by default (adaptive RAM cache, fused AdamW, cuDNN benchmark, DDP bucket view)",
                            value=bool(_NR_STATE.get("nr_turbo_training", True)),
                        )
                        def _runtime_metrics_html() -> str:
                            with _STATE_LOCK:
                                pr = str(_NR_STATE.get("nr_precision", "fp16")).upper()
                                gn = str(_NR_STATE.get("nr_gpu_num", "0-1"))
                            ginfo = _gpu_info_lines(gn).replace("\\n", " · ")
                            return (
                                '<div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin-top:8px">'
                                f'<div class="nr-metric-box"><div class="nr-metric-k">Working Directory</div><div class="nr-metric-v">{html.escape(now_dir)}</div></div>'
                                f'<div class="nr-metric-box"><div class="nr-metric-k">Active Precision</div><div class="nr-metric-v">{html.escape(pr)}</div></div>'
                                f'<div class="nr-metric-box"><div class="nr-metric-k">GPU Allocation</div><div class="nr-metric-v">{html.escape(ginfo)}</div></div>'
                                '<div class="nr-metric-box"><div class="nr-metric-k">Dual T4 Batch Scaling</div><div class="nr-metric-v">Raw 2x per-GPU batch</div></div>'
                                '</div>'
                            )
                        st_runtime_html = gr.HTML(_runtime_metrics_html())

    # End nav_tabs -> Clean Footer
    gr.HTML(
        f'<div class="nr-footer-note">'
        f'<span>${BRAND_NAME} — Beta version {html.escape(str(APP_VERSION))} (Gradio)</span>'
        f'<span>Build {NR_BUILD_REV} · Gradio Smooth Studio</span>'
        f'</div>'
    )

    # ==========================================================================
    # SHARED HELPERS & ZERO-FLICKER EVENT HANDLERS
    # ==========================================================================
    _GR_SKIP = gr.skip() if hasattr(gr, "skip") else gr.update()

    def _extract_file_path(item: Any) -> str:
        if item is None:
            return ""
        if isinstance(item, (str, Path)):
            return str(item)
        for attr in ("path", "name"):
            val = getattr(item, attr, None)
            if isinstance(val, str) and val:
                return val
        if isinstance(item, dict):
            return str(item.get("path") or item.get("name") or "")
        return ""

    def _render_manifest_html() -> str:
        with _STATE_LOCK:
            m_items = list(_NR_STATE.get("nr_manifest", []))
        installed_pths = _list_pth_files("")
        installed_idxs = _list_index_files("")
        custom_pre = sorted(
            str(p.relative_to(now_dir))
            for p in (Path(now_dir) / "rvc" / "models" / "pretraineds" / "custom").glob("*.pth")
            if p.is_file()
        ) if (Path(now_dir) / "rvc" / "models" / "pretraineds" / "custom").is_dir() else []
        cards: list[str] = []
        if m_items:
            cards.append('<div class="nr-subhead">Boot Manifest Links</div>')
            for it in m_items:
                cards.append(
                    f'<div class="nr-metric-box" style="margin-bottom:6px">'
                    f'<div style="display:flex;justify-content:space-between;gap:8px;align-items:center">'
                    f'<span style="font-weight:600;color:#FDF7F7">{html.escape(str(it.get("name", "Model")))}</span>'
                    f'<span class="nr-mono-badge">{html.escape(str(it.get("category", "voice")))}</span></div>'
                    f'<div style="font-family:JetBrains Mono,monospace;font-size:11.5px;color:#AD8288;margin-top:3px;word-break:break-all">{html.escape(str(it.get("url", "")))}</div></div>'
                )
        if custom_pre:
            cards.append(f'<div class="nr-subhead">Installed Custom Pretrains ({len(custom_pre)})</div>')
            for cp in custom_pre[:10]:
                cards.append(f'<div class="nr-metric-box" style="margin-bottom:4px;font-family:JetBrains Mono,monospace;font-size:12px">{html.escape(cp)}</div>')
        cards.append(f'<div class="nr-subhead">Available Voice Models ({len(installed_pths)} .pth · {len(installed_idxs)} .index)</div>')
        if installed_pths:
            for ip in installed_pths[-12:]:
                cards.append(f'<div class="nr-metric-box" style="margin-bottom:4px;font-family:JetBrains Mono,monospace;font-size:12px">{html.escape(ip)}</div>')
        else:
            cards.append('<div class="nr-info-box">No trained or downloaded .pth checkpoints installed in logs/ yet.</div>')
        return "".join(cards)

    def _inspect_selected_pth(pth_rel: str) -> str:
        rel = str(pth_rel or "").strip()
        if not rel:
            return '<div class="nr-info-box">Select any .pth checkpoint above to inspect its internal serialized sample rate, vocoder, epoch, steps, and architecture tags.</div>'
        info = _inspect_pth_model(rel)
        if not info.get("is_valid"):
            return f'<div class="nr-info-box" style="border-color:#E51923;color:#FCA5A5">✖ {html.escape(str(info.get("error") or "Invalid checkpoint"))}</div>'
        cells: list[str] = []
        for k_lbl, k_id in (("Dataset Profile", "dataset"), ("Epochs", "epochs"), ("Steps", "steps"), ("Batch Size", "batch_size"), ("Pretrain Used", "pretrain")):
            ent = info.get(k_id, {})
            cells.append(
                f'<div class="nr-metric-box">'
                f'<div style="display:flex;justify-content:space-between;align-items:center">'
                f'<span class="nr-metric-k">{k_lbl}</span>'
                f'<span class="nr-mono-badge">{int(ent.get("confidence", 0))}% conf</span></div>'
                f'<div class="nr-metric-v">{html.escape(str(ent.get("value", "—")))}</div>'
                f'<div style="font-size:11.5px;color:#C89EA4;margin-top:3px">{html.escape(str(ent.get("detail", "")))}</div></div>'
            )
        return '<div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin-top:6px">' + "".join(cells) + '</div>'

    _DG_STATUS_COL = {"ok": "#10B981", "watch": "#F59E0B", "bad": "#FF2B35"}

    def _dg_note_html(msg: str, kind: str = "warn") -> str:
        col = "#F59E0B" if kind == "warn" else "#FF5A62"
        return (
            f'<div style="border:1px solid {col};background:#1B1207;border-radius:8px;padding:9px 12px;margin:6px 0;'
            f'font-size:12.5px;color:#DFBFC3;line-height:1.5"><span style="color:{col};font-weight:700">⚠</span> {html.escape(str(msg))}</div>'
        )

    def _dg_metric_box_html(label: str, value: str, detail: str, status: str, trend: str = "") -> str:
        sc = _DG_STATUS_COL.get(status, "#6B7280")
        trend_h = f' <span style="font-size:11.5px;color:#C89EA4">{html.escape(str(trend))}</span>' if trend else ""
        return (
            f'<div class="nr-metric-box"><div style="display:flex;justify-content:space-between;align-items:center">'
            f'<span class="nr-metric-k">{html.escape(str(label))}</span>'
            f'<span style="width:7px;height:7px;border-radius:99px;background:{sc};display:inline-block"></span></div>'
            f'<div class="nr-metric-v">{html.escape(str(value))}{trend_h}</div>'
            f'<div style="font-size:11.5px;color:#C89EA4;margin-top:3px">{html.escape(str(detail))}</div></div>'
        )

    def _dg_grid(cells: list[str], cols: int = 2) -> str:
        return f'<div style="display:grid;grid-template-columns:repeat({cols},minmax(0,1fr));gap:8px;margin-bottom:8px">' + "".join(cells) + '</div>'

    def _dg_hidden_outputs(body_h: str, head_h: str, metrics_h: str) -> list[Any]:
        out: list[Any] = [head_h, metrics_h, body_h, "", gr.update(choices=[], value=None, visible=False), "", ""]
        out.append(gr.update(visible=False))
        for _ in range(MAX_RANKED_SLOTS):
            out.extend([gr.update(visible=False), "", gr.update(visible=False)])
        out.extend([[], gr.update(visible=False), gr.update(choices=[], value=None), "", "", gr.update(visible=False)])
        return out

    def _build_diagnostics_bundle(rate_sel: Any = None, sec_sel: Any = None, force_profile: bool = False) -> list[Any]:
        with _STATE_LOCK:
            m_raw = str(_NR_STATE.get("nr_model_name", "")).strip()
            sr_d = int(_NR_STATE.get("nr_sr", 32000) or 32000)
            sev_d = int(_NR_STATE.get("nr_save_every", 5) or 5)
            tot_d = int(_NR_STATE.get("nr_total_epoch", 200) or 200)
            voc_d = str(_NR_STATE.get("nr_vocoder", "HiFi-GAN"))
            gn_d = str(_NR_STATE.get("nr_gpu_num", "0-1"))
            bs_d = int(_NR_STATE.get("nr_batch_size", 2) or 2)
            ext_log = str(_NR_STATE.get("nr_diag_log_input", "") or "").strip()
        m_name = m_raw or "Untitled Model"
        eff_bs = bs_d * max(1, len([x for x in gn_d.split("-") if x.strip()]))
        ratings = _nrd_feedback_load(m_raw)
        head_h = (
            f'<div class="nr-step-head"><span class="nr-info-glyph">⌖</span>'
            f'<div><div class="nr-step-title">Best Epoch Analyzer <span class="nr-mono-badge" style="margin-left:6px">Save Every {sev_d} Epochs</span></div>'
            f'<div class="nr-step-desc">Recommends a saved checkpoint from per-epoch mel loss statistics, GAN/gradient health, dataset audio measurements and your own listening tests.</div></div></div>'
        )
        try:
            zone = _nrd_run(m_raw, sev_d, tot_d, sr_d, ratings, ext_log, force_profile=force_profile)
        except Exception as exc:
            return _dg_hidden_outputs(_dg_note_html(f"Diagnostics could not read this model's training data: {exc}", "bad"), head_h, "")
        meta = zone.get("meta", {})

        metrics_h = (
            '<div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin-bottom:10px">'
            f'<div class="nr-metric-box"><div class="nr-metric-k">Active Model</div><div class="nr-metric-v">{html.escape(m_name)}</div></div>'
            f'<div class="nr-metric-box"><div class="nr-metric-k">Vocoder</div><div class="nr-metric-v">{html.escape(voc_d)}</div></div>'
            f'<div class="nr-metric-box"><div class="nr-metric-k">Sample Rate</div><div class="nr-metric-v">{sr_d} Hz</div></div>'
            f'<div class="nr-metric-box"><div class="nr-metric-k">Effective Batch</div><div class="nr-metric-v">{eff_bs}</div></div>'
            f'<div class="nr-metric-box"><div class="nr-metric-k">Epochs Completed</div><div class="nr-metric-v" style="color:#E51923">{int(zone.get("epochs_completed", 0))}</div></div>'
            f'<div class="nr-metric-box"><div class="nr-metric-k">Dataset</div><div class="nr-metric-v" style="font-size:13px">{html.escape(str(zone.get("dataset_summary", "—")))}</div></div>'
            '</div>'
        )
        src_bits = [
            "imported log" if meta.get("external") else f"{meta.get('event_files', 0)} TensorBoard file(s) · {meta.get('n_tags', 0)} tag(s)",
            f"{meta.get('stdout_epochs', 0)} epoch log line(s)",
            f"{meta.get('ckpts', 0)} checkpoint(s) on disk",
            f"mode: {zone.get('mode', 'none')}",
        ]
        src_h = f'<div style="font-family:JetBrains Mono,monospace;font-size:11.5px;color:#C89EA4;margin:8px 0">DATA SOURCES · {html.escape(" · ".join(src_bits))}</div>'

        if zone["confidence"] == "untrained":
            body_h = (
                src_h
                + '<div class="nr-info-box" style="padding:18px;text-align:center">'
                '<div style="font-family:Space Grotesk,sans-serif;font-size:18px;font-weight:700;color:#FDF7F7">Waiting for Training Data</div>'
                f'<div style="font-size:13.5px;color:#DFBFC3;margin-top:6px;line-height:1.55">{html.escape(str(zone["verdict_guidance"]))}</div></div>'
                + "".join(f'<div style="font-size:12.5px;color:#F59E0B;margin:4px 2px">⚠ {html.escape(str(w))}</div>' for w in zone.get("warnings", []))
            )
            return _dg_hidden_outputs(body_h, head_h, metrics_h)

        vk = str(zone.get("verdict", "sweet_spot"))
        vb_col = "#E51923" if vk == "overtrained" else ("rgba(245,158,11,0.75)" if vk == "undertrained" else "rgba(16,185,129,0.65)")
        vbg_col = "#24090D" if vk == "overtrained" else ("#1B1207" if vk == "undertrained" else "#081A14")
        parts: list[str] = [
            src_h,
            f'<div style="border:1px solid {vb_col};background:{vbg_col};border-radius:10px;padding:14px 16px;margin:10px 0">'
            f'<div style="font-family:Space Grotesk,sans-serif;font-size:17px;font-weight:700;color:#FDF7F7">{html.escape(str(zone["verdict_title"]))}</div>'
            f'<div style="font-size:13px;color:#DFBFC3;margin-top:3px">{html.escape(str(zone["verdict_guidance"]))}</div></div>',
        ]
        if zone.get("mode") == "limited":
            parts.append(_dg_note_html("Limited mode: no per-epoch loss curve was found, so only plateau length can be judged — overfitting cannot be detected. Check that logs/<model>/events.out.tfevents.* exists."))
        for c_msg in zone.get("conflicts", []):
            parts.append(_dg_note_html(c_msg))

        gauges: list[str] = []
        g_left = zone.get("gain_left_pct")
        i_fail, i_tot = int(zone.get("instability_failed", 0)), int(zone.get("instability_total", 0))
        if g_left is not None:
            gauges.append(
                f'<div class="nr-metric-box"><div style="display:flex;justify-content:space-between;font-size:12px;margin-bottom:6px">'
                f'<span style="color:#F59E0B;font-weight:600">Mel gain in last {zone.get("gain_window", 0)} epochs</span>'
                f'<span style="font-family:JetBrains Mono,monospace;color:#FDF7F7;font-weight:700">{g_left:.1f}% of total</span></div>'
                f'<div style="height:8px;background:#160709;border:1px solid #47161D;border-radius:3px;overflow:hidden"><div style="height:100%;width:{max(0.0, min(100.0, g_left)):.0f}%;background:#F59E0B"></div></div></div>'
            )
        if i_tot > 0:
            gauges.append(
                f'<div class="nr-metric-box"><div style="display:flex;justify-content:space-between;font-size:12px;margin-bottom:6px">'
                f'<span style="color:#FF5A62;font-weight:600">Instability checks failing</span>'
                f'<span style="font-family:JetBrains Mono,monospace;color:#FDF7F7;font-weight:700">{i_fail} of {i_tot}</span></div>'
                f'<div style="height:8px;background:#160709;border:1px solid #47161D;border-radius:3px;overflow:hidden"><div style="height:100%;width:{100.0 * i_fail / i_tot:.0f}%;background:#E51923"></div></div></div>'
            )
        if gauges:
            parts.append(_dg_grid(gauges, 2))

        bc = zone.get("best_checkpoint") or {}
        cand_badges = " ".join(
            f'<span class="nr-mono-badge" style="{"border-color:#E51923;color:#FDF7F7;background:#2A0D12;" if ep_c == zone["best_epoch"] else ""}">Epoch {ep_c}</span>'
            for ep_c in zone.get("candidate_epochs", [])[:10]
        )
        win_d = zone.get("window") or {}
        on_ep = zone.get("onset_epoch")
        mel_badge = ("smoothed mel " + _nrd_fmt(zone.get("best_mel"))) if zone.get("best_mel") is not None else "trainer lowest_value"
        reasons_h = "".join(f'<div style="font-size:12.5px;color:#DFBFC3;margin:2px 0">• {html.escape(str(r))}</div>' for r in zone.get("reasons", []))
        warns_h = "".join(f'<div style="font-size:12.5px;color:#F59E0B;margin:2px 0">⚠ {html.escape(str(w))}</div>' for w in zone.get("warnings", []))
        parts.append(
            '<div class="nr-subcard" style="margin-bottom:10px">'
            '<div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px;margin-bottom:10px">'
            '<div><div style="font-size:12.5px;font-weight:600;color:#FF5A63;text-transform:uppercase;letter-spacing:0.04em">Recommended Best Epoch</div>'
            '<div style="display:flex;align-items:baseline;gap:14px;flex-wrap:wrap;margin-top:2px">'
            f'<span style="font-family:Space Grotesk,sans-serif;font-size:28px;font-weight:700;color:#FDF7F7;line-height:1.15">Epoch {zone["best_epoch"]}</span>'
            f'<span class="nr-mono-badge" style="border-color:#E51923;color:#FDF7F7">{html.escape(mel_badge)}</span></div>'
            f'<div style="font-family:JetBrains Mono,monospace;font-size:12.5px;color:#DFBFC3;margin-top:4px">{html.escape(str(bc.get("name", "")))} · {"found on disk" if bc.get("exists") else "file not found on disk"}</div></div>'
            f'<div style="text-align:right"><div style="font-size:12px;color:#C89EA4;margin-bottom:5px">Equivalent checkpoints to audition</div><div>{cand_badges}</div></div></div>'
            '<div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px">'
            f'<div class="nr-zone-card"><div style="font-size:12.5px;font-weight:600;color:#F59E0B">Lowest Smoothed Mel</div><div style="font-family:JetBrains Mono,monospace;font-size:16px;font-weight:700;color:#FDF7F7;margin-top:4px">{_nrd_fmt(zone.get("min_mel"))}</div><div style="font-size:12.5px;color:#C89EA4;margin-top:4px">{("at epoch " + str(zone.get("min_mel_epoch"))) if zone.get("min_mel_epoch") else "per-epoch mel unavailable"}</div></div>'
            f'<div class="nr-zone-card nr-zone-sweet"><div style="font-size:12.5px;font-weight:600;color:#FDF7F7">Equivalent Window</div><div style="font-family:JetBrains Mono,monospace;font-size:16px;font-weight:700;color:#FDF7F7;margin-top:4px">e{win_d.get("min", "—")}–e{win_d.get("max", "—")}</div><div style="font-size:12.5px;color:#DFBFC3;margin-top:4px">Within measurement noise of the best.</div></div>'
            f'<div class="nr-zone-card"><div style="font-size:12.5px;font-weight:600;color:#FF2B35">Instability Onset</div><div style="font-family:JetBrains Mono,monospace;font-size:16px;font-weight:700;color:#FDF7F7;margin-top:4px">{("~e" + str(on_ep)) if on_ep else "None measured"}</div><div style="font-size:12.5px;color:#C89EA4;margin-top:4px">{"Mel began rising here." if on_ep else "No rebound detected in logged data."}</div></div>'
            '</div>'
            f'<div class="nr-metric-k" style="margin:12px 0 4px 0">Why this epoch</div>{reasons_h}{warns_h}</div>'
        )
        body_h = "".join(parts)

        cv = zone.get("curve")
        chart_h = ""
        if cv:
            chart_h = _nrd_chart_svg(
                "Mel loss per epoch" if not cv.get("limited") else "Trainer running-lowest loss (cumulative minimum — cannot show overfitting)",
                cv["epochs"], cv["raw"], cv["smooth"], best=zone["best_epoch"], win=zone.get("window"), onset=zone.get("onset_epoch"), cands=cv.get("cand_epochs"),
            )

        sec = zone.get("secondary") or {}
        if sec:
            sec_key = sec_sel if sec_sel in sec else next(iter(sec))
            sd_ = sec[sec_key]
            sec_upd: Any = gr.update(choices=[(NRD_LABELS.get(k, k), k) for k in sec], value=sec_key, visible=True)
            sec_chart_h = _nrd_chart_svg(NRD_LABELS.get(sec_key, sec_key), sd_["epochs"], sd_["raw"], sd_["smooth"], best=zone["best_epoch"], onset=zone.get("onset_epoch"), color="#F59E0B")
        else:
            sec_upd = gr.update(choices=[], value=None, visible=False)
            sec_chart_h = ""

        checks_h = ""
        if zone.get("checks"):
            checks_h += '<div class="nr-subhead">Instability Checks (measured)</div>' + _dg_grid([_dg_metric_box_html(ck["label"], ck["value"], ck["detail"], ck["status"]) for ck in zone["checks"]])
        if zone.get("metrics"):
            checks_h += '<div class="nr-subhead">Logged Metrics · smoothed value and tail trend</div>' + _dg_grid([_dg_metric_box_html(mb["label"], mb["value"], mb["detail"], mb["status"], mb["trend"]) for mb in zone["metrics"]])

        ranked = list(zone.get("ranked_checkpoints") or [])
        rk_out: list[Any] = []
        for slot_i in range(MAX_RANKED_SLOTS):
            if slot_i < len(ranked):
                rk = ranked[slot_i]
                mel_t = ("Mel " + format(float(rk["mel_loss"]), ".3f")) if rk.get("mel_loss") is not None else "Mel —"
                drift_t = ("%+.1f%% vs best" % float(rk["drift_pct"])) if rk.get("drift_pct") is not None else ""
                rk_html = (
                    '<div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap">'
                    f'<div><strong style="color:#FDF7F7;font-family:JetBrains Mono,monospace">#{slot_i + 1} · {html.escape(str(rk["checkpoint"]))}</strong>'
                    f'<div style="font-size:11.5px;color:#C89EA4">{html.escape(str(rk["tag"]))}{"" if rk.get("exists") else " · file not found on disk"}</div></div>'
                    f'<div style="font-family:JetBrains Mono,monospace;font-size:12px;color:#DFBFC3">{html.escape(mel_t)} · {html.escape(drift_t)}</div></div>'
                )
                rk_out.extend([gr.update(visible=True), rk_html, gr.update(visible=True, interactive=bool(rk.get("exists")), variant="primary" if rk.get("status") == "best" else "secondary")])
            else:
                rk_out.extend([gr.update(visible=False), "", gr.update(visible=False)])

        rate_eps = sorted({int(r["epoch"]) for r in ranked} | set(ratings) | set((cv or {}).get("cand_epochs", [])[-12:]))
        if rate_eps:
            try:
                want = int(rate_sel) if rate_sel not in (None, "") else int(zone["best_epoch"])
            except (TypeError, ValueError):
                want = int(zone["best_epoch"])
            rate_val = want if want in rate_eps else (int(zone["best_epoch"]) if int(zone["best_epoch"]) in rate_eps else rate_eps[0])
            rate_upd: Any = gr.update(choices=[(f"Epoch {e}", e) for e in rate_eps], value=rate_val)
            lbl_map = {"clean": "clean", "undertrained": "undertrained", "overtrained": "overtrained"}
            rate_h = ""
            if ratings:
                rate_h = (
                    '<div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:4px">' + " ".join(f'<span class="nr-mono-badge">e{e}: {lbl_map[r]}</span>' for e, r in sorted(ratings.items())) + '</div>'
                    '<div style="font-size:12px;color:#C89EA4;margin-top:6px">Ratings are saved with the model. \\'Overtrained\\' caps the recommendation below that epoch; \\'undertrained\\' forces it above.</div>'
                )
            listen_upd: Any = gr.update(visible=True)
        else:
            rate_upd = gr.update(choices=[], value=None)
            rate_h = ""
            listen_upd = gr.update(visible=False)

        ds_p = zone.get("dataset")
        ds_h = '<div class="nr-subhead">Dataset audio profile (measured from your sliced clips)</div>'
        reprofile_upd: Any = gr.update(visible=False)
        if ds_p and ds_p.get("ok"):
            q_col = {"good": "#10B981", "fair": "#F59E0B", "poor": "#FF2B35"}[ds_p["quality"]]
            ds_h += f'<div style="font-size:13px;color:#DFBFC3;margin-bottom:6px">Overall: <span style="color:{q_col};font-weight:700">{ds_p["quality"].upper()}</span> · {ds_p["bad"]} failing · {ds_p["watch"]} watch · {ds_p["analyzed"]} of {ds_p["clips"]} clips analyzed</div>'
            ds_h += _dg_grid([_dg_metric_box_html(ck["label"], ck["value"], ck["detail"], ck["status"]) for ck in ds_p["checks"]])
            if ds_p.get("outliers"):
                ds_h += (
                    f'<details style="margin:4px 0 8px 0"><summary style="cursor:pointer;color:#DFBFC3;font-size:12.5px">Mismatched / noisy clips ({len(ds_p["outliers"])} worst)</summary>'
                    + "".join(f'<div style="font-family:JetBrains Mono,monospace;font-size:12px;color:#DFBFC3;margin-top:4px">{html.escape(str(o["name"]))} · {o["dev_db"]} dB spectral deviation (z={o["z"]})</div>' for o in ds_p["outliers"])
                    + '</details>'
                )
            reprofile_upd = gr.update(visible=True)
        else:
            ds_msg = "No sliced dataset audio found (run Preprocess Dataset first)." if not (ds_p and ds_p.get("error")) else f"Dataset profile unavailable: {ds_p['error']}"
            ds_h += f'<div style="font-size:12.5px;color:#C89EA4">{html.escape(ds_msg)}</div>'

        out: list[Any] = [head_h, metrics_h, body_h, chart_h, sec_upd, sec_chart_h, checks_h, gr.update(visible=bool(ranked))]
        out.extend(rk_out)
        out.extend([ranked, listen_upd, rate_upd, rate_h, ds_h, reprofile_upd])
        return out

    def _clip_header_html(qi: int, c: dict[str, Any], pth_sel: str, idx_sel: str, idx_def: float, pitch_def: float, at_def: bool, sp_def: bool) -> str:
        cp_v = round(float(c.get("pitch", pitch_def)), 2)
        cp_str = f"+{cp_v:g}" if cp_v > 0 else f"{cp_v:g}"
        has_ovr = any([
            abs(cp_v - pitch_def) > 1e-6,
            abs(float(c.get("index_rate", idx_def)) - idx_def) > 1e-6,
            bool(c.get("model")) and str(c.get("model")) != pth_sel,
            bool(c.get("index")) and str(c.get("index")) != idx_sel,
            bool(c.get("autotune")) != at_def,
            bool(c.get("split_audio")) != sp_def,
        ])
        badge_lbl = "Custom Override" if has_ovr else "Following Step 3"
        return (
            f'<div style="display:flex;flex-wrap:wrap;align-items:center;gap:8px;padding:4px 0">'
            f'<strong style="color:#FDF7F7;font-size:14.5px">{qi + 1}. {html.escape(str(c.get("name", "clip")))}</strong>'
            f'<span class="nr-mono-badge">Pitch {cp_str} · Index {float(c.get("index_rate", idx_def)):.2f}</span>'
            f'<span class="nr-mono-badge">{html.escape(badge_lbl)}</span></div>'
        )

    def _samples_cli_md() -> str:
        with _STATE_LOCK:
            q_list = list(_NR_STATE.get("nr_sample_queue", []))
            pth_sel = str(_NR_STATE.get("nr_inf_pth", ""))
            idx_sel = str(_NR_STATE.get("nr_inf_idx", ""))
            f0_v = str(_NR_STATE.get("nr_def_f0", "rmvpe"))
            fmt_def = str(_NR_STATE.get("nr_def_fmt", "WAV"))
            idx_def = float(_NR_STATE.get("nr_def_idx_rate", 0.75))
            prot_def = float(_NR_STATE.get("nr_def_protect", 0.5))
            env_def = float(_NR_STATE.get("nr_def_vol_env", 1.0))
            sid_def = int(_NR_STATE.get("nr_def_sid", 0))
            emb_def = str(_NR_STATE.get("nr_def_emb", "contentvec"))
            pitch_def = float(_NR_STATE.get("nr_def_pitch", 0.0))
            at_def = bool(_NR_STATE.get("nr_def_autotune", False))
            pp_def = bool(_NR_STATE.get("nr_def_proposed", False))
            sp_def = bool(_NR_STATE.get("nr_def_split", False))
        first_clip = q_list[0] if q_list else None
        cli_pth = pth_sel or "logs/Model/Model.pth"
        cli_idx = idx_sel or "logs/Model/Model.index"
        cli_in = str(first_clip["path"]) if first_clip else "sample_input.wav"
        cli_pitch = f'{round(float(first_clip["pitch"]), 2):g}' if first_clip else f'{round(pitch_def, 2):g}'
        cli_idx_r = float(first_clip["index_rate"]) if first_clip else idx_def
        cli_prot = float(first_clip["protect"]) if first_clip else prot_def
        cli_env = float(first_clip["volume_envelope"]) if first_clip else env_def
        cli_at = bool(first_clip["autotune"]) if first_clip else at_def
        cli_sp = bool(first_clip["split_audio"]) if first_clip else sp_def
        cli_fmt = str(first_clip["format"] if first_clip else fmt_def).upper()
        cli_cmd = (" " + chr(92) + "\\n").join([
            "python core.py infer",
            f'  --pth_path "{cli_pth}"',
            f'  --index_path "{cli_idx}"',
            f'  --input_path "{cli_in}"',
            '  --output_path "assets/audios/converted/output.wav"',
            f'  --sid {sid_def} --f0_method {f0_v} --embedder_model {emb_def}',
            f'  --pitch {cli_pitch} --index_rate {cli_idx_r:.2f} --protect {cli_prot:g} --volume_envelope {cli_env:g}',
            f'  --f0_autotune {cli_at} --proposed_pitch {pp_def} --split_audio {cli_sp}',
            f'  --export_format {cli_fmt}',
        ])
        return f"\`\`\`bash\\n{cli_cmd}\\n\`\`\`"

    def _build_queue_and_saved_updates():
        with _STATE_LOCK:
            q_list = list(_NR_STATE.get("nr_sample_queue", []))
            s_list = list(_NR_STATE.get("nr_saved_samples", []))
            pth_sel = str(_NR_STATE.get("nr_inf_pth", ""))
            idx_sel = str(_NR_STATE.get("nr_inf_idx", ""))
            fmt_def = str(_NR_STATE.get("nr_def_fmt", "WAV"))
            idx_def = float(_NR_STATE.get("nr_def_idx_rate", 0.75))
            prot_def = float(_NR_STATE.get("nr_def_protect", 0.5))
            env_def = float(_NR_STATE.get("nr_def_vol_env", 1.0))
            pitch_def = float(_NR_STATE.get("nr_def_pitch", 0.0))
            at_def = bool(_NR_STATE.get("nr_def_autotune", False))
            sp_def = bool(_NR_STATE.get("nr_def_split", False))

        pths_all = _list_pth_files("")
        idxs_all = _list_index_files("")
        q_outs: list[Any] = []
        for qi in range(MAX_QUEUE_SLOTS):
            if qi < len(q_list):
                c = q_list[qi]
                src_abs = str(Path(now_dir) / str(c.get("path", "")))
                src_ok = src_abs if (c.get("path") and os.path.isfile(src_abs)) else None
                out_abs = str(c.get("converted_path") or "")
                out_ok = out_abs if (out_abs and os.path.isfile(out_abs)) else None
                cp_v = round(float(c.get("pitch", pitch_def)), 2)
                hdr_h = _clip_header_html(qi, c, pth_sel, idx_sel, idx_def, pitch_def, at_def, sp_def)
                c_mod = str(c.get("model") or "")
                c_idx = str(c.get("index") or "")
                q_outs.extend([
                    gr.update(visible=True),
                    hdr_h,
                    gr.update(value=src_ok),
                    gr.update(value=cp_v),
                    gr.update(value=cp_v),
                    gr.update(value=float(c.get("index_rate", idx_def))),
                    gr.update(choices=[""] + pths_all, value=c_mod if c_mod in ([""] + pths_all) else ""),
                    gr.update(choices=[""] + idxs_all, value=c_idx if c_idx in ([""] + idxs_all) else ""),
                    gr.update(value=str(c.get("format", fmt_def)).upper()),
                    gr.update(value=float(c.get("protect", prot_def))),
                    gr.update(value=float(c.get("volume_envelope", env_def))),
                    gr.update(value=bool(c.get("autotune", at_def))),
                    gr.update(value=bool(c.get("split_audio", sp_def))),
                    gr.update(value=out_ok, visible=bool(out_ok)),
                    gr.update(value=out_ok, visible=bool(out_ok)),
                ])
            else:
                q_outs.extend([
                    gr.update(visible=False),
                    "",
                    gr.update(value=None),
                    gr.update(value=0.0),
                    gr.update(value=0.0),
                    gr.update(value=0.75),
                    gr.update(value=""),
                    gr.update(value=""),
                    gr.update(value="WAV"),
                    gr.update(value=0.5),
                    gr.update(value=1.0),
                    gr.update(value=False),
                    gr.update(value=False),
                    gr.update(value=None, visible=False),
                    gr.update(value=None, visible=False),
                ])

        sav_outs: list[Any] = []
        for si in range(MAX_SAVED_SLOTS):
            if si < len(s_list):
                sv = s_list[si]
                sp_abs = str(sv.get("path") or "")
                sp_ok = sp_abs if (sp_abs and os.path.isfile(sp_abs)) else None
                sp_v = round(float(sv.get("pitch", 0.0)), 2)
                sp_s = f"+{sp_v:g}" if sp_v > 0 else f"{sp_v:g}"
                sh = (
                    f'<div style="font-family:JetBrains Mono,monospace;font-size:12.5px;color:#FDF7F7">{html.escape(str(sv.get("name", "sample.wav")))}</div>'
                    f'<div style="font-size:11.5px;color:#AD8288">{html.escape(str(sv.get("model", "")))} · Pitch {sp_s} · idx {float(sv.get("index_rate", 0.75)):.2f} · {html.escape(str(sv.get("created_at", "")))}</div>'
                )
                sav_outs.extend([
                    gr.update(visible=True),
                    sh,
                    gr.update(value=sp_ok),
                    gr.update(value=sp_ok, visible=bool(sp_ok)),
                ])
            else:
                sav_outs.extend([gr.update(visible=False), "", gr.update(value=None), gr.update(value=None, visible=False)])

        return _build_samples_summary_html(pth_sel, idx_sel), q_outs, sav_outs, _samples_cli_md()

    _queue_outputs_flat = []
    for _qi in range(MAX_QUEUE_SLOTS):
        _queue_outputs_flat.extend([
            clip_groups[_qi],
            clip_headers[_qi],
            clip_src_audios[_qi],
            clip_pitch_sl[_qi],
            clip_pitch_nm[_qi],
            clip_idx_rates[_qi],
            clip_mod_dds[_qi],
            clip_idx_dds[_qi],
            clip_fmt_dds[_qi],
            clip_prots[_qi],
            clip_envs[_qi],
            clip_ats[_qi],
            clip_sps[_qi],
            clip_out_audios[_qi],
            clip_out_dls[_qi],
        ])

    _saved_outputs_flat = []
    for _si in range(MAX_SAVED_SLOTS):
        _saved_outputs_flat.extend([
            sav_groups[_si],
            sav_headers[_si],
            sav_audios[_si],
            sav_dls[_si],
        ])

    def _pack_samples_response():
        sum_h, q_o, s_o, cli_m = _build_queue_and_saved_updates()
        return [sum_h, *q_o, *s_o, cli_m]

    _all_samples_view_outputs = [smp_summary_md, *_queue_outputs_flat, *_saved_outputs_flat, smp_cli_md]

    # --------------------------------------------------------------------------
    # TRAINING TAB EVENTS (STEPS 1-5)
    # --------------------------------------------------------------------------
    def _on_model_meta_change(m_name: str, sr_val: str, voc_val: str, cpu_val: float, gpu_val: str, bs_val: float, sev_val: float, tot_val: float, turbo_val: bool, ds_val: str, cut_val: str, ch_val: float, ov_val: float, tr_sil: bool, sil_ms: float, nf_val: bool, ln_val: bool, f0_val: str, emb_val: str, sil_f: float, sl_val: bool, sw_val: bool, pre_val: bool, fr_val: bool, cg_val: bool, ck_val: bool, cpre_val: bool, cg_in: str, cd_in: str, ia_val: str):
        with _STATE_LOCK:
            _NR_STATE["nr_model_name"] = m_name or ""
            _NR_STATE["nr_sr"] = str(sr_val or "32000")
            _NR_STATE["nr_vocoder"] = str(voc_val or "HiFi-GAN")
            _NR_STATE["nr_cpu_cores"] = int(cpu_val or 4)
            _NR_STATE["nr_gpu_num"] = str(gpu_val or "0-1")
            _NR_STATE["nr_dataset_path"] = str(ds_val or "")
            _NR_STATE["nr_batch_size"] = int(bs_val or 2)
            _NR_STATE["nr_save_every"] = int(sev_val or 5)
            _NR_STATE["nr_total_epoch"] = int(tot_val or 200)
            _NR_STATE["nr_turbo_training"] = bool(turbo_val)
            _NR_STATE["nr_custom_pre"] = bool(cpre_val)
            _NR_STATE["nr_custom_g"] = str(cg_in or "")
            _NR_STATE["nr_custom_d"] = str(cd_in or "")
            fp16_on = str(_NR_STATE.get("nr_precision", "fp16")).lower() == "fp16"
        _save_ui_state()
        safe_m = _safe_model_slug(m_name or "")
        ds_esc = str(ds_val or "<NO_DATASET_PATH_SET>")
        prep_cli = (
            f'\`\`\`bash\\npython core.py preprocess --model_name "{safe_m}" --dataset_path "{ds_esc}" --sample_rate {sr_val} '
            f'--cpu_cores {int(cpu_val or 4)} --cut_preprocess {cut_val} --chunk_len {float(ch_val):.1f} --overlap_len {float(ov_val):.2f} '
            f'--truncate_silence {bool(tr_sil)} --silence_duration_ms {int(sil_ms)} --process_effects {bool(nf_val)} --loudness_target -23 --normalization_mode {"post" if ln_val else "none"}\\n\`\`\`'
        )
        ext_cli = (
            f'\`\`\`bash\\npython core.py extract --model_name "{safe_m}" --f0_method {f0_val} --sample_rate {sr_val} '
            f'--cpu_cores {int(cpu_val or 4)} --gpu {gpu_val} --embedder_model {emb_val} --include_mutes {int(sil_f or 0)}\\n\`\`\`'
        )
        trn_cli = (
            f'\`\`\`bash\\npython core.py train --model_name "{safe_m}" --save_every_epoch {int(sev_val)} --save_only_latest {bool(sl_val)} '
            f'--save_every_weights {bool(sw_val)} --total_epoch {int(tot_val)} --sample_rate {sr_val} --batch_size {int(bs_val)} '
            f'--gpu {gpu_val} --vocoder "{voc_val}" --pretrained {bool(pre_val)} --custom_pretrained {bool(cpre_val)} '
            f'--cleanup {bool(fr_val)} --cache_data_in_gpu {bool(cg_val)} --checkpointing {bool(ck_val)} --fp16 {fp16_on}\\n'
            f'python core.py index --model_name "{safe_m}" --index_algorithm {ia_val}\\n\`\`\`'
        )
        return (
            _topbar_html(m_name, sr_val, voc_val, int(bs_val or 2), gpu_val, int(tot_val or 200)),
            _gpu_banner_html(gpu_val, int(bs_val or 2), str(sr_val), fp16_on),
            _gpu_info_lines(gpu_val),
            prep_cli,
            ext_cli,
            trn_cli,
        )

    _meta_inputs = [
        tr_model_name, tr_sr, tr_vocoder, tr_cpu_cores, tr_gpu_num,
        tr_batch_size, tr_save_every, tr_total_epoch, tr_turbo_chk,
        tr_ds_path, tr_cutting, tr_chunk_len, tr_overlap_len, tr_trunc_sil,
        tr_sil_ms, tr_noise_filter, tr_loud_norm, tr_f0, tr_emb, tr_silent_files,
        tr_save_latest, tr_save_weights, tr_pretrained, tr_fresh_cleanup,
        tr_cache_gpu, tr_checkpointing, tr_custom_pre, tr_cp_g_inp, tr_cp_d_inp, tr_index_algo,
    ]
    _meta_outputs = [topbar_md, tr_gpu_banner, tr_gpu_info, tr_prep_cli, tr_ext_cli, tr_trn_cli]
    for _comp in _meta_inputs:
        _comp.change(_on_model_meta_change, inputs=_meta_inputs, outputs=_meta_outputs)

    def _on_refresh_datasets(cur_val: str):
        _clear_fs_caches()
        dlist = _list_datasets()
        choices = list(dict.fromkeys(([cur_val] if cur_val else []) + dlist))
        pick = cur_val if cur_val in choices else (dlist[0] if dlist else None)
        if pick:
            with _STATE_LOCK:
                _NR_STATE["nr_dataset_path"] = pick
        msg = f'<div class="nr-info-box" style="margin-bottom:8px">Detected {len(dlist)} dataset folder(s) ready.</div>' if dlist else '<div class="nr-info-box" style="margin-bottom:8px">No dataset detected yet — type or upload clips below.</div>'
        return gr.update(choices=choices, value=pick), msg

    tr_ds_refresh_btn.click(_on_refresh_datasets, inputs=[tr_ds_path], outputs=[tr_ds_path, tr_ds_status_md])

    def _on_save_ds_upload(files: Any, model_name: str):
        if not files:
            return gr.update(), '<div class="nr-info-box" style="margin-bottom:8px">Select audio files to upload first.</div>'
        m_slug = _safe_model_slug(model_name or "CustomDataset")
        ds_dir = Path(now_dir) / "assets" / "datasets" / m_slug
        ds_dir.mkdir(parents=True, exist_ok=True)
        saved_n = 0
        for it in (files if isinstance(files, list) else [files]):
            fp = _extract_file_path(it)
            if fp and os.path.isfile(fp):
                shutil.copy2(fp, ds_dir / Path(fp).name)
                saved_n += 1
        _clear_fs_caches()
        with _STATE_LOCK:
            _NR_STATE["nr_dataset_path"] = str(ds_dir)
        _save_ui_state()
        dlist = _list_datasets()
        choices = list(dict.fromkeys([str(ds_dir)] + dlist))
        return gr.update(choices=choices, value=str(ds_dir)), f'<div class="nr-info-box" style="margin-bottom:8px;border-color:#10B981">✔ Saved {saved_n} audio clip(s) into {html.escape(str(ds_dir))}</div>'

    tr_ds_save_btn.click(_on_save_ds_upload, inputs=[tr_ds_files, tr_model_name], outputs=[tr_ds_path, tr_ds_status_md])

    def _on_toggle_custom_pre(val: bool):
        with _STATE_LOCK:
            _NR_STATE["nr_custom_pre"] = bool(val)
        return gr.update(visible=bool(val))

    tr_custom_pre.change(_on_toggle_custom_pre, inputs=[tr_custom_pre], outputs=[tr_cp_grp])

    def _on_upload_custom_g(file_obj: Any):
        fp = _extract_file_path(file_obj)
        if not fp or not os.path.isfile(fp):
            return gr.update()
        cdir = Path(now_dir) / "rvc" / "models" / "pretraineds" / "custom"
        cdir.mkdir(parents=True, exist_ok=True)
        dst = cdir / Path(fp).name
        shutil.copy2(fp, dst)
        rel = str(dst.relative_to(now_dir))
        with _STATE_LOCK:
            _NR_STATE["nr_custom_g"] = rel
        _save_ui_state()
        return rel

    def _on_upload_custom_d(file_obj: Any):
        fp = _extract_file_path(file_obj)
        if not fp or not os.path.isfile(fp):
            return gr.update()
        cdir = Path(now_dir) / "rvc" / "models" / "pretraineds" / "custom"
        cdir.mkdir(parents=True, exist_ok=True)
        dst = cdir / Path(fp).name
        shutil.copy2(fp, dst)
        rel = str(dst.relative_to(now_dir))
        with _STATE_LOCK:
            _NR_STATE["nr_custom_d"] = rel
        _save_ui_state()
        return rel

    def _on_custom_g_text(g_val: str, d_cur: str):
        if g_val and not str(d_cur or "").strip():
            inferred_d = _infer_matching_d_url(g_val)
            if inferred_d:
                with _STATE_LOCK:
                    _NR_STATE["nr_custom_d"] = inferred_d
                return inferred_d
        return gr.update()

    tr_cp_g_up.upload(_on_upload_custom_g, inputs=[tr_cp_g_up], outputs=[tr_cp_g_inp])
    tr_cp_d_up.upload(_on_upload_custom_d, inputs=[tr_cp_d_up], outputs=[tr_cp_d_inp])
    tr_cp_g_inp.change(_on_custom_g_text, inputs=[tr_cp_g_inp, tr_cp_d_inp], outputs=[tr_cp_d_inp])

    def _on_run_preprocess(m_name: str, ds_val: str, sr_val: str, cpu_val: float, cut_val: str, ch_val: float, ov_val: float, tr_sil: bool, sil_ms: float, nf_val: bool, ln_val: bool):
        if not (m_name or "").strip():
            return _progress_html("preprocess", ""), "✖ Enter a Model Name in Step 1 before preprocessing."
        if not (ds_val or "").strip():
            return _progress_html("preprocess", m_name), "✖ Enter or select a Dataset Path in Step 2 first."
        msg = _start_core_task_bg(
            "preprocess",
            "run_preprocess_script",
            m_name.strip(),
            {
                "model_name": m_name.strip(),
                "dataset_path": ds_val.strip(),
                "sample_rate": int(sr_val or 32000),
                "cpu_cores": int(cpu_val or 4),
                "cut_preprocess": str(cut_val or "Automatic"),
                "process_effects": bool(nf_val),
                "noise_reduction": bool(nf_val),
                "noise_reduction_strength": 0.5,
                "chunk_len": float(ch_val or 3.0),
                "overlap_len": float(ov_val or 0.3),
                "normalization_mode": "post" if ln_val else "none",
                "truncate_silence": bool(tr_sil),
                "silence_duration_ms": int(sil_ms or 500),
            },
            "nr_prep_log",
            "Preprocess Complete",
            f"Preprocessed dataset for {m_name.strip()}.",
        )
        with _STATE_LOCK:
            _NR_STATE["nr_prep_log"] = msg
        return _progress_html("preprocess", m_name.strip()), msg

    tr_prep_btn.click(
        _on_run_preprocess,
        inputs=[tr_model_name, tr_ds_path, tr_sr, tr_cpu_cores, tr_cutting, tr_chunk_len, tr_overlap_len, tr_trunc_sil, tr_sil_ms, tr_noise_filter, tr_loud_norm],
        outputs=[tr_prep_prog, tr_prep_log],
    )

    def _on_run_extract(m_name: str, f0_val: str, sr_val: str, cpu_val: float, gpu_val: str, emb_val: str, sil_f: float):
        if not (m_name or "").strip():
            return _progress_html("extract", ""), "✖ Enter a Model Name in Step 1 first."
        msg = _start_core_task_bg(
            "extract",
            "run_extract_script",
            m_name.strip(),
            {
                "f0_method": str(f0_val or "rmvpe"),
                "hop_length": 128,
                "sample_rate": int(sr_val or 32000),
                "cpu_cores": int(cpu_val or 4),
                "gpu": str(gpu_val or "0-1"),
                "model_name": m_name.strip(),
                "embedder_model": str(emb_val or "contentvec"),
                "embedder_model_custom": None,
                "include_mutes": int(sil_f or 0),
            },
            "nr_ext_log",
            "Feature Extraction Complete",
            f"Extracted pitch and speaker embeddings for {m_name.strip()}.",
        )
        with _STATE_LOCK:
            _NR_STATE["nr_ext_log"] = msg
        return _progress_html("extract", m_name.strip()), msg

    tr_ext_btn.click(
        _on_run_extract,
        inputs=[tr_model_name, tr_f0, tr_sr, tr_cpu_cores, tr_gpu_num, tr_emb, tr_silent_files],
        outputs=[tr_ext_prog, tr_ext_log],
    )

    def _on_start_training(m_name: str, sr_val: str, voc_val: str, bs_val: float, sev_val: float, tot_val: float, gpu_val: str, pre_val: bool, cpre_val: bool, cg_in: str, cd_in: str, sl_val: bool, sw_val: bool, fr_val: bool, cg_val: bool, ck_val: bool, shut_val: bool, ia_val: str, turbo_val: bool, terms_ok: bool):
        if not terms_ok:
            return "", "✖ Check 'I agree to the terms of use' before starting training."
        if not (m_name or "").strip():
            return "", "✖ Enter a Model Name in Step 1 before starting training."
        with _STATE_LOCK:
            _NR_STATE["nr_turbo_training"] = bool(turbo_val)
            _NR_STATE["nr_batch_size"] = int(bs_val or 2)
            _NR_STATE["nr_save_every"] = int(sev_val or 5)
            _NR_STATE["nr_total_epoch"] = int(tot_val or 200)
            _NR_STATE["nr_shutdown_after_finish"] = bool(shut_val)
        msg = _start_training_bg(
            m_name.strip(),
            {
                "model_name": m_name.strip(),
                "save_every_epoch": int(sev_val or 5),
                "save_only_latest": bool(sl_val),
                "save_every_weights": bool(sw_val),
                "total_epoch": int(tot_val or 200),
                "sample_rate": int(sr_val or 32000),
                "batch_size": int(bs_val or 2),
                "gpu": str(gpu_val or "0-1"),
                "overtraining_detector": False,
                "overtraining_threshold": 50,
                "pretrained": bool(pre_val),
                "custom_pretrained": bool(cpre_val),
                "g_pretrained_path": str(cg_in or "").strip(),
                "d_pretrained_path": str(cd_in or "").strip(),
                "cleanup": bool(fr_val),
                "cache_data_in_gpu": bool(cg_val),
                "index_algorithm": str(ia_val or "Auto"),
                "vocoder": str(voc_val or "HiFi-GAN"),
                "checkpointing": bool(ck_val),
            },
        )
        if bool(shut_val) and not msg.startswith("✖"):
            msg += "\\nNote: Shutdown After Finish toggle recorded safely in state."
        with _STATE_LOCK:
            _NR_STATE["nr_trn_log"] = msg
        _save_ui_state()
        return _compute_live_training_html(m_name.strip(), int(tot_val or 200), int(sev_val or 5)), msg

    tr_start_btn.click(
        _on_start_training,
        inputs=[
            tr_model_name, tr_sr, tr_vocoder, tr_batch_size, tr_save_every, tr_total_epoch,
            tr_gpu_num, tr_pretrained, tr_custom_pre, tr_cp_g_inp, tr_cp_d_inp,
            tr_save_latest, tr_save_weights, tr_fresh_cleanup, tr_cache_gpu, tr_checkpointing,
            tr_shutdown, tr_index_algo, tr_turbo_chk, tr_terms,
        ],
        outputs=[tr_trn_eta_html, tr_trn_log],
    )

    def _on_stop_training(m_name: str, tot_val: float, sev_val: float):
        msg = _stop_training(m_name.strip() or "UnnamedModel")
        with _STATE_LOCK:
            _NR_STATE["nr_trn_log"] = msg
        return _compute_live_training_html(m_name.strip(), int(tot_val or 200), int(sev_val or 5)), msg

    tr_stop_btn.click(_on_stop_training, inputs=[tr_model_name, tr_total_epoch, tr_save_every], outputs=[tr_trn_eta_html, tr_trn_log])

    def _on_gen_index(m_name: str, ia_val: str):
        if not (m_name or "").strip():
            return _progress_html("index", ""), "✖ Enter a Model Name in Step 1 first."
        msg = _start_core_task_bg(
            "index",
            "run_index_script",
            m_name.strip(),
            {"model_name": m_name.strip(), "index_algorithm": str(ia_val or "Auto")},
            "nr_trn_log",
            "Index Generated",
            f"Built .index retrieval file for {m_name.strip()}.",
        )
        with _STATE_LOCK:
            _NR_STATE["nr_trn_log"] = msg
        return _progress_html("index", m_name.strip()), msg

    tr_idx_btn.click(_on_gen_index, inputs=[tr_model_name, tr_index_algo], outputs=[tr_idx_prog, tr_trn_log])

    def _on_refresh_exports(cur_p: str, cur_i: str):
        _clear_fs_caches()
        pths = _list_pth_files("")
        idxs = _list_index_files("")
        p_pick = cur_p if cur_p in pths else (pths[-1] if pths else None)
        i_pick = cur_i if cur_i in idxs else (_match_index(p_pick or "", idxs) or (idxs[0] if idxs else None))
        p_abs = str(Path(now_dir) / p_pick) if (p_pick and (Path(now_dir) / p_pick).is_file()) else None
        i_abs = str(Path(now_dir) / i_pick) if (i_pick and (Path(now_dir) / i_pick).is_file()) else None
        return (
            gr.update(choices=pths, value=p_pick),
            gr.update(choices=idxs, value=i_pick),
            gr.update(value=p_abs, visible=bool(p_abs)),
            gr.update(value=i_abs, visible=bool(i_abs)),
        )

    tr_exp_ref_btn.click(_on_refresh_exports, inputs=[tr_exp_pth, tr_exp_idx], outputs=[tr_exp_pth, tr_exp_idx, tr_exp_dl_pth, tr_exp_dl_idx])
    tr_exp_pth.change(_on_refresh_exports, inputs=[tr_exp_pth, tr_exp_idx], outputs=[tr_exp_pth, tr_exp_idx, tr_exp_dl_pth, tr_exp_dl_idx])
    tr_exp_idx.change(_on_refresh_exports, inputs=[tr_exp_pth, tr_exp_idx], outputs=[tr_exp_pth, tr_exp_idx, tr_exp_dl_pth, tr_exp_dl_idx])

    def _on_rescue_pth(m_name: str, sr_val: str, voc_val: str):
        raw_mn = (m_name or "").strip() or "UnnamedModel"
        safe_mn = _safe_model_slug(raw_mn)
        m_dir = Path(now_dir) / "logs" / raw_mn
        if not m_dir.is_dir():
            m_dir = Path(now_dir) / "logs" / safe_mn
        if not m_dir.is_dir():
            return "✖ No model folder found in logs/ yet.", gr.update(), gr.update(), gr.update(), gr.update()
        g_cands = sorted([p for p in m_dir.glob("G_*.pth") if p.is_file() and p.stat().st_size > 1024], key=lambda p: p.stat().st_mtime, reverse=True)
        if not g_cands:
            return f"✖ No generator G_*.pth checkpoint found in logs/{m_dir.name}.", gr.update(), gr.update(), gr.update(), gr.update()
        g_best = g_cands[0]
        try:
            import torch
            import types as _types
            from rvc.train.process.extract_model import extract_model
            ckpt = torch.load(str(g_best), map_location="cpu", weights_only=False)
            ep_num = int(ckpt.get("iteration") or ckpt.get("epoch") or 1)
            stp_m = re.search(r"(\\d+)$", g_best.stem)
            stp_num = int(ckpt.get("step") or (stp_m.group(1) if stp_m else 0))
            out_pth = m_dir / f"{m_dir.name}_{ep_num}e_rescued.pth"
            cfg_p = m_dir / "config.json"
            def _to_ns(o):
                if isinstance(o, dict):
                    return _types.SimpleNamespace(**{k: _to_ns(v) for k, v in o.items()})
                return [_to_ns(x) for x in o] if isinstance(o, list) else o
            hps_obj = _to_ns(json.loads(cfg_p.read_text(encoding="utf-8"))) if cfg_p.is_file() else None
            if not out_pth.is_file() and isinstance(ckpt, dict) and "model" in ckpt:
                sig = inspect.signature(extract_model)
                pool = {"ckpt": ckpt["model"], "sr": int(sr_val or 32000), "name": str(m_dir.name), "model_path": str(out_pth), "epoch": ep_num, "step": stp_num, "hps": hps_obj, "vocoder": str(voc_val or "HiFi-GAN"), "version": str(ckpt.get("version") or "v2")}
                call_kw = pool if any(p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()) else {k: v for k, v in pool.items() if k in sig.parameters}
                extract_model(**call_kw)
            _clear_fs_caches()
            ep_res, ei_res, edp, edi = _on_refresh_exports(str(out_pth.relative_to(now_dir)), "")
            return f"✔ Exported rescued .pth checkpoint: {out_pth.name}", ep_res, ei_res, edp, edi
        except Exception as exc:
            return f"✖ Rescue failed: {exc}", gr.update(), gr.update(), gr.update(), gr.update()

    tr_rescue_btn.click(_on_rescue_pth, inputs=[tr_model_name, tr_sr, tr_vocoder], outputs=[tr_trn_log, tr_exp_pth, tr_exp_idx, tr_exp_dl_pth, tr_exp_dl_idx])

    # --------------------------------------------------------------------------
    # MODELS TAB EVENTS
    # --------------------------------------------------------------------------
    def _on_dl_model_url(url_in: str):
        u = str(url_in or "").strip()
        if not u:
            return "✖ Enter a Hugging Face, Pixeldrain, Google Drive, or ZIP URL first.", gr.update(), gr.update(), gr.update(), gr.update(), gr.update(), gr.update()
        rc, msg = _run_core_sync("run_download_script", {"model_link": u})
        _clear_fs_caches()
        if rc == 0:
            with _STATE_LOCK:
                ml = list(_NR_STATE.get("nr_manifest", []))
                ml.append({"id": f"dl-{int(time.time())}", "name": Path(urllib.parse.urlsplit(u).path).name or "Model", "category": "voice", "url": u})
                _NR_STATE["nr_manifest"] = ml
                _NR_STATE["nr_dl_log"] = msg
            _save_ui_state()
        pths = _list_pth_files("")
        idxs = _list_index_files("")
        last_p = pths[-1] if pths else None
        match_i = _match_index(last_p or "", idxs) if last_p else ""
        return (
            msg,
            _render_manifest_html(),
            gr.update(choices=pths, value=last_p),
            gr.update(choices=pths, value=last_p),
            gr.update(choices=[""] + idxs, value=match_i),
            gr.update(choices=[""] + pths, value=last_p or ""),
            gr.update(choices=[""] + idxs, value=match_i),
        )

    md_dl_btn.click(_on_dl_model_url, inputs=[md_url], outputs=[md_dl_log, md_manifest_html, md_insp_sel, smp_pth_dd, smp_idx_dd, tts_pth, tts_idx])

    def _on_upload_local_models(files: Any):
        if not files:
            return "Select one or more .pth, .index, or .zip files first.", gr.update(), gr.update(), gr.update(), gr.update(), gr.update(), gr.update()
        saved_msgs: list[str] = []
        last_rel = ""
        up_dir = Path(now_dir) / "logs" / "downloads"
        up_dir.mkdir(parents=True, exist_ok=True)
        for it in (files if isinstance(files, list) else [files]):
            fp = _extract_file_path(it)
            if not fp or not os.path.isfile(fp):
                continue
            fn = Path(fp).name
            ext = fn.lower().rsplit(".", 1)[-1] if "." in fn else ""
            if ext == "zip":
                stem_d = up_dir / re.sub(r"[^A-Za-z0-9_.-]+", "_", Path(fn).stem)
                stem_d.mkdir(parents=True, exist_ok=True)
                with zipfile.ZipFile(fp, "r") as zf:
                    for mem in zf.namelist():
                        if not mem.endswith("/") and Path(mem).name.lower().endswith((".pth", ".index")):
                            dst = stem_d / Path(mem).name
                            dst.write_bytes(zf.read(mem))
                            last_rel = str(dst.relative_to(now_dir))
                saved_msgs.append(f"✔ Extracted {fn} -> logs/downloads/{stem_d.name}")
            elif ext in ("pth", "index"):
                dst = up_dir / fn
                shutil.copy2(fp, dst)
                if ext == "pth":
                    if not _is_valid_torch_file(dst, min_bytes=1024):
                        saved_msgs.append(f"✖ {fn} failed PyTorch header validation.")
                        dst.unlink(missing_ok=True)
                        continue
                    last_rel = str(dst.relative_to(now_dir))
                saved_msgs.append(f"✔ Saved {fn} -> logs/downloads/{fn}")
        _clear_fs_caches()
        pths = _list_pth_files("")
        idxs = _list_index_files("")
        pick_p = last_rel if last_rel in pths else (pths[-1] if pths else None)
        match_i = _match_index(pick_p or "", idxs) if pick_p else ""
        return (
            "\\n".join(saved_msgs) or "No supported .pth/.index/.zip files uploaded.",
            _render_manifest_html(),
            gr.update(choices=pths, value=pick_p),
            gr.update(choices=pths, value=pick_p),
            gr.update(choices=[""] + idxs, value=match_i),
            gr.update(choices=[""] + pths, value=pick_p or ""),
            gr.update(choices=[""] + idxs, value=match_i),
        )

    md_up_btn.click(_on_upload_local_models, inputs=[md_up_files], outputs=[md_up_log, md_manifest_html, md_insp_sel, smp_pth_dd, smp_idx_dd, tts_pth, tts_idx])
    md_insp_sel.change(_inspect_selected_pth, inputs=[md_insp_sel], outputs=[md_insp_html])
    md_insp_ref_btn.click(lambda p: (gr.update(choices=_list_pth_files("")), _inspect_selected_pth(p)), inputs=[md_insp_sel], outputs=[md_insp_sel, md_insp_html])

    def _on_pre_arch_change(arch_val: str):
        return gr.update(visible=(arch_val == "Custom URL / HF Repo / ZIP"))

    md_pre_arch.change(_on_pre_arch_change, inputs=[md_pre_arch], outputs=[md_pre_custom_grp])

    def _on_pre_g_change(g_u: str, d_cur: str):
        if g_u and not str(d_cur or "").strip():
            inf_d = _infer_matching_d_url(g_u)
            if inf_d:
                return inf_d
        return gr.update()

    md_pre_g_url.change(_on_pre_g_change, inputs=[md_pre_g_url, md_pre_d_url], outputs=[md_pre_d_url])

    def _on_dl_pretrained(arch_val: str, sr_val: str, g_url: str, d_url: str):
        cdir = Path(now_dir) / "rvc" / "models" / "pretraineds" / "custom"
        use_c = arch_val == "Custom URL / HF Repo / ZIP"
        msg = _start_pretrain_download_bg({
            "cdir": str(cdir),
            "use_custom": use_c,
            "pre_arch": arch_val,
            "pre_sr": sr_val,
            "g_val": str(g_url or "").strip(),
            "d_val": str(d_url or "").strip(),
            "label": "custom pretrains" if use_c else f"{arch_val} ({sr_val})",
        })
        with _STATE_LOCK:
            _NR_STATE["nr_pre_log_text"] = msg
        return _progress_html("pretrained", "pretrained weights"), msg

    md_pre_btn.click(_on_dl_pretrained, inputs=[md_pre_arch, md_pre_sr, md_pre_g_url, md_pre_d_url], outputs=[md_pre_prog, md_pre_log])

    # --------------------------------------------------------------------------
    # SAMPLES TAB EVENTS (ZERO-FLICKER PERSISTENT QUEUE)
    # --------------------------------------------------------------------------
    def _make_clip_dict(name_s: str, rel_path: str, prefix: str = "clip") -> dict[str, Any]:
        with _STATE_LOCK:
            return {
                "id": _next_clip_id(prefix),
                "name": name_s,
                "path": rel_path,
                "pitch": round(float(_NR_STATE.get("nr_def_pitch", 0.0)), 2),
                "index_rate": float(_NR_STATE.get("nr_def_idx_rate", 0.75)),
                "protect": float(_NR_STATE.get("nr_def_protect", 0.5)),
                "volume_envelope": float(_NR_STATE.get("nr_def_vol_env", 1.0)),
                "autotune": bool(_NR_STATE.get("nr_def_autotune", False)),
                "proposed_pitch": bool(_NR_STATE.get("nr_def_proposed", False)),
                "split_audio": bool(_NR_STATE.get("nr_def_split", False)),
                "format": str(_NR_STATE.get("nr_def_fmt", "WAV")).upper(),
                "model": "",
                "index": "",
                "converted_path": "",
            }

    def _on_smp_model_change(pth_s: str, idx_s: str):
        p_clean = str(pth_s or "").strip()
        idxs = _list_index_files("")
        i_clean = str(idx_s or "").strip()
        if p_clean and not i_clean:
            i_clean = _match_index(p_clean, idxs)
        with _STATE_LOCK:
            _NR_STATE["nr_inf_pth"] = p_clean
            _NR_STATE["nr_inf_idx"] = i_clean
        _save_ui_state()
        return gr.update(value=i_clean if i_clean in ([""] + idxs) else ""), _build_samples_summary_html(p_clean, i_clean), _samples_cli_md()

    def _on_smp_idx_change(idx_s: str, pth_s: str):
        i_clean = str(idx_s or "").strip()
        p_clean = str(pth_s or "").strip()
        with _STATE_LOCK:
            _NR_STATE["nr_inf_idx"] = i_clean
        _save_ui_state()
        return _build_samples_summary_html(p_clean, i_clean), _samples_cli_md()

    smp_pth_dd.change(_on_smp_model_change, inputs=[smp_pth_dd, smp_idx_dd], outputs=[smp_idx_dd, smp_summary_md, smp_cli_md])
    smp_idx_dd.change(_on_smp_idx_change, inputs=[smp_idx_dd, smp_pth_dd], outputs=[smp_summary_md, smp_cli_md])

    def _on_smp_refresh_models(cur_p: str, cur_i: str):
        _clear_fs_caches()
        pths = _list_pth_files("")
        idxs = _list_index_files("")
        p_pick = cur_p if cur_p in pths else (pths[-1] if pths else None)
        i_pick = cur_i if cur_i in idxs else (_match_index(p_pick or "", idxs) if p_pick else "")
        with _STATE_LOCK:
            _NR_STATE["nr_inf_pth"] = p_pick or ""
            _NR_STATE["nr_inf_idx"] = i_pick or ""
        return gr.update(choices=pths, value=p_pick), gr.update(choices=[""] + idxs, value=i_pick or ""), _build_samples_summary_html(p_pick or "", i_pick or ""), _samples_cli_md()

    smp_refresh_models_btn.click(_on_smp_refresh_models, inputs=[smp_pth_dd, smp_idx_dd], outputs=[smp_pth_dd, smp_idx_dd, smp_summary_md, smp_cli_md])

    def _on_smp_unload():
        with _STATE_LOCK:
            _NR_STATE["nr_inf_pth"] = ""
            _NR_STATE["nr_inf_idx"] = ""
        _save_ui_state()
        return None, "", _build_samples_summary_html("", ""), _samples_cli_md()

    smp_unload_btn.click(_on_smp_unload, outputs=[smp_pth_dd, smp_idx_dd, smp_summary_md, smp_cli_md])

    smp_mode_rad.change(
        lambda m: (gr.update(visible=(m == "Audio Files")), gr.update(visible=(m == "Batch"))),
        inputs=[smp_mode_rad],
        outputs=[smp_files_mode_grp, smp_batch_mode_grp],
    )

    def _on_smp_upload_files(files: Any):
        if not files:
            return [None, *_pack_samples_response()]
        in_dir = Path(now_dir) / "assets" / "audios"
        in_dir.mkdir(parents=True, exist_ok=True)
        with _STATE_LOCK:
            existing_paths = {c["path"] for c in _NR_STATE.get("nr_sample_queue", [])}
        for it in (files if isinstance(files, list) else [files]):
            fp = _extract_file_path(it)
            if not fp or not os.path.isfile(fp):
                continue
            fn = Path(fp).name
            dst = in_dir / fn
            if os.path.abspath(fp) != os.path.abspath(dst):
                shutil.copy2(fp, dst)
            rel = str(dst.relative_to(now_dir))
            if rel not in existing_paths and len(_NR_STATE.get("nr_sample_queue", [])) < MAX_QUEUE_SLOTS:
                clip = _make_clip_dict(fn, rel, "up")
                with _STATE_LOCK:
                    _NR_STATE["nr_sample_queue"].append(clip)
                existing_paths.add(rel)
        _clear_fs_caches()
        _save_ui_state()
        return [None, *_pack_samples_response()]

    smp_up_files.upload(_on_smp_upload_files, inputs=[smp_up_files], outputs=[smp_up_files, *_all_samples_view_outputs])

    def _on_smp_add_url(raw_u: str):
        val = str(raw_u or "").strip()
        if not val:
            return ["", *_pack_samples_response()]
        in_dir = Path(now_dir) / "assets" / "audios"
        in_dir.mkdir(parents=True, exist_ok=True)
        rel = ""
        fn = "imported_clip.wav"
        if val.startswith(("http://", "https://")):
            fn = urllib.parse.unquote(Path(urllib.parse.urlsplit(val).path).name) or f"clip_{int(time.time())}.wav"
            dst = in_dir / fn
            try:
                urllib.request.urlretrieve(val, dst)
                rel = str(dst.relative_to(now_dir))
            except Exception:
                rel = ""
        else:
            p_cand = Path(val) if os.path.isabs(val) else (Path(now_dir) / val)
            if p_cand.is_file():
                fn = p_cand.name
                dst = in_dir / fn
                if p_cand.resolve() != dst.resolve():
                    shutil.copy2(p_cand, dst)
                rel = str(dst.relative_to(now_dir))
        if rel:
            with _STATE_LOCK:
                existing_paths = {c["path"] for c in _NR_STATE.get("nr_sample_queue", [])}
                if rel not in existing_paths and len(_NR_STATE["nr_sample_queue"]) < MAX_QUEUE_SLOTS:
                    _NR_STATE["nr_sample_queue"].append(_make_clip_dict(fn, rel, "url"))
            _clear_fs_caches()
            _save_ui_state()
        return ["", *_pack_samples_response()]

    smp_url_btn.click(_on_smp_add_url, inputs=[smp_url_inp], outputs=[smp_url_inp, *_all_samples_view_outputs])

    def _on_smp_add_lib(rel_p: str):
        rel = str(rel_p or "").strip()
        if rel and (Path(now_dir) / rel).is_file():
            with _STATE_LOCK:
                existing_paths = {c["path"] for c in _NR_STATE.get("nr_sample_queue", [])}
                if rel not in existing_paths and len(_NR_STATE["nr_sample_queue"]) < MAX_QUEUE_SLOTS:
                    _NR_STATE["nr_sample_queue"].append(_make_clip_dict(Path(rel).name, rel, "lib"))
            _save_ui_state()
        return _pack_samples_response()

    smp_lib_add_btn.click(_on_smp_add_lib, inputs=[smp_lib_dd], outputs=_all_samples_view_outputs)

    def _on_smp_add_batch(folder_in: str):
        f_str = str(folder_in or "").strip()
        f_p = Path(f_str) if os.path.isabs(f_str) else (Path(now_dir) / f_str)
        if f_p.is_dir():
            exts = (".wav", ".mp3", ".flac", ".ogg", ".m4a")
            with _STATE_LOCK:
                existing_paths = {c["path"] for c in _NR_STATE.get("nr_sample_queue", [])}
                for fp in sorted(f_p.iterdir()):
                    if fp.is_file() and fp.suffix.lower() in exts:
                        rel = str(fp.relative_to(now_dir)) if str(fp).startswith(now_dir) else str(fp)
                        if rel not in existing_paths and len(_NR_STATE["nr_sample_queue"]) < MAX_QUEUE_SLOTS:
                            _NR_STATE["nr_sample_queue"].append(_make_clip_dict(fp.name, rel, "bat"))
                            existing_paths.add(rel)
            _save_ui_state()
        return _pack_samples_response()

    smp_batch_btn.click(_on_smp_add_batch, inputs=[smp_batch_dir], outputs=_all_samples_view_outputs)

    def _on_smp_add_fs_one(fs_id: str):
        item = next((x for x in FREE_SAMPLES_CATALOG if x["id"] == fs_id), FREE_SAMPLES_CATALOG[0])
        loc = _ensure_free_wav(item)
        if loc.is_file():
            rel = str(loc.relative_to(now_dir))
            with _STATE_LOCK:
                existing_paths = {c["path"] for c in _NR_STATE.get("nr_sample_queue", [])}
                if rel not in existing_paths and len(_NR_STATE["nr_sample_queue"]) < MAX_QUEUE_SLOTS:
                    _NR_STATE["nr_sample_queue"].append(_make_clip_dict(item["fileName"], rel, f"fs-{item['id']}"))
            _save_ui_state()
        return _pack_samples_response()

    def _on_smp_add_fs_all():
        with _STATE_LOCK:
            existing_paths = {c["path"] for c in _NR_STATE.get("nr_sample_queue", [])}
        for item in FREE_SAMPLES_CATALOG:
            loc = _ensure_free_wav(item)
            if loc.is_file():
                rel = str(loc.relative_to(now_dir))
                if rel not in existing_paths and len(_NR_STATE["nr_sample_queue"]) < MAX_QUEUE_SLOTS:
                    with _STATE_LOCK:
                        _NR_STATE["nr_sample_queue"].append(_make_clip_dict(item["fileName"], rel, f"fs-{item['id']}"))
                    existing_paths.add(rel)
        _save_ui_state()
        return _pack_samples_response()

    smp_fs_add_one_btn.click(_on_smp_add_fs_one, inputs=[smp_fs_pick_dd], outputs=_all_samples_view_outputs)
    smp_fs_add_all_btn.click(_on_smp_add_fs_all, outputs=_all_samples_view_outputs)

    # Master Pitch Slider <-> Manual Number <-> Quick Presets (Loop-Free)
    def _set_master_pitch(val: float):
        v = round(max(-32.0, min(32.0, float(val or 0.0))), 2)
        with _STATE_LOCK:
            _NR_STATE["nr_def_pitch"] = v
            for c in _NR_STATE.get("nr_sample_queue", []):
                c["pitch"] = v
        _save_ui_state()
        res = _pack_samples_response()
        return [v, v, *res]

    smp_pitch_sl.input(lambda v: _set_master_pitch(v)[1:], inputs=[smp_pitch_sl], outputs=[smp_pitch_nm, *_all_samples_view_outputs])
    smp_pitch_nm.submit(lambda v: [_set_master_pitch(v)[0], *_set_master_pitch(v)[2:]], inputs=[smp_pitch_nm], outputs=[smp_pitch_sl, *_all_samples_view_outputs])
    smp_pitch_nm.blur(lambda v: [_set_master_pitch(v)[0], *_set_master_pitch(v)[2:]], inputs=[smp_pitch_nm], outputs=[smp_pitch_sl, *_all_samples_view_outputs])
    for _p_btn, _p_val in ((smp_p_m12, -12.0), (smp_p_m5, -5.0), (smp_p_0, 0.0), (smp_p_p5, 5.0), (smp_p_p12, 12.0)):
        _p_btn.click(lambda v=_p_val: _set_master_pitch(v), outputs=[smp_pitch_sl, smp_pitch_nm, *_all_samples_view_outputs])

    def _on_apply_proposed_master(pth_sel: str):
        with _STATE_LOCK:
            q_list = list(_NR_STATE.get("nr_sample_queue", []))
            p_cur = pth_sel or str(_NR_STATE.get("nr_inf_pth", ""))
        if not q_list:
            return gr.update(), gr.update(), '<div class="nr-info-box">Queue at least one audio clip in Step 2 first.</div>', *_pack_samples_response()
        target_hz = _estimate_dataset_target_f0(p_cur)
        fp_src = Path(now_dir) / str(q_list[0].get("path", ""))
        est = _estimate_proposed_pitch(str(fp_src), fp_src.stat().st_mtime if fp_src.is_file() else 0.0, target_hz)
        if not est.get("ok"):
            return gr.update(), gr.update(), '<div class="nr-info-box">Could not detect clear vocal F0 in the first queued clip.</div>', *_pack_samples_response()
        rec_st = float(est["recommended_semitones"])
        with _STATE_LOCK:
            _NR_STATE["nr_def_pitch"] = rec_st
            _NR_STATE["nr_def_proposed"] = True
            for c in _NR_STATE.get("nr_sample_queue", []):
                c["pitch"] = rec_st
                c["proposed_pitch"] = True
        _save_ui_state()
        msg_h = f'<div class="nr-info-box" style="border-color:#10B981">✔ Calibrated {rec_st:+.1f} st (input {est["detected_hz"]} Hz -> target {target_hz:.0f} Hz · {est["confidence"]}% conf)</div>'
        return rec_st, rec_st, msg_h, *_pack_samples_response()

    smp_pp_btn.click(_on_apply_proposed_master, inputs=[smp_pth_dd], outputs=[smp_pitch_sl, smp_pitch_nm, smp_pp_md, *_all_samples_view_outputs])

    def _on_adv_samples_change(idx_r: float, vol_e: float, prot: float, sid: float, f0_v: str, emb_v: str, fmt_v: str, at_v: bool, pp_v: bool, sp_v: bool, cl_v: bool, cl_db: float, fm_v: bool, qf_v: float, tf_v: float):
        with _STATE_LOCK:
            _NR_STATE["nr_def_idx_rate"] = float(idx_r)
            _NR_STATE["nr_def_vol_env"] = float(vol_e)
            _NR_STATE["nr_def_protect"] = float(prot)
            _NR_STATE["nr_def_sid"] = int(sid or 0)
            _NR_STATE["nr_def_f0"] = str(f0_v or "rmvpe")
            _NR_STATE["nr_def_emb"] = str(emb_v or "contentvec")
            _NR_STATE["nr_def_fmt"] = str(fmt_v or "WAV")
            _NR_STATE["nr_def_autotune"] = bool(at_v)
            _NR_STATE["nr_def_proposed"] = bool(pp_v)
            _NR_STATE["nr_def_split"] = bool(sp_v)
            _NR_STATE["nr_def_clean"] = bool(cl_v)
            _NR_STATE["nr_def_clean_db"] = int(cl_db or 12)
            _NR_STATE["nr_def_formant"] = bool(fm_v)
            _NR_STATE["nr_def_qf"] = float(qf_v or 1.0)
            _NR_STATE["nr_def_timbre"] = float(tf_v or 1.0)
            for c in _NR_STATE.get("nr_sample_queue", []):
                c["index_rate"] = float(idx_r)
                c["volume_envelope"] = float(vol_e)
                c["protect"] = float(prot)
                c["format"] = str(fmt_v or "WAV").upper()
                c["autotune"] = bool(at_v)
                c["proposed_pitch"] = bool(pp_v)
                c["split_audio"] = bool(sp_v)
        _save_ui_state()
        return _pack_samples_response()

    _smp_adv_inputs = [
        smp_idx_rate, smp_vol_env, smp_protect, smp_sid, smp_f0, smp_emb,
        smp_fmt, smp_at, smp_pp, smp_split, smp_clean, smp_clean_db,
        smp_formant, smp_qf, smp_timbre,
    ]
    for _ac in _smp_adv_inputs:
        _ac.input(_on_adv_samples_change, inputs=_smp_adv_inputs, outputs=_all_samples_view_outputs)

    def _run_infer_for_clip(clip: dict[str, Any], pth_sel: str, idx_sel: str, out_dir_rel: str, used_names: set[str]) -> tuple[bool, str, str]:
        c_pth = str(clip.get("model") or pth_sel or "").strip()
        c_idx = str(clip.get("index") or idx_sel or "").strip()
        if not c_pth:
            return False, "✖ Select a Voice Model (.pth) in Step 1 first.", ""
        c_pth_abs = str(Path(now_dir) / c_pth) if not os.path.isabs(c_pth) else c_pth
        ok_val, val_err = _ensure_valid_predictors_and_model(c_pth_abs)
        if not ok_val:
            return False, val_err, ""
        out_dir_p = Path(out_dir_rel) if os.path.isabs(out_dir_rel) else (Path(now_dir) / (out_dir_rel or "assets/audios/converted"))
        out_dir_p.mkdir(parents=True, exist_ok=True)
        fmt_ext = str(clip.get("format") or "WAV").lower()
        out_name = _clean_sample_filename(c_pth, str(clip.get("name") or "sample"), fmt_ext, out_dir_p, used_names)
        out_abs = str(out_dir_p / out_name)
        with _STATE_LOCK:
            f0_cur = str(_NR_STATE.get("nr_def_f0", "rmvpe"))
            emb_cur = str(_NR_STATE.get("nr_def_emb", "contentvec"))
            sid_cur = int(_NR_STATE.get("nr_def_sid", 0))
            clean_on = bool(_NR_STATE.get("nr_def_clean", False))
            clean_db = float(_NR_STATE.get("nr_def_clean_db", 12))
            fm_on = bool(_NR_STATE.get("nr_def_formant", False))
            qf_v = float(_NR_STATE.get("nr_def_qf", 1.0))
            tf_v = float(_NR_STATE.get("nr_def_timbre", 1.0))
        cp_v = round(float(clip.get("pitch", 0.0)), 2)
        rc, msg = _run_core_sync(
            "run_infer_script",
            {
                "pitch": cp_v,
                "index_rate": float(clip.get("index_rate", 0.75)),
                "volume_envelope": float(clip.get("volume_envelope", 1.0)),
                "protect": float(clip.get("protect", 0.5)),
                "f0_method": f0_cur,
                "input_path": str(Path(now_dir) / str(clip["path"])) if not os.path.isabs(str(clip["path"])) else str(clip["path"]),
                "output_path": out_abs,
                "pth_path": c_pth_abs,
                "index_path": (str(Path(now_dir) / c_idx) if not os.path.isabs(c_idx) else c_idx) if c_idx else "",
                "split_audio": bool(clip.get("split_audio", False)),
                "f0_autotune": bool(clip.get("autotune", False)),
                "f0_autotune_strength": 1.0,
                "proposed_pitch": bool(clip.get("proposed_pitch", False)),
                "proposed_pitch_threshold": float(_estimate_dataset_target_f0(c_pth)),
                "clean_audio": clean_on,
                "clean_strength": clean_db / 30.0,
                "export_format": fmt_ext.upper(),
                "embedder_model": emb_cur,
                "sid": sid_cur,
                "formant_shifting": fm_on,
                "formant_qfrency": qf_v,
                "formant_timbre": tf_v,
            },
        )
        if rc == 0 and os.path.isfile(out_abs):
            _polish_inferred_audio(out_abs)
            clip["converted_path"] = out_abs
            with _STATE_LOCK:
                _NR_STATE["nr_saved_samples"].insert(0, {
                    "id": _next_clip_id("out"),
                    "name": out_name,
                    "path": out_abs,
                    "pitch": cp_v,
                    "index_rate": float(clip.get("index_rate", 0.75)),
                    "model": Path(c_pth).name,
                    "created_at": time.strftime("%H:%M:%S"),
                })
                _NR_STATE["nr_saved_samples"] = _NR_STATE["nr_saved_samples"][:MAX_SAVED_SLOTS]
            return True, f"✔ {clip['name']} -> {out_name}", out_abs
        return False, f"✖ {clip['name']}: {_filter_status_lines(msg, msg)}", ""

    # Wire per-slot actions for all 16 persistent slots (zero duplicate outputs)
    for _slot_i in range(MAX_QUEUE_SLOTS):
        def _bind_slot(idx_s: int):
            def _slot_hdr_snapshot():
                with _STATE_LOCK:
                    q_list = _NR_STATE.get("nr_sample_queue", [])
                    if idx_s >= len(q_list):
                        return ""
                    return _clip_header_html(
                        idx_s,
                        q_list[idx_s],
                        str(_NR_STATE.get("nr_inf_pth", "")),
                        str(_NR_STATE.get("nr_inf_idx", "")),
                        float(_NR_STATE.get("nr_def_idx_rate", 0.75)),
                        float(_NR_STATE.get("nr_def_pitch", 0.0)),
                        bool(_NR_STATE.get("nr_def_autotune", False)),
                        bool(_NR_STATE.get("nr_def_split", False)),
                    )

            def _on_conv_slot(pth_sel: str, idx_sel: str, out_dir_s: str):
                with _STATE_LOCK:
                    q_list = _NR_STATE.get("nr_sample_queue", [])
                    if idx_s >= len(q_list):
                        return ["Slot is empty.", *_pack_samples_response()]
                    clip = q_list[idx_s]
                _, msg, _ = _run_infer_for_clip(clip, pth_sel, idx_sel, out_dir_s, set())
                with _STATE_LOCK:
                    _NR_STATE["nr_inf_log"] = msg
                _save_ui_state()
                return [msg, *_pack_samples_response()]

            def _on_del_slot():
                with _STATE_LOCK:
                    q_list = list(_NR_STATE.get("nr_sample_queue", []))
                    if idx_s < len(q_list):
                        q_list.pop(idx_s)
                        _NR_STATE["nr_sample_queue"] = q_list
                _save_ui_state()
                return _pack_samples_response()

            def _on_slot_pitch_sl(v: float):
                val = round(max(-32.0, min(32.0, float(v or 0.0))), 2)
                with _STATE_LOCK:
                    q_list = _NR_STATE.get("nr_sample_queue", [])
                    if idx_s < len(q_list):
                        q_list[idx_s]["pitch"] = val
                _save_ui_state()
                return [val, _slot_hdr_snapshot(), _samples_cli_md()]

            def _on_slot_pitch_nm(v: float):
                val = round(max(-32.0, min(32.0, float(v or 0.0))), 2)
                with _STATE_LOCK:
                    q_list = _NR_STATE.get("nr_sample_queue", [])
                    if idx_s < len(q_list):
                        q_list[idx_s]["pitch"] = val
                _save_ui_state()
                return [val, _slot_hdr_snapshot(), _samples_cli_md()]

            def _on_slot_pp(pth_sel: str):
                with _STATE_LOCK:
                    q_list = _NR_STATE.get("nr_sample_queue", [])
                    if idx_s >= len(q_list):
                        return [gr.update(), gr.update(), "", gr.update(), _samples_cli_md()]
                    clip = q_list[idx_s]
                    c_pth = str(clip.get("model") or pth_sel or _NR_STATE.get("nr_inf_pth", ""))
                target_hz = _estimate_dataset_target_f0(c_pth)
                fp = Path(now_dir) / str(clip.get("path", ""))
                est = _estimate_proposed_pitch(str(fp), fp.stat().st_mtime if fp.is_file() else 0.0, target_hz)
                if not est.get("ok"):
                    return [gr.update(), gr.update(), '<div class="nr-info-box">No clear vocal pitch detected.</div>', _slot_hdr_snapshot(), _samples_cli_md()]
                rec = float(est["recommended_semitones"])
                with _STATE_LOCK:
                    clip["pitch"] = rec
                    clip["proposed_pitch"] = True
                _save_ui_state()
                return [rec, rec, f'<div class="nr-info-box" style="border-color:#10B981">✔ {rec:+.1f} st ({est["detected_hz"]} Hz -> {target_hz:.0f} Hz)</div>', _slot_hdr_snapshot(), _samples_cli_md()]

            def _on_slot_overrides(ir_v: float, pr_v: float, ev_v: float, mod_v: str, idx_v: str, fmt_v: str, at_v: bool, sp_v: bool):
                with _STATE_LOCK:
                    q_list = _NR_STATE.get("nr_sample_queue", [])
                    if idx_s < len(q_list):
                        c = q_list[idx_s]
                        c["index_rate"] = float(ir_v)
                        c["protect"] = float(pr_v)
                        c["volume_envelope"] = float(ev_v)
                        c["model"] = str(mod_v or "")
                        c["index"] = str(idx_v or "")
                        c["format"] = str(fmt_v or "WAV").upper()
                        c["autotune"] = bool(at_v)
                        c["split_audio"] = bool(sp_v)
                _save_ui_state()
                return [_slot_hdr_snapshot(), _samples_cli_md()]

            def _on_slot_reset():
                with _STATE_LOCK:
                    q_list = _NR_STATE.get("nr_sample_queue", [])
                    if idx_s < len(q_list):
                        c = q_list[idx_s]
                        c["pitch"] = round(float(_NR_STATE.get("nr_def_pitch", 0.0)), 2)
                        c["index_rate"] = float(_NR_STATE.get("nr_def_idx_rate", 0.75))
                        c["protect"] = float(_NR_STATE.get("nr_def_protect", 0.5))
                        c["volume_envelope"] = float(_NR_STATE.get("nr_def_vol_env", 1.0))
                        c["model"] = ""
                        c["index"] = ""
                        c["format"] = str(_NR_STATE.get("nr_def_fmt", "WAV")).upper()
                        c["autotune"] = bool(_NR_STATE.get("nr_def_autotune", False))
                        c["split_audio"] = bool(_NR_STATE.get("nr_def_split", False))
                _save_ui_state()
                return _pack_samples_response()

            clip_conv_btns[idx_s].click(_on_conv_slot, inputs=[smp_pth_dd, smp_idx_dd, smp_out_dir], outputs=[smp_log, *_all_samples_view_outputs])
            clip_del_btns[idx_s].click(_on_del_slot, outputs=_all_samples_view_outputs)
            clip_pitch_sl[idx_s].input(_on_slot_pitch_sl, inputs=[clip_pitch_sl[idx_s]], outputs=[clip_pitch_nm[idx_s], clip_headers[idx_s], smp_cli_md])
            clip_pitch_nm[idx_s].submit(_on_slot_pitch_nm, inputs=[clip_pitch_nm[idx_s]], outputs=[clip_pitch_sl[idx_s], clip_headers[idx_s], smp_cli_md])
            clip_pitch_nm[idx_s].blur(_on_slot_pitch_nm, inputs=[clip_pitch_nm[idx_s]], outputs=[clip_pitch_sl[idx_s], clip_headers[idx_s], smp_cli_md])
            clip_pp_btns[idx_s].click(_on_slot_pp, inputs=[smp_pth_dd], outputs=[clip_pitch_sl[idx_s], clip_pitch_nm[idx_s], clip_pp_mds[idx_s], clip_headers[idx_s], smp_cli_md])
            _ovr_comps = [clip_idx_rates[idx_s], clip_prots[idx_s], clip_envs[idx_s], clip_mod_dds[idx_s], clip_idx_dds[idx_s], clip_fmt_dds[idx_s], clip_ats[idx_s], clip_sps[idx_s]]
            for _oc in _ovr_comps:
                _oc.input(_on_slot_overrides, inputs=_ovr_comps, outputs=[clip_headers[idx_s], smp_cli_md])
            clip_rst_btns[idx_s].click(_on_slot_reset, outputs=_all_samples_view_outputs)

        _bind_slot(_slot_i)

    def _on_conv_all(pth_sel: str, idx_sel: str, out_dir_s: str):
        with _STATE_LOCK:
            q_list = list(_NR_STATE.get("nr_sample_queue", []))
        if not q_list:
            msg = "✖ Queue is empty — add at least one audio clip in Step 2 first."
            return [msg, *_pack_samples_response()]
        used_names: set[str] = set()
        msgs: list[str] = []
        for clip in q_list:
            _, msg, _ = _run_infer_for_clip(clip, pth_sel, idx_sel, out_dir_s, used_names)
            msgs.append(msg)
        full_log = "\\n".join(msgs)
        with _STATE_LOCK:
            _NR_STATE["nr_inf_log"] = full_log
        _save_ui_state()
        return [full_log, *_pack_samples_response()]

    smp_conv_all_btn.click(_on_conv_all, inputs=[smp_pth_dd, smp_idx_dd, smp_out_dir], outputs=[smp_log, *_all_samples_view_outputs])

    def _on_clear_saved_outputs():
        with _STATE_LOCK:
            _NR_STATE["nr_saved_samples"] = []
            for c in _NR_STATE.get("nr_sample_queue", []):
                c["converted_path"] = ""
        _save_ui_state()
        return ["Cleared saved sample previews.", *_pack_samples_response()]

    smp_clear_out_btn.click(_on_clear_saved_outputs, outputs=[smp_log, *_all_samples_view_outputs])

    # --------------------------------------------------------------------------
    # FREE SAMPLES TAB EVENTS
    # --------------------------------------------------------------------------
    def _on_fs_filter(mode_g: str):
        with _STATE_LOCK:
            _NR_STATE["nr_free_gender"] = mode_g
        _save_ui_state()
        return (
            gr.update(variant="primary" if mode_g == "All" else "secondary"),
            gr.update(variant="primary" if mode_g == "Male" else "secondary"),
            gr.update(variant="primary" if mode_g == "Female" else "secondary"),
            gr.update(visible=mode_g in ("All", "Male")),
            gr.update(visible=mode_g in ("All", "Female")),
        )

    fs_flt_all_btn.click(lambda: _on_fs_filter("All"), outputs=[fs_flt_all_btn, fs_flt_male_btn, fs_flt_female_btn, fs_male_grp, fs_female_grp])
    fs_flt_male_btn.click(lambda: _on_fs_filter("Male"), outputs=[fs_flt_all_btn, fs_flt_male_btn, fs_flt_female_btn, fs_male_grp, fs_female_grp])
    fs_flt_female_btn.click(lambda: _on_fs_filter("Female"), outputs=[fs_flt_all_btn, fs_flt_male_btn, fs_flt_female_btn, fs_male_grp, fs_female_grp])

    def _on_fs_load_all():
        with _STATE_LOCK:
            existing_paths = {c["path"] for c in _NR_STATE.get("nr_sample_queue", [])}
        for item in FREE_SAMPLES_CATALOG:
            loc = _ensure_free_wav(item)
            if loc.is_file():
                rel = str(loc.relative_to(now_dir))
                if rel not in existing_paths and len(_NR_STATE["nr_sample_queue"]) < MAX_QUEUE_SLOTS:
                    with _STATE_LOCK:
                        _NR_STATE["nr_sample_queue"].append(_make_clip_dict(item["fileName"], rel, f"fs-{item['id']}"))
                    existing_paths.add(rel)
        _save_ui_state()
        return [gr.update(selected="tab_samples"), *_pack_samples_response()]

    fs_load_all_btn.click(_on_fs_load_all, outputs=[nav_tabs, *_all_samples_view_outputs])

    def _on_fs_fetch_all():
        aud_vals = []
        dl_vals = []
        for item in FREE_SAMPLES_CATALOG:
            _ensure_free_wav(item)
        for item, _ in fs_audios:
            lp = fs_dir / str(item["repoWav"])
            ok = str(lp) if (lp.is_file() and lp.stat().st_size > 1024) else None
            aud_vals.append(ok)
            dl_vals.append(ok)
        z_out = _build_all_free_zip()
        return [gr.update(value=z_out, visible=bool(z_out)), *aud_vals, *dl_vals]

    fs_fetch_all_btn.click(_on_fs_fetch_all, outputs=[fs_zip_dl, *[a for _, a in fs_audios], *[d for _, d in fs_dls]])

    for _fs_item, _fs_btn in fs_use_btns:
        def _bind_fs_use(item_f: dict[str, Any]):
            def _fn():
                loc = _ensure_free_wav(item_f)
                if loc.is_file():
                    rel = str(loc.relative_to(now_dir))
                    with _STATE_LOCK:
                        existing_paths = {c["path"] for c in _NR_STATE.get("nr_sample_queue", [])}
                        if rel not in existing_paths and len(_NR_STATE["nr_sample_queue"]) < MAX_QUEUE_SLOTS:
                            _NR_STATE["nr_sample_queue"].append(_make_clip_dict(item_f["fileName"], rel, f"fs-{item_f['id']}"))
                    _save_ui_state()
                return [gr.update(selected="tab_samples"), *_pack_samples_response()]
            return _fn
        _fs_btn.click(_bind_fs_use(_fs_item), outputs=[nav_tabs, *_all_samples_view_outputs])

    # --------------------------------------------------------------------------
    # DIAGNOSTICS TAB EVENTS
    # --------------------------------------------------------------------------
    _diag_all_outputs = [
        dg_head_html, dg_metrics_html, dg_body_html, dg_chart_html, dg_sec_dd, dg_sec_chart_html, dg_checks_html, dg_rk_head,
        *[x for trip in zip(dg_rk_groups, dg_rk_htmls, dg_rk_btns) for x in trip],
        dg_ranked_state, dg_listen_col, dg_rate_dd, dg_rate_html, dg_dataset_html, dg_reprofile_btn,
    ]

    def _pack_diag_response(rate_sel: Any = None, sec_sel: Any = None, force_profile: bool = False):
        return _build_diagnostics_bundle(rate_sel, sec_sel, force_profile)

    dg_refresh_btn.click(lambda r, s: _pack_diag_response(r, s), inputs=[dg_rate_dd, dg_sec_dd], outputs=_diag_all_outputs)
    dg_sec_dd.input(lambda r, s: _pack_diag_response(r, s), inputs=[dg_rate_dd, dg_sec_dd], outputs=_diag_all_outputs)
    dg_reprofile_btn.click(lambda r, s: _pack_diag_response(r, s, True), inputs=[dg_rate_dd, dg_sec_dd], outputs=_diag_all_outputs)

    for _sf_btn, _sf_val in ((dg_sf_clear, "clear"), (dg_sf_under, "undertrained"), (dg_sf_clean, "clean"), (dg_sf_over, "overtrained")):
        def _bind_sf(sv: str):
            def _fn(rate_sel: Any, sec_sel: Any):
                with _STATE_LOCK:
                    m_raw = str(_NR_STATE.get("nr_model_name", "")).strip()
                try:
                    rate_ep = int(rate_sel)
                except (TypeError, ValueError):
                    return _pack_diag_response(rate_sel, sec_sel)
                new_r = dict(_nrd_feedback_load(m_raw))
                if sv == "clear":
                    new_r.pop(rate_ep, None)
                else:
                    new_r[rate_ep] = sv
                _nrd_feedback_save(m_raw, new_r)
                return _pack_diag_response(rate_ep, sec_sel)
            return _fn
        _sf_btn.click(_bind_sf(_sf_val), inputs=[dg_rate_dd, dg_sec_dd], outputs=_diag_all_outputs)

    for _ri in range(MAX_RANKED_SLOTS):
        def _bind_rk(slot_r: int):
            def _fn(ranked: Any):
                ranked = list(ranked or [])
                if slot_r >= len(ranked):
                    return [gr.update(selected="tab_samples"), gr.update(), gr.update(), _build_samples_summary_html()]
                rk_ep = int(ranked[slot_r]["epoch"])
                rk_name = str(ranked[slot_r]["checkpoint"])
                with _STATE_LOCK:
                    m_raw = str(_NR_STATE.get("nr_model_name", "")).strip()
                m_slug = _safe_model_slug(m_raw)
                pths = _list_pth_files("")
                idxs = _list_index_files("")
                cand = next((p for p in pths if Path(p).name == rk_name), "")
                if not cand:
                    cand = next((p for p in pths if f"_{rk_ep}e" in Path(p).name and (not m_raw or m_slug.lower() in p.lower())), "")
                if not cand:
                    cand = next((p for p in pths if f"_{rk_ep}e" in Path(p).name), "")
                chosen_p = cand or (f"logs/{m_slug}/{rk_name}" if m_raw else rk_name)
                auto_i = _match_index(chosen_p, idxs)
                with _STATE_LOCK:
                    _NR_STATE["nr_inf_pth"] = chosen_p
                    _NR_STATE["nr_inf_idx"] = auto_i
                _save_ui_state()
                p_choices = list(dict.fromkeys(pths + ([chosen_p] if chosen_p else [])))
                return [
                    gr.update(selected="tab_samples"),
                    gr.update(choices=p_choices, value=chosen_p),
                    gr.update(choices=[""] + idxs, value=auto_i),
                    _build_samples_summary_html(chosen_p, auto_i),
                ]
            return _fn
        dg_rk_btns[_ri].click(_bind_rk(_ri), inputs=[dg_ranked_state], outputs=[nav_tabs, smp_pth_dd, smp_idx_dd, smp_summary_md])

    def _on_diag_upload(file_obj: Any, rate_sel: Any, sec_sel: Any):
        fp = _extract_file_path(file_obj)
        if fp and os.path.isfile(fp):
            with _STATE_LOCK:
                _NR_STATE["nr_diag_log_input"] = Path(fp).read_text(encoding="utf-8", errors="replace")
        return _pack_diag_response(rate_sel, sec_sel)

    def _on_diag_reset(rate_sel: Any, sec_sel: Any):
        with _STATE_LOCK:
            _NR_STATE["nr_diag_log_input"] = ""
        return [None, *_pack_diag_response(rate_sel, sec_sel)]

    dg_up_file.upload(_on_diag_upload, inputs=[dg_up_file, dg_rate_dd, dg_sec_dd], outputs=_diag_all_outputs)
    dg_clr_btn.click(_on_diag_reset, inputs=[dg_rate_dd, dg_sec_dd], outputs=[dg_up_file, *_diag_all_outputs])

    # --------------------------------------------------------------------------
    # VOICE BLENDER EVENTS
    # --------------------------------------------------------------------------
    def _on_vb_up(file_obj: Any):
        fp = _extract_file_path(file_obj)
        if not fp or not os.path.isfile(fp):
            return gr.update()
        dst = Path(now_dir) / "logs" / Path(fp).name
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(fp, dst)
        _clear_fs_caches()
        return str(dst.relative_to(now_dir))

    vb_a_up.upload(_on_vb_up, inputs=[vb_a_up], outputs=[vb_a_inp])
    vb_b_up.upload(_on_vb_up, inputs=[vb_b_up], outputs=[vb_b_inp])
    vb_a_pick.change(lambda v: v if v else gr.update(), inputs=[vb_a_pick], outputs=[vb_a_inp])
    vb_b_pick.change(lambda v: v if v else gr.update(), inputs=[vb_b_pick], outputs=[vb_b_inp])

    vb_ratio_sl.input(lambda v: round(float(v or 0.5), 2), inputs=[vb_ratio_sl], outputs=[vb_ratio_nm])
    vb_ratio_nm.submit(lambda v: round(max(0.0, min(1.0, float(v or 0.5))), 2), inputs=[vb_ratio_nm], outputs=[vb_ratio_sl])
    vb_ratio_nm.blur(lambda v: round(max(0.0, min(1.0, float(v or 0.5))), 2), inputs=[vb_ratio_nm], outputs=[vb_ratio_sl])
    vb_ratio_rst.click(lambda: (0.5, 0.5), outputs=[vb_ratio_sl, vb_ratio_nm])

    def _update_vb_cli(pa: str, pb: str, nm: str, rt: float):
        bn = re.sub(r"[^a-zA-Z0-9_-]+", "-", (nm or "").strip()) or "BlendedVoice"
        return f'\`\`\`bash\\npython core.py model_blend --model_name "{bn}" --pth_path_1 "{pa or "logs/ModelA.pth"}" --pth_path_2 "{pb or "logs/ModelB.pth"}" --ratio {float(rt or 0.5):.2f}\\n\`\`\`'

    for _vc in (vb_a_inp, vb_b_inp, vb_name, vb_ratio_sl, vb_ratio_nm):
        _vc.change(_update_vb_cli, inputs=[vb_a_inp, vb_b_inp, vb_name, vb_ratio_sl], outputs=[vb_cli_md])

    def _on_vb_fusion(pa: str, pb: str, nm: str, rt: float):
        pa_c = (pa or "").strip()
        pb_c = (pb or "").strip()
        if not pa_c or not pb_c:
            return "✖ Provide both Model A and Model B .pth checkpoints.", gr.update(visible=False)
        bn = re.sub(r"[^a-zA-Z0-9_-]+", "-", (nm or "").strip()) or "BlendedVoice"
        rc, msg = _run_core_sync(
            "run_model_blender_script",
            {
                "model_name": bn,
                "pth_path_1": pa_c if os.path.isabs(pa_c) else os.path.join(now_dir, pa_c),
                "pth_path_2": pb_c if os.path.isabs(pb_c) else os.path.join(now_dir, pb_c),
                "ratio": float(rt or 0.5),
            },
        )
        _clear_fs_caches()
        cand = Path(now_dir) / "logs" / f"{bn}.pth"
        ok = cand.is_file() and cand.stat().st_size > 1024
        return _filter_status_lines(msg, msg), gr.update(value=str(cand) if ok else None, visible=bool(ok))

    vb_fusion_btn.click(_on_vb_fusion, inputs=[vb_a_inp, vb_b_inp, vb_name, vb_ratio_sl], outputs=[vb_log, vb_dl_btn])

    # --------------------------------------------------------------------------
    # TTS EVENTS
    # --------------------------------------------------------------------------
    def _on_tts_pth_change(pth_val: str):
        if not pth_val:
            return ""
        return _match_index(pth_val, _list_index_files(""))

    tts_pth.change(_on_tts_pth_change, inputs=[tts_pth], outputs=[tts_idx])

    def _on_run_tts(voice_v: str, pth_v: str, idx_v: str, txt_v: str, p_v: float, r_v: float, ir_v: float, pr_v: float):
        if not (txt_v or "").strip():
            return "✖ Enter text to speak first.", gr.update(visible=False), gr.update(visible=False)
        pth_abs = os.path.join(now_dir, pth_v) if (pth_v and not os.path.isabs(pth_v)) else (pth_v or "")
        ok_t, err_t = _ensure_valid_predictors_and_model(pth_abs or None)
        if not ok_t:
            return err_t, gr.update(visible=False), gr.update(visible=False)
        out_tts = os.path.join(now_dir, "assets", "audios", "tts_output.wav")
        out_rvc = os.path.join(now_dir, "assets", "audios", "tts_rvc_output.wav")
        rc, msg = _run_core_sync(
            "run_tts_script",
            {
                "tts_file": "",
                "tts_text": txt_v.strip(),
                "tts_voice": str(voice_v or "en-GB-RyanNeural"),
                "tts_rate": int(r_v or 0),
                "pitch": round(float(p_v or 0.0), 2),
                "index_rate": float(ir_v or 0.75),
                "volume_envelope": 1.0,
                "protect": float(pr_v or 0.5),
                "f0_method": "rmvpe",
                "output_tts_path": out_tts,
                "output_rvc_path": out_rvc,
                "pth_path": pth_abs,
                "index_path": (os.path.join(now_dir, idx_v) if not os.path.isabs(idx_v) else idx_v) if idx_v else "",
                "f0_autotune": False,
                "f0_autotune_strength": 1.0,
                "proposed_pitch": False,
                "proposed_pitch_threshold": 155.0,
                "export_format": "WAV",
                "embedder_model": "contentvec",
            },
        )
        target_au = out_rvc if (pth_v and os.path.isfile(out_rvc)) else out_tts
        ok_au = rc == 0 and os.path.isfile(target_au)
        if ok_au:
            _polish_inferred_audio(target_au)
        return _filter_status_lines(msg, msg), gr.update(value=target_au if ok_au else None, visible=bool(ok_au)), gr.update(value=target_au if ok_au else None, visible=bool(ok_au))

    tts_run_btn.click(_on_run_tts, inputs=[tts_voice, tts_pth, tts_idx, tts_text, tts_pitch, tts_rate, tts_idx_r, tts_prot], outputs=[tts_log, tts_audio, tts_dl_btn])

    # --------------------------------------------------------------------------
    # SETTINGS TAB EVENTS
    # --------------------------------------------------------------------------
    st_sub_gen_btn.click(lambda: (gr.update(variant="primary"), gr.update(variant="secondary"), gr.update(visible=True), gr.update(visible=False)), outputs=[st_sub_gen_btn, st_sub_trn_btn, st_gen_grp, st_trn_grp])
    st_sub_trn_btn.click(lambda: (gr.update(variant="secondary"), gr.update(variant="primary"), gr.update(visible=False), gr.update(visible=True)), outputs=[st_sub_gen_btn, st_sub_trn_btn, st_gen_grp, st_trn_grp])

    def _on_st_filter(val: bool):
        cfg = _load_config()
        cfg["filter"] = bool(val)
        _save_config(cfg)

    def _on_st_rmvpe(on: bool, mode: str, ceil: float):
        cfg = _load_config()
        cfg["rmvpe_high_register"] = {"enabled": bool(on), "mode": str(mode or "true_pitch"), "ceiling_hz": int(ceil or 1450)}
        _save_config(cfg)

    def _on_st_discord(val: bool):
        cfg = _load_config()
        cfg["discord_presence"] = bool(val)
        cfg["nr_discord_initialized"] = True
        _save_config(cfg)

    def _on_st_lang(val: str):
        chosen = str(val or "System Auto")
        with _STATE_LOCK:
            _NR_STATE["nr_lang"] = chosen
        cfg = _load_config()
        cfg["lang"] = {"override": chosen != "System Auto", "selected_lang": chosen}
        _save_config(cfg)
        _save_ui_state()
        return f"✔ Active WebUI language set to {LANG_LABELS.get(chosen, chosen)}."

    st_lf_chk.change(_on_st_filter, inputs=[st_lf_chk])
    for _rc in (st_rmv_on, st_rmv_mode, st_rmv_ceil):
        _rc.change(_on_st_rmvpe, inputs=[st_rmv_on, st_rmv_mode, st_rmv_ceil])
    st_dc_chk.change(_on_st_discord, inputs=[st_dc_chk])
    st_lang_sel.change(_on_st_lang, inputs=[st_lang_sel], outputs=[st_ver_box])

    def _ver_tuple(ver_s: str) -> tuple[int, ...]:
        nums = re.findall(r"[0-9]+", str(ver_s or ""))
        return tuple(int(x) for x in nums[:4]) if nums else (0,)

    def _is_newer_ver(cand_s: str, cur_s: str) -> bool:
        a = _ver_tuple(cand_s)
        b = _ver_tuple(cur_s)
        mlen = max(len(a), len(b))
        return (a + (0,) * (mlen - len(a))) > (b + (0,) * (mlen - len(b)))

    def _extract_rev_and_ver(raw_bytes: bytes) -> tuple[int, str]:
        txt_b = raw_bytes.decode("utf-8", errors="replace")
        m_rev = re.search(r"NR_BUILD_REV\\s*=\\s*([0-9]+)", txt_b)
        m_ver = re.search(r"""APP_VERSION\\s*=\\s*['"]([0-9]+\\.[0-9]+\\.[0-9]+)['"]""", txt_b)
        return (int(m_rev.group(1)) if m_rev else 0), (m_ver.group(1) if m_ver else "")

    def _on_check_updates():
        gh_headers = {"User-Agent": "NoRegretsRVC-UpdateChecker", "Accept": "application/vnd.github+json", "Cache-Control": "no-cache"}
        newest_ver = APP_VERSION
        rel_url = "https://github.com/HunterThatsMe/NoRegretsRVC/releases"
        sha = ""
        remote_rev = 0
        try:
            try:
                req_rel = urllib.request.Request("https://api.github.com/repos/HunterThatsMe/NoRegretsRVC/releases/latest", headers=gh_headers)
                with urllib.request.urlopen(req_rel, timeout=7) as r_rel:
                    rel_d = json.loads(r_rel.read().decode("utf-8"))
                    tag_s = str(rel_d.get("tag_name") or "").lstrip("vV").strip()
                    if tag_s:
                        newest_ver = tag_s
                    if rel_d.get("html_url"):
                        rel_url = str(rel_d["html_url"])
            except Exception:
                pass
            try:
                req_cm = urllib.request.Request("https://api.github.com/repos/HunterThatsMe/NoRegretsRVC/commits/main", headers=gh_headers)
                with urllib.request.urlopen(req_cm, timeout=7) as r_cm:
                    sha = str(json.loads(r_cm.read().decode("utf-8")).get("sha") or "")[:7]
            except Exception:
                pass
            ts_bust = int(time.time())
            try:
                req_def = urllib.request.Request(f"https://raw.githubusercontent.com/HunterThatsMe/NoRegretsRVC/main/src/data/defaults.ts?t={ts_bust}", headers={"User-Agent": "NoRegretsRVC", "Cache-Control": "no-cache"})
                with urllib.request.urlopen(req_def, timeout=6) as r_def:
                    _, raw_ver = _extract_rev_and_ver(r_def.read())
                    if raw_ver and _is_newer_ver(raw_ver, newest_ver):
                        newest_ver = raw_ver
            except Exception:
                pass
            try:
                req_app = urllib.request.Request(f"https://raw.githubusercontent.com/HunterThatsMe/NoRegretsRVC/main/app.py?t={ts_bust}", headers={"User-Agent": "NoRegretsRVC", "Cache-Control": "no-cache"})
                with urllib.request.urlopen(req_app, timeout=6) as r_app:
                    r_rev2, _ = _extract_rev_and_ver(r_app.read())
                    remote_rev = max(remote_rev, r_rev2)
            except Exception:
                pass
            sha_part = f" (commit {sha})" if sha else ""
            if _is_newer_ver(newest_ver, APP_VERSION):
                msg = f"Update available! Installed: Beta version {APP_VERSION} -> Newest GitHub release: {newest_ver}{sha_part}. Click 'Apply WebUI Update & Restart' to install it."
                lnk = f'<a class="nr-link-btn" href="{html.escape(rel_url)}" target="_blank" rel="noopener noreferrer">Open GitHub Releases ↗</a>'
                return msg, lnk
            if remote_rev > NR_BUILD_REV:
                msg = f"Update available! A newer WebUI build (rev {remote_rev}{sha_part}) is on GitHub for Beta version {APP_VERSION}. Click 'Apply WebUI Update & Restart' to install it."
                return msg, ""
            return f"✔ NoRegretsRVC Beta version {APP_VERSION} is up to date (newest version: {newest_ver}){sha_part}.", ""
        except Exception as exc:
            return f"NoRegretsRVC Beta version {APP_VERSION} (could not reach GitHub: {exc}).", ""

    def _trigger_restart_supervisor(status_msg: str) -> str:
        sup_env = os.environ.get("NR_KAGGLE_SUPERVISOR") == "1"
        has_kaggle_logs = any((Path(now_dir) / fn).is_file() for fn in ("webui-lt.log", "webui-hrzn.log", "webui-ngrok.log", "webui.log"))
        if sup_env or has_kaggle_logs:
            NR_STATE_DIR.mkdir(parents=True, exist_ok=True)
            (NR_STATE_DIR / "nr_restart_webui").write_text("1", encoding="utf-8")
            threading.Timer(2.0, lambda: os._exit(0)).start()
            return status_msg
        _clear_fs_caches()
        return status_msg + " (Standalone mode: cache cleared; reload browser tab if needed.)"

    def _on_apply_updates():
        if _has_active_bg_work():
            return "✖ Cannot restart WebUI while training or a background task is actively running.", ""
        upd_errors: list[str] = []
        candidates: dict[str, tuple[Path, str, bytes]] = {}
        ts_bust = int(time.time())
        raw_targets = [
            ("app.py", Path(now_dir) / "app.py", "CRIMSON_CSS"),
            ("gradio_theme.py", Path(now_dir) / "gradio_theme.py", "build_crimson_theme"),
            ("noregrets_turbo.py", Path(now_dir) / "noregrets_turbo.py", "def apply("),
        ]
        for gh_path, dst_path, marker_str in raw_targets:
            try:
                req_raw = urllib.request.Request(f"https://raw.githubusercontent.com/HunterThatsMe/NoRegretsRVC/main/{gh_path}?t={ts_bust}", headers={"User-Agent": "NoRegretsRVC", "Cache-Control": "no-cache"})
                with urllib.request.urlopen(req_raw, timeout=10) as r_up:
                    body_bytes = r_up.read()
                body_txt = body_bytes.decode("utf-8", errors="replace")
                if marker_str in body_txt and len(body_bytes) > 64:
                    if gh_path.endswith(".py"):
                        compile(body_txt, gh_path, "exec")
                    candidates[gh_path] = (dst_path, marker_str, body_bytes)
            except Exception as exc_u:
                upd_errors.append(f"{gh_path}: {exc_u}")
        updated_files: list[str] = []
        skipped_older = False
        if candidates:
            NR_STATE_DIR.mkdir(parents=True, exist_ok=True)
            for label_rel, (dst_path, _, new_bytes) in candidates.items():
                cur_bytes = dst_path.read_bytes() if dst_path.is_file() else b""
                new_rev, _ = _extract_rev_and_ver(new_bytes)
                cur_rev, _ = _extract_rev_and_ver(cur_bytes)
                if cur_bytes and new_rev > 0 and cur_rev > 0 and new_rev < cur_rev:
                    skipped_older = True
                    continue
                if cur_bytes == new_bytes:
                    continue
                if cur_bytes:
                    (NR_STATE_DIR / f"{dst_path.name}.bak").write_bytes(cur_bytes)
                dst_path.write_bytes(new_bytes)
                updated_files.append(label_rel)
        if updated_files:
            return _trigger_restart_supervisor(f"✔ Synced {', '.join(updated_files)} from GitHub main! Reloading WebUI in ~4 seconds..."), ""
        if candidates and not skipped_older:
            return f"✔ Already running the newest NoRegretsRVC build (Beta {APP_VERSION}).", ""
        if skipped_older:
            return f"GitHub main currently hosts an older build revision than Beta {APP_VERSION}. Kept your newer build intact.", ""
        return f"Could not fetch valid WebUI files from GitHub main ({'; '.join(upd_errors) or 'unavailable'}).", ""

    def _on_restart_webui():
        if _has_active_bg_work():
            return "✖ Cannot restart WebUI while training or a background task is actively running."
        return _trigger_restart_supervisor("Restarting NoRegretsRVC WebUI cleanly (~4 seconds)...")

    st_chk_upd_btn.click(_on_check_updates, outputs=[st_ver_box, st_rel_html])
    st_apply_upd_btn.click(_on_apply_updates, outputs=[st_ver_box, st_rel_html])
    st_restart_btn.click(_on_restart_webui, outputs=[st_ver_box])

    def _on_set_author(a_val: str):
        cleaned = str(a_val or "").strip() or "None"
        with _STATE_LOCK:
            _NR_STATE["nr_author"] = cleaned
        cfg = _load_config()
        cfg["model_author"] = cleaned
        _save_config(cfg)
        _save_ui_state()
        return f'Model author set to "{cleaned}".'

    def _on_set_precision(p_val: str):
        chosen = "fp32" if str(p_val).lower() == "fp32" else "fp16"
        with _STATE_LOCK:
            _NR_STATE["nr_precision"] = chosen
            gn = str(_NR_STATE.get("nr_gpu_num", "0-1"))
            bs = int(_NR_STATE.get("nr_batch_size", 2))
            sr = str(_NR_STATE.get("nr_sr", "32000"))
        cfg = _load_config()
        cfg["precision"] = chosen
        cfg["nr_precision_initialized"] = True
        _save_config(cfg)
        _save_ui_state()
        return f"Training & inference precision updated to {chosen.upper()}.", _gpu_banner_html(gn, bs, sr, chosen == "fp16"), _runtime_metrics_html()

    def _on_toggle_turbo_setting(val: bool):
        with _STATE_LOCK:
            _NR_STATE["nr_turbo_training"] = bool(val)
        _save_ui_state()
        return bool(val)

    st_author_btn.click(_on_set_author, inputs=[st_author_inp], outputs=[st_author_out])
    st_prec_btn.click(_on_set_precision, inputs=[st_prec_sel], outputs=[st_prec_out, tr_gpu_banner, st_runtime_html])
    st_turbo_chk.change(_on_toggle_turbo_setting, inputs=[st_turbo_chk], outputs=[tr_turbo_chk])

    # --------------------------------------------------------------------------
    # INITIAL LOAD + LIVE NON-BLOCKING POLLER (ZERO JITTER / ZERO SCROLL JUMP)
    # --------------------------------------------------------------------------
    def _on_initial_load():
        d_tup = _pack_diag_response()
        return [_render_manifest_html(), *d_tup, *_pack_samples_response()]

    demo.load(_on_initial_load, outputs=[md_manifest_html, *_diag_all_outputs, *_all_samples_view_outputs])

    def _on_live_poll(m_name: str, tot_ep: float, sev_ep: float, cur_exp_p: str, cur_exp_i: str, cur_smp_p: str, cur_smp_i: str):
        changed, completed = _poll_core_tasks()
        has_bg = _has_active_bg_work()
        if not changed and not completed and not has_bg:
            return [_GR_SKIP] * 20
        with _STATE_LOCK:
            prep_l = str(_NR_STATE.get("nr_prep_log", ""))
            ext_l = str(_NR_STATE.get("nr_ext_log", ""))
            trn_l = str(_NR_STATE.get("nr_trn_log", ""))
            pre_l = str(_NR_STATE.get("nr_pre_log_text", ""))
            cg = str(_NR_STATE.get("nr_custom_g", ""))
            cd = str(_NR_STATE.get("nr_custom_d", ""))
            cpre = bool(_NR_STATE.get("nr_custom_pre", False))
        m_clean = str(m_name or "").strip()
        eta_h = _compute_live_training_html(m_clean, int(tot_ep or 200), int(sev_ep or 5))
        if completed:
            _clear_fs_caches()
            pths = _list_pth_files("")
            idxs = _list_index_files("")
            ep_v = cur_exp_p if cur_exp_p in pths else (pths[-1] if pths else None)
            ei_v = cur_exp_i if cur_exp_i in idxs else (_match_index(ep_v or "", idxs) or (idxs[0] if idxs else None))
            ep_abs = str(Path(now_dir) / ep_v) if (ep_v and (Path(now_dir) / ep_v).is_file()) else None
            ei_abs = str(Path(now_dir) / ei_v) if (ei_v and (Path(now_dir) / ei_v).is_file()) else None
            sp_v = cur_smp_p if cur_smp_p in pths else (pths[-1] if pths else None)
            si_v = cur_smp_i if cur_smp_i in idxs else (_match_index(sp_v or "", idxs) if sp_v else "")
            return [
                _progress_html("preprocess", m_clean), prep_l,
                _progress_html("extract", m_clean), ext_l,
                eta_h, _progress_html("index", m_clean), trn_l,
                _progress_html("pretrained", "pretrained weights"), pre_l,
                _render_manifest_html(),
                gr.update(value=cpre), gr.update(visible=cpre), cg, cd,
                gr.update(choices=pths, value=ep_v), gr.update(choices=idxs, value=ei_v),
                gr.update(value=ep_abs, visible=bool(ep_abs)), gr.update(value=ei_abs, visible=bool(ei_abs)),
                gr.update(choices=pths, value=sp_v), gr.update(choices=[""] + idxs, value=si_v),
            ]
        return [
            _progress_html("preprocess", m_clean), prep_l,
            _progress_html("extract", m_clean), ext_l,
            eta_h, _progress_html("index", m_clean), trn_l,
            _progress_html("pretrained", "pretrained weights"), pre_l,
            _GR_SKIP,
            _GR_SKIP, _GR_SKIP, _GR_SKIP, _GR_SKIP,
            _GR_SKIP, _GR_SKIP, _GR_SKIP, _GR_SKIP,
            _GR_SKIP, _GR_SKIP,
        ]

    _poll_outputs = [
        tr_prep_prog, tr_prep_log,
        tr_ext_prog, tr_ext_log,
        tr_trn_eta_html, tr_idx_prog, tr_trn_log,
        md_pre_prog, md_pre_log,
        md_manifest_html,
        tr_custom_pre, tr_cp_grp, tr_cp_g_inp, tr_cp_d_inp,
        tr_exp_pth, tr_exp_idx, tr_exp_dl_pth, tr_exp_dl_idx,
        smp_pth_dd, smp_idx_dd,
    ]
    if hasattr(gr, "Timer"):
        _nr_poll_timer = gr.Timer(1.5, active=True)
        _nr_poll_timer.tick(
            _on_live_poll,
            inputs=[tr_model_name, tr_total_epoch, tr_save_every, tr_exp_pth, tr_exp_idx, smp_pth_dd, smp_idx_dd],
            outputs=_poll_outputs,
        )

# ==============================================================================
# QUEUE & LAUNCH (LOOPBACK 127.0.0.1:6969 + OPTIONAL GRADIO SHARE / AUTH)
# ==============================================================================
_queue_kw: dict[str, Any] = {"default_concurrency_limit": 8, "max_size": 64}
demo.queue(**_gr_kw(demo.queue, **_queue_kw))

_auth_u = os.environ.get("APPLIO_AUTH_USERNAME", "noregrets")
_auth_p = os.environ.get("APPLIO_AUTH_PASSWORD", "").strip()
_launch_kw: dict[str, Any] = {
    "server_name": os.environ.get("GRADIO_SERVER_NAME", "127.0.0.1"),
    "server_port": int(os.environ.get("GRADIO_SERVER_PORT", "6969")),
    "share": os.environ.get("NR_GRADIO_SHARE", "0") == "1",
    "show_error": True,
    "inbrowser": False,
    "allowed_paths": [
        now_dir,
        os.path.join(now_dir, "assets"),
        os.path.join(now_dir, "logs"),
        os.path.join(now_dir, ".nr_state"),
    ],
    "max_file_size": "2048mb",
}
if _auth_p:
    _launch_kw["auth"] = (_auth_u, _auth_p)
    _launch_kw["auth_message"] = "${BRAND_NAME} (Beta ${APP_VERSION}) — Sign in with the WebUI credentials from your Kaggle Live Monitor"
if GRADIO_6:
    if theme_obj is not None:
        _launch_kw["theme"] = theme_obj
    if CRIMSON_CSS:
        _launch_kw["css"] = CRIMSON_CSS

if __name__ == "__main__":
    demo.launch(**_gr_kw(demo.launch, **_launch_kw))
`;
}
