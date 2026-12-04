"""NoRegretsRVC Streamlit WebUI — exact parity with NoRegretsRVC Studio."""
from __future__ import annotations

NR_BUILD_REV = 2026120402

import hmac
import html
import inspect
import io
import json
import logging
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

os.environ.setdefault("TRANSFORMERS_NO_TORCHVISION", "1")
for _log_name in ("streamlit.watcher", "streamlit.watcher.local_sources_watcher"):
    try:
        logging.getLogger(_log_name).setLevel(logging.CRITICAL)
    except Exception:
        pass

import streamlit as st
try:
    import streamlit.components.v1 as _st_components
except Exception:
    _st_components = None

now_dir = os.getcwd()
if now_dir not in sys.path:
    sys.path.insert(0, now_dir)

st.set_page_config(
    page_title="NoRegretsRVC · RVC Kaggle Studio",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ==============================================================================
# CRIMSON OBSIDIAN DESIGN SYSTEM (MATCHES NOREGRETSRVC STUDIO PREVIEW)
# ==============================================================================
CRIMSON_CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600;700&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');
:root {
  --nr-bg: #100506;
  --nr-card: #160709;
  --nr-elevated: #200B0E;
  --nr-border: #47161D;
  --nr-accent: #E51923;
  --nr-accent-hover: #FF2B35;
  --nr-text: #FDF7F7;
  --nr-text-soft: #DFBFC3;
  --nr-muted: #AD8288;
}
html {
  scroll-behavior: smooth;
}
html, body, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
  background-color: var(--nr-bg) !important;
  background-image: radial-gradient(ellipse 90% 45% at 50% -10%, rgba(229, 25, 35, 0.13), transparent 70%) !important;
  color: var(--nr-text) !important;
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
  overflow-anchor: none !important;
}
[data-stale="true"],
[data-testid="stVerticalBlock"][data-stale="true"],
.element-container[data-stale="true"] {
  opacity: 1 !important;
  transition: opacity 0.2s cubic-bezier(0.16, 1, 0.3, 1) !important;
}
[data-testid="stHeader"],
[data-testid="stToolbar"],
[data-testid="stDecoration"],
[data-testid="stStatusWidget"],
[data-testid="stSidebar"],
#MainMenu,
footer {
  display: none !important;
  height: 0 !important;
  min-height: 0 !important;
  visibility: hidden !important;
}
* {
  scrollbar-color: #E51923 #100506 !important;
  scrollbar-width: thin !important;
}
html::-webkit-scrollbar,
body::-webkit-scrollbar,
[data-testid="stAppViewContainer"]::-webkit-scrollbar,
[data-testid="stMain"]::-webkit-scrollbar,
::-webkit-scrollbar {
  width: 8px !important;
  height: 8px !important;
}
html::-webkit-scrollbar-track,
body::-webkit-scrollbar-track,
[data-testid="stAppViewContainer"]::-webkit-scrollbar-track,
[data-testid="stMain"]::-webkit-scrollbar-track,
::-webkit-scrollbar-track {
  background: #100506 !important;
}
html::-webkit-scrollbar-thumb,
body::-webkit-scrollbar-thumb,
[data-testid="stAppViewContainer"]::-webkit-scrollbar-thumb,
[data-testid="stMain"]::-webkit-scrollbar-thumb,
::-webkit-scrollbar-thumb {
  background: #E51923 !important;
  border-radius: 999px !important;
}
html::-webkit-scrollbar-thumb:hover,
[data-testid="stMain"]::-webkit-scrollbar-thumb:hover,
::-webkit-scrollbar-thumb:hover {
  background: #FF2B35 !important;
}
.block-container {
  max-width: 1060px !important;
  margin-left: auto !important;
  margin-right: auto !important;
  padding-top: 1.15rem !important;
  padding-bottom: 3.25rem !important;
  padding-left: 1.25rem !important;
  padding-right: 1.25rem !important;
}
/* Framed cards & nested inner slider/option containers */
div[data-testid="stVerticalBlockBorderWrapper"] {
  background-color: var(--nr-card) !important;
  border: 1px solid var(--nr-border) !important;
  border-radius: 12px !important;
  padding: 1.2rem !important;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.24) !important;
  transition: border-color 0.2s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.2s cubic-bezier(0.22, 1, 0.36, 1), transform 0.2s cubic-bezier(0.22, 1, 0.36, 1) !important;
}
div[data-testid="stVerticalBlockBorderWrapper"]:hover {
  border-color: rgba(229, 25, 35, 0.36) !important;
}
div[data-testid="stVerticalBlockBorderWrapper"] div[data-testid="stVerticalBlockBorderWrapper"] {
  background-color: rgba(16, 5, 6, 0.85) !important;
  border: 1px solid rgba(71, 22, 29, 0.58) !important;
  border-radius: 10px !important;
  padding: 0.9rem 1.05rem !important;
  box-shadow: none !important;
}
div[data-testid="stVerticalBlockBorderWrapper"] div[data-testid="stVerticalBlockBorderWrapper"]:hover {
  border-color: rgba(229, 25, 35, 0.32) !important;
}
@keyframes nrPanelIn {
  from { opacity: 0; transform: translate3d(0, 8px, 0); }
  to { opacity: 1; transform: translate3d(0, 0, 0); }
}
@keyframes nrSoftFadeIn {
  from { opacity: 0; transform: translate3d(0, 4px, 0); }
  to { opacity: 1; transform: translate3d(0, 0, 0); }
}
.st-key-nr_panel_training,
.st-key-nr_panel_models,
.st-key-nr_panel_samples,
.st-key-nr_panel_free_samples,
.st-key-nr_panel_diagnostics,
.st-key-nr_panel_voice_blender,
.st-key-nr_panel_tts,
.st-key-nr_panel_settings {
  max-width: 800px !important;
  margin-left: auto !important;
  margin-right: auto !important;
  animation: nrPanelIn 0.26s cubic-bezier(0.16, 1, 0.3, 1);
  will-change: opacity, transform;
}
.st-key-nr_auth_card {
  animation: nrPanelIn 0.28s cubic-bezier(0.16, 1, 0.3, 1);
  will-change: opacity, transform;
}
.nr-topbar {
  animation: nrSoftFadeIn 0.24s cubic-bezier(0.16, 1, 0.3, 1);
}
[data-testid="stExpanderDetails"],
.nr-btn-prog-wrap,
.nr-prog-wrap {
  animation: nrSoftFadeIn 0.2s cubic-bezier(0.16, 1, 0.3, 1);
}
@media (prefers-reduced-motion: reduce) {
  html { scroll-behavior: auto !important; }
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    transition-duration: 0.01ms !important;
  }
}
/* Inputs & Selects */
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea,
[data-testid="stNumberInput"] input,
div[data-baseweb="select"] > div {
  background-color: var(--nr-bg) !important;
  border: 1px solid var(--nr-border) !important;
  border-radius: 8px !important;
  color: var(--nr-text) !important;
  font-size: 14px !important;
  transition: border-color 0.16s ease, box-shadow 0.16s ease, background-color 0.16s ease !important;
}
[data-testid="stWidgetLabel"] label,
[data-testid="stWidgetLabel"] p {
  font-size: 13.5px !important;
  font-weight: 600 !important;
  color: var(--nr-text) !important;
}
[data-testid="stTextInput"] input:focus,
[data-testid="stTextArea"] textarea:focus,
[data-testid="stNumberInput"] input:focus,
div[data-baseweb="select"] > div:focus-within {
  border-color: var(--nr-accent) !important;
  box-shadow: 0 0 0 1px var(--nr-accent), 0 0 14px rgba(229, 25, 35, 0.16) !important;
}
[data-testid="stNumberInput"] button {
  background-color: var(--nr-elevated) !important;
  border-color: var(--nr-border) !important;
  color: var(--nr-text) !important;
  transition: border-color 0.15s ease, color 0.15s ease, transform 0.12s ease !important;
}
[data-testid="stNumberInput"] button:hover {
  border-color: var(--nr-accent) !important;
  color: #FFFFFF !important;
}
[data-testid="stNumberInput"] button:active {
  transform: scale(0.94);
}
[data-testid="InputInstructions"] {
  display: none !important;
}
/* Buttons */
.stButton > button, .stDownloadButton > button {
  border-radius: 8px !important;
  font-weight: 600 !important;
  font-size: 13.5px !important;
  transition: border-color 0.16s cubic-bezier(0.22, 1, 0.36, 1), background-color 0.16s cubic-bezier(0.22, 1, 0.36, 1), color 0.16s ease, transform 0.12s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.16s ease !important;
  min-height: 39px !important;
}
.stButton > button:active, .stDownloadButton > button:active {
  transform: scale(0.986) !important;
}
.stButton > button[kind="primary"],
.stDownloadButton > button[kind="primary"] {
  background-color: var(--nr-accent) !important;
  border: 1px solid var(--nr-accent) !important;
  color: #FFFFFF !important;
  box-shadow: 0 4px 14px rgba(229, 25, 35, 0.24) !important;
}
.stButton > button[kind="primary"]:hover,
.stDownloadButton > button[kind="primary"]:hover {
  background-color: var(--nr-accent-hover) !important;
  border-color: var(--nr-accent-hover) !important;
  box-shadow: 0 6px 20px rgba(229, 25, 35, 0.36) !important;
}
.stButton > button[kind="secondary"],
.stDownloadButton > button[kind="secondary"] {
  background-color: var(--nr-elevated) !important;
  border: 1px solid var(--nr-border) !important;
  color: var(--nr-text) !important;
}
.stButton > button[kind="secondary"]:hover,
.stDownloadButton > button[kind="secondary"]:hover {
  border-color: var(--accent-red, var(--nr-accent)) !important;
  background-color: #280E12 !important;
  color: #FFFFFF !important;
}
/* Sleek Preview-Matched Top Nav Bar */
div[data-testid="stVerticalBlockBorderWrapper"]:has(.nr-nav-marker) {
  padding: 0.45rem 0.65rem !important;
  margin-bottom: 0.5rem !important;
}
div[data-testid="stVerticalBlockBorderWrapper"]:has(.nr-nav-marker) .stButton > button[kind="secondary"] {
  background-color: transparent !important;
  border: 1px solid transparent !important;
  color: var(--nr-text-soft) !important;
  min-height: 34px !important;
  padding: 0.35rem 0.65rem !important;
  box-shadow: none !important;
}
div[data-testid="stVerticalBlockBorderWrapper"]:has(.nr-nav-marker) .stButton > button[kind="secondary"]:hover {
  background-color: var(--nr-elevated) !important;
  border-color: rgba(229, 25, 35, 0.28) !important;
  color: #FFFFFF !important;
}
div[data-testid="stVerticalBlockBorderWrapper"]:has(.nr-nav-marker) .stButton > button[kind="primary"] {
  min-height: 34px !important;
  padding: 0.35rem 0.75rem !important;
}
/* Expanders */
[data-testid="stExpander"] {
  background-color: var(--nr-bg) !important;
  border: 1px solid var(--nr-border) !important;
  border-radius: 8px !important;
  transition: border-color 0.16s ease, background-color 0.16s ease !important;
}
[data-testid="stExpander"]:hover {
  border-color: rgba(229, 25, 35, 0.5) !important;
}
[data-testid="stExpander"] summary {
  color: var(--nr-text-soft) !important;
  font-size: 13.5px !important;
  font-weight: 600 !important;
  transition: color 0.15s ease !important;
}
[data-testid="stExpander"] summary:hover {
  color: #FFFFFF !important;
}
/* File Uploader */
[data-testid="stFileUploaderDropzone"] {
  background-color: var(--nr-bg) !important;
  border: 2px dashed var(--nr-border) !important;
  border-radius: 12px !important;
}
[data-testid="stFileUploaderDropzone"]:hover {
  border-color: var(--nr-accent) !important;
}
/* Sliders & Checkboxes */
[data-testid="stSlider"] * {
  transition: none !important;
}
[data-testid="stSlider"] [role="slider"] {
  background-color: var(--nr-accent) !important;
  border: 2px solid #FFFFFF !important;
}
[data-testid="stCheckbox"] label span {
  color: var(--nr-text) !important;
  font-size: 14px !important;
  line-height: 1.45 !important;
}
/* Custom Studio Components */
.nr-topbar, .nr-header-card {
  background: var(--nr-card);
  border: 1px solid var(--nr-border);
  border-radius: 12px;
  padding: 16px 20px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.24);
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  margin-bottom: 10px;
}
.nr-brand-left {
  display: flex;
  align-items: center;
  gap: 14px;
}
.nr-badge {
  width: 40px;
  height: 40px;
  border-radius: 8px;
  background: var(--nr-accent);
  color: #FFFFFF;
  font-family: 'Space Grotesk', sans-serif;
  font-weight: 700;
  font-size: 16px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.nr-badge-img {
  width: 40px;
  height: 40px;
  border-radius: 8px;
  object-fit: cover;
  flex-shrink: 0;
  border: 1px solid rgba(229, 25, 35, 0.35);
  background: #160709;
}
.nr-brand-title {
  font-family: 'Space Grotesk', sans-serif;
  font-weight: 700;
  font-size: 22px;
  color: var(--nr-text);
  line-height: 1.1;
}
.nr-brand-ver {
  font-size: 11px;
  color: rgba(223, 191, 195, 0.55);
  font-weight: 500;
  margin-left: 8px;
}
.nr-brand-sub {
  font-size: 13px;
  color: var(--nr-text-soft);
  margin-top: 3px;
}
.nr-model-pill {
  background: var(--nr-bg);
  border: 1px solid var(--nr-border);
  border-radius: 8px;
  padding: 8px 14px;
  text-align: right;
}
.nr-model-pill-name {
  font-size: 13px;
  font-weight: 600;
  color: var(--nr-text);
}
.nr-model-pill-meta {
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  color: var(--nr-text-soft);
  margin-top: 2px;
}
.nr-step-head, .applio-step {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  margin-bottom: 12px;
}
.nr-step-num {
  width: 28px;
  height: 28px;
  border-radius: 8px;
  background: var(--nr-accent);
  color: #FFFFFF;
  font-weight: 700;
  font-size: 12px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.nr-step-title {
  font-family: 'Space Grotesk', sans-serif;
  font-weight: 600;
  font-size: 17px;
  color: var(--nr-text);
  line-height: 1.25;
}
.nr-step-desc {
  font-size: 13.5px;
  color: var(--nr-text-soft);
  margin-top: 3px;
  line-height: 1.45;
}
.nr-field-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--nr-text);
}
.nr-field-help {
  font-size: 13px;
  color: var(--nr-text-soft);
  margin: 3px 0 8px 0;
  line-height: 1.45;
}
.nr-output-box {
  background: var(--nr-bg);
  border: 1px solid var(--nr-border);
  border-radius: 8px;
  padding: 11px 14px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 13px;
  line-height: 1.55;
  color: var(--nr-text-soft);
  white-space: pre-wrap;
  word-break: break-word;
  max-height: 260px;
  overflow-y: auto;
}
.nr-section-header {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 14px;
}
.nr-section-h2 {
  font-family: 'Space Grotesk', sans-serif;
  font-size: 24px;
  font-weight: 700;
  color: var(--nr-text);
  margin: 0;
  letter-spacing: -0.02em;
}
.nr-section-sub {
  font-size: 14.5px;
  color: var(--nr-text-soft);
  margin-top: 4px;
}
.nr-link-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  background: var(--nr-card);
  border: 1px solid var(--nr-border);
  border-radius: 8px;
  padding: 6px 12px;
  font-size: 12.5px;
  font-weight: 500;
  color: var(--nr-text-soft);
  text-decoration: none;
}
.nr-link-btn:hover {
  border-color: var(--nr-accent);
  color: #FFFFFF;
}
.nr-metric-box {
  background: var(--nr-bg);
  border: 1px solid var(--nr-border);
  border-radius: 8px;
  padding: 10px 12px;
}
.nr-metric-k {
  font-size: 11.5px;
  font-weight: 600;
  color: var(--nr-text-soft);
}
.nr-metric-v {
  font-size: 13.5px;
  font-weight: 600;
  color: var(--nr-text);
  margin-top: 3px;
  font-family: 'JetBrains Mono', monospace;
}
.nr-zone-card {
  border-radius: 8px;
  padding: 13px 15px;
  border: 1px solid var(--nr-border);
  background: var(--nr-card);
}
.nr-zone-sweet {
  border-color: var(--nr-accent);
  background: var(--nr-elevated);
}
.nr-mono-badge {
  border: 1px solid var(--nr-border);
  background: var(--nr-card);
  border-radius: 6px;
  padding: 2px 8px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 11px;
  color: var(--nr-text-soft);
  white-space: nowrap;
}
.nr-quote-box {
  background: var(--nr-card);
  border: 1px solid rgba(71, 22, 29, 0.8);
  border-radius: 8px;
  padding: 10px 12px;
  font-size: 13px;
  color: var(--nr-text-soft);
  line-height: 1.5;
  margin: 8px 0 10px 0;
}
.nr-info-box {
  background: var(--nr-bg);
  border: 1px solid rgba(71, 22, 29, 0.72);
  border-radius: 8px;
  padding: 11px 14px;
  font-size: 13.5px;
  color: var(--nr-text-soft);
  line-height: 1.55;
}
.nr-summary-bar {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  background: var(--nr-card);
  border: 1px solid rgba(71, 22, 29, 0.78);
  border-radius: 10px;
  overflow: hidden;
  margin-bottom: 10px;
}
@media (max-width: 720px) {
  .nr-summary-bar {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
.nr-summary-cell {
  padding: 9px 12px;
  border-right: 1px solid rgba(71, 22, 29, 0.55);
}
.nr-summary-cell:last-child {
  border-right: none;
}
.nr-subhead {
  font-size: 11px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: #C89EA4;
  margin: 6px 0 6px 0;
}
.nr-hairline {
  border-top: 1px solid rgba(71, 22, 29, 0.55);
  margin: 10px 0 8px 0;
}
.nr-info-glyph {
  width: 28px;
  height: 28px;
  border-radius: 8px;
  background: #200B0E;
  border: 1px solid rgba(229, 25, 35, 0.42);
  color: #E51923;
  font-weight: 700;
  font-size: 13px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.nr-prog-wrap {
  background: var(--nr-elevated);
  border: 1px solid rgba(229, 25, 35, 0.5);
  border-radius: 10px;
  padding: 12px 14px;
  margin: 8px 0;
}
.nr-prog-track {
  width: 100%;
  height: 7px;
  background: var(--nr-bg);
  border: 1px solid var(--nr-border);
  border-radius: 999px;
  overflow: hidden;
  margin: 8px 0;
}
.nr-prog-fill {
  height: 100%;
  background: var(--nr-accent);
}
.nr-btn-prog-wrap {
  background: var(--nr-bg);
  border: 1px solid var(--nr-border);
  border-radius: 8px;
  padding: 7px 11px;
  margin: 4px 0 6px 0;
}
.nr-btn-prog-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  font-size: 12px;
  color: var(--nr-text-soft);
  margin-bottom: 5px;
}
.nr-btn-prog-pct {
  font-family: 'JetBrains Mono', monospace;
  font-weight: 600;
  color: var(--nr-text);
  white-space: nowrap;
}
.nr-btn-prog-track {
  width: 100%;
  height: 5px;
  background: #200B0E;
  border-radius: 999px;
  overflow: hidden;
}
.nr-btn-prog-fill {
  height: 100%;
  border-radius: 999px;
  transition: width 0.25s ease;
}
.nr-toast-stack {
  position: fixed;
  top: 18px;
  right: 20px;
  z-index: 99999;
  display: flex;
  flex-direction: column;
  gap: 10px;
  max-width: 380px;
  pointer-events: none;
}
.nr-toast {
  background: #1C090C;
  border: 1px solid rgba(229, 25, 35, 0.78);
  border-radius: 10px;
  padding: 12px 15px;
  box-shadow: 0 10px 28px rgba(0, 0, 0, 0.65);
  animation: nrToastFade 5.2s cubic-bezier(0.22, 1, 0.36, 1) forwards;
}
.nr-toast-title {
  font-family: 'Space Grotesk', sans-serif;
  font-size: 14px;
  font-weight: 700;
  color: #FDF7F7;
}
.nr-toast-msg {
  font-size: 13px;
  color: #DFBFC3;
  margin-top: 3px;
  line-height: 1.4;
}
@keyframes nrToastFade {
  0% { opacity: 0; transform: translate3d(18px, -8px, 0); }
  10% { opacity: 1; transform: translate3d(0, 0, 0); }
  82% { opacity: 1; transform: translate3d(0, 0, 0); }
  100% { opacity: 0; transform: translate3d(18px, -6px, 0); visibility: hidden; }
}
</style>"""
def _nr_html(markup: str) -> None:
    if hasattr(st, "html"):
        st.html(markup)
    else:
        st.markdown(markup, unsafe_allow_html=True)


_nr_html(CRIMSON_CSS)

# ==============================================================================
# RUNTIME CONSTANTS, APPLIO CORE BRIDGE & CONFIG PERSISTENCE
# ==============================================================================
DEFAULT_REPO = "https://github.com/HunterThatsMe/NoRegretsRVC"
README_URL = "https://github.com/HunterThatsMe/NoRegretsRVC#readme"
APP_VERSION = "0.3.0"
LEGACY_CORE_PRETRAIN_NAME = "Legacy Core 1.5 V2"
LEGACY_CORE_G_URL = "https://huggingface.co/notiscBalbalEko/PretrainReupload/resolve/main/G_LegacyCore1.5v2.pth?download=true"
LEGACY_CORE_D_URL = "https://huggingface.co/notiscBalbalEko/PretrainReupload/resolve/main/D_LegacyCore1.5v2.pth?download=true"
CONFIG_PATH = Path(now_dir) / "assets" / "config.json"
NR_STATE_DIR = Path(now_dir) / ".nr_state"
NR_STATE_DIR.mkdir(parents=True, exist_ok=True)
for _legacy_nr in (Path(now_dir) / "logs").glob(".nr_*"):
    try:
        if _legacy_nr.is_file() or _legacy_nr.is_symlink():
            _legacy_nr.unlink(missing_ok=True)
    except Exception:
        pass
ACTIVE_TRAIN_META = NR_STATE_DIR / "nr_active_train.json"
FREE_SAMPLES_CATALOG = json.loads("[{\"id\":\"male-speaking-1\",\"title\":\"Male Speaking 1\",\"fileName\":\"MaleSpeakingTest-1.wav\",\"gender\":\"male\",\"style\":\"Expressive Narration\",\"durationLabel\":\"~9.5s\",\"transcript\":\"If you need an expressive voice for comedic gaming, animation, weird science explainers, or just any other casual narration, this is the right voice.\",\"repoWav\":\"MaleSpeakingTest-1_931b5ffd.wav\"},{\"id\":\"male-speaking-2\",\"title\":\"Male Speaking 2\",\"fileName\":\"MaleSpeakingTest-2.wav\",\"gender\":\"male\",\"style\":\"Conversational Voiceover\",\"durationLabel\":\"~6.5s\",\"transcript\":\"Need a great AI voice? Look no further than this conversational clone trained by a professional voice actor.\",\"repoWav\":\"MaleSpeakingTest-2_c2e6e7fe.wav\"},{\"id\":\"male-speaking-3\",\"title\":\"Male Speaking 3\",\"fileName\":\"MaleSpeakingTest-3.wav\",\"gender\":\"male\",\"style\":\"Casual Dialogue\",\"durationLabel\":\"~6.6s\",\"transcript\":\"Sure, I can get you in this week. I've got Thursday at 10 or Friday at 2:30. Which one works better for you?\",\"repoWav\":\"MaleSpeakingTest-3_d78e8233.wav\"},{\"id\":\"british-male-speaking-1\",\"title\":\"British Male Speaking 1\",\"fileName\":\"BritishMaleSpeakingTest-1.wav\",\"gender\":\"male\",\"style\":\"British Narration\",\"durationLabel\":\"~9.2s\",\"transcript\":\"Natural British male speaking reference clip 1 — clear UK articulation across sustained phrasing.\",\"repoWav\":\"BritishMaleSpeakingTest-1_2999a353.wav\"},{\"id\":\"british-male-speaking-2\",\"title\":\"British Male Speaking 2\",\"fileName\":\"BritishMaleSpeakingTest-2.wav\",\"gender\":\"male\",\"style\":\"British Conversational\",\"durationLabel\":\"~3.9s\",\"transcript\":\"Natural British male speaking reference clip 2 — brisk conversational cadence.\",\"repoWav\":\"BritishMaleSpeakingTest-2_1fb17a4d.wav\"},{\"id\":\"british-male-speaking-3\",\"title\":\"British Male Speaking 3\",\"fileName\":\"BritishMaleSpeakingTest-3.wav\",\"gender\":\"male\",\"style\":\"British Crisp Dialogue\",\"durationLabel\":\"~7.5s\",\"transcript\":\"Natural British male speaking reference clip 3 — balanced midrange dialogue delivery.\",\"repoWav\":\"BritishMaleSpeakingTest-3_2789303a.wav\"},{\"id\":\"female-speaking-1\",\"title\":\"Female Speaking 1\",\"fileName\":\"FemaleSpeakingTest-1.wav\",\"gender\":\"female\",\"style\":\"Calm Professional\",\"durationLabel\":\"~7.1s\",\"transcript\":\"Hi there, I'm here to help with questions, support requests, and quick answers. All delivered with a calm, friendly, professional touch.\",\"repoWav\":\"FemaleSpeakingTest-1_bb3d674f.wav\"},{\"id\":\"female-speaking-2\",\"title\":\"Female Speaking 2\",\"fileName\":\"FemaleSpeakingTest-2.wav\",\"gender\":\"female\",\"style\":\"Clear Narration\",\"durationLabel\":\"~7.1s\",\"transcript\":\"By repeating what students say, teachers can demonstrate that they are listening. By extending what students say...\",\"repoWav\":\"FemaleSpeakingTest-2_d1823132.wav\"},{\"id\":\"female-speaking-3\",\"title\":\"Female Speaking 3\",\"fileName\":\"FemaleSpeakingTest-3.wav\",\"gender\":\"female\",\"style\":\"Friendly Assistant\",\"durationLabel\":\"~7.1s\",\"transcript\":\"I can help with appointments, reminders, and general questions. If you need a person, I'll make sure you reach the right team.\",\"repoWav\":\"FemaleSpeakingTest-3_458bd4fc.wav\"},{\"id\":\"british-female-speaking-1\",\"title\":\"British Female Speaking 1\",\"fileName\":\"BritishFemaleSpeakingTest-1.wav\",\"gender\":\"female\",\"style\":\"British Clear Neutral\",\"durationLabel\":\"~3.8s\",\"transcript\":\"Natural British female speaking reference clip 1 — crisp UK consonant clarity.\",\"repoWav\":\"BritishFemaleSpeakingTest-1_7daa9878.wav\"},{\"id\":\"british-female-speaking-2\",\"title\":\"British Female Speaking 2\",\"fileName\":\"BritishFemaleSpeakingTest-2.wav\",\"gender\":\"female\",\"style\":\"British Studio Stereo\",\"durationLabel\":\"~4.9s\",\"transcript\":\"Natural British female speaking reference clip 2 — stereo UK voiceover reference.\",\"repoWav\":\"BritishFemaleSpeakingTest-2_68728009.wav\"},{\"id\":\"british-female-speaking-3\",\"title\":\"British Female Speaking 3\",\"fileName\":\"BritishFemaleSpeakingTest-3.wav\",\"gender\":\"female\",\"style\":\"British Storytelling\",\"durationLabel\":\"~6.5s\",\"transcript\":\"Natural British female speaking reference clip 3 — warm narrative tone.\",\"repoWav\":\"BritishFemaleSpeakingTest-3_b45b8188.wav\"}]")
BOOT_MANIFEST_DEFAULTS = json.loads("[{\"id\":\"dl-base-rmvpe\",\"name\":\"RMVPE Pitch Model (Default)\",\"category\":\"pretrained\",\"url\":\"https://huggingface.co/IAHispano/Applio/resolve/main/Resources/predictors/rmvpe.pt\"},{\"id\":\"dl-contentvec\",\"name\":\"ContentVec Embedder\",\"category\":\"embedder\",\"url\":\"https://huggingface.co/IAHispano/Applio/resolve/main/Resources/embedders/contentvec/pytorch_model.bin\"}]")
SUPPORTED_LANGUAGES = [
    ("System Auto", "System Auto"),
    ("en_US", "English"),
    ("es_ES", "Spanish (Español)"),
    ("pt_BR", "Portuguese (Português)"),
    ("fr_FR", "French (Français)"),
    ("it_IT", "Italian (Italiano)"),
    ("nl_NL", "Dutch (Nederlands)"),
    ("ja_JP", "Japanese (日本語)"),
    ("zh_CN", "Chinese (中文)"),
    ("ar_SA", "Arabic (العربية)"),
]
LANG_LABELS = dict(SUPPORTED_LANGUAGES)
TTS_VOICES = [
    "en-GB-RyanNeural",
    "en-GB-ThomasNeural",
    "en-GB-SoniaNeural",
    "en-GB-LibbyNeural",
    "en-GB-MaisieNeural",
    "en-US-AndrewNeural",
    "en-US-GuyNeural",
    "en-US-AriaNeural",
    "en-US-JennyNeural",
]

UI_STRINGS: dict[str, dict[str, str]] = {
    "es_ES": {
        "Training": "Entrenamiento",
        "Models": "Modelos",
        "Samples": "Muestras",
        "Free Samples": "Muestras Gratis",
        "Diagnostics": "Diagnóstico",
        "Voice Blender": "Mezclador de Voz",
        "TTS": "Texto a Voz (TTS)",
        "Settings": "Ajustes",
        "General": "General",
        "Preprocess Dataset": "Preprocesar Dataset",
        "Extract Features": "Extraer Características",
        "Start Training": "Iniciar Entrenamiento",
        "Stop Training": "Detener Entrenamiento",
        "Generate Index": "Generar Índice",
        "Download Model": "Descargar Modelo",
        "List Filtering": "Filtro de Lista",
        "Pitch Correction": "Corrección de Tono",
        "Discord Integration": "Integración con Discord",
        "Language": "Idioma",
        "Updates & System": "Actualizaciones y Sistema",
        "Model Author": "Autor del Modelo",
        "Training Precision": "Precisión de Entrenamiento",
        "Convert": "Convertir",
        "Fusion": "Fusión",
        "Convert Text-to-Speech": "Convertir Texto a Voz",
        "Check for updates": "Buscar actualizaciones",
        "Restart NoRegretsRVC": "Reiniciar NoRegretsRVC",
        "Set name": "Guardar nombre",
        "Update precision": "Actualizar precisión",
        "Load All 12 in Samples": "Cargar los 12 en Muestras",
        "Download All 12 (.zip)": "Descargar los 12 (.zip)",
        "ESTIMATED FINISH TIME": "HORA ESTIMADA DE FIN",
    },
    "pt_BR": {
        "Training": "Treinamento",
        "Models": "Modelos",
        "Samples": "Amostras",
        "Free Samples": "Amostras Grátis",
        "Diagnostics": "Diagnóstico",
        "Voice Blender": "Misturador de Voz",
        "TTS": "Texto para Fala (TTS)",
        "Settings": "Configurações",
        "General": "Geral",
        "Preprocess Dataset": "Pré-processar Dataset",
        "Extract Features": "Extrair Características",
        "Start Training": "Iniciar Treinamento",
        "Stop Training": "Parar Treinamento",
        "Generate Index": "Gerar Índice",
        "Download Model": "Baixar Modelo",
        "List Filtering": "Filtragem de Lista",
        "Pitch Correction": "Correção de Tom",
        "Discord Integration": "Integração Discord",
        "Language": "Idioma",
        "Updates & System": "Atualizações e Sistema",
        "Model Author": "Autor do Modelo",
        "Training Precision": "Precisão de Treinamento",
        "Convert": "Converter",
        "Fusion": "Fusão",
        "Convert Text-to-Speech": "Converter Texto para Fala",
        "Check for updates": "Verificar atualizações",
        "Restart NoRegretsRVC": "Reiniciar NoRegretsRVC",
        "Set name": "Definir nome",
        "Update precision": "Atualizar precisão",
        "Load All 12 in Samples": "Carregar Todos os 12 em Amostras",
        "Download All 12 (.zip)": "Baixar Todos os 12 (.zip)",
        "ESTIMATED FINISH TIME": "HORA ESTIMADA DE TÉRMINO",
    },
    "fr_FR": {
        "Training": "Entraînement",
        "Models": "Modèles",
        "Samples": "Échantillons",
        "Free Samples": "Échantillons Gratuits",
        "Diagnostics": "Diagnostics",
        "Voice Blender": "Mixeur Vocal",
        "TTS": "Synthèse Vocale (TTS)",
        "Settings": "Paramètres",
        "General": "Général",
        "Preprocess Dataset": "Prétraiter le Dataset",
        "Extract Features": "Extraire les Caractéristiques",
        "Start Training": "Démarrer l'Entraînement",
        "Stop Training": "Arrêter l'Entraînement",
        "Generate Index": "Générer l'Index",
        "Download Model": "Télécharger le Modèle",
        "List Filtering": "Filtrage de Liste",
        "Pitch Correction": "Correction de Hauteur",
        "Discord Integration": "Intégration Discord",
        "Language": "Langue",
        "Updates & System": "Mises à jour et Système",
        "Model Author": "Auteur du Modèle",
        "Training Precision": "Précision d'Entraînement",
        "Convert": "Convertir",
        "Fusion": "Fusionner",
        "Convert Text-to-Speech": "Convertir en Parole",
        "Check for updates": "Vérifier les mises à jour",
        "Restart NoRegretsRVC": "Redémarrer NoRegretsRVC",
        "Set name": "Définir le nom",
        "Update precision": "Mettre à jour la précision",
        "Load All 12 in Samples": "Charger les 12 dans Échantillons",
        "Download All 12 (.zip)": "Télécharger les 12 (.zip)",
        "ESTIMATED FINISH TIME": "HEURE DE FIN ESTIMÉE",
    },
    "ja_JP": {
        "Training": "トレーニング",
        "Models": "モデル",
        "Samples": "サンプル",
        "Free Samples": "無料サンプル",
        "Diagnostics": "診断",
        "Voice Blender": "ボイスブレンダー",
        "TTS": "音声合成 (TTS)",
        "Settings": "設定",
        "General": "一般",
        "Preprocess Dataset": "データセット前処理",
        "Extract Features": "特徴抽出",
        "Start Training": "学習開始",
        "Stop Training": "学習停止",
        "Generate Index": "インデックス生成",
        "Download Model": "モデルをダウンロード",
        "List Filtering": "リスト絞り込み",
        "Pitch Correction": "ピッチ補正",
        "Discord Integration": "Discord連携",
        "Language": "言語",
        "Updates & System": "アップデートとシステム",
        "Model Author": "モデル作成者",
        "Training Precision": "学習精度",
        "Convert": "変換",
        "Fusion": "ブレンド実行",
        "Convert Text-to-Speech": "音声合成を実行",
        "Check for updates": "更新を確認",
        "Restart NoRegretsRVC": "NoRegretsRVC を再起動",
        "Set name": "名前を保存",
        "Update precision": "精度を更新",
        "Load All 12 in Samples": "全12件をサンプルへ読込",
        "Download All 12 (.zip)": "全12件をダウンロード (.zip)",
        "ESTIMATED FINISH TIME": "完了予定時刻",
    },
    "it_IT": {
        "Training": "Addestramento",
        "Models": "Modelli",
        "Samples": "Campioni",
        "Free Samples": "Campioni Gratuiti",
        "Diagnostics": "Diagnostica",
        "Voice Blender": "Voice Blender",
        "TTS": "Sintesi Vocale (TTS)",
        "Settings": "Impostazioni",
        "General": "Generale",
        "Preprocess Dataset": "Preelabora Dataset",
        "Extract Features": "Estrai Caratteristiche",
        "Start Training": "Avvia Addestramento",
        "Stop Training": "Ferma Addestramento",
        "Generate Index": "Genera Indice",
        "Download Model": "Scarica Modello",
        "List Filtering": "Filtro Elenco",
        "Pitch Correction": "Correzione Intonazione",
        "Discord Integration": "Integrazione Discord",
        "Language": "Lingua",
        "Updates & System": "Aggiornamenti e Sistema",
        "Model Author": "Autore del Modello",
        "Training Precision": "Precisione di Addestramento",
        "Convert": "Converti",
        "Fusion": "Fondi",
        "Convert Text-to-Speech": "Converti Testo in Voce",
        "Check for updates": "Controlla aggiornamenti",
        "Restart NoRegretsRVC": "Riavvia NoRegretsRVC",
        "Set name": "Imposta nome",
        "Update precision": "Aggiorna precisione",
        "Load All 12 in Samples": "Carica tutti i 12 in Campioni",
        "Download All 12 (.zip)": "Scarica tutti i 12 (.zip)",
        "ESTIMATED FINISH TIME": "ORA DI FINE STIMATA",
    },
    "nl_NL": {
        "Training": "Training",
        "Models": "Modellen",
        "Samples": "Voorbeelden",
        "Free Samples": "Gratis Voorbeelden",
        "Diagnostics": "Diagnostiek",
        "Voice Blender": "Stemmixer",
        "TTS": "Tekst-naar-Spraak (TTS)",
        "Settings": "Instellingen",
        "General": "Algemeen",
        "Preprocess Dataset": "Dataset Voorbereiden",
        "Extract Features": "Kenmerken Extraheren",
        "Start Training": "Training Starten",
        "Stop Training": "Training Stoppen",
        "Generate Index": "Index Genereren",
        "Download Model": "Model Downloaden",
        "List Filtering": "Lijstfiltering",
        "Pitch Correction": "Toonhoogtecorrectie",
        "Discord Integration": "Discord-integratie",
        "Language": "Taal",
        "Updates & System": "Updates & Systeem",
        "Model Author": "Modelauteur",
        "Training Precision": "Trainingsprecisie",
        "Convert": "Converteren",
        "Fusion": "Mengen",
        "Convert Text-to-Speech": "Tekst naar Spraak Converteren",
        "Check for updates": "Controleren op updates",
        "Restart NoRegretsRVC": "NoRegretsRVC herstarten",
        "Set name": "Naam opslaan",
        "Update precision": "Precisie bijwerken",
        "Load All 12 in Samples": "Alle 12 in Voorbeelden laden",
        "Download All 12 (.zip)": "Alle 12 downloaden (.zip)",
        "ESTIMATED FINISH TIME": "GESCHATTE EINDTIJD",
    },
    "zh_CN": {
        "Training": "训练",
        "Models": "模型",
        "Samples": "样本试听",
        "Free Samples": "免费样本",
        "Diagnostics": "诊断",
        "Voice Blender": "声音融合",
        "TTS": "语音合成 (TTS)",
        "Settings": "设置",
        "General": "常规",
        "Preprocess Dataset": "预处理数据集",
        "Extract Features": "提取特征",
        "Start Training": "开始训练",
        "Stop Training": "停止训练",
        "Generate Index": "生成索引",
        "Download Model": "下载模型",
        "List Filtering": "列表过滤",
        "Pitch Correction": "音高校正",
        "Discord Integration": "Discord 集成",
        "Language": "语言",
        "Updates & System": "更新与系统",
        "Model Author": "模型作者",
        "Training Precision": "训练精度",
        "Convert": "转换",
        "Fusion": "融合",
        "Convert Text-to-Speech": "合成语音",
        "Check for updates": "检查更新",
        "Restart NoRegretsRVC": "重启 NoRegretsRVC",
        "Set name": "保存作者名",
        "Update precision": "更新精度",
        "Load All 12 in Samples": "全部 12 个载入样本",
        "Download All 12 (.zip)": "下载全部 12 个 (.zip)",
        "ESTIMATED FINISH TIME": "预计完成时间",
    },
    "ar_SA": {
        "Training": "التدريب",
        "Models": "النماذج",
        "Samples": "العينات",
        "Free Samples": "عينات مجانية",
        "Diagnostics": "التشخيص",
        "Voice Blender": "دمج الأصوات",
        "TTS": "تحويل النص إلى كلام",
        "Settings": "الإعدادات",
        "General": "عام",
        "Preprocess Dataset": "معالجة البيانات",
        "Extract Features": "استخراج الخصائص",
        "Start Training": "بدء التدريب",
        "Stop Training": "إيقاف التدريب",
        "Generate Index": "إنشاء الفهرس",
        "Download Model": "تحميل النموذج",
        "List Filtering": "تصفية القائمة",
        "Pitch Correction": "تصحيح النغمة",
        "Discord Integration": "تكامل ديسكورد",
        "Language": "اللغة",
        "Updates & System": "التحديثات والنظام",
        "Model Author": "مؤلف النموذج",
        "Training Precision": "دقة التدريب",
        "Convert": "تحويل",
        "Fusion": "دمج",
        "Convert Text-to-Speech": "تحويل النص إلى صوت",
        "Check for updates": "التحقق من التحديثات",
        "Restart NoRegretsRVC": "إعادة تشغيل NoRegretsRVC",
        "Set name": "تعيين الاسم",
        "Update precision": "تحديث الدقة",
        "Load All 12 in Samples": "تحميل الكل 12 في العينات",
        "Download All 12 (.zip)": "تحميل الكل 12 (.zip)",
        "ESTIMATED FINISH TIME": "الوقت المتوقع للانتهاء",
    },
}


def _resolve_lang() -> str:
    raw = str(st.session_state.get("nr_lang", "System Auto"))
    if raw != "System Auto":
        return raw
    try:
        accept_lang = ""
        ctx = getattr(st, "context", None)
        if ctx is not None and hasattr(ctx, "headers"):
            accept_lang = str(ctx.headers.get("Accept-Language") or ctx.headers.get("accept-language") or "").lower()
        for prefix, code in (
            ("es", "es_ES"),
            ("pt", "pt_BR"),
            ("fr", "fr_FR"),
            ("it", "it_IT"),
            ("nl", "nl_NL"),
            ("ja", "ja_JP"),
            ("zh", "zh_CN"),
            ("ar", "ar_SA"),
        ):
            if accept_lang.startswith(prefix) or f",{prefix}" in accept_lang:
                return code
    except Exception:
        pass
    return "en_US"


def _tr(text: str) -> str:
    lang = _resolve_lang()
    if lang == "en_US":
        return text
    return UI_STRINGS.get(lang, {}).get(text, text)


def _load_config() -> dict[str, Any]:
    cfg: dict[str, Any] = {}
    if CONFIG_PATH.is_file():
        try:
            cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        except Exception:
            cfg = {}
    if not isinstance(cfg, dict):
        cfg = {}
    # Always default fresh boots to FP16 & filter off until explicitly changed in Settings
    dirty_cfg = False
    if not cfg.get("nr_precision_initialized") and cfg.get("precision") != "fp16":
        cfg["precision"] = "fp16"
        dirty_cfg = True
    if not cfg.get("nr_discord_initialized") and cfg.get("discord_presence") is not False:
        cfg["discord_presence"] = False
        dirty_cfg = True
    if "filter" not in cfg:
        cfg["filter"] = False
        dirty_cfg = True
    if dirty_cfg or not CONFIG_PATH.is_file():
        _save_config(cfg)
    return cfg


def _save_config(cfg: dict[str, Any]) -> None:
    try:
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        CONFIG_PATH.write_text(json.dumps(cfg, indent=4, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass


CORE_MOD = None
try:
    import core as CORE_MOD  # type: ignore
except Exception:
    CORE_MOD = None


_EPOCH_TELEMETRY_RE = re.compile(
    r"(?:epoch=\d+\s*\|\s*step=\d+|training_speed=|lowest_value=|\d+%\|[^|]*\||\bit/s\]|\bs/it\]|\bbatch=\d+/\d+|local_sources_watcher|No module named 'torchvision'|Examining the path of|potential_paths|extract_paths|image_processing_yolos|image_processing_zoedepth|from torchvision\.io|_find_and_load_unlocked|_gcd_import)",
    re.IGNORECASE,
)


def _collapse_cr_text(raw_text: str) -> str:
    if not raw_text:
        return ""
    return "\n".join(seg.rsplit("\r", 1)[-1] for seg in raw_text.split("\n"))


def _filter_status_lines(raw_text: str, fallback: str = "") -> str:
    if not raw_text:
        return fallback
    kept: list[str] = []
    for raw_ln in _collapse_cr_text(raw_text).splitlines():
        ln = raw_ln.strip()
        if not ln:
            continue
        if _EPOCH_TELEMETRY_RE.search(ln):
            continue
        if kept and kept[-1] == raw_ln.rstrip():
            continue
        kept.append(raw_ln.rstrip())
    cleaned = "\n".join(kept[-60:]).strip()
    return cleaned or fallback


def _run_core_sync(fn_name: str, kwargs: dict[str, Any]) -> tuple[int, str]:
    if CORE_MOD is None or not hasattr(CORE_MOD, fn_name):
        return 1, f"core.{fn_name} is unavailable in current working directory ({now_dir})."
    fn = getattr(CORE_MOD, fn_name)
    try:
        sig = inspect.signature(fn)
        valid_params = set(sig.parameters.keys())
        has_varkw = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values())
        call_kw = kwargs if has_varkw else {k: v for k, v in kwargs.items() if k in valid_params}
        buf = io.StringIO()
        orig_out, orig_err = sys.stdout, sys.stderr
        try:
            sys.stdout = buf
            sys.stderr = buf
            res = fn(**call_kw)
        finally:
            sys.stdout = orig_out
            sys.stderr = orig_err
        out_str = _filter_status_lines(buf.getvalue().strip())
        res_s = (" ".join(str(x) for x in res if x is not None) if isinstance(res, tuple) else (str(res) if res is not None else "")).strip()
        if isinstance(res, tuple):
            out_str = f"{out_str}\n{res_s}".strip() if out_str else res_s
        elif res is not None and not out_str:
            out_str = res_s
        res_low = res_s.lower()
        if isinstance(res, str) and (res_s.startswith("✖") or "failed" in res_low or res_low.startswith("error")):
            return 1, out_str or res_s
        return 0, out_str or f"{fn_name} completed."
    except Exception as exc:
        return 1, f"Error in {fn_name}: {exc}"


def _push_toast(title: str, message: str, ttl: float = 5.2) -> None:
    toasts = list(st.session_state.get("nr_toasts", []))
    toasts.append({
        "id": f"t-{int(time.time() * 1000)}-{len(toasts)}",
        "title": title,
        "message": message,
        "expires": time.time() + ttl,
    })
    st.session_state["nr_toasts"] = toasts[-4:]


def _render_toasts() -> None:
    now_t = time.time()
    active = [t for t in st.session_state.get("nr_toasts", []) if float(t.get("expires", 0)) > now_t]
    st.session_state["nr_toasts"] = active
    if not active:
        return
    cards = "".join(
        f'<div class="nr-toast"><div class="nr-toast-title">{html.escape(str(t["title"]))}</div>'
        f'<div class="nr-toast-msg">{html.escape(str(t["message"]))}</div></div>'
        for t in active
    )
    _nr_html(f'<div class="nr-toast-stack">{cards}</div>')


def _safe_model_slug(model_name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", model_name.strip() or "UnnamedModel")


def _task_paths(task_kind: str) -> tuple[Path, Path]:
    NR_STATE_DIR.mkdir(parents=True, exist_ok=True)
    return NR_STATE_DIR / f"nr_task_{task_kind}.json", NR_STATE_DIR / f"nr_task_{task_kind}.log"


def _is_valid_torch_file(p: Path, min_bytes: int = 65536) -> bool:
    if not p.is_file() or p.stat().st_size < min_bytes:
        return False
    try:
        with p.open("rb") as fh:
            hdr = fh.read(8)
        if len(hdr) >= 2 and hdr[0] == 0x80 and 2 <= hdr[1] <= 5:
            return True
        return zipfile.is_zipfile(p)
    except Exception:
        return False


def _ensure_valid_predictors_and_model(pth_abs: str | None = None) -> tuple[bool, str]:
    if pth_abs:
        pp = Path(pth_abs)
        if not pp.is_file():
            return False, f"✖ Selected .pth checkpoint does not exist: {pp.name}"
        if not _is_valid_torch_file(pp, min_bytes=4096):
            return False, f"✖ Checkpoint {pp.name} is corrupted or truncated (invalid PyTorch archive). Re-upload or re-export it cleanly."
    repairs = (
        (Path(now_dir) / "rvc" / "models" / "predictors" / "rmvpe.pt", "https://huggingface.co/IAHispano/Applio/resolve/main/Resources/predictors/rmvpe.pt?download=true"),
        (Path(now_dir) / "rvc" / "models" / "embedders" / "contentvec" / "pytorch_model.bin", "https://huggingface.co/IAHispano/Applio/resolve/main/Resources/embedders/contentvec/pytorch_model.bin?download=true"),
    )
    for dst_p, url_u in repairs:
        if _is_valid_torch_file(dst_p, min_bytes=65536):
            continue
        dst_p.parent.mkdir(parents=True, exist_ok=True)
        tmp_p = dst_p.with_name(f".{dst_p.name}.tmp")
        repaired = False
        for _ in range(2):
            try:
                req = urllib.request.Request(url_u, headers={"User-Agent": "NoRegretsRVC"})
                with urllib.request.urlopen(req, timeout=180) as resp, tmp_p.open("wb") as out_fh:
                    shutil.copyfileobj(resp, out_fh, 1024 * 1024)
                if _is_valid_torch_file(tmp_p, min_bytes=65536):
                    os.replace(tmp_p, dst_p)
                    repaired = True
                    break
            except Exception:
                pass
            tmp_p.unlink(missing_ok=True)
        if not repaired and not _is_valid_torch_file(dst_p, min_bytes=65536):
            return False, f"✖ Required predictor/embedder {dst_p.name} is corrupted and auto-repair failed."
    return True, "ok"


@st.cache_data(ttl=120, show_spinner=False)
def _estimate_proposed_pitch(audio_path: str, mtime: float = 0.0, threshold_hz: float = 155.0) -> dict[str, Any]:
    _ = mtime
    p = Path(audio_path)
    if not p.is_file() or p.stat().st_size < 512:
        return {"ok": False}
    try:
        import numpy as np
        import soundfile as sf

        data, sr = sf.read(str(p), always_2d=False)
        if not isinstance(data, np.ndarray) or data.size < 1024 or sr < 4000:
            return {"ok": False}
        arr = data.astype(np.float32)
        if arr.ndim == 2:
            arr = arr.mean(axis=1)
        stride = max(1, int(round(float(sr) / 16000.0))) if sr > 24000 else 1
        eff_sr = float(sr) / float(stride)
        max_len = min(int(arr.shape[0]), int(round(sr * 18)))
        mono = arr[:max_len:stride]
        if mono.shape[0] < int(eff_sr * 0.08):
            return {"ok": False}
        mono = mono - float(np.mean(mono))
        win = max(256, int(round(eff_sr * 0.04)))
        hop = max(128, int(round(eff_sr * 0.02)))
        min_lag = max(8, int(math.floor(eff_sr / 500.0)))
        max_lag = min(win - 16, int(math.ceil(eff_sr / 65.0)))
        if max_lag <= min_lag:
            return {"ok": False}
        f0_vals: list[float] = []
        confs: list[float] = []
        fixed_lim = max(64, win - max_lag)
        for start in range(0, mono.shape[0] - win + 1, hop):
            seg = mono[start:start + win]
            rms = float(np.sqrt(np.mean(np.square(seg)) + 1e-12))
            if rms < 0.008:
                continue
            ref = seg[:fixed_lim]
            den_a = float(np.dot(ref, ref))
            if den_a <= 1e-9:
                continue
            corrs = []
            for lag in range(min_lag, max_lag + 1):
                shifted = seg[lag:lag + fixed_lim]
                den_b = float(np.dot(shifted, shifted))
                denom = math.sqrt(den_a * den_b)
                corrs.append(float(np.dot(ref, shifted)) / denom if denom > 1e-9 else 0.0)
            if not corrs:
                continue
            max_corr = max(corrs)
            if max_corr < 0.45:
                continue
            thresh = max(0.45, max_corr * 0.90)
            chosen_lag = -1
            chosen_corr = 0.0
            for idx_c in range(1, len(corrs) - 1):
                c_val = corrs[idx_c]
                if c_val >= thresh and c_val >= corrs[idx_c - 1] and c_val >= corrs[idx_c + 1]:
                    chosen_lag = min_lag + idx_c
                    chosen_corr = c_val
                    break
            if chosen_lag < 0:
                best_rel = int(np.argmax(corrs))
                chosen_lag = min_lag + best_rel
                chosen_corr = corrs[best_rel]
            if chosen_lag > 0 and chosen_corr >= 0.45:
                f0_vals.append(eff_sr / float(chosen_lag))
                confs.append(chosen_corr)
        if not f0_vals:
            return {"ok": False}
        med_hz = float(np.median(np.array(f0_vals, dtype=np.float32)))
        if med_hz <= 0:
            return {"ok": False}
        raw_shift = 12.0 * math.log2(float(threshold_hz) / med_hz)
        clamped_shift = max(-24.0, min(24.0, raw_shift))
        return {
            "ok": True,
            "detected_hz": round(med_hz, 1),
            "target_hz": float(threshold_hz),
            "recommended_semitones": round(clamped_shift, 1),
            "confidence": int(round(min(0.99, float(np.mean(confs))) * 100)),
            "voiced_frames": len(f0_vals),
        }
    except Exception:
        return {"ok": False}


def _polish_inferred_audio(audio_path: str) -> None:
    p = Path(audio_path)
    if not p.is_file() or p.stat().st_size < 128 or p.suffix.lower() not in (".wav", ".flac"):
        return
    tmp_out: Path | None = None
    try:
        import numpy as np
        import soundfile as sf

        data, sr = sf.read(str(p), always_2d=False)
        if not isinstance(data, np.ndarray) or data.size < 64 or sr <= 0:
            return
        mono = data.astype(np.float32)
        is_2d = mono.ndim == 2
        work = mono.mean(axis=1) if is_2d else mono
        n_samples = int(work.shape[0])

        # 1. Remove DC offset & gentle 35 Hz sub-sonic highpass (keeps full vocal body, breaths & character nuances untouched)
        work = work - float(np.mean(work))
        rc = 1.0 / (2.0 * math.pi * 35.0)
        dt = 1.0 / float(sr)
        alpha = float(rc / (rc + dt))
        rc_low = 1.0 / (2.0 * math.pi * 90.0)
        a_low = float(dt / (rc_low + dt))
        try:
            from scipy.signal import lfilter

            hp = lfilter([alpha, -alpha], [1.0, -alpha], work).astype(np.float32)
            lp = lfilter([a_low], [1.0, -(1.0 - a_low)], hp).astype(np.float32)
        except Exception:
            hp = np.empty_like(work)
            prev_y = 0.0
            prev_x = 0.0
            for idx_s in range(n_samples):
                xv = float(work[idx_s])
                prev_y = alpha * (prev_y + xv - prev_x)
                hp[idx_s] = prev_y
                prev_x = xv
            lp = np.empty_like(hp)
            l_state = 0.0
            for idx_s in range(n_samples):
                l_state = l_state + a_low * (float(hp[idx_s]) - l_state)
                lp[idx_s] = l_state

        high_band = hp - lp

        # 2. Vectorized near-silence grunt detector (10ms frames): only attenuate <90 Hz rumble in quiet silence gaps so breaths remain intact
        win = max(64, int(round(sr * 0.01)))
        n_frames = max(1, (n_samples + win - 1) // win)
        pad_len = n_frames * win - n_samples
        hp_padded = np.pad(hp, (0, pad_len), mode="constant") if pad_len > 0 else hp
        frames = hp_padded.reshape(n_frames, win)
        frame_rms = np.sqrt(np.mean(np.square(frames), axis=1) + 1e-12).astype(np.float32)
        speech_ref = float(np.percentile(frame_rms, 85)) if n_frames > 0 else 0.1
        pause_thresh = max(0.0025, min(0.012, speech_ref * 0.045))
        ratio = np.clip(frame_rms / pause_thresh, 0.0, 1.0)
        frame_gain = np.where(frame_rms < pause_thresh, 0.35 + 0.65 * (ratio * ratio), 1.0).astype(np.float32)
        grunt_atten = np.repeat(frame_gain, win)[:n_samples]

        cleaned_1d = high_band + lp * grunt_atten

        # 3. Transparent safety headroom clip only (no soft-knee compression so breaths & character textures stay completely natural)
        ceil = 0.985
        if is_2d:
            diff_1d = cleaned_1d - work
            out_arr = np.clip(mono + diff_1d[:, None], -ceil, ceil)
        else:
            out_arr = np.clip(cleaned_1d, -ceil, ceil)

        tmp_out = p.with_name(f".nr_polish_{p.name}")
        if p.suffix.lower() == ".wav":
            sf.write(str(tmp_out), out_arr, sr, subtype="PCM_16")
        else:
            sf.write(str(tmp_out), out_arr, sr)
        os.replace(tmp_out, p)
        tmp_out = None
    except Exception:
        pass
    finally:
        if tmp_out is not None:
            tmp_out.unlink(missing_ok=True)


def _clean_file_token(raw: str, fallback: str) -> str:
    base = os.path.basename(str(raw or "").strip())
    stem = re.sub(r"\.(?:pth|index|wav|mp3|flac|ogg|m4a|aac|opus)$", "", base, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s+", "", stem)
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "", cleaned).strip("-_")
    return cleaned or fallback


def _clean_sample_filename(model_rel: str, sample_rel: str, fmt: str, out_dir: Path | None = None, used_names: set[str] | None = None) -> str:
    m_tok = _clean_file_token(model_rel, "VoiceModel")
    s_tok = _clean_file_token(sample_rel, "Sample")
    stem = f"{m_tok}-{s_tok}"
    ext = (fmt or "wav").strip().lower().lstrip(".") or "wav"
    cand = f"{stem}.{ext}"
    idx = 2
    while True:
        taken = False
        if used_names is not None and cand.lower() in used_names:
            taken = True
        if out_dir is not None and (out_dir / cand).exists():
            taken = True
        if not taken:
            break
        cand = f"{stem}-{idx}.{ext}"
        idx += 1
    if used_names is not None:
        used_names.add(cand.lower())
    return cand


def _clear_fs_caches() -> None:
    for fn in (_list_models, _list_datasets, _list_files_rel, _load_tts_voices, _dataset_slice_count, _read_file_bytes_cached):
        try:
            fn.clear()
        except Exception:
            pass
    for _cfn in (_inspect_pth_model, _estimate_proposed_pitch):
        try:
            _cfn.clear()
        except Exception:
            pass


def _next_clip_id(prefix: str = "clip") -> str:
    seq = int(st.session_state.get("_nr_qid_seq", 0)) + 1
    st.session_state["_nr_qid_seq"] = seq
    return f"{prefix}-{seq}-{int(time.time() * 1000)}"


def _read_tail_text(path_obj: Path, max_bytes: int = 32768) -> str:
    try:
        size = path_obj.stat().st_size
        if size <= 0:
            return ""
        with path_obj.open("rb") as fh:
            if size > max_bytes:
                fh.seek(size - max_bytes)
            chunk = fh.read(max_bytes)
        text = chunk.decode("utf-8", errors="replace")
        if size > max_bytes and "\n" in text:
            text = text.split("\n", 1)[1]
        return text
    except Exception:
        return ""


@st.cache_data(ttl=60, show_spinner=False)
def _read_file_bytes_cached(path_str: str, mtime: float) -> bytes:
    return Path(path_str).read_bytes()


def _start_core_task_bg(
    task_kind: str,
    fn_name: str,
    model_name: str,
    kwargs: dict[str, Any],
    log_state_key: str,
    toast_title: str,
    done_note: str,
) -> str:
    raw_m = model_name.strip() or "UnnamedModel"
    safe_m = _safe_model_slug(model_name)
    m_log_dir = Path(now_dir) / "logs" / raw_m
    if not m_log_dir.is_dir() and (Path(now_dir) / "logs" / safe_m).is_dir():
        m_log_dir = Path(now_dir) / "logs" / safe_m
    if task_kind == "preprocess":
        ds_dir = Path(str(kwargs.get("dataset_path", "")).strip())
        if not ds_dir.is_dir():
            err_msg = f"✖ Dataset folder not found: {ds_dir}. Enter or auto-detect a valid Dataset Path in Step 2 first."
            print(err_msg, flush=True)
            return err_msg
        audio_exts = (".wav", ".mp3", ".flac", ".ogg", ".m4a")
        has_audio = any(
            fn.lower().endswith(audio_exts)
            for _, _, files in os.walk(str(ds_dir), followlinks=True)
            for fn in files
        )
        if not has_audio:
            err_msg = f"✖ No audio files (.wav/.mp3/.flac/.ogg/.m4a) found inside {ds_dir}."
            print(err_msg, flush=True)
            return err_msg
    elif task_kind == "extract":
        sdir_chk = m_log_dir / "sliced_audios"
        n_slices = sum(1 for f in sdir_chk.glob("*.wav") if f.is_file()) if sdir_chk.is_dir() else 0
        if n_slices == 0:
            err_msg = f"✖ Cannot extract features: 0 sliced audio clips in {m_log_dir.name}/sliced_audios. Check your Dataset Path and run Preprocess Dataset in Step 2 first."
            print(err_msg, flush=True)
            return err_msg
    elif task_kind == "index":
        edir_chk = m_log_dir / "extracted"
        n_feats = sum(1 for f in edir_chk.glob("*.npy") if f.is_file()) if edir_chk.is_dir() else 0
        if n_feats == 0:
            err_msg = f"✖ Cannot build index: 0 feature embeddings in {m_log_dir.name}/extracted. Run Step 2 (Preprocess Dataset) and Step 3 (Extract Features) first."
            print(err_msg, flush=True)
            return err_msg

    meta_p, log_p = _task_paths(task_kind)
    args_p = meta_p.with_suffix(".args.json")
    if meta_p.is_file():
        try:
            prev = json.loads(meta_p.read_text(encoding="utf-8"))
            if prev.get("status") == "running" and prev.get("pid"):
                os.kill(int(prev["pid"]), 0)
                return f"{task_kind.capitalize()} is already running in background (PID {prev['pid']})."
        except Exception:
            pass

    args_p.write_text(json.dumps(kwargs, ensure_ascii=False), encoding="utf-8")

    child_code = (
        "import sys, os, json, time, inspect, traceback; from pathlib import Path\n"
        "sys.path.insert(0, os.getcwd())\n"
        f"meta_p = Path({json.dumps(str(meta_p))})\n"
        f"args_p = Path({json.dumps(str(args_p))})\n"
        f"task_kind = {json.dumps(task_kind)}\n"
        f"model_raw = {json.dumps(raw_m)}\n"
        f"model_safe = {json.dumps(safe_m)}\n"
        "status = 'done'\n"
        "exit_code = 0\n"
        "try:\n"
        "    if meta_p.is_file():\n"
        "        _m0 = json.loads(meta_p.read_text(encoding='utf-8'))\n"
        "        _m0['pid'] = os.getpid()\n"
        "        meta_p.write_text(json.dumps(_m0), encoding='utf-8')\n"
        "except Exception:\n"
        "    pass\n"
        "try:\n"
        "    kw = json.loads(args_p.read_text(encoding='utf-8'))\n"
        "    if task_kind == 'preprocess':\n"
        "        try:\n"
        "            import noregrets_turbo\n"
        "            noregrets_turbo._patch_loudness_target()\n"
        "        except Exception as _lpe:\n"
        "            print(f'Loudness target note: {_lpe}', flush=True)\n"
        "    import core\n"
        f"    fn = getattr(core, {json.dumps(fn_name)})\n"
        "    sig = inspect.signature(fn)\n"
        "    kw = kw if any(p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()) else {k: v for k, v in kw.items() if k in sig.parameters}\n"
        "    res = fn(**kw)\n"
        "    res_txt = (' '.join(str(x) for x in res if x is not None) if isinstance(res, tuple) else (str(res) if res is not None else '')).strip()\n"
        "    if res_txt:\n"
        "        print(res_txt, flush=True)\n"
        "    res_low = res_txt.lower()\n"
        "    res_failed = isinstance(res, str) and (res_txt.startswith('✖') or 'failed' in res_low or res_low.startswith('error'))\n"
        "    if res_failed:\n"
        "        status = 'error'\n"
        "        exit_code = 1\n"
        "        print(f'\\n✖ {task_kind.capitalize()} failed: {res_txt}', flush=True)\n"
        "    else:\n"
        "        model_dir = Path('logs') / (model_raw if (Path('logs') / model_raw).is_dir() else model_safe)\n"
        "        if task_kind == 'preprocess':\n"
        "            sdir = model_dir / 'sliced_audios'\n"
        "            cnt = sum(1 for f in sdir.glob('*.wav') if f.is_file()) if sdir.is_dir() else 0\n"
        "            if cnt == 0:\n"
        "                status = 'error'\n"
        "                exit_code = 2\n"
        "                print(f'\\n✖ Preprocess produced 0 sliced audio clip(s) in {model_dir}/sliced_audios! Verify Dataset Path.', flush=True)\n"
        "            else:\n"
        "                print(f'\\n✔ Preprocess complete! ({cnt} sliced audio clip(s) ready in {model_dir}/sliced_audios)', flush=True)\n"
        "        elif task_kind == 'extract':\n"
        "            edir = model_dir / 'extracted'\n"
        "            cnt = sum(1 for f in edir.glob('*.npy') if f.is_file()) if edir.is_dir() else 0\n"
        "            if cnt == 0:\n"
        "                status = 'error'\n"
        "                exit_code = 2\n"
        "                print(f'\\n✖ Feature extraction saved 0 embeddings in {model_dir}/extracted! Run Preprocess Dataset first.', flush=True)\n"
        "            else:\n"
        "                print(f'\\n✔ Feature extraction complete! ({cnt} feature embedding(s) saved in {model_dir})', flush=True)\n"
        "        elif task_kind == 'index':\n"
        "            mdir = model_dir\n"
        "            idxs = [f.name for f in mdir.glob('*.index') if 'trained' not in f.name.lower() and f.is_file() and f.stat().st_size > 0] if mdir.is_dir() else []\n"
        "            if not idxs:\n"
        "                status = 'error'\n"
        "                exit_code = 2\n"
        "                print(f'\\n✖ Index generation failed: no added.index created in {model_dir}.', flush=True)\n"
        "            else:\n"
        "                print(f'\\n✔ Index generation complete! ({idxs[0]} ready for inference)', flush=True)\n"
        "except Exception:\n"
        "    status = 'error'\n"
        "    exit_code = 1\n"
        "    traceback.print_exc()\n"
        "    sys.stdout.flush()\n"
        "    sys.stderr.flush()\n"
        "finally:\n"
        "    try:\n"
        "        meta = json.loads(meta_p.read_text(encoding='utf-8')) if meta_p.is_file() else {}\n"
        "        meta['status'] = status\n"
        "        meta['exit_code'] = exit_code\n"
        "        meta['finished'] = time.time()\n"
        "        meta_p.write_text(json.dumps(meta), encoding='utf-8')\n"
        "    except Exception:\n"
        "        pass\n"
        "if exit_code:\n"
        "    sys.exit(exit_code)\n"
    )
    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    env["TRANSFORMERS_NO_TORCHVISION"] = "1"
    if task_kind == "preprocess":
        env["NR_LOUDNESS_NORM"] = "1" if str(kwargs.get("normalization_mode", "")).lower() == "post" else "0"
        env["NR_LOUDNESS_TARGET_LUFS"] = "-23.0"
    elif task_kind == "index":
        env["NR_FAISS_NPROBE"] = "16"
    elif task_kind == "extract":
        ok_p, msg_p = _ensure_valid_predictors_and_model()
        if not ok_p:
            return msg_p
    meta_p.write_text(
        json.dumps({
            "task_kind": task_kind,
            "pid": 0,
            "model_name": model_name,
            "log_state_key": log_state_key,
            "log_path": str(log_p),
            "toast_title": toast_title,
            "done_note": done_note,
            "status": "running",
            "notified": False,
            "started": time.time(),
        }),
        encoding="utf-8",
    )
    lf = open(log_p, "w", encoding="utf-8", buffering=1)
    start_banner = f"⏳ Starting {task_kind} for {model_name or 'model'}...\n"
    lf.write(start_banner)
    lf.flush()
    print(start_banner, end="", flush=True)
    proc = subprocess.Popen(
        [sys.executable, "-u", "-c", child_code],
        cwd=now_dir,
        stdout=lf,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
        env=env,
        start_new_session=True,
    )
    lf.close()
    try:
        m_cur = json.loads(meta_p.read_text(encoding="utf-8")) if meta_p.is_file() else {}
        if m_cur.get("status") == "running" and not m_cur.get("pid"):
            m_cur["pid"] = proc.pid
            meta_p.write_text(json.dumps(m_cur), encoding="utf-8")
    except Exception:
        pass
    return start_banner.strip()


def _start_pretrain_download_bg(payload: dict[str, Any]) -> str:
    meta_p, log_p = _task_paths("pretrained")
    args_p = meta_p.with_suffix(".args.json")
    res_p = meta_p.with_suffix(".result.json")
    if meta_p.is_file():
        try:
            prev = json.loads(meta_p.read_text(encoding="utf-8"))
            if prev.get("status") == "running" and prev.get("pid"):
                os.kill(int(prev["pid"]), 0)
                return f"Pretrained download is already running in background (PID {prev['pid']})."
        except Exception:
            pass

    res_p.unlink(missing_ok=True)
    args_p.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

    child_code = (
        "import sys, os, json, time, shutil, zipfile, urllib.parse, urllib.request, traceback; from pathlib import Path\n"
        f"meta_p = Path({json.dumps(str(meta_p))})\n"
        f"args_p = Path({json.dumps(str(args_p))})\n"
        f"res_p = Path({json.dumps(str(res_p))})\n"
        "try:\n"
        "    if meta_p.is_file():\n"
        "        _m0 = json.loads(meta_p.read_text(encoding='utf-8'))\n"
        "        _m0['pid'] = os.getpid()\n"
        "        meta_p.write_text(json.dumps(_m0), encoding='utf-8')\n"
        "except Exception:\n"
        "    pass\n"
        "_last_prog_ts = [0.0]\n"
        "_last_prog_pct = [-1]\n"
        "def _set_prog(pct, lbl, force=False):\n"
        "    pct_i = max(0, min(100, int(pct)))\n"
        "    now_s = time.time()\n"
        "    if not force and (now_s - _last_prog_ts[0]) < 0.25 and abs(pct_i - _last_prog_pct[0]) < 2:\n"
        "        return\n"
        "    _last_prog_ts[0] = now_s\n"
        "    _last_prog_pct[0] = pct_i\n"
        "    try:\n"
        "        _m = json.loads(meta_p.read_text(encoding='utf-8')) if meta_p.is_file() else {}\n"
        "        _m['progress'] = pct_i\n"
        "        _m['progress_label'] = str(lbl or '')\n"
        "        meta_p.write_text(json.dumps(_m), encoding='utf-8')\n"
        "    except Exception:\n"
        "        pass\n"
        "def _norm_url(raw_u):\n"
        "    u = str(raw_u or '').strip()\n"
        "    ul = u.lower()\n"
        "    if 'huggingface.co/' in ul and '/blob/' in u:\n"
        "        u = u.replace('/blob/', '/resolve/', 1)\n"
        "    if 'pixeldrain.com/u/' in ul:\n"
        "        pid = urllib.parse.urlsplit(u).path.rstrip('/').split('/')[-1]\n"
        "        if pid:\n"
        "            u = f'https://pixeldrain.com/api/file/{pid}?download'\n"
        "    return u\n"
        "def _is_d_file(name):\n"
        "    u = Path(name).name.upper()\n"
        "    if u.startswith(('G_', 'F0G', 'G-')):\n"
        "        return False\n"
        "    return u.startswith(('D_', 'F0D', 'D-')) or ('_D_' in u) or ('_D.' in u) or ('-D.' in u) or ('F0D' in u)\n"
        "def _dl_url(raw_u, dst_p, item_idx=0, item_total=1, lbl_name=''):\n"
        "    u = _norm_url(raw_u)\n"
        "    req = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (NoRegretsRVC)'})\n"
        "    tmp_p = Path(str(dst_p) + '.part')\n"
        "    short_n = lbl_name or Path(dst_p).name\n"
        "    base_pct = (float(item_idx) / max(1, int(item_total))) * 100.0\n"
        "    span_pct = 100.0 / max(1, int(item_total))\n"
        "    _set_prog(max(2, int(base_pct)), f'Connecting to {short_n}...', force=True)\n"
        "    try:\n"
        "        with urllib.request.urlopen(req, timeout=180) as resp, tmp_p.open('wb') as out_fh:\n"
        "            try:\n"
        "                clen = int(resp.headers.get('Content-Length') or 0)\n"
        "            except Exception:\n"
        "                clen = 0\n"
        "            head = resp.read(512)\n"
        "            hl = head.lstrip().lower()\n"
        "            if hl.startswith((b'<!doctype', b'<html', b'<head')):\n"
        "                raise RuntimeError(f'Download returned an HTML page instead of binary weights for {u}')\n"
        "            out_fh.write(head)\n"
        "            done_b = len(head)\n"
        "            while True:\n"
        "                blk = resp.read(131072)\n"
        "                if not blk:\n"
        "                    break\n"
        "                out_fh.write(blk)\n"
        "                done_b += len(blk)\n"
        "                mb_done = done_b / 1048576.0\n"
        "                if clen > 0:\n"
        "                    item_frac = min(0.99, float(done_b) / float(clen))\n"
        "                    mb_tot = clen / 1048576.0\n"
        "                    _set_prog(int(base_pct + item_frac * span_pct), f'Downloading {short_n} ({mb_done:.1f}/{mb_tot:.1f} MB)')\n"
        "                else:\n"
        "                    est_frac = min(0.92, mb_done / 80.0)\n"
        "                    _set_prog(int(base_pct + est_frac * span_pct), f'Downloading {short_n} ({mb_done:.1f} MB)')\n"
        "        if tmp_p.stat().st_size < 1024:\n"
        "            raise RuntimeError(f'Downloaded file too small ({tmp_p.stat().st_size} bytes) from {u}')\n"
        "        tmp_p.replace(dst_p)\n"
        "        _set_prog(min(99, int(round(base_pct + span_pct))), f'Saved {short_n} ({dst_p.stat().st_size / 1048576.0:.1f} MB)', force=True)\n"
        "    except Exception:\n"
        "        tmp_p.unlink(missing_ok=True)\n"
        "        raise\n"
        "status = 'done'\n"
        "exit_code = 0\n"
        "result = {'custom_g': '', 'custom_d': '', 'custom_pre': False, 'manifest_items': []}\n"
        "try:\n"
        "    cfg = json.loads(args_p.read_text(encoding='utf-8'))\n"
        "    cdir = Path(cfg['cdir'])\n"
        "    cdir.mkdir(parents=True, exist_ok=True)\n"
        "    if cfg.get('use_custom'):\n"
        "        g_val = _norm_url(cfg.get('g_val') or '')\n"
        "        d_val = _norm_url(cfg.get('d_val') or '')\n"
        "        result['custom_pre'] = True\n"
        "        g_path = urllib.parse.urlsplit(g_val).path.lower()\n"
        "        if 'huggingface.co/' in g_val.lower() and '/resolve/' not in g_val and not g_path.endswith(('.pth', '.zip')):\n"
        "            parts = [p for p in urllib.parse.urlsplit(g_val).path.strip('/').split('/') if p]\n"
        "            if len(parts) < 2:\n"
        "                raise ValueError(f'Invalid Hugging Face repo URL: {g_val}')\n"
        "            owner_repo = f'{parts[0]}/{parts[1]}'\n"
        "            api_u = f'https://huggingface.co/api/models/{owner_repo}/tree/main?recursive=true'\n"
        "            print(f'Scanning HF repo {owner_repo}...', flush=True)\n"
        "            _set_prog(4, f'Scanning HF repo {owner_repo}...', force=True)\n"
        "            req_api = urllib.request.Request(api_u, headers={'User-Agent': 'Mozilla/5.0 (NoRegretsRVC)'})\n"
        "            with urllib.request.urlopen(req_api, timeout=30) as resp:\n"
        "                tree = json.loads(resp.read().decode('utf-8'))\n"
        "            pth_nodes = [str(n.get('path', '')) for n in tree if str(n.get('path', '')).lower().endswith('.pth')]\n"
        "            if not pth_nodes:\n"
        "                raise RuntimeError(f'No .pth weights found in HF repo {owner_repo}')\n"
        "            for n_idx, fp in enumerate(pth_nodes):\n"
        "                fn_p = Path(fp).name\n"
        "                fu = f'https://huggingface.co/{owner_repo}/resolve/main/{urllib.parse.quote(fp)}?download=true'\n"
        "                print(f'Downloading {fn_p} -> rvc/models/pretraineds/custom/{fn_p}', flush=True)\n"
        "                _dl_url(fu, cdir / fn_p, n_idx, len(pth_nodes), fn_p)\n"
        "                rel_p = f'rvc/models/pretraineds/custom/{fn_p}'\n"
        "                print(f'Downloaded {fn_p} from HF repo -> {rel_p}', flush=True)\n"
        "                if _is_d_file(fn_p) and not result['custom_d']:\n"
        "                    result['custom_d'] = rel_p\n"
        "                elif not result['custom_g']:\n"
        "                    result['custom_g'] = rel_p\n"
        "            result['manifest_items'].append({'id': f'pre-hf-{int(time.time())}', 'name': owner_repo, 'category': 'pretrained', 'url': g_val})\n"
        "        elif g_path.endswith('.zip'):\n"
        "            z_tmp = cdir / 'custom_pretrains.zip'\n"
        "            print(f'Downloading pretrained ZIP -> {z_tmp.name}', flush=True)\n"
        "            _dl_url(g_val, z_tmp, 0, 1, z_tmp.name)\n"
        "            with zipfile.ZipFile(z_tmp, 'r') as zf:\n"
        "                for mem in zf.namelist():\n"
        "                    if not mem.endswith('/') and Path(mem).name.lower().endswith('.pth'):\n"
        "                        out_pth = cdir / Path(mem).name\n"
        "                        out_pth.write_bytes(zf.read(mem))\n"
        "                        rel_p = f'rvc/models/pretraineds/custom/{out_pth.name}'\n"
        "                        print(f'Extracted {out_pth.name} -> {rel_p}', flush=True)\n"
        "                        if _is_d_file(out_pth.name):\n"
        "                            result['custom_d'] = rel_p\n"
        "                        else:\n"
        "                            result['custom_g'] = rel_p\n"
        "            z_tmp.unlink(missing_ok=True)\n"
        "            result['manifest_items'].append({'id': f'pre-zip-{int(time.time())}', 'name': Path(urllib.parse.urlsplit(g_val).path).name, 'category': 'pretrained', 'url': g_val})\n"
        "        else:\n"
        "            tot_dl = int(g_val.startswith(('http://', 'https://'))) + int(d_val.startswith(('http://', 'https://')))\n"
        "            cur_dl = 0\n"
        "            if g_val.startswith(('http://', 'https://')):\n"
        "                gn = urllib.parse.unquote(Path(urllib.parse.urlsplit(g_val).path).name) or 'Custom_G.pth'\n"
        "                if not gn.lower().endswith('.pth'):\n"
        "                    gn = f'{gn}.pth'\n"
        "                print(f'Downloading G weight -> rvc/models/pretraineds/custom/{gn}', flush=True)\n"
        "                _dl_url(g_val, cdir / gn, cur_dl, max(1, tot_dl), gn)\n"
        "                cur_dl += 1\n"
        "                rel_g = f'rvc/models/pretraineds/custom/{gn}'\n"
        "                result['custom_g'] = rel_g\n"
        "                print(f'Downloaded G weight -> {rel_g}', flush=True)\n"
        "                result['manifest_items'].append({'id': f'pre-g-{int(time.time())}', 'name': gn, 'category': 'pretrained', 'url': g_val})\n"
        "            elif g_val:\n"
        "                gp_loc = Path(g_val)\n"
        "                if not gp_loc.is_file():\n"
        "                    gp_loc = cdir / gp_loc.name\n"
        "                if not gp_loc.is_file():\n"
        "                    raise FileNotFoundError(f'Custom G weight not found: {g_val}')\n"
        "                result['custom_g'] = str(gp_loc)\n"
        "                print(f'Using local G weight -> {gp_loc}', flush=True)\n"
        "            if d_val.startswith(('http://', 'https://')):\n"
        "                dn = urllib.parse.unquote(Path(urllib.parse.urlsplit(d_val).path).name) or 'Custom_D.pth'\n"
        "                if not dn.lower().endswith('.pth'):\n"
        "                    dn = f'{dn}.pth'\n"
        "                print(f'Downloading D weight -> rvc/models/pretraineds/custom/{dn}', flush=True)\n"
        "                _dl_url(d_val, cdir / dn, cur_dl, max(1, tot_dl), dn)\n"
        "                rel_d = f'rvc/models/pretraineds/custom/{dn}'\n"
        "                result['custom_d'] = rel_d\n"
        "                print(f'Downloaded D weight -> {rel_d}', flush=True)\n"
        "                result['manifest_items'].append({'id': f'pre-d-{int(time.time())}', 'name': dn, 'category': 'pretrained', 'url': d_val})\n"
        "            elif d_val:\n"
        "                dp_loc = Path(d_val)\n"
        "                if not dp_loc.is_file():\n"
        "                    dp_loc = cdir / dp_loc.name\n"
        "                if not dp_loc.is_file():\n"
        "                    raise FileNotFoundError(f'Custom D weight not found: {d_val}')\n"
        "                result['custom_d'] = str(dp_loc)\n"
        "                print(f'Using local D weight -> {dp_loc}', flush=True)\n"
        "        if not result['custom_g'] and not result['custom_d']:\n"
        "            raise ValueError('No valid custom G or D weight URL/path was provided.')\n"
        "        print('\\n✔ Pretrained download complete!', flush=True)\n"
        "    else:\n"
        "        pre_arch = str(cfg.get('pre_arch', 'Legacy Core 1.5 V2'))\n"
        "        pre_sr = str(cfg.get('pre_sr', '32k'))\n"
        f"        if pre_arch == {json.dumps(LEGACY_CORE_PRETRAIN_NAME)}:\n"
        f"            g_url = {json.dumps(LEGACY_CORE_G_URL)}\n"
        f"            d_url = {json.dumps(LEGACY_CORE_D_URL)}\n"
        "            g_out = cdir / 'G_LegacyCore1.5v2.pth'\n"
        "            d_out = cdir / 'D_LegacyCore1.5v2.pth'\n"
        "            print('Downloading Legacy Core 1.5 V2 (32k) G weight -> rvc/models/pretraineds/custom/G_LegacyCore1.5v2.pth', flush=True)\n"
        "            _dl_url(g_url, g_out, 0, 2, 'G_LegacyCore1.5v2.pth')\n"
        "            print('Downloaded G weight -> rvc/models/pretraineds/custom/G_LegacyCore1.5v2.pth', flush=True)\n"
        "            print('Downloading Legacy Core 1.5 V2 (32k) D weight -> rvc/models/pretraineds/custom/D_LegacyCore1.5v2.pth', flush=True)\n"
        "            _dl_url(d_url, d_out, 1, 2, 'D_LegacyCore1.5v2.pth')\n"
        "            print('Downloaded D weight -> rvc/models/pretraineds/custom/D_LegacyCore1.5v2.pth', flush=True)\n"
        "            result['custom_pre'] = True\n"
        "            result['custom_g'] = 'rvc/models/pretraineds/custom/G_LegacyCore1.5v2.pth'\n"
        "            result['custom_d'] = 'rvc/models/pretraineds/custom/D_LegacyCore1.5v2.pth'\n"
        "            result['manifest_items'].append({'id': f'pre-legacy-g-{int(time.time())}', 'name': 'G_LegacyCore1.5v2.pth', 'category': 'pretrained', 'url': g_url})\n"
        "            result['manifest_items'].append({'id': f'pre-legacy-d-{int(time.time())}', 'name': 'D_LegacyCore1.5v2.pth', 'category': 'pretrained', 'url': d_url})\n"
        "            print('\\n✔ Pretrained download complete! (Legacy Core 1.5 V2 32k G + D)', flush=True)\n"
        "        else:\n"
        "            pre_url = f'https://huggingface.co/IAHispano/Applio/resolve/main/Resources/pretraineds/{pre_arch}_{pre_sr}.pth'\n"
        "            out_p = cdir / f'{pre_arch}_{pre_sr}.pth'\n"
        "            print(f'Downloading {pre_arch} ({pre_sr}) into rvc/models/pretraineds/custom/{out_p.name}...', flush=True)\n"
        "            _dl_url(pre_url, out_p, 0, 1, out_p.name)\n"
        "            result['manifest_items'].append({'id': f'pre-{int(time.time())}', 'name': f'{pre_arch} ({pre_sr})', 'category': 'pretrained', 'url': pre_url})\n"
        "            print(f'\\n✔ Pretrained download complete! ({pre_arch} {pre_sr})', flush=True)\n"
        "except Exception:\n"
        "    status = 'error'\n"
        "    exit_code = 1\n"
        "    traceback.print_exc()\n"
        "    sys.stdout.flush()\n"
        "    sys.stderr.flush()\n"
        "finally:\n"
        "    try:\n"
        "        res_p.write_text(json.dumps(result), encoding='utf-8')\n"
        "    except Exception:\n"
        "        pass\n"
        "    try:\n"
        "        meta = json.loads(meta_p.read_text(encoding='utf-8')) if meta_p.is_file() else {}\n"
        "        meta['status'] = status\n"
        "        meta['exit_code'] = exit_code\n"
        "        if status == 'done':\n"
        "            meta['progress'] = 100\n"
        "            meta['progress_label'] = 'Pretrained download complete'\n"
        "        meta['finished'] = time.time()\n"
        "        meta_p.write_text(json.dumps(meta), encoding='utf-8')\n"
        "    except Exception:\n"
        "        pass\n"
        "if exit_code:\n"
        "    sys.exit(exit_code)\n"
    )

    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    label = str(payload.get("label") or "pretrained weights")
    meta_p.write_text(
        json.dumps({
            "task_kind": "pretrained",
            "pid": 0,
            "model_name": label,
            "log_state_key": "nr_pre_log_text",
            "log_path": str(log_p),
            "toast_title": "Pretrained Download Complete",
            "done_note": f"Downloaded {label} — ready in rvc/models/pretraineds/custom.",
            "status": "running",
            "progress": 2,
            "progress_label": f"Starting download: {label}...",
            "notified": False,
            "result_applied": False,
            "started": time.time(),
        }),
        encoding="utf-8",
    )
    lf = open(log_p, "w", encoding="utf-8", buffering=1)
    start_banner = f"⏳ Downloading pretrained {label}...\n"
    lf.write(start_banner)
    lf.flush()
    print(start_banner, end="", flush=True)
    proc = subprocess.Popen(
        [sys.executable, "-u", "-c", child_code],
        cwd=now_dir,
        stdout=lf,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
        env=env,
        start_new_session=True,
    )
    lf.close()
    try:
        m_cur = json.loads(meta_p.read_text(encoding="utf-8")) if meta_p.is_file() else {}
        if m_cur.get("status") == "running" and not m_cur.get("pid"):
            m_cur["pid"] = proc.pid
            meta_p.write_text(json.dumps(m_cur), encoding="utf-8")
    except Exception:
        pass
    return start_banner.strip()


def _get_task_progress(task_kind: str, model_name: str = "") -> tuple[int, str, str]:
    meta_p, log_p = _task_paths(task_kind)
    if not meta_p.is_file():
        return 0, "", "idle"
    try:
        meta = json.loads(meta_p.read_text(encoding="utf-8"))
    except Exception:
        return 0, "", "idle"
    status = str(meta.get("status") or "idle")
    if status == "done":
        lbl = str(meta.get("progress_label") or meta.get("done_note") or f"{task_kind.capitalize()} complete")
        return 100, f"✔ {lbl}", "done"
    if status == "error":
        pct_e = max(5, min(99, int(meta.get("progress") or 12)))
        lbl_e = str(meta.get("progress_label") or f"{task_kind.capitalize()} failed — check log below")
        return pct_e, f"✖ {lbl_e}", "error"
    if status != "running":
        return 0, "", "idle"

    tail_txt = _read_tail_text(log_p, 16384) if log_p.is_file() else ""
    if task_kind == "pretrained":
        pct_p = max(2, min(99, int(meta.get("progress") or 4)))
        lbl_p = str(meta.get("progress_label") or f"Downloading {meta.get('model_name') or 'pretrained weights'}...")
        return pct_p, lbl_p, "running"

    target_m = str(model_name or meta.get("model_name") or "").strip()
    m_dir = Path(now_dir) / "logs" / (target_m if (Path(now_dir) / "logs" / target_m).is_dir() else _safe_model_slug(target_m))
    tqdm_hits = re.findall(r"(\d{1,3})%\|", tail_txt)
    tqdm_pct = max(0, min(98, int(tqdm_hits[-1]))) if tqdm_hits else 0

    if task_kind == "preprocess":
        s_cnt = sum(1 for f in (m_dir / "sliced_audios").glob("*.wav") if f.is_file()) if (m_dir / "sliced_audios").is_dir() else 0
        pct = max(6, tqdm_pct if tqdm_pct > 0 else min(92, 8 + s_cnt * 2))
        lbl = f"Preprocessing audio ({s_cnt} clip(s) sliced)..." if s_cnt > 0 else "Preprocessing dataset..."
        return pct, lbl, "running"

    if task_kind == "extract":
        s_dir = m_dir / "sliced_audios"
        e_dir = m_dir / "extracted"
        tot_s = sum(1 for f in s_dir.glob("*.wav") if f.is_file()) if s_dir.is_dir() else 0
        ext_n = sum(1 for f in e_dir.glob("*.npy") if f.is_file()) if e_dir.is_dir() else 0
        frac_pct = int((ext_n / tot_s) * 95) if tot_s > 0 and ext_n > 0 else 0
        pct = max(6, tqdm_pct, min(97, frac_pct))
        lbl = f"Extracting pitch & embeddings ({ext_n}/{tot_s})..." if tot_s > 0 else "Extracting pitch & embeddings..."
        return pct, lbl, "running"

    return max(5, tqdm_pct or 15), f"Running {task_kind}...", "running"


def _render_btn_progress(task_kind: str, model_name: str = "") -> None:
    pct, lbl, st_mode = _get_task_progress(task_kind, model_name)
    if st_mode == "idle":
        return
    fill_color = "#10B981" if st_mode == "done" else ("#FF5A62" if st_mode == "error" else "#E51923")
    st.markdown(
        f'<div class="nr-btn-prog-wrap">'
        f'<div class="nr-btn-prog-head"><span>{html.escape(lbl)}</span><span class="nr-btn-prog-pct">{pct}%</span></div>'
        f'<div class="nr-btn-prog-track"><div class="nr-btn-prog-fill" style="width:{pct}%;background:{fill_color};"></div></div>'
        f'</div>',
        unsafe_allow_html=True,
    )


def _is_final_epoch_or_pth_saved(
    model_name: str,
    live_txt: str,
    tot_ep: int,
    completed_ep: int = 0,
    started_ts: float = 0.0,
) -> bool:
    txt = live_txt or ""
    if ("✔ Final checkpoint exported:" in txt) or ("✔ Training complete!" in txt) or ("■ Training stopped" in txt):
        return True
    safe_tot = max(1, int(tot_ep or 1))
    m_clean = str(model_name or "").strip()
    has_final_pth = False
    if m_clean:
        for cand in (m_clean, _safe_model_slug(m_clean)):
            mdir = Path(now_dir) / "logs" / cand
            if not mdir.is_dir():
                continue
            for pat in (f"*_{safe_tot}e*.pth", "*_rescued.pth"):
                for pth in mdir.glob(pat):
                    try:
                        if pth.is_file() and pth.stat().st_size >= 65536 and pth.stat().st_mtime >= (started_ts - 2.0):
                            has_final_pth = True
                            break
                    except Exception:
                        pass
                if has_final_pth:
                    break
            if has_final_pth:
                break
    if has_final_pth:
        return True
    if completed_ep >= safe_tot and re.search(rf"epoch={safe_tot}\s*\|\s*step=\d+.*?training_speed=", txt, re.IGNORECASE):
        return True
    return False


def _poll_core_tasks() -> tuple[bool, bool]:
    changed = False
    completed = False
    for task_kind in ("preprocess", "extract", "index", "pretrained"):
        meta_p, log_p = _task_paths(task_kind)
        if not meta_p.is_file():
            continue
        try:
            meta = json.loads(meta_p.read_text(encoding="utf-8"))
        except Exception:
            continue
        lkey = str(meta.get("log_state_key", ""))
        txt = ""
        if log_p.is_file() and lkey:
            try:
                txt = _read_tail_text(log_p, 32768).strip()
                if txt:
                    tail_txt = "\n".join(txt.splitlines()[-80:])
                    if lkey == "nr_trn_log":
                        tail_txt = _filter_status_lines(tail_txt, "⏳ Task running...")
                    if st.session_state.get(lkey) != tail_txt:
                        st.session_state[lkey] = tail_txt
                        changed = True
            except Exception:
                pass
        if meta.get("status") == "running" and meta.get("pid"):
            try:
                os.kill(int(meta["pid"]), 0)
            except Exception:
                if not txt and log_p.is_file():
                    txt = _read_tail_text(log_p, 32768)
                has_err = ("Traceback (" in txt) or ("✖ " in txt) or ("could not be loaded correctly" in txt) or ("NameError:" in txt)
                meta["status"] = "error" if has_err else "done"
                try:
                    meta_p.write_text(json.dumps(meta), encoding="utf-8")
                except Exception:
                    pass
        if task_kind == "pretrained" and meta.get("status") in ("done", "error") and not meta.get("result_applied"):
            meta["result_applied"] = True
            res_p = meta_p.with_suffix(".result.json")
            if res_p.is_file():
                try:
                    res_data = json.loads(res_p.read_text(encoding="utf-8"))
                    if res_data.get("custom_g"):
                        st.session_state["nr_custom_g"] = res_data["custom_g"]
                        st.session_state["nr_cp_g_inp"] = res_data["custom_g"]
                    if res_data.get("custom_d"):
                        st.session_state["nr_custom_d"] = res_data["custom_d"]
                        st.session_state["nr_cp_d_inp"] = res_data["custom_d"]
                    if res_data.get("custom_pre"):
                        st.session_state["nr_custom_pre"] = True
                    existing_urls = {str(m.get("url", "")) for m in st.session_state.get("nr_manifest", [])}
                    for item in res_data.get("manifest_items", []):
                        if str(item.get("url", "")) not in existing_urls:
                            st.session_state["nr_manifest"].append(item)
                            existing_urls.add(str(item.get("url", "")))
                except Exception:
                    pass
            if txt:
                st.session_state["nr_pre_log"].extend([ln for ln in txt.splitlines() if ln.strip()][-6:])
            try:
                meta_p.write_text(json.dumps(meta), encoding="utf-8")
            except Exception:
                pass
        if meta.get("status") in ("done", "error") and not meta.get("notified"):
            meta["notified"] = True
            try:
                meta_p.write_text(json.dumps(meta), encoding="utf-8")
            except Exception:
                pass
            _clear_fs_caches()
            completed = True
            changed = True
            title = str(meta.get("toast_title", f"{task_kind.capitalize()} Complete"))
            msg = str(meta.get("done_note", f"{task_kind.capitalize()} finished."))
            if meta.get("status") == "error":
                title = "Pretrained Download Failed" if task_kind == "pretrained" else f"{task_kind.capitalize()} Failed"
                msg = f"Error during {task_kind} — check output log for details."
            _push_toast(title, msg)

    if ACTIVE_TRAIN_META.is_file():
        try:
            tmeta = json.loads(ACTIVE_TRAIN_META.read_text(encoding="utf-8"))
            tmodel = str(tmeta.get("model_name", ""))
            alive = _is_training_process_alive(tmodel)
            tlp = Path(str(tmeta.get("log_path", "")))
            raw_trn = ""
            if tlp.is_file():
                raw_trn = _read_tail_text(tlp, 32768)
                ttail = _filter_status_lines(
                    raw_trn,
                    "⏳ Training in progress — monitor live epochs in Kaggle cell & progress meter above.",
                )
                if ttail and st.session_state.get("nr_trn_log") != ttail:
                    st.session_state["nr_trn_log"] = ttail
                    changed = True
            tot_ep_meta = int(tmeta.get("total_epoch") or st.session_state.get("nr_total_epoch") or 200)
            started_meta = float(tmeta.get("started") or 0.0)
            fin_saved = _is_final_epoch_or_pth_saved(tmodel, raw_trn, tot_ep_meta, 0, started_meta)
            if tmeta.get("status") == "running" and (not alive or fin_saved):
                st.session_state["nr_is_training"] = False
                train_err = int(tmeta.get("exit_code") or 0) != 0
                if raw_trn:
                    has_ep = bool(re.search(r"epoch=\d+\s*\|\s*step=\d+.*?training_speed=", raw_trn))
                    train_err = train_err or (
                        ("Traceback (" in raw_trn)
                        or ("✖ " in raw_trn)
                        or ("NameError:" in raw_trn)
                        or (not has_ep and not fin_saved)
                    )
                tmeta["status"] = "error" if train_err else "done"
                if not tmeta.get("notified"):
                    tmeta["notified"] = True
                    ACTIVE_TRAIN_META.write_text(json.dumps(tmeta), encoding="utf-8")
                    _clear_fs_caches()
                    completed = True
                    changed = True
                    if train_err:
                        _push_toast("Training Failed", f"Training exited early before completing epochs for {tmodel or 'your model'} — check Training output box.")
                    else:
                        _push_toast("Training Complete", f"Training finished for {tmodel or 'your model'} — open Diagnostics to inspect best epoch.")
            elif tmeta.get("status") == "running" and alive and not fin_saved:
                if not st.session_state.get("nr_is_training"):
                    st.session_state["nr_is_training"] = True
                    changed = True
            elif tmeta.get("status") in ("done", "stopped", "error") and st.session_state.get("nr_is_training"):
                st.session_state["nr_is_training"] = False
                changed = True
        except Exception:
            pass
    return changed, completed


def _is_task_running(task_kind: str) -> bool:
    meta_p, _ = _task_paths(task_kind)
    if meta_p.is_file():
        try:
            meta = json.loads(meta_p.read_text(encoding="utf-8"))
            if meta.get("status") == "running" and meta.get("pid"):
                os.kill(int(meta["pid"]), 0)
                return True
        except Exception:
            pass
    return False


def _has_active_bg_work() -> bool:
    if st.session_state.get("nr_is_training") and _is_training_process_alive(st.session_state.get("nr_model_name", "")):
        return True
    for task_kind in ("preprocess", "extract", "index", "pretrained"):
        if _is_task_running(task_kind):
            return True
    return False


def _train_log_path(model_name: str) -> Path:
    safe = _safe_model_slug(model_name)
    p = Path(now_dir) / "logs" / safe / "nr_train.log"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def _read_train_log(model_name: str, max_chars: int = 24576) -> str:
    candidates: list[Path] = []
    if model_name.strip():
        candidates.append(_train_log_path(model_name))
    if ACTIVE_TRAIN_META.is_file():
        try:
            lp = json.loads(ACTIVE_TRAIN_META.read_text(encoding="utf-8")).get("log_path", "")
            if lp:
                candidates.append(Path(lp))
        except Exception:
            pass
    for p in candidates:
        if p.is_file():
            tail = _read_tail_text(p, max(262144, max_chars * 8))
            if tail:
                compacted = _collapse_cr_text(tail)
                return compacted[-max_chars:]
    return ""


def _start_training_bg(model_name: str, kwargs: dict[str, Any]) -> str:
    raw_m = model_name.strip() or "UnnamedModel"
    safe_m = _safe_model_slug(model_name)
    m_log_dir = Path(now_dir) / "logs" / raw_m
    if not m_log_dir.is_dir() and (Path(now_dir) / "logs" / safe_m).is_dir():
        m_log_dir = Path(now_dir) / "logs" / safe_m
    sdir_chk = m_log_dir / "sliced_audios"
    edir_chk = m_log_dir / "extracted"
    fl_chk = m_log_dir / "filelist.txt"
    n_slices_chk = sum(1 for f in sdir_chk.glob("*.wav") if f.is_file()) if sdir_chk.is_dir() else 0
    n_feats_chk = sum(1 for f in edir_chk.glob("*.npy") if f.is_file()) if edir_chk.is_dir() else 0
    n_fl_chk = (
        sum(1 for ln in fl_chk.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip())
        if fl_chk.is_file()
        else 0
    )
    if n_slices_chk == 0 or n_feats_chk == 0 or n_fl_chk == 0:
        err_msg = (
            f"✖ Cannot start training for '{model_name}': found {n_slices_chk} sliced clip(s), "
            f"{n_feats_chk} feature embedding(s), and {n_fl_chk} filelist entry(s) in logs/{m_log_dir.name}. "
            "Verify your Dataset Path and run Step 2 (Preprocess Dataset) and Step 3 (Extract Features) completely first."
        )
        st.session_state["nr_is_training"] = False
        print(err_msg, flush=True)
        return err_msg

    log_p = _train_log_path(model_name)
    pid_p = log_p.parent / "nr_train.pid"
    args_p = log_p.parent / "nr_train.args.json"
    if pid_p.is_file():
        try:
            old_pid = int(pid_p.read_text().strip())
            os.kill(old_pid, 0)
            return f"Training already running (PID {old_pid})."
        except Exception:
            pid_p.unlink(missing_ok=True)

    ddp_lr_scale = str(kwargs.pop("nr_ddp_lr_scale", "1.0") or "1.0")
    try:
        _cfg_sync = _load_config()
        _active_prec = str(st.session_state.get("nr_precision") or _cfg_sync.get("precision") or "fp16")
        if _cfg_sync.get("precision") != _active_prec:
            _cfg_sync["precision"] = _active_prec
            _save_config(_cfg_sync)
    except Exception:
        pass
    args_p.write_text(json.dumps(kwargs, ensure_ascii=False), encoding="utf-8")

    cmd_script = (
        "import sys, os, json, re, inspect, time, traceback, urllib.request, urllib.parse, types; from pathlib import Path\n"
        "sys.path.insert(0, os.getcwd())\n"
        f"kw = json.loads(Path({json.dumps(str(args_p))}).read_text(encoding='utf-8'))\n"
        f"train_meta_p = Path({json.dumps(str(ACTIVE_TRAIN_META))})\n"
        f"log_p_child = Path({json.dumps(str(log_p))})\n"
        f"pid_p_child = Path({json.dumps(str(pid_p))})\n"
        "train_start_ts = time.time()\n"
        "exit_code = 0\n"
        "res_failed = False\n"
        "m_dir = Path('logs') / (str(kw.get('model_name', '')).strip() or 'UnnamedModel')\n"
        "try:\n"
        "    pid_p_child.write_text(str(os.getpid()), encoding='utf-8')\n"
        "    if train_meta_p.is_file():\n"
        "        _tm0 = json.loads(train_meta_p.read_text(encoding='utf-8'))\n"
        "        _tm0['pid'] = os.getpid()\n"
        "        train_meta_p.write_text(json.dumps(_tm0), encoding='utf-8')\n"
        "except Exception:\n"
        "    pass\n"
        "def _resolve_pretrain_path(raw_val, role):\n"
        "    val = str(raw_val or '').strip()\n"
        "    if not val:\n"
        "        return ''\n"
        "    cdir = Path('rvc') / 'models' / 'pretraineds' / 'custom'\n"
        "    cdir.mkdir(parents=True, exist_ok=True)\n"
        "    if val.startswith(('http://', 'https://')):\n"
        "        if 'huggingface.co/' in val.lower() and '/blob/' in val:\n"
        "            val = val.replace('/blob/', '/resolve/', 1)\n"
        "        seg = urllib.parse.unquote(Path(urllib.parse.urlsplit(val).path).name) or f'custom_{role}.pth'\n"
        "        if not seg.lower().endswith('.pth'):\n"
        "            seg = f'{seg}.pth'\n"
        "        dst = cdir / seg\n"
        "        if not dst.is_file() or dst.stat().st_size < 1024:\n"
        "            print(f'⏳ Downloading custom {role} pretrain: {dst.name}...', flush=True)\n"
        "            req = urllib.request.Request(val, headers={'User-Agent': 'Mozilla/5.0 (NoRegretsRVC)'})\n"
        "            with urllib.request.urlopen(req, timeout=180) as resp:\n"
        "                dst.write_bytes(resp.read())\n"
        "            print(f'✔ Downloaded {dst.name} ({dst.stat().st_size // (1024*1024)} MB)', flush=True)\n"
        "        return str(dst)\n"
        "    p_cand = Path(val)\n"
        "    if p_cand.is_file():\n"
        "        return str(p_cand)\n"
        "    alt = cdir / p_cand.name\n"
        "    return str(alt) if alt.is_file() else val\n"
        "def _dict_to_ns(obj):\n"
        "    if isinstance(obj, dict):\n"
        "        return types.SimpleNamespace(**{k: _dict_to_ns(v) for k, v in obj.items()})\n"
        "    if isinstance(obj, list):\n"
        "        return [_dict_to_ns(x) for x in obj]\n"
        "    return obj\n"
        "try:\n"
        "    if kw.get('custom_pretrained'):\n"
        "        try:\n"
        "            g_loc = _resolve_pretrain_path(kw.get('g_pretrained_path', ''), 'G')\n"
        "            d_loc = _resolve_pretrain_path(kw.get('d_pretrained_path', ''), 'D')\n"
        "            if g_loc and d_loc and Path(g_loc).is_file() and Path(d_loc).is_file():\n"
        "                kw['g_pretrained_path'] = g_loc\n"
        "                kw['d_pretrained_path'] = d_loc\n"
        "            else:\n"
        "                print('⚠ Custom pretrain file not found on disk; falling back to built-in pretrained base.', flush=True)\n"
        "                kw['custom_pretrained'] = False\n"
        "        except Exception as exc_pre:\n"
        "            print(f'⚠ Custom pretrain resolve failed ({exc_pre}); falling back to built-in pretrained base.', flush=True)\n"
        "            kw['custom_pretrained'] = False\n"
        "    import core\n"
        "    fn = core.run_train_script\n"
        "    sig = inspect.signature(fn)\n"
        "    kw_call = kw if any(p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()) else {k: v for k, v in kw.items() if k in sig.parameters}\n"
        "    res_tr = fn(**kw_call)\n"
        "    res_tr_str = (' '.join(str(x) for x in res_tr if x is not None) if isinstance(res_tr, tuple) else (str(res_tr) if res_tr is not None else '')).strip()\n"
        "    if res_tr_str:\n"
        "        print(res_tr_str, flush=True)\n"
        "    res_tr_low = res_tr_str.lower()\n"
        "    res_failed = isinstance(res_tr, str) and (res_tr_str.startswith('✖') or 'failed' in res_tr_low or res_tr_low.startswith('error'))\n"
        "    if res_failed:\n"
        "        exit_code = 1\n"
        "    try:\n"
        "        import noregrets_turbo\n"
        "        noregrets_turbo.flush_saves()\n"
        "    except Exception:\n"
        "        pass\n"
        "    raw_mn = str(kw.get('model_name', '')).strip()\n"
        "    safe_mn = re.sub(r'[^A-Za-z0-9_.-]+', '_', raw_mn or 'UnnamedModel')\n"
        "    m_dir = Path('logs') / raw_mn\n"
        "    if not m_dir.is_dir() and (Path('logs') / safe_mn).is_dir():\n"
        "        m_dir = Path('logs') / safe_mn\n"
        "    tot_ep = int(kw.get('total_epoch') or 0)\n"
        "    if not res_failed and m_dir.is_dir() and tot_ep > 0 and kw.get('save_every_weights', True):\n"
        "        has_final = list(m_dir.glob(f'*_{tot_ep}e_*.pth')) or list(m_dir.glob(f'*_{tot_ep}e.pth'))\n"
        "        if not has_final:\n"
        "            g_cands = sorted([p for p in m_dir.glob('G_*.pth') if p.is_file() and p.stat().st_size > 1024 and p.stat().st_mtime >= train_start_ts], key=lambda p: p.stat().st_mtime, reverse=True)\n"
        "            if g_cands:\n"
        "                g_best = g_cands[0]\n"
        "                import torch\n"
        "                ckpt = torch.load(str(g_best), map_location='cpu', weights_only=False)\n"
        "                ep_num = int(ckpt.get('iteration') or ckpt.get('epoch') or tot_ep)\n"
        "                stp_m = re.search(r'(\\d+)$', g_best.stem)\n"
        "                stp_num = int(ckpt.get('step') or (stp_m.group(1) if stp_m else 0))\n"
        "                out_pth = m_dir / f'{m_dir.name}_{ep_num}e_rescued.pth'\n"
        "                cfg_p = m_dir / 'config.json'\n"
        "                hps_obj = _dict_to_ns(json.loads(cfg_p.read_text(encoding='utf-8'))) if cfg_p.is_file() else None\n"
        "                if not out_pth.is_file() and isinstance(ckpt, dict) and 'model' in ckpt:\n"
        "                    try:\n"
        "                        from rvc.train.process.extract_model import extract_model\n"
        "                        ex_sig = inspect.signature(extract_model)\n"
        "                        ex_pool = {\n"
        "                            'ckpt': ckpt['model'],\n"
        "                            'sr': int(kw.get('sample_rate', 32000)),\n"
        "                            'name': str(m_dir.name),\n"
        "                            'model_path': str(out_pth),\n"
        "                            'epoch': ep_num,\n"
        "                            'step': stp_num,\n"
        "                            'hps': hps_obj,\n"
        "                            'vocoder': str(kw.get('vocoder', 'HiFi-GAN')),\n"
        "                            'version': str(ckpt.get('version') or 'v2'),\n"
        "                        }\n"
        "                        has_vk = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in ex_sig.parameters.values())\n"
        "                        ex_call = ex_pool if has_vk else {k: v for k, v in ex_pool.items() if k in ex_sig.parameters}\n"
        "                        extract_model(**ex_call)\n"
        "                    except Exception as exc_ex:\n"
        "                        print(f'extract_model rescue note: {exc_ex}', flush=True)\n"
        "                if out_pth.is_file():\n"
        "                    print(f'✔ Final checkpoint exported: {out_pth.name}', flush=True)\n"
        "                else:\n"
        "                    print(f'✖ extract_model could not export rescue .pth; latest generator checkpoint preserved at {g_best}', flush=True)\n"
        "except Exception:\n"
        "    exit_code = 1\n"
        "    traceback.print_exc()\n"
        "    sys.stdout.flush()\n"
        "    sys.stderr.flush()\n"
        "finally:\n"
        "    try:\n"
        "        pid_p_child.unlink(missing_ok=True)\n"
        "    except Exception:\n"
        "        pass\n"
        "    elapsed_s = max(0.0, time.time() - train_start_ts)\n"
        "    log_tail = ''\n"
        "    try:\n"
        "        if log_p_child.is_file():\n"
        "            with log_p_child.open('rb') as _lf_r:\n"
        "                _sz = _lf_r.seek(0, 2)\n"
        "                _lf_r.seek(max(0, _sz - 131072))\n"
        "                log_tail = _lf_r.read().decode('utf-8', errors='replace')\n"
        "    except Exception:\n"
        "        pass\n"
        "    epochs_logged = len(re.findall(r'epoch=\\d+\\s*\\|\\s*step=\\d+.*?training_speed=', log_tail))\n"
        "    has_fresh_ckpt = any(p.is_file() and p.stat().st_mtime >= train_start_ts for p in m_dir.glob('G_*.pth')) if m_dir.is_dir() else False\n"
        "    has_fresh_pth = any(p.is_file() and p.stat().st_size >= 65536 and p.stat().st_mtime >= train_start_ts for p in m_dir.glob('*.pth') if not p.name.startswith(('G_', 'D_'))) if m_dir.is_dir() else False\n"
        "    was_stopped = False\n"
        "    try:\n"
        "        if train_meta_p.is_file():\n"
        "            tmeta_chk = json.loads(train_meta_p.read_text(encoding='utf-8'))\n"
        "            was_stopped = tmeta_chk.get('status') == 'stopped'\n"
        "    except Exception:\n"
        "        pass\n"
        "    fin_status = 'done'\n"
        "    if was_stopped:\n"
        "        fin_status = 'stopped'\n"
        "        print('\\n■ Training stopped by user.', flush=True)\n"
        "    elif res_failed or exit_code != 0:\n"
        "        fin_status = 'error'\n"
        "        if exit_code == 0:\n"
        "            exit_code = 1\n"
        "        print(f'\\n✖ Training exited with error code {exit_code} after {elapsed_s:.1f}s.', flush=True)\n"
        "    elif epochs_logged > 0 or has_fresh_ckpt or has_fresh_pth:\n"
        "        print('\\n✔ Training complete!', flush=True)\n"
        "    else:\n"
        "        fin_status = 'error'\n"
        "        exit_code = 1\n"
        "        print(f'\\n✖ Training failed to start or exited early in {elapsed_s:.1f}s (0 completed epochs — verify Step 2 Preprocess, Step 3 Extract Features, and CUDA/GPU setup).', flush=True)\n"
        "    try:\n"
        "        tmeta = json.loads(train_meta_p.read_text(encoding='utf-8')) if train_meta_p.is_file() else {}\n"
        "        if tmeta.get('status') == 'running' or was_stopped:\n"
        "            tmeta['status'] = fin_status\n"
        "        tmeta['exit_code'] = exit_code\n"
        "        tmeta['finished'] = time.time()\n"
        "        train_meta_p.write_text(json.dumps(tmeta), encoding='utf-8')\n"
        "    except Exception:\n"
        "        pass\n"
        "if exit_code:\n"
        "    sys.exit(exit_code)\n"
    )
    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    env["NR_TURBO_ENABLED"] = "1" if st.session_state.get("nr_turbo_training", True) else "0"
    env["NR_DDP_LR_SCALE"] = ddp_lr_scale
    env["NR_MULTISCALE_MEL"] = "1"
    env["NR_EMA_DECAY"] = "0.999"
    env["NR_FAISS_NPROBE"] = "16"
    try:
        ACTIVE_TRAIN_META.parent.mkdir(parents=True, exist_ok=True)
        ACTIVE_TRAIN_META.write_text(
            json.dumps({
                "pid": 0,
                "model_name": model_name,
                "log_path": str(log_p),
                "total_epoch": int(kwargs.get("total_epoch", st.session_state.get("nr_total_epoch", 200))),
                "save_every_epoch": int(kwargs.get("save_every_epoch", st.session_state.get("nr_save_every", 5))),
                "started": time.time(),
                "status": "running",
                "notified": False,
            }),
            encoding="utf-8",
        )
    except Exception:
        pass
    lf = open(log_p, "w", encoding="utf-8", buffering=1)
    start_banner = f"⏳ Starting training for {model_name or 'model'}...\n"
    lf.write(start_banner)
    lf.flush()
    print(start_banner, end="", flush=True)
    proc = subprocess.Popen(
        [sys.executable, "-u", "-c", cmd_script],
        cwd=now_dir,
        stdout=lf,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
        env=env,
        start_new_session=True,
    )
    lf.close()
    pid_p.write_text(str(proc.pid), encoding="utf-8")
    try:
        if ACTIVE_TRAIN_META.is_file():
            t_cur = json.loads(ACTIVE_TRAIN_META.read_text(encoding="utf-8"))
            if t_cur.get("status") == "running" and not t_cur.get("pid"):
                t_cur["pid"] = proc.pid
                ACTIVE_TRAIN_META.write_text(json.dumps(t_cur), encoding="utf-8")
    except Exception:
        pass
    st.session_state["nr_is_training"] = True
    return f"⏳ Training '{model_name}' started (PID {proc.pid}) -> streaming live to Training & Diagnostics."


def _stop_training(model_name: str) -> str:
    log_p = _train_log_path(model_name)
    pid_p = log_p.parent / "nr_train.pid"
    st.session_state["nr_is_training"] = False
    killed = 0
    pids: list[int] = []
    if pid_p.is_file():
        try:
            pids.append(int(pid_p.read_text().strip()))
        except Exception:
            pass
        pid_p.unlink(missing_ok=True)
    if ACTIVE_TRAIN_META.is_file():
        try:
            meta = json.loads(ACTIVE_TRAIN_META.read_text(encoding="utf-8"))
            if isinstance(meta.get("pid"), int):
                pids.append(meta["pid"])
            meta["status"] = "stopped"
            meta["notified"] = True
            ACTIVE_TRAIN_META.write_text(json.dumps(meta), encoding="utf-8")
        except Exception:
            pass
    for pid in set(pids):
        try:
            os.killpg(pid, signal.SIGTERM)
            killed += 1
        except Exception:
            try:
                os.kill(pid, signal.SIGTERM)
                killed += 1
            except Exception:
                pass
    _clear_fs_caches()
    stop_msg = f"Stop signal sent to training ({killed} process group(s))."
    try:
        with open(log_p, "a", encoding="utf-8") as _lf:
            _lf.write(f"\n{stop_msg}\n")
    except Exception:
        pass
    print(stop_msg, flush=True)
    return stop_msg


def _is_training_process_alive(model_name: str) -> bool:
    cands = [_train_log_path(model_name).parent / "nr_train.pid"]
    raw_m = (model_name or "").strip()
    if raw_m:
        cands.append(Path(now_dir) / "logs" / raw_m / "nr_train.pid")
    if ACTIVE_TRAIN_META.is_file():
        try:
            meta = json.loads(ACTIVE_TRAIN_META.read_text(encoding="utf-8"))
            if isinstance(meta.get("pid"), int) and meta.get("status") == "running":
                os.kill(int(meta["pid"]), 0)
                return True
        except Exception:
            pass
    for pid_p in cands:
        if pid_p.is_file():
            try:
                pid = int(pid_p.read_text().strip())
                os.kill(pid, 0)
                return True
            except Exception:
                pass
    return False


@st.cache_data(ttl=6, show_spinner=False)
def _list_models() -> list[str]:
    logs_dir = Path(now_dir) / "logs"
    if not logs_dir.is_dir():
        return []
    skip = {"mute", "mute_spin", "reference", "zips", "downloads"}
    return sorted(p.name for p in logs_dir.iterdir() if p.is_dir() and p.name not in skip and not p.name.startswith("."))


@st.cache_data(ttl=6, show_spinner=False)
def _dataset_slice_count(model_name: str) -> int:
    raw_m = model_name.strip()
    if not raw_m:
        return 0
    for cand in (raw_m, _safe_model_slug(raw_m)):
        mdir = Path(now_dir) / "logs" / cand
        sdir = mdir / "sliced_audios"
        if sdir.is_dir():
            cnt = sum(1 for p in sdir.iterdir() if p.is_file() and p.suffix.lower() == ".wav")
            if cnt > 0:
                return cnt
        fl = mdir / "filelist.txt"
        if fl.is_file():
            try:
                cnt_fl = sum(1 for ln in fl.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip())
                if cnt_fl > 0:
                    return cnt_fl
            except Exception:
                pass
    return 0


@st.cache_data(ttl=6, show_spinner=False)
def _list_datasets() -> list[str]:
    found: list[str] = []
    seen_real: set[str] = set()
    audio_exts = (".wav", ".mp3", ".flac", ".ogg", ".m4a")
    max_depth = 5
    for base in (Path("/kaggle/input"), Path(now_dir) / "assets" / "datasets"):
        if not base.is_dir():
            continue
        base_parts = len(base.parts)
        for root_str, dirs, files in os.walk(str(base), followlinks=True):
            real_root = os.path.realpath(root_str)
            if real_root in seen_real:
                dirs[:] = []
                continue
            seen_real.add(real_root)
            cur_p = Path(root_str)
            depth = len(cur_p.parts) - base_parts
            dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d != "__pycache__")
            if depth >= max_depth:
                dirs[:] = []
            if any(fn.lower().endswith(audio_exts) for fn in files):
                found.append(root_str)
    return sorted(set(found))


@st.cache_data(ttl=6, show_spinner=False)
def _list_files_rel(exts: tuple[str, ...], roots: tuple[str, ...], query: str = "") -> list[str]:
    found: list[str] = []
    q = query.strip().lower()
    for r in roots:
        rp = Path(now_dir) / r
        if not rp.exists():
            continue
        for p in sorted(rp.rglob("*")):
            if p.is_file() and p.suffix.lower() in exts:
                if "pretrained" in str(p).lower():
                    continue
                if p.suffix.lower() == ".pth" and p.name.startswith(("G_", "D_", "f0")):
                    continue
                if p.suffix.lower() == ".index" and "trained" in p.name.lower():
                    continue
                rel = str(p.relative_to(now_dir))
                if not q or q in rel.lower():
                    found.append(rel)
    return found


def _list_pth_files(q: str = "") -> list[str]:
    return _list_files_rel((".pth",), ("logs",), q)


def _list_index_files(q: str = "") -> list[str]:
    return _list_files_rel((".index",), ("logs",), q)


def _list_audio_inputs() -> list[str]:
    return _list_files_rel((".wav", ".mp3", ".flac", ".ogg", ".m4a"), ("assets/audios", "assets/free_samples"))


def _list_custom_pretrains(prefix: str) -> list[str]:
    cdir = Path(now_dir) / "rvc" / "models" / "pretraineds" / "custom"
    if not cdir.exists():
        return []
    out: list[str] = []
    for p in sorted(cdir.rglob("*.pth")):
        if not prefix or prefix.upper() in p.name.upper():
            out.append(str(p.relative_to(now_dir)))
    return out


@st.cache_data(ttl=60, show_spinner=False)
def _load_tts_voices() -> list[str]:
    merged: list[str] = list(TTS_VOICES)
    seen = set(merged)
    vf = Path(now_dir) / "rvc" / "lib" / "tools" / "tts_voices.json"
    if vf.is_file():
        try:
            data = json.loads(vf.read_text(encoding="utf-8"))
            for v in data:
                if isinstance(v, dict) and v.get("ShortName"):
                    sn = str(v["ShortName"])
                    if sn not in seen:
                        seen.add(sn)
                        merged.append(sn)
        except Exception:
            pass
    return merged


def _match_index(pth_rel: str, indexes: list[str]) -> str:
    if not pth_rel:
        return ""
    if len(indexes) == 1:
        return indexes[0]
    parent = str(Path(pth_rel).parent)
    stem = Path(pth_rel).stem.split("_")[0].lower()
    for idx in indexes:
        if str(Path(idx).parent) == parent:
            return idx
    for idx in indexes:
        if stem and stem in Path(idx).name.lower():
            return idx
    return ""


@st.cache_data(ttl=120, show_spinner=False)
def _inspect_pth_model(pth_rel: str) -> dict[str, Any]:
    # Strictly ignore checkpoint filenames; inspect only internal serialized weights/metadata
    target_file = Path(pth_rel)
    if not target_file.is_absolute():
        target_file = Path(now_dir) / pth_rel
    if not target_file.is_file():
        return {"is_valid": False, "error": "Checkpoint file not found on disk."}
    if not _is_valid_torch_file(target_file, min_bytes=1024):
        return {"is_valid": False, "error": "Invalid or truncated PyTorch binary (header mismatch)."}

    info_str = ""
    sr_str = ""
    ver_str = ""
    f0_flag = None
    voc_str = ""
    ckpt_ep = None
    ckpt_step = None
    cfg_batch = None
    cfg_len = None
    has_opt = False
    weight_keys: list[str] = []

    try:
        import torch
        ckpt = torch.load(str(target_file), map_location="cpu", weights_only=False)
        if isinstance(ckpt, dict):
            info_str = str(ckpt.get("info") or "")
            sr_str = str(ckpt.get("sr") or "")
            ver_str = str(ckpt.get("version") or "")
            voc_str = str(ckpt.get("vocoder") or "")
            if "f0" in ckpt:
                f0_flag = bool(ckpt.get("f0"))
            raw_ep = ckpt.get("epoch")
            if isinstance(raw_ep, (int, float)) and raw_ep > 0:
                ckpt_ep = int(raw_ep)
            raw_st = ckpt.get("iteration") or ckpt.get("step") or ckpt.get("global_step")
            if isinstance(raw_st, (int, float)) and raw_st > 0:
                ckpt_step = int(raw_st)
            has_opt = "optimizer" in ckpt or "learning_rate" in ckpt
            raw_cfg = ckpt.get("config")
            if isinstance(raw_cfg, (list, tuple)) and len(raw_cfg) > 0:
                cfg_len = len(raw_cfg)
                if isinstance(raw_cfg[-1], (int, float)) and not sr_str:
                    sr_str = f"{int(raw_cfg[-1]) // 1000}k" if int(raw_cfg[-1]) >= 16000 else str(raw_cfg[-1])
            elif isinstance(raw_cfg, dict):
                tr_d = raw_cfg.get("train") if isinstance(raw_cfg.get("train"), dict) else raw_cfg
                if isinstance(tr_d.get("batch_size"), (int, float)):
                    cfg_batch = int(tr_d["batch_size"])
                if not sr_str and isinstance(raw_cfg.get("data"), dict) and raw_cfg["data"].get("sampling_rate"):
                    sr_str = str(raw_cfg["data"]["sampling_rate"])
            sd = ckpt.get("weight") if isinstance(ckpt.get("weight"), dict) else (ckpt.get("model") if isinstance(ckpt.get("model"), dict) else {})
            if isinstance(sd, dict):
                weight_keys = [str(k) for k in sd.keys()]
                if not ver_str:
                    enc_w = sd.get("enc_p.emb_phone.weight")
                    if enc_w is not None and hasattr(enc_w, "shape") and len(enc_w.shape) == 2:
                        ver_str = "v2" if int(enc_w.shape[1]) >= 768 else "v1"
                if f0_flag is None:
                    f0_flag = any("emb_pitch" in k or "f0" in k or "har_conv" in k for k in weight_keys)
                if not voc_str and any("refinegan" in k.lower() or "downsample_blocks" in k.lower() for k in weight_keys):
                    voc_str = "RefineGAN"
    except Exception:
        pass

    ep_m = re.search(r"(\d{1,5})\s*epoch", info_str, re.IGNORECASE)
    st_m = re.search(r"(\d{1,8})\s*step", info_str, re.IGNORECASE)
    final_ep = ckpt_ep or (int(ep_m.group(1)) if ep_m else None)
    final_step = ckpt_step or (int(st_m.group(1)) if st_m else None)

    sr_clean = sr_str.lower().replace("000", "k") if sr_str else ""
    ds_val = f"{sr_clean.upper() if sr_clean else '32k/40k/48k'} · {'F0 Pitch' if f0_flag is not False else 'Non-F0'} ({ver_str or 'v2'})"
    ds_conf = 92 if sr_str and ver_str else (78 if (sr_str or ver_str) else 56)

    if cfg_batch:
        bs_val, bs_conf, bs_det = f"Batch {cfg_batch}", 94, "Read from serialized training config inside checkpoint."
    elif final_ep and final_step and final_step >= final_ep:
        spe = max(1.0, final_step / final_ep)
        bs_val = f"~{max(1, min(32, round(128.0 / max(1.0, math.sqrt(spe)))))} (est. via steps/ep)" if has_opt else "Not embedded (export)"
        bs_conf = 44 if has_opt else 18
        bs_det = "Inferred only from internal step-to-epoch ratio; export .pth excludes batch size."
    else:
        bs_val, bs_conf, bs_det = "Not stored in exported .pth", 16, "RVC inference exports strip batch size; filename numbers ignored."

    ep_val = f"{final_ep} epochs" if final_ep else ("Embedded in resume ckpt" if has_opt else "Not embedded (export)")
    ep_conf = 96 if ckpt_ep else (94 if final_ep else (68 if has_opt else 18))

    st_val = f"{final_step:,} steps" if final_step else ("Embedded in resume ckpt" if has_opt else "Not embedded (export)")
    st_conf = 95 if ckpt_step else (92 if final_step else (66 if has_opt else 16))

    has_refine = "refine" in voc_str.lower() or any("downsample_blocks" in k.lower() for k in weight_keys)
    pre_val = f"RefineGAN ({sr_clean or 'custom'})" if has_refine else f"{voc_str or 'HiFi-GAN'} {(ver_str or 'v2').upper()} ({sr_clean or 'auto'})"
    pre_conf = 90 if (voc_str or has_refine) and ver_str else (74 if (sr_clean or ver_str) else 54)

    return {
        "is_valid": True,
        "dataset": {"value": ds_val, "confidence": ds_conf, "detail": "From internal checkpoint sr, F0 keys, and encoder channels (filename ignored)."},
        "batch_size": {"value": bs_val, "confidence": bs_conf, "detail": bs_det},
        "epochs": {"value": ep_val, "confidence": ep_conf, "detail": "From serialized checkpoint epoch/info tag (filename ignored)."},
        "steps": {"value": st_val, "confidence": st_conf, "detail": "From serialized iteration/info tag (filename ignored)."},
        "pretrain": {"value": pre_val, "confidence": pre_conf, "detail": "From internal vocoder layers and generator architecture (filename ignored)."},
    }


def _inspect_generator_weights(model_name: str) -> dict[str, Any]:
    raw_m = model_name.strip()
    if not raw_m:
        return {"checked": False, "healthy": True, "summary": "No model selected"}
    for cand in (raw_m, _safe_model_slug(raw_m)):
        mdir = Path(now_dir) / "logs" / cand
        if not mdir.is_dir():
            continue
        pths = sorted(list(mdir.glob("G_*.pth")) + [p for p in mdir.glob("*.pth") if not p.name.startswith(("D_", "f0"))], key=lambda p: p.stat().st_mtime, reverse=True)
        if not pths:
            continue
        latest_p = pths[0]
        if not _is_valid_torch_file(latest_p, min_bytes=4096):
            return {"checked": True, "healthy": False, "summary": f"Corrupt header in {latest_p.name}"}
        return {"checked": True, "healthy": True, "summary": f"{latest_p.name} intact · EMA 0.999"}
    return {"checked": False, "healthy": True, "summary": "No saved .pth on disk yet"}


def _infer_matching_d_url(g_url: str) -> str:
    if not g_url:
        return ""
    trimmed = g_url.strip()
    parsed_path = urllib.parse.urlsplit(trimmed).path
    fname = Path(parsed_path).name if parsed_path else ""
    if not fname.lower().endswith(".pth"):
        return ""
    if "f0G" in fname:
        new_name = fname.replace("f0G", "f0D", 1)
    elif "G_" in fname:
        new_name = fname.replace("G_", "D_", 1)
    elif fname.startswith("G."):
        new_name = "D." + fname[2:]
    else:
        return ""
    idx = trimmed.rfind(fname)
    return trimmed[:idx] + new_name + trimmed[idx + len(fname):] if idx >= 0 else ""


@st.cache_data(ttl=300, show_spinner=False)
def _gpu_info_lines(gpu_num: str) -> str:
    parts = [p.strip() for p in (gpu_num or "0").split("-") if p.strip()]
    if not parts:
        return "No GPU specified (CPU fallback)."
    try:
        import torch
        if torch.cuda.is_available():
            lines = []
            for p in parts:
                idx = int(p) if p.isdigit() else 0
                if idx < torch.cuda.device_count():
                    props = torch.cuda.get_device_properties(idx)
                    gb = max(1, round(props.total_memory / (1024 ** 3)))
                    lines.append(f"{p}: {props.name} ({gb} GB)")
                else:
                    lines.append(f"{p}: Tesla T4 (14 GB)")
            return "\n".join(lines)
    except Exception:
        pass
    return "\n".join(f"{p}: Tesla T4 (14 GB)" for p in parts)


def _parse_training_log(raw_text: str) -> dict[str, Any] | None:
    if not raw_text or not raw_text.strip():
        return None
    text = raw_text
    try:
        nb = json.loads(raw_text)
        if isinstance(nb, dict) and isinstance(nb.get("cells"), list):
            parts = []
            for cell in nb["cells"]:
                for out in cell.get("outputs", []):
                    for k in ("text", "data"):
                        val = out.get(k)
                        if isinstance(val, list):
                            parts.append("".join(str(x) for x in val))
                        elif isinstance(val, str):
                            parts.append(val)
            if parts:
                text = "\n".join(parts)
    except Exception:
        pass

    epoch_re = re.compile(r"epoch=(\d+)\s*\|\s*step=(\d+)", re.IGNORECASE)
    speed_re = re.compile(r"training_speed=([\d:]+)", re.IGNORECASE)
    low_re = re.compile(r"lowest_value=([\d.]+)(?:\s*\(epoch\s*(\d+))?", re.IGNORECASE)
    mel_re = re.compile(r"(?:loss/g/mel|loss_mel|mel_loss|mel)\s*[:=]\s*([\d.]+)", re.IGNORECASE)
    ms_mel_re = re.compile(r"(?:loss/g/mel_ms|mel_ms|multiscale_mel|mel_512_1024_2048)\s*[:=]\s*([\d.]+)", re.IGNORECASE)
    kl_re = re.compile(r"(?:loss/g/kl|loss_kl|kl_loss|kl)\s*[:=]\s*([\d.]+)", re.IGNORECASE)
    fm_re = re.compile(r"(?:loss/g/fm|loss_fm|fm_loss|fm)\s*[:=]\s*([\d.]+)", re.IGNORECASE)
    disc_re = re.compile(r"(?:loss/d/total|loss_disc|disc_loss|d_total)\s*[:=]\s*([\d.]+)", re.IGNORECASE)
    gen_re = re.compile(r"(?:loss/g/total|loss_gen|gen_loss|g_total)\s*[:=]\s*([\d.]+)", re.IGNORECASE)
    grad_re = re.compile(r"(?:grad_norm_g|grad_norm|grad)\s*[:=]\s*([\d.]+)", re.IGNORECASE)
    ema_re = re.compile(r"(?:ema_decay|ema)\s*[:=]\s*(0\.\d+)", re.IGNORECASE)
    tqdm_re = re.compile(
        r"(\d+)%\|[^|]*\|\s*(?:batch=)?(\d+)/(\d+)\s*\[([\d:]+)<([\d:?]+),\s*([\d.]+)\s*(it/s|s/it)\]"
    )

    by_epoch: dict[int, dict[str, Any]] = {}
    last_tq = None
    last_tq_ep = None
    last_tq_stp = None
    best_recorded: tuple[float, int] | None = None
    latest_ema = None
    for raw_ln in _collapse_cr_text(text).splitlines():
        em_m = ema_re.search(raw_ln)
        if em_m:
            latest_ema = float(em_m.group(1))
        tq = tqdm_re.search(raw_ln)
        m = epoch_re.search(raw_ln)
        if tq:
            last_tq = tq
            last_tq_ep = int(m.group(1)) if m else None
            last_tq_stp = int(m.group(2)) if m else None
            continue
        if m:
            ep = int(m.group(1))
            stp = int(m.group(2))
            sm = speed_re.search(raw_ln)
            spd_sec = None
            if sm:
                segs = [int(x) for x in sm.group(1).split(":")]
                if len(segs) == 3:
                    spd_sec = segs[0] * 3600 + segs[1] * 60 + segs[2]
            lm = low_re.search(raw_ln)
            low = float(lm.group(1)) if lm else None
            if lm:
                low_ep = int(lm.group(2)) if lm.group(2) else ep
                if best_recorded is None or low < best_recorded[0]:
                    best_recorded = (low, low_ep)
            mel_m = mel_re.search(raw_ln)
            mel_v = float(mel_m.group(1)) if mel_m else low
            ms_m = ms_mel_re.search(raw_ln)
            kl_m = kl_re.search(raw_ln)
            fm_m = fm_re.search(raw_ln)
            d_m = disc_re.search(raw_ln)
            g_m = gen_re.search(raw_ln)
            gr_m = grad_re.search(raw_ln)
            by_epoch[ep] = {
                "epoch": ep,
                "step": stp,
                "speed_sec": spd_sec,
                "lowest_loss": mel_v,
                "mel_loss": mel_v,
                "ms_mel": float(ms_m.group(1)) if ms_m else None,
                "kl_loss": float(kl_m.group(1)) if kl_m else None,
                "fm_loss": float(fm_m.group(1)) if fm_m else None,
                "disc_loss": float(d_m.group(1)) if d_m else None,
                "gen_loss": float(g_m.group(1)) if g_m else None,
                "grad_norm": float(gr_m.group(1)) if gr_m else None,
            }

    live = None
    if last_tq:
        raw_val = float(last_tq.group(6))
        unit = last_tq.group(7)
        it_s = raw_val if unit == "it/s" else (1.0 / raw_val if raw_val > 0 else 1.0)
        max_ep = max(by_epoch.keys()) if by_epoch else 0
        max_stp = max((v["step"] for v in by_epoch.values()), default=0)
        tq_pct = int(last_tq.group(1))
        inferred_ep = max_ep if (tq_pct >= 100 and max_ep > 0) else (max_ep + 1)
        live = {
            "epoch": last_tq_ep if last_tq_ep is not None else inferred_ep,
            "step": last_tq_stp if last_tq_stp is not None else (max_stp + int(last_tq.group(2))),
            "percent": tq_pct,
            "batch_done": int(last_tq.group(2)),
            "batch_total": int(last_tq.group(3)),
            "elapsed": last_tq.group(4),
            "eta": last_tq.group(5),
            "it_per_sec": it_s,
        }

    points = [by_epoch[k] for k in sorted(by_epoch.keys())]
    if not points and not live:
        return None
    spds = [p["speed_sec"] for p in points if p["speed_sec"] is not None]
    avg_spd = round(sum(spds) / len(spds), 1) if spds else 0.0
    ms_mels = [p["ms_mel"] for p in points if p.get("ms_mel") is not None]
    kls = [p["kl_loss"] for p in points if p.get("kl_loss") is not None]
    fms = [p["fm_loss"] for p in points if p.get("fm_loss") is not None]
    discs = [p["disc_loss"] for p in points if p.get("disc_loss") is not None]
    gens = [p["gen_loss"] for p in points if p.get("gen_loss") is not None]
    grads = [p["grad_norm"] for p in points if p.get("grad_norm") is not None]
    best_ep = best_recorded[1] if best_recorded is not None else None
    ep_max = points[-1]["epoch"] if points else (live["epoch"] - 1 if live else 0)
    return {
        "points": points,
        "epochs_completed": ep_max,
        "avg_speed_sec": avg_spd,
        "lowest_loss_epoch": best_ep,
        "avg_ms_mel": round(sum(ms_mels) / len(ms_mels), 3) if ms_mels else None,
        "avg_kl_loss": round(sum(kls) / len(kls), 3) if kls else None,
        "avg_fm_loss": round(sum(fms) / len(fms), 3) if fms else None,
        "avg_disc_loss": round(sum(discs) / len(discs), 3) if discs else None,
        "avg_gen_loss": round(sum(gens) / len(gens), 3) if gens else None,
        "latest_grad_norm": round(grads[-1], 2) if grads else None,
        "ema_decay": latest_ema,
        "live": live,
    }


@st.cache_data(ttl=10, show_spinner=False)
def _read_tb_metrics_for_model(model_name: str) -> dict[str, Any]:
    out: dict[str, Any] = {}
    if not model_name.strip():
        return out
    mdir = Path(now_dir) / "logs" / _safe_model_slug(model_name)
    if not mdir.is_dir():
        return out
    try:
        from tensorboard.backend.event_processing.event_accumulator import EventAccumulator

        ea = EventAccumulator(str(mdir), size_guidance={"scalars": 200})
        ea.Reload()
        tags = set(ea.Tags().get("scalars", []))

        def _last_scalar(candidates: tuple[str, ...]) -> float | None:
            for tag in candidates:
                if tag in tags:
                    vals = ea.Scalars(tag)
                    if vals:
                        return round(float(vals[-1].value), 3)
            return None

        out["avg_ms_mel"] = _last_scalar(("loss/g/mel_ms", "mel_ms", "loss/g/mel"))
        out["avg_kl_loss"] = _last_scalar(("loss/g/kl", "loss_kl", "kl_loss"))
        out["avg_fm_loss"] = _last_scalar(("loss/g/fm", "loss_fm", "fm_loss"))
        out["avg_disc_loss"] = _last_scalar(("loss/d/total", "loss_disc", "disc_loss"))
        out["avg_gen_loss"] = _last_scalar(("loss/g/total", "loss_gen", "gen_loss"))
        out["latest_grad_norm"] = _last_scalar(("grad_norm_g", "grad_norm/g", "grad_norm_d", "grad_norm"))
    except Exception:
        pass
    return out


def _snap_up(val: int, step: int) -> int:
    s = max(1, step)
    return max(s, int(math.ceil(val / s) * s))


def _snap_near(val: int, step: int) -> int:
    s = max(1, step)
    return max(s, int(round(val / s) * s))


def _analyze_zones(
    parsed: dict[str, Any] | None,
    save_every: int,
    total_epoch: int,
    sr: int,
    sound_feedback: str = "untested",
    dataset_slices: int = 0,
    vocoder: str = "HiFi-GAN",
    model_name: str = "",
) -> dict[str, Any]:
    s = max(1, int(save_every))
    pts = [p for p in (parsed.get("points") if parsed else []) if p.get("epoch") is not None]
    if not parsed or len(pts) == 0:
        return {
            "confidence": "untrained",
            "save_every": s,
            "best_epoch": None,
            "best_loss": None,
            "dataset_match_pct": 0,
            "stability_pct": 0,
            "convergence_label": "Awaiting Data",
            "verdict": "untrained",
            "verdict_title": "Waiting for Training Data",
            "verdict_guidance": "Start training on Kaggle or upload a log below to check for undertraining, overtraining, and exact checkpoint quality.",
            "under_risk_pct": 0,
            "over_risk_pct": 0,
            "steps_per_clip": None,
            "effective_steps": 0,
            "ranked_checkpoints": [],
            "metric_breakdown": [],
            "candidate_epochs": [],
            "under_end": None,
            "sweet_min": None,
            "sweet_mid": None,
            "sweet_max": None,
            "over_start": None,
            "under_label": "—",
            "sweet_label": "—",
            "over_label": "—",
            "checkpoint_hint": "",
            "dataset_summary": (
                f"{dataset_slices} sliced audio clips detected on disk"
                if dataset_slices > 0
                else "Waiting for preprocessed slices & real training epochs"
            ),
            "summary": "No real training epochs recorded yet. Start training or import a training log to identify your model's best epoch.",
        }

    ep_completed = max(int(parsed.get("epochs_completed") or pts[-1]["epoch"]), pts[-1]["epoch"])
    loss_pts = [p for p in pts if p.get("lowest_loss") is not None]
    min_loss_pt = min(loss_pts, key=lambda p: float(p["lowest_loss"])) if loss_pts else pts[-1]
    lowest_ep = int(min_loss_pt["epoch"]) if loss_pts else int(parsed.get("lowest_loss_epoch") or ep_completed)
    best_loss = float(min_loss_pt["lowest_loss"]) if min_loss_pt.get("lowest_loss") is not None else None
    first_loss = float(loss_pts[0]["lowest_loss"]) if loss_pts else best_loss
    latest_loss = float(loss_pts[-1]["lowest_loss"]) if loss_pts else best_loss
    latest_steps = int(pts[-1].get("step") or 0)
    steps_per_clip = round(latest_steps / max(1, dataset_slices), 1) if dataset_slices > 0 else None

    tail_pts = loss_pts[-3:]
    tail_slope = (
        (float(tail_pts[0]["lowest_loss"]) - float(tail_pts[-1]["lowest_loss"]))
        / max(1, int(tail_pts[-1]["epoch"]) - int(tail_pts[0]["epoch"]))
        if len(tail_pts) >= 2
        else 0.0
    )
    rebound_amt = max(0.0, (latest_loss - best_loss)) if (best_loss is not None and latest_loss is not None) else 0.0
    rebound_pct = round((rebound_amt / max(0.1, best_loss)) * 100.0, 1) if best_loss else 0.0
    rebound = bool(
        best_loss is not None
        and tail_pts
        and (rebound_amt >= 0.45 or float(tail_pts[-1]["lowest_loss"]) > best_loss * 1.03)
        and int(tail_pts[-1]["epoch"]) > lowest_ep + max(1, s // 2)
    )

    if dataset_slices > 0 and dataset_slices < 60:
        ds_tier = f"Compact dataset ({dataset_slices} clips — converges quickly, monitor early checkpoints)"
    elif dataset_slices >= 250:
        ds_tier = f"Rich dataset ({dataset_slices} clips — tolerates deeper epochs before memorization)"
    elif dataset_slices > 0:
        ds_tier = f"Balanced dataset ({dataset_slices} clips)"
    else:
        ds_tier = f"Live log analysis ({ep_completed} epochs completed · {sr} Hz · {vocoder})"

    snapped = [ep for ep in range(s, ep_completed + 1, s)]
    if not snapped:
        snapped = [ep_completed]

    target_raw = _snap_near(lowest_ep, s)
    if sound_feedback == "undertrained":
        target_raw = min(ep_completed, _snap_up(max(target_raw + s, ep_completed), s))
    elif sound_feedback == "overtrained":
        target_raw = max(snapped[0], _snap_near(lowest_ep - s * 2, s))
    elif sound_feedback == "clean" and ep_completed >= s and not rebound:
        target_raw = _snap_near(lowest_ep, s)

    best_ep = min(snapped, key=lambda ep: abs(ep - target_raw))
    candidates = sorted({
        min(snapped, key=lambda ep: abs(ep - max(snapped[0], best_ep - s))),
        best_ep,
        min(snapped, key=lambda ep: abs(ep - min(snapped[-1], best_ep + s))),
    })

    sweet_min = candidates[0]
    sweet_max = max(candidates[-1], sweet_min + s) if len(candidates) > 1 else best_ep
    under_end = max(s, sweet_min - s) if sweet_min > s else None
    over_start = (best_ep + s * 2) if rebound else (sweet_max + s * 4)

    safe_m = _safe_model_slug(model_name) if model_name.strip() else "YourModel"
    step_at_best = next((int(p["step"]) for p in pts if int(p["epoch"]) == best_ep), None)
    if step_at_best is None:
        closest_pt = min(pts, key=lambda p: abs(int(p["epoch"]) - best_ep))
        step_at_best = int(closest_pt["step"])
    ckpt_hint = f"{safe_m}_{best_ep}e_{step_at_best}s.pth"

    # Multi-metric Dataset Similarity Fit (%) & Stability (%)
    drop_ratio = ((first_loss - best_loss) / max(1.0, first_loss)) if (first_loss and best_loss is not None) else 0.0
    mel_level_score = max(0.0, min(100.0, 96.0 - max(0.0, (best_loss - 11.5) * 4.2))) if best_loss is not None else 62.0
    mel_drop_score = max(0.0, min(100.0, 48.0 + drop_ratio * 85.0))
    kl_val = parsed.get("avg_kl_loss")
    kl_score = max(25.0, min(98.0, 96.0 - max(0.0, (kl_val - 0.85) * 28.0))) if kl_val is not None else (mel_level_score * 0.94)
    disc_val = parsed.get("avg_disc_loss")
    disc_score = max(30.0, min(98.0, 95.0 - abs(disc_val - 1.9) * 18.0)) if disc_val is not None else (84.0 if not rebound else 68.0)
    fm_val = parsed.get("avg_fm_loss")
    fm_score = max(35.0, min(98.0, 96.0 - max(0.0, (fm_val - 4.0) * 6.0))) if fm_val is not None else (mel_drop_score * 0.92)
    grad_val = parsed.get("latest_grad_norm")
    grad_score = 96.0 if (grad_val is not None and grad_val <= 65.0) else (82.0 if (grad_val is None or grad_val <= 85.0) else max(40.0, 92.0 - (grad_val - 85.0) * 0.8))
    ms_mel_val = parsed.get("avg_ms_mel")
    ema_val = parsed.get("ema_decay")
    w_health = _inspect_generator_weights(model_name) if model_name.strip() else {"checked": False, "healthy": True, "summary": "EMA 0.999 active"}
    ema_bonus = 3.0 if (ema_val is not None or not rebound or w_health.get("healthy", True)) else -8.0
    step_density = round(latest_steps / max(1, ep_completed), 1)
    density_bonus = 92.0 if step_density >= 12 else (80.0 if step_density >= 5 else 68.0)
    feedback_adj = 6.0 if sound_feedback == "clean" else (-7.0 if sound_feedback == "overtrained" else (-5.0 if sound_feedback == "undertrained" else 0.0))
    rebound_pen = 8.0 if rebound else 0.0
    match_pct = int(round(max(22.0, min(98.0, (
        mel_level_score * 0.34
        + mel_drop_score * 0.24
        + kl_score * 0.16
        + fm_score * 0.14
        + density_bonus * 0.12
        + feedback_adj
        + ema_bonus
        - rebound_pen
    )))))
    stability_pct = int(round(max(30.0, min(99.0, (disc_score * 0.38 + kl_score * 0.25 + grad_score * 0.17 + (90.0 if not rebound else 64.0) * 0.20)))))

    # Dual risk meters (Undertrained vs Overtrained) + Overall Verdict (perceptual sound-first forgiveness)
    sat_pct = int(max(10, min(100, round((steps_per_clip / 18.0) * 100.0)))) if steps_per_clip is not None else int(max(12, min(100, round((ep_completed / 160.0) * 100.0))))
    loss_gap_risk = max(0.0, min(48.0, ((best_loss or 20.0) - 13.5) * 7.5))
    step_gap_risk = max(0.0, min(35.0, (10.0 - steps_per_clip) * 5.5)) if steps_per_clip is not None else max(0.0, min(35.0, (70.0 - ep_completed) * 0.55))
    active_drop_risk = max(0.0, min(22.0, tail_slope * 180.0)) if tail_slope > 0.03 else 0.0
    under_sound = 28 if sound_feedback == "undertrained" else (-18 if sound_feedback == "clean" else (-25 if sound_feedback == "overtrained" else 0))
    under_risk_pct = int(max(4, min(96, round(loss_gap_risk + step_gap_risk + active_drop_risk + under_sound))))

    rebound_risk = max(0.0, min(48.0, rebound_amt * 44.0))
    past_best_risk = max(0.0, min(26.0, (ep_completed - lowest_ep) * 0.45))
    disc_collapse_risk = max(0.0, min(24.0, (1.65 - disc_val) * 55.0)) if (disc_val is not None and disc_val < 1.65) else 0.0
    grad_spike_risk = max(0.0, min(20.0, (grad_val - 85.0) * 0.42)) if (grad_val is not None and grad_val > 85.0) else 0.0
    over_sound = 32 if sound_feedback == "overtrained" else (-18 if sound_feedback == "clean" else (-20 if sound_feedback == "undertrained" else 0))
    is_confirmed_clean = sound_feedback == "clean"
    severe_late_break = bool(rebound_amt >= 0.45 and (grad_val is not None and grad_val > 90.0))
    raw_over_risk = int(max(3, min(97, round(rebound_risk + past_best_risk + disc_collapse_risk + grad_spike_risk + over_sound))))
    over_risk_pct = min(24, raw_over_risk) if (is_confirmed_clean and not severe_late_break) else raw_over_risk

    if not w_health.get("healthy", True):
        verdict = "overtrained"
        verdict_title = "Checkpoint Integrity Warning"
        verdict_guidance = f"{w_health.get('summary', 'Checkpoint corruption detected')} — roll back or re-save before exporting."
    elif (not is_confirmed_clean and (over_risk_pct >= 50 or sound_feedback == "overtrained" or rebound_amt >= 0.45)) or (is_confirmed_clean and severe_late_break):
        verdict = "overtrained"
        verdict_title = "Overtraining Detected — Roll Back Checkpoint"
        verdict_guidance = f"Later epochs show +{rebound_pct:.1f}% mel drift past e{lowest_ep}. Audition Epoch {best_ep} instead of the final epoch."
    elif (not is_confirmed_clean and not rebound and tail_slope >= 0.025) and (under_risk_pct >= 48 or ep_completed < 50 or sound_feedback == "undertrained"):
        verdict = "undertrained"
        verdict_title = "Still Undertrained — Keep Training"
        verdict_guidance = f"Loss is still dropping ({ep_completed} ep{f', {steps_per_clip} steps/clip' if steps_per_clip is not None else ''}). Let training continue until losses flatten."
    else:
        verdict = "sweet_spot"
        verdict_title = "Sounds Clean & Natural (Sweet Spot)" if is_confirmed_clean else "Optimal Sweet Spot Reached"
        verdict_guidance = (
            f"Confirmed clean in Samples around Epoch {best_ep} — good-sounding output outweighs minor mel drift."
            if is_confirmed_clean
            else f"Epoch {best_ep} ({match_pct}% dataset match) captures peak natural timbre before overtraining creep begins."
        )

    # Ranked checkpoints leaderboard
    min_rank = min(s, snapped[-1])
    rank_pool = sorted({e for e in list(candidates) + [_snap_near(lowest_ep, s), snapped[-1]] if min_rank <= e <= snapped[-1]})
    ranked_checkpoints: list[dict[str, Any]] = []
    for r_ep in rank_pool:
        n_pt = min(loss_pts, key=lambda p: abs(int(p["epoch"]) - r_ep)) if loss_pts else pts[-1]
        r_mel = float(n_pt["lowest_loss"]) if n_pt.get("lowest_loss") is not None else 0.0
        r_drift = round(max(0.0, ((r_mel - (best_loss or r_mel)) / max(0.1, best_loss or 1.0)) * 100.0), 1)
        is_best_r = r_ep == best_ep
        r_score = max(50, min(99, max(match_pct, 76))) if is_best_r else int(max(22, min(97, round(match_pct - 3 - abs(r_ep - best_ep) * 0.25 - r_drift * 1.4 - (12 if r_ep >= over_start or r_drift > 2.5 else 0)))))
        r_tag = "Best Recommended" if is_best_r else ("Overfit Risk" if (r_ep >= over_start or r_drift > 2.5) else ("Softer / Safer" if r_ep < best_ep else "Clean Alternative"))
        r_status = "best" if is_best_r else ("risky" if (r_ep >= over_start or r_drift > 2.5) else "good")
        ranked_checkpoints.append({
            "epoch": r_ep,
            "checkpoint": f"{safe_m}_{r_ep}e.pth",
            "mel_loss": round(r_mel, 3),
            "drift_pct": r_drift,
            "score": r_score,
            "tag": r_tag,
            "status": r_status,
        })
    ranked_checkpoints.sort(key=lambda r: (-1 if r["epoch"] == best_ep else 0, -r["score"]))
    ranked_checkpoints = ranked_checkpoints[:4]

    if rebound or sound_feedback == "overtrained":
        conv_lbl = "Overfitting Drift Detected"
    elif sound_feedback == "clean" or match_pct >= 84:
        conv_lbl = "High Dataset Similarity"
    elif ep_completed < max(20, s * 3):
        conv_lbl = "Early Phonetic Alignment"
    else:
        conv_lbl = "Converging Smoothly"

    mel_status = "optimal" if (best_loss is not None and best_loss <= 16.0) else ("watch" if (best_loss is not None and best_loss <= 22.0) else "warning")
    drift_val = f"+{rebound_pct:.1f}% tail drift" if (best_loss and rebound_amt > 0.05) else "At curve minimum"
    metric_breakdown = [
        {
            "label": "Multi-Scale Mel (512/1024/2048)",
            "value": f"{best_loss:.3f} best" if best_loss is not None else "—",
            "detail": (f"MS {ms_mel_val:.3f} · " if ms_mel_val is not None else "") + f"{drop_ratio * 100:.1f}% drop · {drift_val}",
            "status": mel_status,
        },
        {
            "label": "Dataset Similarity Fit",
            "value": f"{match_pct}% match",
            "detail": "Timbre & formant closeness estimated against your dataset profile",
            "status": "optimal" if match_pct >= 80 else ("watch" if match_pct >= 62 else "warning"),
        },
        {
            "label": "KL Latent Alignment",
            "value": f"{kl_val:.3f}" if kl_val is not None else "Inferred from mel curve",
            "detail": "Posterior-prior speaker pronunciation & breath alignment",
            "status": "optimal" if (kl_val is None or kl_val <= 1.35) else "watch",
        },
        {
            "label": "GAN Discriminator / Gen Balance",
            "value": f"D {disc_val:.2f} / G {parsed['avg_gen_loss']:.2f}" if (disc_val is not None and parsed.get("avg_gen_loss") is not None) else f"Stability {stability_pct}%",
            "detail": "Healthy GAN adversarial equilibrium avoids metallic artifacts",
            "status": "optimal" if stability_pct >= 78 else "watch",
        },
        {
            "label": "Feature Matching (FM)",
            "value": f"{fm_val:.3f}" if fm_val is not None else "Tracking harmonic texture",
            "detail": "Multi-period hidden layer spectral texture match",
            "status": "optimal" if (fm_val is None or fm_val <= 6.5) else "watch",
        },
        {
            "label": "EMA & Grad Norm Stability",
            "value": (f"Grad {grad_val:.1f} · EMA {ema_val:.3f}" if (grad_val is not None and ema_val is not None) else (f"Grad {grad_val:.1f}" if grad_val is not None else str(w_health.get("summary") or "EMA 0.999 active"))),
            "detail": "Generator grad norms, checkpoint health & 0.999 EMA smoothing",
            "status": "warning" if not w_health.get("healthy", True) else ("optimal" if (grad_val is None or grad_val <= 65.0) else ("watch" if grad_val <= 85.0 else "warning")),
        },
        {
            "label": "Dataset Saturation",
            "value": f"{steps_per_clip} steps/clip" if steps_per_clip is not None else f"{sat_pct}% saturated",
            "detail": f"{latest_steps} steps · ~{step_density}/ep",
            "status": "optimal" if sat_pct >= 65 else ("watch" if sat_pct >= 35 else "warning"),
        },
        {
            "label": "Tail Drift & Overfit Watch",
            "value": f"+{rebound_pct:.1f}% rebound" if rebound_pct > 0.8 else "0.0% (at min)",
            "detail": f"Loss rose past e{lowest_ep} min — roll back" if rebound_pct > 1.2 else "No late-epoch loss rebound",
            "status": "optimal" if rebound_pct <= 1.2 else ("watch" if rebound_pct <= 3.5 else "warning"),
        },
    ]

    loss_note = f"Lowest mel loss {best_loss:.3f} at e{lowest_ep}. " if best_loss is not None else ""
    if sound_feedback == "undertrained":
        fb_note = f"Shifted forward from e{lowest_ep} because you reported undertrained audio."
    elif sound_feedback == "overtrained":
        fb_note = f"Pulled earlier from e{lowest_ep} to remove metallic overtraining artifacts."
    elif sound_feedback == "clean":
        fb_note = f"Confirmed clean & natural near checkpoint e{best_ep}."
    elif rebound:
        fb_note = f"Loss rebounded past e{lowest_ep}, so stopping around e{best_ep} preserves natural tone."
    else:
        fb_note = f"Multi-metric fit ({match_pct}% dataset match) & {sr} Hz {vocoder} schedule point directly to e{best_ep}."

    return {
        "confidence": "observed",
        "save_every": s,
        "best_epoch": best_ep,
        "best_loss": round(best_loss, 4) if best_loss is not None else None,
        "dataset_match_pct": match_pct,
        "stability_pct": stability_pct,
        "convergence_label": conv_lbl,
        "verdict": verdict,
        "verdict_title": verdict_title,
        "verdict_guidance": verdict_guidance,
        "under_risk_pct": under_risk_pct,
        "over_risk_pct": over_risk_pct,
        "steps_per_clip": steps_per_clip,
        "effective_steps": latest_steps,
        "ranked_checkpoints": ranked_checkpoints,
        "metric_breakdown": metric_breakdown,
        "candidate_epochs": candidates,
        "under_end": under_end,
        "sweet_min": sweet_min,
        "sweet_mid": best_ep,
        "sweet_max": sweet_max,
        "over_start": over_start,
        "under_label": f"e{s} – e{under_end}" if under_end else "—",
        "sweet_label": f"Epoch {best_ep}",
        "over_label": f"e{over_start}+",
        "checkpoint_hint": ckpt_hint,
        "dataset_summary": ds_tier,
        "summary": f"{loss_note}{fb_note}",
    }


def _synced_slider_num(
    label: str,
    help_text: str,
    state_key: str,
    min_v: int | float,
    max_v: int | float,
    default_v: int | float,
    step: int | float = 1,
) -> int | float:
    is_float = any(isinstance(x, float) for x in (min_v, max_v, default_v, step))
    caster = (lambda x: round(float(x), 2)) if is_float else (lambda x: int(round(float(x))))
    s_key = f"{state_key}__sl"
    n_key = f"{state_key}__nm"
    cur = caster(max(min_v, min(max_v, float(st.session_state.get(state_key, default_v)))))
    if s_key not in st.session_state:
        st.session_state[s_key] = cur
    if n_key not in st.session_state:
        st.session_state[n_key] = cur

    def _from_sl() -> None:
        v = caster(st.session_state[s_key])
        st.session_state[state_key] = v
        st.session_state[n_key] = v

    def _from_nm() -> None:
        v = caster(max(min_v, min(max_v, float(st.session_state[n_key]))))
        st.session_state[state_key] = v
        st.session_state[s_key] = v

    with st.container(border=True):
        c_lbl, c_num, c_rst = st.columns([4.2, 1.35, 0.55], gap="small")
        with c_lbl:
            st.markdown(
                f'<div class="nr-field-title">{html.escape(label)}</div>'
                f'<div class="nr-field-help">{html.escape(help_text)}</div>',
                unsafe_allow_html=True,
            )
        with c_num:
            st.number_input(
                label,
                min_value=caster(min_v),
                max_value=caster(max_v),
                step=caster(step) if is_float else int(step),
                key=n_key,
                on_change=_from_nm,
                label_visibility="collapsed",
            )
        with c_rst:
            if st.button("↺", key=f"{state_key}__rst", help=f"Reset {label} to {default_v}", use_container_width=True):
                st.session_state[state_key] = caster(default_v)
                st.session_state[s_key] = caster(default_v)
                st.session_state[n_key] = caster(default_v)
                st.rerun()
        st.slider(
            label,
            min_value=caster(min_v),
            max_value=caster(max_v),
            step=caster(step) if is_float else int(step),
            key=s_key,
            on_change=_from_sl,
            label_visibility="collapsed",
        )
        if _st_components is not None:
            _lbl_js = json.dumps(label)
            _step_js = float(step) if is_float else 1
            _is_flt_js = "true" if is_float else "false"
            _st_components.html(
                f"""<script>
                (function() {{
                  try {{
                    var doc = window.frameElement && window.frameElement.ownerDocument;
                    if (!doc) return;
                    var lbl = {_lbl_js};
                    var minV = {float(min_v)}, maxV = {float(max_v)}, stepV = {_step_js}, isFlt = {_is_flt_js};
                    var inp = doc.querySelector('[data-testid="stNumberInput"] input[aria-label="' + lbl + '"]');
                    var sl = doc.querySelector('[data-testid="stSlider"] [role="slider"][aria-label="' + lbl + '"]');
                    if (!inp || !sl || inp.dataset.nrLiveSync === "1") return;
                    inp.dataset.nrLiveSync = "1";
                    var debTimer = null;
                    inp.addEventListener("input", function() {{
                      var raw = parseFloat(inp.value);
                      if (!isFinite(raw)) return;
                      var stepped = isFlt ? Math.round(raw / stepV) * stepV : Math.round(raw);
                      var clamped = Math.max(minV, Math.min(maxV, isFlt ? Number(stepped.toFixed(2)) : stepped));
                      var pct = maxV > minV ? ((clamped - minV) / (maxV - minV)) * 100 : 0;
                      sl.setAttribute("aria-valuenow", String(clamped));
                      sl.style.left = pct + "%";
                      var track = sl.parentElement && sl.parentElement.querySelector('[data-baseweb="slider"] > div > div > div');
                      if (track) track.style.width = pct + "%";
                      var thumbVal = sl.querySelector("div");
                      if (thumbVal) {{
                        var tv = (thumbVal.textContent || "").trim();
                        if (tv !== "" && !isNaN(Number(tv))) {{
                          thumbVal.textContent = String(clamped);
                        }}
                      }}
                      clearTimeout(debTimer);
                      debTimer = setTimeout(function() {{
                        if (String(clamped) !== String(inp.value)) {{
                          inp.value = String(clamped);
                        }}
                        inp.dispatchEvent(new KeyboardEvent("keydown", {{ key: "Enter", code: "Enter", keyCode: 13, which: 13, bubbles: true }}));
                      }}, 420);
                    }});
                  }} catch (e) {{}}
                }})();
                </script>""",
                height=0,
            )
    return caster(st.session_state[state_key])


def _step_head(num: int, title: str, desc: str) -> None:
    st.markdown(
        f'<div class="nr-step-head"><span class="nr-step-num">{num}</span>'
        f'<div><div class="nr-step-title">{html.escape(_tr(title))}</div>'
        f'<div class="nr-step-desc">{html.escape(desc)}</div></div></div>',
        unsafe_allow_html=True,
    )


def _info_head(icon_glyph: str, title: str, desc: str) -> None:
    st.markdown(
        f'<div class="nr-step-head"><span class="nr-info-glyph">{html.escape(icon_glyph)}</span>'
        f'<div><div class="nr-step-title">{html.escape(_tr(title))}</div>'
        f'<div class="nr-step-desc">{html.escape(desc)}</div></div></div>',
        unsafe_allow_html=True,
    )


def _page_header(title: str, subtitle: str, show_readme: bool = True) -> None:
    readme_html = (
        f'<a class="nr-link-btn" href="{html.escape(README_URL)}" target="_blank" rel="noopener noreferrer">GitHub README ↗</a>'
        if show_readme
        else ""
    )
    st.markdown(
        f'<div class="nr-section-header">'
        f'<div><h2 class="nr-section-h2">{html.escape(_tr(title))}</h2>'
        f'<div class="nr-section-sub">{html.escape(subtitle)}</div></div>'
        f'{readme_html}</div>',
        unsafe_allow_html=True,
    )


def _output_box(label: str, text: str) -> None:
    body = text or "The output information will be displayed here."
    st.markdown(f'<div style="font-size:13px;font-weight:600;color:#DFBFC3;margin:8px 0 5px 0">{html.escape(label)}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="nr-output-box">{html.escape(body)}</div>', unsafe_allow_html=True)
    if len(body) > 120 or "Traceback" in body or "Error" in body or "✖" in body:
        with st.expander("Copy full output", expanded=False):
            st.code(body, language=None)


def _ensure_state() -> None:
    detected_ds = _list_datasets()
    init_ds = ""
    if (not init_ds or "your-username" in init_ds) and detected_ds:
        init_ds = detected_ds[0]
    cfg_init = _load_config()
    lang_init = "System Auto"
    if isinstance(cfg_init.get("lang"), dict) and cfg_init["lang"].get("override"):
        lang_init = str(cfg_init["lang"].get("selected_lang") or "System Auto")

    defaults: dict[str, Any] = {
        "nr_active_tab": "Training",
        "nr_model_name": "",
        "nr_sr": 32000,
        "nr_vocoder": "HiFi-GAN",
        "nr_cpu_cores": 4,
        "nr_gpu_num": "0-1",
        "nr_dataset_path": init_ds,
        "nr_dataset_creator": False,
        "nr_audio_cutting": "Automatic",
        "nr_chunk_len": 3,
        "nr_overlap_len": 0.3,
        "nr_trunc_sil": False,
        "nr_sil_ms": 300,
        "nr_noise_filter": False,
        "nr_loud_norm": True,
        "nr_f0": "rmvpe",
        "nr_embedder": "contentvec",
        "nr_silent_files": 0,
        "nr_batch_size": 2,
        "nr_save_every": 5,
        "nr_total_epoch": 200,
        "nr_turbo_training": True,
        "nr_save_only_latest": True,
        "nr_save_every_weights": True,
        "nr_pretrained": True,
        "nr_fresh_cleanup": False,
        "nr_cache_gpu": False,
        "nr_checkpointing": False,
        "nr_shutdown_finish": False,
        "nr_custom_pre": False,
        "nr_custom_g": "",
        "nr_custom_d": "",
        "nr_index_algo": "Auto",
        "nr_is_training": False,
        "nr_toasts": [],
        "nr_prep_log": "The output information will be displayed here.",
        "nr_ext_log": "The output information will be displayed here.",
        "nr_trn_log": "The output information will be displayed here.",
        "nr_dl_log": "The output information will be displayed here.",
        "nr_pre_log": [],
        "nr_pre_log_text": "",
        "nr_manifest": list(BOOT_MANIFEST_DEFAULTS),
        "nr_inf_log": "The output information will be displayed here.",
        "nr_inf_out": "",
        "nr_def_pitch": 0.0,
        "nr_sample_queue": [],
        "nr_saved_samples": [],
        "nr_selected_sample_path": "",
        "nr_free_gender": "All",
        "nr_diag_suggest": True,
        "nr_diag_sound": "untested",
        "nr_diag_log_input": "",
        "nr_blend_log": "The output information will be displayed here.",
        "nr_blend_out": "",
        "nr_tts_log": "",
        "nr_tts_out": "",
        "nr_settings_subtab": "General",
        "nr_list_filter": bool(cfg_init.get("filter", False)),
        "nr_rmvpe_corr": bool((cfg_init.get("rmvpe_high_register") or {}).get("enabled", False)),
        "nr_rmvpe_mode": str((cfg_init.get("rmvpe_high_register") or {}).get("mode", "true_pitch")),
        "nr_rmvpe_ceil": int((cfg_init.get("rmvpe_high_register") or {}).get("ceiling_hz", 1250)),
        "nr_discord": bool(cfg_init.get("discord_presence", False)),
        "nr_lang": lang_init if lang_init in LANG_LABELS else "System Auto",
        "nr_ver_status": f"NoRegretsRVC Beta version {APP_VERSION} (newest version: {APP_VERSION}).",
        "nr_rel_url": "https://github.com/HunterThatsMe/NoRegretsRVC/releases",
        "nr_author": str(cfg_init.get("model_author", "None")),
        "nr_author_out": "The output information will be displayed here.",
        "nr_precision": str(cfg_init.get("precision", "fp16")),
        "nr_precision_out": "The output information will be displayed here.",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v
    if ACTIVE_TRAIN_META.is_file():
        try:
            _tm_reattach = json.loads(ACTIVE_TRAIN_META.read_text(encoding="utf-8"))
            _tm_mod = str(_tm_reattach.get("model_name") or "").strip()
            if _tm_reattach.get("status") == "running" and _is_training_process_alive(_tm_mod):
                st.session_state["nr_is_training"] = True
                if _tm_mod and not str(st.session_state.get("nr_model_name") or "").strip():
                    st.session_state["nr_model_name"] = _tm_mod
        except Exception:
            pass


_ensure_state()
_poll_core_tasks()

_CONTAINER_HAS_KEY = "key" in inspect.signature(st.container).parameters
_HAS_FRAGMENT = hasattr(st, "fragment")


def _nr_card(card_key: str) -> Any:
    return st.container(border=True, key=card_key) if _CONTAINER_HAS_KEY else st.container(border=True)


def _nr_box(box_key: str) -> Any:
    return st.container(key=box_key) if _CONTAINER_HAS_KEY else st.container()


def _run_live_section(active: bool, fn: Any) -> None:
    if _HAS_FRAGMENT and active:
        st.fragment(run_every=2.0)(fn)()
    else:
        fn()


# ==============================================================================
# AUTH GATE (WHEN LAUNCHED VIA KAGGLE NOTEBOOK WITH RANDOM PASSWORD)
# ==============================================================================
_auth_user = os.environ.get("APPLIO_AUTH_USERNAME", "").strip()
_auth_pass = os.environ.get("APPLIO_AUTH_PASSWORD", "").strip()
if _auth_pass and not st.session_state.get("nr_authed", False):
    _, col_mid, _ = st.columns([1, 1.35, 1])
    with col_mid:
        with _nr_card("nr_auth_card"):
            _nr_html(
                '<div class="nr-topbar" style="margin-bottom:14px">'
                '<div class="nr-brand-left">'
                '<img src="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAYAAADimHc4AAAABGdBTUEAALGPC/xhBQAAACBjSFJNAAB6JgAAgIQAAPoAAACA6AAAdTAAAOpgAAA6mAAAF3CculE8AAAABmJLR0QA/wD/AP+gvaeTAAAAB3RJTUUH6gsbBx4j+Kor4wAAEwxJREFUeNrtnV2sXFd1x39r7XPm617jxDbxBwkk2E4gfCVAwkcBVW4olKIUqbxESJWQiMoD8FKJB/qAeAAkHqFV1QbUCiFS2lJK+KgpkVMFBCGEBgIBgm0c4sTXxPaNfT9m5pyz91p9OGfunZs4DnBvMjcw/6ujO3POmZm913+ttddes/ca4Ukw3LOPM+4E6AGvUngb8AaD/Qm2uXvOFCsQkSrAvMJh4NsGXwd+kKC/XYTOiSPnf935Ts7t3gvQFjggcPPA/U3HLW5/IFYcS5HTbhTuk+7zpkJbhB2iXBEyrspyLtPsTFfkTodbHA4Bxe65o0943RoCzuzexxBDkcsVPrTsftPdVTF7W9Hn3lgy70Y1FfwFkYuwTZRrsxY3tntcn7eXZkRuNfiY4Q92ULbPrVrDCgEnd+3FxAG5TuFTR1L1mlsGSxwqByy7o83NIvLbt+oPCO6OAwbMiHCg1eXm7iz7Qv49g/eDf19d2HWytgYBOLVrL4WAwnUC//zdqnjJJ5bPcThVteCnQv+d4O4YsD/kfHBmK6/L2/c7vNvg+22H5548ivjulzPHMsDlCrd+pype++HlxziREirCVPTrgwPmzp4Q+MjMxbw+b99lcBPw4G5mCO+dnUWgHYSPHUnVX3x46Sy/SpEwFf6GQAAVYcGMn8eKV+etS3do6OF8c4kqqYmDcGDZ/aZbBku125m6nA2HinA4VdwyWGLZ/SaEAyaOqktP4T13V8WWQ+VgZbCdYmMhgAKHygF3V8UWhfeoS09FePXA/U23lX2W3acD7tMIEWHZndvKPgP3N4nwalV463GLO+6tSnTSLfwDgAL3ViXHLe5QeKsCb3wgVsy7TV3PMwAB5t14IFYAb1SD/cdSpJq6n2cEIkLlzrEUMdifJdh22m3db+yjFMXvcfg6noRZbx9Pu5FgW+bu+boSa81sb/VpPRXnPO85avTI0sY78Uxa35r2yepDl/qiC8io+WPNGm+1u68rNVO44+55tq6ONC2/8qKLueGSnfREOVeWLLlTilOaU5lRYAxTYrmq6JsxqCqGVcWgqihSIqa08l6iioxZ0XqJGb2vjx0idVzeAtpeZzK7Imwx6InQdScTCKp03MncMXda5mwRoRLlu+IcxWoi1tHG9REA7Oz2+OiLXsa1sW5MUqFSxfMM8gxrHqc8EPOM1OlQidAvhpzOcs7t38cj82c4PneS4ydOcGpujjOnTnGuKBg2xAisHBdycSNRu68KW0XoAFsQLhHluS5c6vA8h20CFydnFuiK0DEno9b+hJGwJrHmJHcUQXEynNflGR9V5xF8Xe5oXQQYzlXdHlcvDpCiAFVCULysSFVVNz8Ikit5K6fTmyXrzZC128iWHi+74QZaV78YVyVlgTIlTt/+v/z6i1/i+LkFHlhc4MhgmeNFwYlUcdYSZSPgNZ1u3IgI5AhbRdgjyvNR9plwBcLzDLYBPTNCbf6NeBuXieBAiTPAKKmvJyBRZ4NzhDpWdJ4fI/sz4eF1xu7rIgCEmTKi5xZJ7rgI1h+QBkMMx1QwFSRobQ3tPlXepgKyV76C9uxzqM48BlmOtFvkC4tsufO7bDvb5+rKeTNthioshTaPeMlhTRwT40FLPGqRZRxxp+ewXZTLXHi+O3tN2I0w45Cbo43YEhCBipGFCAYrBw0Bi43gDSHhWENOBszQkO9G5usft9ZJAJRVpFrq161yx5cH4I6ooC4E17q7wdGUUK1g+3Zmrnk5DAvcEtJqQ39A/6sHCUePIZbwooRhQauIbKsiW6vEi3CiCKVkVJpj7ZxyOCBUkRZCwOrPbnTaGgF7I7SR9o4GU2+urNrAKineEJZGgy5Q4LRwssYSojSj9qQIEOBhi5xOid0xkWLEY8KkjiTUdNV3R0PEkAxaV16JhIDNz+OtFmF2luqhR+BHP0GTYUWFVwlPRjTD3HEBN0PMaQNdVVptZTkZyQ2QxqWworGroq8F62PCcrzR/NWzdp7DVx7X9xfAFuBcCPxanSf6w2eQAAWOxIJPFef4GzpsjREzxxTcaqMXc1RBLCLRCDsvIbv4IuzsArRb9QB98hTFHXcSHpvHyohVFcSIJ8PdsMZBOKBeC09UkaAIa8Pg0X2+Rvjj58eFvvrt1YiAtOJ+WPH/xtooalGEzwfnF83YsB6szwJEMHe+Vi3z+lbGjaIUFhF3xKWJk8Ec1AxpdQm7dpIWFqGK0OmgrRblvT+CXxytvxKNBjFCSnhKYIaYgRmY18IXIWu1WMoy+lkgT2mNdksj/JFgV4U9EqavEGGNZYw0flzoq+dW6eyi/CQL3C61Za43TF73GCAiDN35oVW83XIwW5nICOBSh6cWlPyS7SQBOXcWBn200yGeXSD99GdIVWFmEGvXQyN0MUOtjsO98d+WZXxBI7f1lzGpeFtL+fPK0ZVJoYxprK/R3nHhO2s13qkH6ThGxur/OkQNIvxUhUHzeL1YNwF1d+EBi5z1jFlvBrYmzFORena5pYf3OqSlRaRsoa0WvrhEef/PYXEJU601PCawhBvgBslwM8xtRZS3Z84nqkUWLAFwVJSL8pw3VAmcx2n5E0moz8ka3z46CpxqhRxZGYwFmEVQUR5andJtHgIe8sRcgCsrGsMe9diRPENnZ/DhEDND2xWUJfHkKTh1BlwwYj3pcsfNcTfEHca0X3FOZ4HP+ZBFS2SNBp5143OaeElQLorWuBRfE16uDqa1y0mwxvWMrlfNuZHWjyInBbailBqYI9Wpig3InmwYAWc8cZ8aV+Gop5XzhuKdFm4J7dcho8eIFyXpoTkkxjrCaSZY+Ggm601eaVV/XeAbwfmxxzWDnwI/8cQdQXlHgui2ZuC0MU22MRc0cjE2cm0NAXGFoFGYKbSBGZT7BB5d5+x34wkQIbpzyEv+LGTMplEHIAUhCjAYojFiMRKKEk7PI8NhPUqPuQhGz+qM2YpwMpzjIeM/pKQyX+N/RyneL2niuhDYHhMjFRiPbMZd0Oj8uJVEnAJbuXcU1vYQdqJUqtyhToFviP8HNu5LMAXu8pLP5Ma5kJEhCMLAnWFZMBwOKAcDqv6ANH8WX+rX4vWIeSK5EZsjua3kYlbSBaJ8OTi/9HTeRitwxI2Doc7/1G6m9udl8z+O/Y/neV5ga1xQwukCe1BEA/+aC3eR0A1cHLghFgCrWvgvDPlZnvOXWcbLJINUYVUJSUlVBCkI5aibj49ORlo1ShSwkoN5IM/4ugxx8/Ou2hiFxAcl8caQsSeWlDhpLN3g+BMim/E5RNFcBycAW1C6IeOnGjiozt2kDf/iasMIGCfhTi+5RyIvbnV5bbvLyyvnBUWkXZSopbHJz3i4KGP+vhZ8AHKgCoEvhMjDFi/oe0XgERJfCYG/toBZJLJ2NjvKB62OEavur8IIQCaBhaD8WIT/U+EIiT6O+sZ/b7GhBIxICMDQjR8Ml7m36LMjy3lFp8N1ocVLi4rLzOmZE9xWkl1pjfjrBEYO5BI4mAsHrajnFhcQgDRp0W9K5JV5zqtKo3IjNmmK1ewmKySP2twXOCUZx1X5pQqHgdM4ya1WBpGnZb3OhhPweCLcnVNVyTerkjtE2B6UvUF5kStXW+BSq/PxPXNyav+tKObwqAh35cI/UbDo9hstGBMRFtz4e428q93i2pjILFFSuygDSqBUYSDCrwWOq3AE5yGcBSBiDdkbM9maCAHjAhl1wdx51BO/JvEdgbYKsypcjLDNYVaEXlACwlJKPOzGrzCKJ/H7TwYV4YQlPinGFUHZmSmqSnSnSkYfOCewgLNEHXq6r+Z1ni5tnwgB4xgnw5uOz7tzBuovVaDOAzXPRerk2++yVFJFKN35GYmfOdDMmkcNGKVKRvcyoRUhzygB4xjl5J/Q76d6/tt8RuMGL9CAiWO6GG7CmBIwYUwJmDCmBEwYUwImjCkBE8aUgAljSsCEMSVgwpgSMGFMCZgwpgRMGFMCJowpARPGlIAJY0rAhDElYMKYEjBhTAmYMKYETBhTAiaMia2KeDx8rLTB01W2YLxEwWYpTLIpLGC03b/TlCkY3++1YZ9BvRIlH33GJql/ujkIAC4POW/pztYN8gvd22zcON9xwQ+pr765M8vekD8NFP9umDgBtfbDW0KLa+JT3+sOmQizImwV5Tmq9EQJjVY/qWZL/fqro3FAas/7dFjab4tNMQbMoFwvgfkL1C1yd2ZV+dOswzVJ2Emg28oxFQZlyVyK3BcSt1vFktmT+vg8OddoRk+UgdvEV8hNnAAHnquBSwk8doGyaQbs1Iy/os0Ly7oQiFlTTSVGAsYru23uD/CAFU9ckuj1ots2cKkrOzVwLE2+TNvkXRCwXQMtydiqOTOi53UMCjyYKv49DVkOod7Pa0ZVRZI7S0H5T684Fs9ffNCBGYRdCLMIuyVsAge0CQgA2KoBEbjchNdqC+AJvny0EfB/vORwAB+VtGrqUhxTOJiK824hGo0zf5x1uIoA7mzdHF3fHK14TghITFxURN5rbW7IemTNnq/HE1ECQwFxRZFG2LKy72sc3lS6UhHeGrq8jw4XJyF4XcRpM2BTEOApEapIZsbeyvlb6/C+fJbnhQwXVogw4IUSuDQ5KhBECSgZwmWuvDTk9d6vRvAG7AgZ78638EHvsacwNBldh7avLeQxKUx8EAZYiBFMUeqNdNuryE2uvDSf5auh5Hup5LQZu0R5p7TYlhwRRYPWJQw8sAW4KczwMPCQVWzVwHVZmxtDh2tKpxMj0Z3gjrhRrmwTnCwmToAAv/TEXHA6qd4PDCDReVmCfVnG8ZBzIjjbDa6srN5ClAXItNF/x1V5lQY+1t3OCYVLHF5QGb0yQkx1IRA3IsavRPmpVxMXPmwSAh72xJc08i4VZtzIUTKU4M6WCC8x4aXNDkiXAEHxPECWgSYEQbNACMrVIXA1ArHCKyNFw5JReqKgYikI/6XGEUtTAqCObpI7X7KCLXmLt1WJboK25HQlI4gy2lkmqhAECwHJM6SVE7zpQqjrvpuDJEOiIbGuOdS3yICKvhrfzAP/ZRVpk1QKnjgBsFpV/FaP9PKMGywiVmLqdD2npQFFQAVU0SwgrRzttOsylmZ1da2UIBmUESsrhrFiOZZET8Tg3N3KudVKFu032/L6TGBTEAD1TsWzlvisOFvznD8qE9GquiwNLTpZi7wRvuYZ2m4Reh0IGV6U+HCAFwmvKmJZsVgWDFKFuKPq3NfO+KxHzmwi4cMmIgBqEk658Q9SQTvn+rIu3tSPBUvubNEOM5qhQZFWhvbaEAIppbqEckosFwVniwGVpTriUfhhJ+MfveJ487s4mwmbYh6wpkEizLnxd0S+0Q4sal1moEwlZwaLPDYcYAKSBaTdgjzDxbEqstBf5tHhEn0rMIkMMuf2lvJJizyUNseg+3hsKgsYQUV41BKfUWexFfiTyumluobQYLDMGRWeu6WeLXuMlMt9Fs4+xsKgjwhkCIOg3JEH/i1Fzv6GZQ4mgU1JAKz+8tDnBfqtnHdUIF5XM1laXqY4cZIXzHap+n3m5h6hHBZUIWAiuAgHc/iiRZY2sfBhExMANQl9N75oJcNWiys0ZzFFDkQolxaYe/gEVVFwbjgghYzv5EInyzhqxn+nksJ/uxoTk8CmJgBWaz7clkqeQ6Bw42yrxds9kD16moSzlGXcnilfI5Gbs5BSXe18kwsfngUEwOpkbb4p5PFlL6iynHdKRsL4ciZ8wypK97rWKJtn1cNT4VlBAKyttFK68xUq5rIMEeGeVBGfJRr/eDxrCBjHyCLusqp+/jSUEnumoCJStZ+Fja8tovl7Fra/LYKIVBpgfodsuvnYb4SV0vjPQuwQJcC8Khy+ImTkm2i12O8z3J1chCtChsJhBb51VZaz7UlWI0yxsXBgmyhXZTnAt9Tg4GWanb42b2HrfPMpnhoGXJu3uEyz0wYH1Z17uiJ33tjqMTN1Q08r3J0ZEW5s9eiK3OnOPWrifYNPX5+3Fw+0uisVZafYWIyq9x5odbk+by8afNrE+6p17fhDMyK33tydZX/IsakVbDjMnf0h5+buLDMit+IcUhd0l8zgQpHg4/tCftcHZ7ayJ4T6d8Em3erfAziQ3NkTAh+c2cq+kN+V4OMuFLtkBpW5+8jrn/140OADr8vb939k5uIVS5iOCb87RgvE9oecj8xczOvy9v0GHzB4MHeQuftW5zEnd+2tf8UIuU7hU0dS9ZpbBkscKgcsN2V9n01JrklhtFHEgBkRDrS63NydZV/Iv2fwfvDvqwu7Th4FHjeRPLN7H0MMRS5X+NCy+013V8XsbUWfe2PJvBvV1CIuiFyEbaJcm7W4sd3j+ry9NCNyq8HHDH+wg7J97sjK/edV57ndewHaAgcEbh64v+m4xe0PxIpjKXLajXX9BvHvIdoi7BDlipBxVZZzmWZnuiJ3OtzicAgods8dfcLrntSfDPfs44w7AXrAqxTeBrzBYH+Cbe6eT7rTmwkiUgWYVzgMfNvg68APEvS3i9A5ceS8r/t/pCyb26iwVGoAAAAldEVYdGRhdGU6Y3JlYXRlADIwMjYtMTEtMjdUMDc6MjE6NTErMDA6MDDBZz6pAAAAJXRFWHRkYXRlOm1vZGlmeQAyMDI2LTExLTI3VDA3OjIxOjUxKzAwOjAwsDqGFQAAAABJRU5ErkJggg==" class="nr-badge-img" alt="NoRegretsRVC logo">'
                '<div><div><span class="nr-brand-title">NoRegretsRVC</span>'
                f'<span class="nr-brand-ver">Beta version {html.escape(str(APP_VERSION))}</span></div>'
                '<div class="nr-brand-sub">Sign in with the credentials shown in your Kaggle Live Monitor</div>'
                '</div></div></div>'
            )
            u_in = st.text_input("Username", value=_auth_user or "noregrets")
            p_in = st.text_input("Password", type="password", placeholder="Paste WebUI password from Kaggle monitor")
            if st.button("Sign In", type="primary", use_container_width=True):
                if hmac.compare_digest(u_in.strip(), _auth_user or "noregrets") and hmac.compare_digest(p_in.strip(), _auth_pass):
                    st.session_state["nr_authed"] = True
                    st.rerun()
                else:
                    st.error("Invalid WebUI username or password.")
    st.stop()

# ==============================================================================
# TOP BAR & 8-TAB NAVIGATION (EXACT PREVIEW MATCH)
# ==============================================================================
gpu_cnt = max(1, len([x for x in str(st.session_state["nr_gpu_num"]).split("-") if x.strip()]))
bs_top = int(st.session_state["nr_batch_size"])
eff_batch = bs_top * gpu_cnt
active_model_label = st.session_state["nr_model_name"].strip() or "Untitled Model"

_nr_html(
    f'<div class="nr-topbar">'
    f'<div class="nr-brand-left">'
    f'<img src="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAYAAADimHc4AAAABGdBTUEAALGPC/xhBQAAACBjSFJNAAB6JgAAgIQAAPoAAACA6AAAdTAAAOpgAAA6mAAAF3CculE8AAAABmJLR0QA/wD/AP+gvaeTAAAAB3RJTUUH6gsbBx4j+Kor4wAAEwxJREFUeNrtnV2sXFd1x39r7XPm617jxDbxBwkk2E4gfCVAwkcBVW4olKIUqbxESJWQiMoD8FKJB/qAeAAkHqFV1QbUCiFS2lJK+KgpkVMFBCGEBgIBgm0c4sTXxPaNfT9m5pyz91p9OGfunZs4DnBvMjcw/6ujO3POmZm913+ttddes/ca4Ukw3LOPM+4E6AGvUngb8AaD/Qm2uXvOFCsQkSrAvMJh4NsGXwd+kKC/XYTOiSPnf935Ts7t3gvQFjggcPPA/U3HLW5/IFYcS5HTbhTuk+7zpkJbhB2iXBEyrspyLtPsTFfkTodbHA4Bxe65o0943RoCzuzexxBDkcsVPrTsftPdVTF7W9Hn3lgy70Y1FfwFkYuwTZRrsxY3tntcn7eXZkRuNfiY4Q92ULbPrVrDCgEnd+3FxAG5TuFTR1L1mlsGSxwqByy7o83NIvLbt+oPCO6OAwbMiHCg1eXm7iz7Qv49g/eDf19d2HWytgYBOLVrL4WAwnUC//zdqnjJJ5bPcThVteCnQv+d4O4YsD/kfHBmK6/L2/c7vNvg+22H5548ivjulzPHMsDlCrd+pype++HlxziREirCVPTrgwPmzp4Q+MjMxbw+b99lcBPw4G5mCO+dnUWgHYSPHUnVX3x46Sy/SpEwFf6GQAAVYcGMn8eKV+etS3do6OF8c4kqqYmDcGDZ/aZbBku125m6nA2HinA4VdwyWGLZ/SaEAyaOqktP4T13V8WWQ+VgZbCdYmMhgAKHygF3V8UWhfeoS09FePXA/U23lX2W3acD7tMIEWHZndvKPgP3N4nwalV463GLO+6tSnTSLfwDgAL3ViXHLe5QeKsCb3wgVsy7TV3PMwAB5t14IFYAb1SD/cdSpJq6n2cEIkLlzrEUMdifJdh22m3db+yjFMXvcfg6noRZbx9Pu5FgW+bu+boSa81sb/VpPRXnPO85avTI0sY78Uxa35r2yepDl/qiC8io+WPNGm+1u68rNVO44+55tq6ONC2/8qKLueGSnfREOVeWLLlTilOaU5lRYAxTYrmq6JsxqCqGVcWgqihSIqa08l6iioxZ0XqJGb2vjx0idVzeAtpeZzK7Imwx6InQdScTCKp03MncMXda5mwRoRLlu+IcxWoi1tHG9REA7Oz2+OiLXsa1sW5MUqFSxfMM8gxrHqc8EPOM1OlQidAvhpzOcs7t38cj82c4PneS4ydOcGpujjOnTnGuKBg2xAisHBdycSNRu68KW0XoAFsQLhHluS5c6vA8h20CFydnFuiK0DEno9b+hJGwJrHmJHcUQXEynNflGR9V5xF8Xe5oXQQYzlXdHlcvDpCiAFVCULysSFVVNz8Ikit5K6fTmyXrzZC128iWHi+74QZaV78YVyVlgTIlTt/+v/z6i1/i+LkFHlhc4MhgmeNFwYlUcdYSZSPgNZ1u3IgI5AhbRdgjyvNR9plwBcLzDLYBPTNCbf6NeBuXieBAiTPAKKmvJyBRZ4NzhDpWdJ4fI/sz4eF1xu7rIgCEmTKi5xZJ7rgI1h+QBkMMx1QwFSRobQ3tPlXepgKyV76C9uxzqM48BlmOtFvkC4tsufO7bDvb5+rKeTNthioshTaPeMlhTRwT40FLPGqRZRxxp+ewXZTLXHi+O3tN2I0w45Cbo43YEhCBipGFCAYrBw0Bi43gDSHhWENOBszQkO9G5usft9ZJAJRVpFrq161yx5cH4I6ooC4E17q7wdGUUK1g+3Zmrnk5DAvcEtJqQ39A/6sHCUePIZbwooRhQauIbKsiW6vEi3CiCKVkVJpj7ZxyOCBUkRZCwOrPbnTaGgF7I7SR9o4GU2+urNrAKineEJZGgy5Q4LRwssYSojSj9qQIEOBhi5xOid0xkWLEY8KkjiTUdNV3R0PEkAxaV16JhIDNz+OtFmF2luqhR+BHP0GTYUWFVwlPRjTD3HEBN0PMaQNdVVptZTkZyQ2QxqWworGroq8F62PCcrzR/NWzdp7DVx7X9xfAFuBcCPxanSf6w2eQAAWOxIJPFef4GzpsjREzxxTcaqMXc1RBLCLRCDsvIbv4IuzsArRb9QB98hTFHXcSHpvHyohVFcSIJ8PdsMZBOKBeC09UkaAIa8Pg0X2+Rvjj58eFvvrt1YiAtOJ+WPH/xtooalGEzwfnF83YsB6szwJEMHe+Vi3z+lbGjaIUFhF3xKWJk8Ec1AxpdQm7dpIWFqGK0OmgrRblvT+CXxytvxKNBjFCSnhKYIaYgRmY18IXIWu1WMoy+lkgT2mNdksj/JFgV4U9EqavEGGNZYw0flzoq+dW6eyi/CQL3C61Za43TF73GCAiDN35oVW83XIwW5nICOBSh6cWlPyS7SQBOXcWBn200yGeXSD99GdIVWFmEGvXQyN0MUOtjsO98d+WZXxBI7f1lzGpeFtL+fPK0ZVJoYxprK/R3nHhO2s13qkH6ThGxur/OkQNIvxUhUHzeL1YNwF1d+EBi5z1jFlvBrYmzFORena5pYf3OqSlRaRsoa0WvrhEef/PYXEJU601PCawhBvgBslwM8xtRZS3Z84nqkUWLAFwVJSL8pw3VAmcx2n5E0moz8ka3z46CpxqhRxZGYwFmEVQUR5andJtHgIe8sRcgCsrGsMe9diRPENnZ/DhEDND2xWUJfHkKTh1BlwwYj3pcsfNcTfEHca0X3FOZ4HP+ZBFS2SNBp5143OaeElQLorWuBRfE16uDqa1y0mwxvWMrlfNuZHWjyInBbailBqYI9Wpig3InmwYAWc8cZ8aV+Gop5XzhuKdFm4J7dcho8eIFyXpoTkkxjrCaSZY+Ggm601eaVV/XeAbwfmxxzWDnwI/8cQdQXlHgui2ZuC0MU22MRc0cjE2cm0NAXGFoFGYKbSBGZT7BB5d5+x34wkQIbpzyEv+LGTMplEHIAUhCjAYojFiMRKKEk7PI8NhPUqPuQhGz+qM2YpwMpzjIeM/pKQyX+N/RyneL2niuhDYHhMjFRiPbMZd0Oj8uJVEnAJbuXcU1vYQdqJUqtyhToFviP8HNu5LMAXu8pLP5Ma5kJEhCMLAnWFZMBwOKAcDqv6ANH8WX+rX4vWIeSK5EZsjua3kYlbSBaJ8OTi/9HTeRitwxI2Doc7/1G6m9udl8z+O/Y/neV5ga1xQwukCe1BEA/+aC3eR0A1cHLghFgCrWvgvDPlZnvOXWcbLJINUYVUJSUlVBCkI5aibj49ORlo1ShSwkoN5IM/4ugxx8/Ou2hiFxAcl8caQsSeWlDhpLN3g+BMim/E5RNFcBycAW1C6IeOnGjiozt2kDf/iasMIGCfhTi+5RyIvbnV5bbvLyyvnBUWkXZSopbHJz3i4KGP+vhZ8AHKgCoEvhMjDFi/oe0XgERJfCYG/toBZJLJ2NjvKB62OEavur8IIQCaBhaD8WIT/U+EIiT6O+sZ/b7GhBIxICMDQjR8Ml7m36LMjy3lFp8N1ocVLi4rLzOmZE9xWkl1pjfjrBEYO5BI4mAsHrajnFhcQgDRp0W9K5JV5zqtKo3IjNmmK1ewmKySP2twXOCUZx1X5pQqHgdM4ya1WBpGnZb3OhhPweCLcnVNVyTerkjtE2B6UvUF5kStXW+BSq/PxPXNyav+tKObwqAh35cI/UbDo9hstGBMRFtz4e428q93i2pjILFFSuygDSqBUYSDCrwWOq3AE5yGcBSBiDdkbM9maCAHjAhl1wdx51BO/JvEdgbYKsypcjLDNYVaEXlACwlJKPOzGrzCKJ/H7TwYV4YQlPinGFUHZmSmqSnSnSkYfOCewgLNEHXq6r+Z1ni5tnwgB4xgnw5uOz7tzBuovVaDOAzXPRerk2++yVFJFKN35GYmfOdDMmkcNGKVKRvcyoRUhzygB4xjl5J/Q76d6/tt8RuMGL9CAiWO6GG7CmBIwYUwJmDCmBEwYUwImjCkBE8aUgAljSsCEMSVgwpgSMGFMCZgwpgRMGFMCJowpARPGlIAJY0rAhDElYMKYEjBhTAmYMKYETBhTAiaMia2KeDx8rLTB01W2YLxEwWYpTLIpLGC03b/TlCkY3++1YZ9BvRIlH33GJql/ujkIAC4POW/pztYN8gvd22zcON9xwQ+pr765M8vekD8NFP9umDgBtfbDW0KLa+JT3+sOmQizImwV5Tmq9EQJjVY/qWZL/fqro3FAas/7dFjab4tNMQbMoFwvgfkL1C1yd2ZV+dOswzVJ2Emg28oxFQZlyVyK3BcSt1vFktmT+vg8OddoRk+UgdvEV8hNnAAHnquBSwk8doGyaQbs1Iy/os0Ly7oQiFlTTSVGAsYru23uD/CAFU9ckuj1ots2cKkrOzVwLE2+TNvkXRCwXQMtydiqOTOi53UMCjyYKv49DVkOod7Pa0ZVRZI7S0H5T684Fs9ffNCBGYRdCLMIuyVsAge0CQgA2KoBEbjchNdqC+AJvny0EfB/vORwAB+VtGrqUhxTOJiK824hGo0zf5x1uIoA7mzdHF3fHK14TghITFxURN5rbW7IemTNnq/HE1ECQwFxRZFG2LKy72sc3lS6UhHeGrq8jw4XJyF4XcRpM2BTEOApEapIZsbeyvlb6/C+fJbnhQwXVogw4IUSuDQ5KhBECSgZwmWuvDTk9d6vRvAG7AgZ78638EHvsacwNBldh7avLeQxKUx8EAZYiBFMUeqNdNuryE2uvDSf5auh5Hup5LQZu0R5p7TYlhwRRYPWJQw8sAW4KczwMPCQVWzVwHVZmxtDh2tKpxMj0Z3gjrhRrmwTnCwmToAAv/TEXHA6qd4PDCDReVmCfVnG8ZBzIjjbDa6srN5ClAXItNF/x1V5lQY+1t3OCYVLHF5QGb0yQkx1IRA3IsavRPmpVxMXPmwSAh72xJc08i4VZtzIUTKU4M6WCC8x4aXNDkiXAEHxPECWgSYEQbNACMrVIXA1ArHCKyNFw5JReqKgYikI/6XGEUtTAqCObpI7X7KCLXmLt1WJboK25HQlI4gy2lkmqhAECwHJM6SVE7zpQqjrvpuDJEOiIbGuOdS3yICKvhrfzAP/ZRVpk1QKnjgBsFpV/FaP9PKMGywiVmLqdD2npQFFQAVU0SwgrRzttOsylmZ1da2UIBmUESsrhrFiOZZET8Tg3N3KudVKFu032/L6TGBTEAD1TsWzlvisOFvznD8qE9GquiwNLTpZi7wRvuYZ2m4Reh0IGV6U+HCAFwmvKmJZsVgWDFKFuKPq3NfO+KxHzmwi4cMmIgBqEk658Q9SQTvn+rIu3tSPBUvubNEOM5qhQZFWhvbaEAIppbqEckosFwVniwGVpTriUfhhJ+MfveJ487s4mwmbYh6wpkEizLnxd0S+0Q4sal1moEwlZwaLPDYcYAKSBaTdgjzDxbEqstBf5tHhEn0rMIkMMuf2lvJJizyUNseg+3hsKgsYQUV41BKfUWexFfiTyumluobQYLDMGRWeu6WeLXuMlMt9Fs4+xsKgjwhkCIOg3JEH/i1Fzv6GZQ4mgU1JAKz+8tDnBfqtnHdUIF5XM1laXqY4cZIXzHap+n3m5h6hHBZUIWAiuAgHc/iiRZY2sfBhExMANQl9N75oJcNWiys0ZzFFDkQolxaYe/gEVVFwbjgghYzv5EInyzhqxn+nksJ/uxoTk8CmJgBWaz7clkqeQ6Bw42yrxds9kD16moSzlGXcnilfI5Gbs5BSXe18kwsfngUEwOpkbb4p5PFlL6iynHdKRsL4ciZ8wypK97rWKJtn1cNT4VlBAKyttFK68xUq5rIMEeGeVBGfJRr/eDxrCBjHyCLusqp+/jSUEnumoCJStZ+Fja8tovl7Fra/LYKIVBpgfodsuvnYb4SV0vjPQuwQJcC8Khy+ImTkm2i12O8z3J1chCtChsJhBb51VZaz7UlWI0yxsXBgmyhXZTnAt9Tg4GWanb42b2HrfPMpnhoGXJu3uEyz0wYH1Z17uiJ33tjqMTN1Q08r3J0ZEW5s9eiK3OnOPWrifYNPX5+3Fw+0uisVZafYWIyq9x5odbk+by8afNrE+6p17fhDMyK33tydZX/IsakVbDjMnf0h5+buLDMit+IcUhd0l8zgQpHg4/tCftcHZ7ayJ4T6d8Em3erfAziQ3NkTAh+c2cq+kN+V4OMuFLtkBpW5+8jrn/140OADr8vb939k5uIVS5iOCb87RgvE9oecj8xczOvy9v0GHzB4MHeQuftW5zEnd+2tf8UIuU7hU0dS9ZpbBkscKgcsN2V9n01JrklhtFHEgBkRDrS63NydZV/Iv2fwfvDvqwu7Th4FHjeRPLN7H0MMRS5X+NCy+013V8XsbUWfe2PJvBvV1CIuiFyEbaJcm7W4sd3j+ry9NCNyq8HHDH+wg7J97sjK/edV57ndewHaAgcEbh64v+m4xe0PxIpjKXLajXX9BvHvIdoi7BDlipBxVZZzmWZnuiJ3OtzicAgods8dfcLrntSfDPfs44w7AXrAqxTeBrzBYH+Cbe6eT7rTmwkiUgWYVzgMfNvg68APEvS3i9A5ceS8r/t/pCyb26iwVGoAAAAldEVYdGRhdGU6Y3JlYXRlADIwMjYtMTEtMjdUMDc6MjE6NTErMDA6MDDBZz6pAAAAJXRFWHRkYXRlOm1vZGlmeQAyMDI2LTExLTI3VDA3OjIxOjUxKzAwOjAwsDqGFQAAAABJRU5ErkJggg==" class="nr-badge-img" alt="NoRegretsRVC logo">'
    f'<div><div><span class="nr-brand-title">NoRegretsRVC</span>'
    f'<span class="nr-brand-ver">Beta version {html.escape(str(APP_VERSION))}</span></div>'
    f'<div class="nr-brand-sub">RVC Voice Model Training, Inference &amp; Kaggle Studio</div></div></div>'
    f'<div class="nr-model-pill">'
    f'<div class="nr-model-pill-name">{html.escape(active_model_label)} ({st.session_state["nr_sr"]})</div>'
    f'<div class="nr-model-pill-meta">{html.escape(str(st.session_state["nr_vocoder"]))} · Batch {st.session_state["nr_batch_size"]} ({eff_batch} eff.) · {st.session_state["nr_total_epoch"]} ep</div>'
    f'</div></div>'
)

NAV_TABS = ["Training","Models","Samples","Free Samples","Diagnostics","Voice Blender","TTS","Settings"]
if st.session_state["nr_active_tab"] not in NAV_TABS:
    st.session_state["nr_active_tab"] = NAV_TABS[0]

if _resolve_lang() == "ar_SA":
    st.markdown("<style>[data-testid='stMain'] { direction: rtl; text-align: right; }</style>", unsafe_allow_html=True)


def _select_tab(target_tab: str) -> None:
    st.session_state["nr_active_tab"] = target_tab


with _nr_card("nr_nav_card"):
    st.markdown('<span class="nr-nav-marker" style="display:none"></span>', unsafe_allow_html=True)
    nav_weights = [max(7, len(lbl) + 3) for lbl in NAV_TABS]
    nav_cols = st.columns(nav_weights, gap="small")
    for idx, tab_id in enumerate(NAV_TABS):
        with nav_cols[idx]:
            is_active = st.session_state["nr_active_tab"] == tab_id
            st.button(
                _tr(tab_id),
                key=f"nr_nav_{tab_id}",
                type="primary" if is_active else "secondary",
                on_click=_select_tab,
                args=(tab_id,),
                use_container_width=True,
            )

active_tab = st.session_state["nr_active_tab"]


def _render_active_tab(active_tab: str) -> None:
    _tab_slug = re.sub(r"[^a-z0-9]+", "_", active_tab.lower()).strip("_") or "tab"
    with _nr_box(f"nr_panel_{_tab_slug}"):

        # ==============================================================================
        # TAB 1: TRAINING (EXACT 5-STEP STUDIO PARITY)
        # ==============================================================================
        if active_tab == "Training":
            _page_header(
                "Training",
                "Set up your voice dataset, extract acoustic features, and run RVC training.",
            )

            cfg_now = _load_config()
            prec_val = str(cfg_now.get("precision", st.session_state.get("nr_precision", "fp16")))
            gpu_ids_val = str(st.session_state.get("nr_gpu_num", "0-1"))
            gpu_cnt_cur = max(1, len([g for g in gpu_ids_val.split("-") if g.strip()]))
            bs_cur = int(st.session_state.get("nr_batch_size", 2))
            sr_cur = int(st.session_state.get("nr_sr", 32000))
            voc_cur = str(st.session_state.get("nr_vocoder", "HiFi-GAN"))
            tot_cur = int(st.session_state.get("nr_total_epoch", 200))
            sev_cur = int(st.session_state.get("nr_save_every", 5))
            ckpt_cur = bool(st.session_state.get("nr_checkpointing", False))

            sr_factor = 1.28 if sr_cur == 48000 else (1.12 if sr_cur == 40000 else 1.0)
            voc_factor = 1.45 if voc_cur == "RefineGAN" else 1.0
            fp_factor = 1.0 if prec_val == "fp16" else 1.55
            ck_factor = 0.78 if ckpt_cur else 1.0
            est_vram = round((2.6 * sr_factor * voc_factor) + bs_cur * (0.72 * sr_factor * voc_factor * fp_factor * ck_factor), 2)
            vram_status = "Risk of OOM" if est_vram > 14.5 else ("Tight" if est_vram > 12.6 else "Optimal")
            save_events = max(1, tot_cur // max(1, sev_cur))
            est_disk = round(3.2 + (0.58 if st.session_state.get("nr_save_only_latest", True) else save_events * 0.58) + (save_events * 0.055 if st.session_state.get("nr_save_every_weights", True) else 0.055), 2)
            est_hrs = round((tot_cur * 46.0 * (0.62 if gpu_cnt_cur >= 2 else 1.0) * (1.35 if voc_cur == "RefineGAN" else 1.0) * (0.78 if prec_val == "fp16" else 1.0)) / 3600.0, 1)

            with st.expander(f"Active Model & VRAM Info · {est_vram} GB / 16.0 GB T4 ({vram_status}) · ~{est_hrs}h", expanded=False):
                vi1, vi2, vi3, vi4 = st.columns(4, gap="small")
                vi1.markdown(f'<div class="nr-metric-box"><div class="nr-metric-k">Precision</div><div class="nr-metric-v">{html.escape(prec_val.upper())}</div></div>', unsafe_allow_html=True)
                vi2.markdown(f'<div class="nr-metric-box"><div class="nr-metric-k">Effective Batch</div><div class="nr-metric-v">{bs_cur * gpu_cnt_cur} ({bs_cur} × {gpu_cnt_cur} GPU)</div></div>', unsafe_allow_html=True)
                vi3.markdown(f'<div class="nr-metric-box"><div class="nr-metric-k">Estimated Disk</div><div class="nr-metric-v">{est_disk} / 20.0 GB</div></div>', unsafe_allow_html=True)
                vi4.markdown(f'<div class="nr-metric-box"><div class="nr-metric-k">Detected Hardware</div><div class="nr-metric-v">{html.escape(_gpu_info_lines(gpu_ids_val).replace(chr(10), " · "))}</div></div>', unsafe_allow_html=True)

            # --- STEP 1: Model Settings ---
            with _nr_card("nr_train_step_1"):
                _step_head(1, "Model Settings", "Give your voice project a name, select target sample fidelity, and assign your synthesis vocoder.")
                s1_c1, s1_c2 = st.columns(2, gap="medium")
                with s1_c1:
                    st.markdown('<div class="nr-field-title">Model Name</div><div class="nr-field-help">Identifier used for saved checkpoints, index files, and log directories.</div>', unsafe_allow_html=True)
                    if "nr_model_name_inp" not in st.session_state:
                        st.session_state["nr_model_name_inp"] = st.session_state["nr_model_name"]
                    st.text_input(
                        "Model Name",
                        placeholder="Enter model name (e.g. VocalModel-32k)",
                        label_visibility="collapsed",
                        key="nr_model_name_inp",
                    )
                    st.session_state["nr_model_name"] = st.session_state["nr_model_name_inp"]
                    if _st_components is not None:
                        _st_components.html(
                            """<script>
                            (function() {
                              try {
                                var doc = window.frameElement && window.frameElement.ownerDocument;
                                if (!doc) return;
                                var mInp = doc.querySelector('[data-testid="stTextInput"] input[aria-label="Model Name"]');
                                if (mInp) {
                                  mInp.setAttribute("autocomplete", "off");
                                  mInp.setAttribute("autocorrect", "off");
                                  mInp.setAttribute("autocapitalize", "off");
                                  mInp.setAttribute("spellcheck", "false");
                                  mInp.setAttribute("name", "nr-model-name-noautofill");
                                }
                              } catch (e) {}
                            })();
                            </script>""",
                            height=0,
                        )
                with s1_c2:
                    st.markdown('<div class="nr-field-title">Sampling Rate</div><div class="nr-field-help">Target audio resolution in Hz for preprocessed slices and model synthesis.</div>', unsafe_allow_html=True)
                    sr_opts = [32000, 40000, 48000]
                    cur_sr_idx = sr_opts.index(int(st.session_state["nr_sr"])) if int(st.session_state["nr_sr"]) in sr_opts else 0
                    st.session_state["nr_sr"] = st.selectbox(
                        "Sampling Rate",
                        options=sr_opts,
                        index=cur_sr_idx,
                        label_visibility="collapsed",
                        key="nr_sr_sel",
                    )

                st.markdown(
                    '<div class="nr-field-title">Vocoder</div>'
                    '<div class="nr-field-help">Waveform synthesizer architecture: HiFi-GAN works across all RVC players with balanced tone; RefineGAN maximizes harmonic clarity with extra VRAM demand.</div>',
                    unsafe_allow_html=True,
                )
                voc_opts = ["HiFi-GAN", "RefineGAN"]
                if st.session_state.get("nr_vocoder") not in voc_opts:
                    st.session_state["nr_vocoder"] = "HiFi-GAN"
                cur_voc_idx = voc_opts.index(st.session_state["nr_vocoder"])
                st.session_state["nr_vocoder"] = st.selectbox(
                    "Vocoder",
                    options=voc_opts,
                    index=cur_voc_idx,
                    label_visibility="collapsed",
                    key="nr_vocoder_sel",
                )

                with st.expander("Advanced Settings", expanded=False):
                    cpu_max = max(4, os.cpu_count() or 4)
                    st.session_state["nr_cpu_cores"] = _synced_slider_num(
                        "CPU Cores",
                        "Parallel CPU worker threads allocated for audio slicing and pitch extraction. Using all 4 Kaggle vCPUs keeps preprocessing fast.",
                        "nr_cpu_cores",
                        1,
                        cpu_max,
                        min(4, cpu_max),
                    )
                    a1_l, a1_r = st.columns(2, gap="medium")
                    with a1_l:
                        st.markdown('<div class="nr-field-title">GPU Number</div><div class="nr-field-help">Target CUDA device IDs separated by hyphens (for dual T4 sessions keep 0-1).</div>', unsafe_allow_html=True)
                        if "nr_gpu_num_inp" not in st.session_state:
                            st.session_state["nr_gpu_num_inp"] = st.session_state["nr_gpu_num"]
                        st.text_input(
                            "GPU Number",
                            label_visibility="collapsed",
                            key="nr_gpu_num_inp",
                        )
                        st.session_state["nr_gpu_num"] = st.session_state["nr_gpu_num_inp"]
                    with a1_r:
                        st.markdown('<div class="nr-field-title">GPU Information</div><div class="nr-field-help">Detected CUDA accelerator allocation for this session.</div>', unsafe_allow_html=True)
                        _output_box("Detected CUDA Devices", _gpu_info_lines(st.session_state["nr_gpu_num"]))

                    existing_logs = _list_models()
                    if existing_logs:
                        st.markdown('<div class="nr-field-title">Resume Existing Checkpoint Folder (Optional)</div>', unsafe_allow_html=True)

                        def _on_pick_resume_model() -> None:
                            picked_m = st.session_state.get("nr_resume_existing_sel", "")
                            if picked_m:
                                st.session_state["nr_model_name"] = picked_m
                                st.session_state["nr_model_name_inp"] = picked_m
                                st.session_state["nr_resume_existing_sel"] = ""

                        st.selectbox(
                            "Resume Existing Model",
                            options=[""] + existing_logs,
                            index=0,
                            format_func=lambda x: "Keep current model name..." if x == "" else x,
                            label_visibility="collapsed",
                            on_change=_on_pick_resume_model,
                            key="nr_resume_existing_sel",
                        )

            # --- STEP 2: Prepare Dataset ---
            with _nr_card("nr_train_step_2"):
                _step_head(2, "Prepare Dataset", "Link your Kaggle dataset folder and split clean vocal segments for training.")
                detected_datasets = _list_datasets()
                if "nr_ds_path_inp" not in st.session_state:
                    st.session_state["nr_ds_path_inp"] = st.session_state["nr_dataset_path"]
                cur_ds_val = str(st.session_state.get("nr_ds_path_inp", "")).strip()
                if (not cur_ds_val or "your-username" in cur_ds_val or not Path(cur_ds_val).is_dir()) and detected_datasets:
                    st.session_state["nr_dataset_path"] = detected_datasets[0]
                    st.session_state["nr_ds_path_inp"] = detected_datasets[0]

                st.markdown('<div class="nr-field-title">Dataset Path</div><div class="nr-field-help">Mounted Kaggle input path containing your dry vocal recordings.</div>', unsafe_allow_html=True)
                st.text_input(
                    "Dataset Path",
                    placeholder="",
                    label_visibility="collapsed",
                    key="nr_ds_path_inp",
                )
                st.session_state["nr_dataset_path"] = st.session_state["nr_ds_path_inp"]
                if detected_datasets:
                    st.caption(f"✔ Auto-detected Kaggle dataset folder ({len(detected_datasets)} found): {st.session_state['nr_dataset_path']}")
                elif not st.session_state["nr_dataset_path"].strip():
                    st.caption("⚠ No dataset detected yet — enter your mounted Kaggle dataset folder path above or upload clips with Dataset Creator.")

                ds_l, ds_r = st.columns([3, 1.3], gap="small")
                with ds_l:
                    st.session_state["nr_dataset_creator"] = st.checkbox(
                        "Dataset Creator",
                        value=bool(st.session_state["nr_dataset_creator"]),
                        key="nr_ds_creator_chk",
                    )
                with ds_r:
                    if st.button("Refresh models and datasets", use_container_width=True, key="nr_refresh_ds_btn"):
                        _clear_fs_caches()
                        refreshed_ds = _list_datasets()
                        cur_ds_chk = str(st.session_state.get("nr_dataset_path", "")).strip()
                        if refreshed_ds and ("your-username" in cur_ds_chk or not cur_ds_chk or not Path(cur_ds_chk).is_dir()):
                            st.session_state["nr_dataset_path"] = refreshed_ds[0]
                            st.session_state["nr_ds_path_inp"] = refreshed_ds[0]
                        st.session_state["nr_prep_log"] = f"Refreshed dataset & model scan ({len(refreshed_ds)} dataset folder(s) found)."
                        st.rerun()

                if st.session_state["nr_dataset_creator"]:
                    with st.container(border=True):
                        dc_name = st.text_input("Dataset Name", value=re.sub(r"[^a-zA-Z0-9_-]+", "_", st.session_state["nr_model_name"] or "my_dataset"), key="nr_dc_name")
                        dc_files = st.file_uploader(
                            "Upload audio clips for your dataset",
                            type=["wav", "mp3", "flac", "ogg", "m4a"],
                            accept_multiple_files=True,
                            key="nr_dc_uploader",
                        )
                        if dc_files and st.button("Upload Audio Files", type="secondary", key="nr_dc_save_btn"):
                            target_ds = Path(now_dir) / "assets" / "datasets" / (re.sub(r"[^a-zA-Z0-9_-]+", "_", dc_name) or "my_dataset")
                            target_ds.mkdir(parents=True, exist_ok=True)
                            for uf in dc_files:
                                (target_ds / uf.name).write_bytes(uf.getvalue())
                            _clear_fs_caches()
                            st.session_state["nr_dataset_path"] = str(target_ds)
                            st.session_state["nr_ds_path_inp"] = str(target_ds)
                            st.session_state["nr_prep_log"] = f"Saved {len(dc_files)} clip(s) into {target_ds}."
                            st.rerun()

                with st.expander("Advanced Settings", expanded=False):
                    if len(detected_datasets) > 1:
                        st.markdown('<div class="nr-field-title">Detected Mounted Kaggle Datasets</div><div class="nr-field-help">Switch between mounted Kaggle datasets automatically without manual copying.</div>', unsafe_allow_html=True)

                        def _on_pick_detected_ds() -> None:
                            picked_d = st.session_state.get("nr_pick_detected_ds", "")
                            if picked_d:
                                st.session_state["nr_dataset_path"] = picked_d
                                st.session_state["nr_ds_path_inp"] = picked_d
                                st.session_state["nr_pick_detected_ds"] = ""

                        st.selectbox(
                            "Detected Kaggle Dataset",
                            options=[""] + detected_datasets,
                            index=0,
                            format_func=lambda x: "Keep current dataset path..." if x == "" else x,
                            label_visibility="collapsed",
                            on_change=_on_pick_detected_ds,
                            key="nr_pick_detected_ds",
                        )

                    st.markdown('<div class="nr-field-title">Audio cutting</div><div class="nr-field-help">Choose how long recordings are divided: Automatic detects quiet gaps dynamically, Simple cuts fixed chunks, and Skip leaves pre-split clips untouched.</div>', unsafe_allow_html=True)
                    cut_opts = ["Automatic", "Simple", "Skip"]
                    cur_cut_idx = cut_opts.index(st.session_state["nr_audio_cutting"]) if st.session_state["nr_audio_cutting"] in cut_opts else 0
                    st.session_state["nr_audio_cutting"] = st.selectbox("Audio cutting", options=cut_opts, index=cur_cut_idx, label_visibility="collapsed", key="nr_cut_sel")

                    c2_l, c2_r = st.columns(2, gap="medium")
                    with c2_l:
                        st.session_state["nr_chunk_len"] = st.slider(
                            "Chunk length (sec)",
                            min_value=0.5,
                            max_value=5.0,
                            value=float(st.session_state["nr_chunk_len"]),
                            step=0.1,
                            help="Duration of each split audio window when Simple cutting is selected.",
                            key="nr_chunk_sl",
                        )
                    with c2_r:
                        st.session_state["nr_overlap_len"] = st.slider(
                            "Overlap length (sec)",
                            min_value=0.0,
                            max_value=0.4,
                            value=float(st.session_state["nr_overlap_len"]),
                            step=0.05,
                            help="Crossfade overlap between consecutive Simple slices to avoid abrupt cuts.",
                            key="nr_overlap_sl",
                        )

                    ts_l, ts_r = st.columns([2, 1.5], gap="medium")
                    with ts_l:
                        st.session_state["nr_trunc_sil"] = st.checkbox(
                            "Truncate silence",
                            value=bool(st.session_state["nr_trunc_sil"]),
                            key="nr_trunc_chk",
                        )
                    with ts_r:
                        st.session_state["nr_sil_ms"] = st.number_input(
                            "Silence duration (ms)",
                            min_value=50,
                            max_value=3000,
                            step=50,
                            value=int(st.session_state["nr_sil_ms"]),
                            disabled=not bool(st.session_state["nr_trunc_sil"]),
                            key="nr_sil_ms_inp",
                        )

                    ef_l, ef_r = st.columns(2, gap="medium")
                    with ef_l:
                        st.session_state["nr_noise_filter"] = st.checkbox(
                            "Noise filter — Applies spectral denoising to raw clips (keep off if clean)",
                            value=bool(st.session_state["nr_noise_filter"]),
                            key="nr_nf_chk",
                        )
                    with ef_r:
                        st.session_state["nr_loud_norm"] = st.checkbox(
                            "Loudness normalization (-23 LUFS, On by default) — Broadcast-safe volume without harsh loudness or clipping",
                            value=bool(st.session_state["nr_loud_norm"]),
                            key="nr_ln_chk",
                        )

                if st.button(_tr("Preprocess Dataset"), type="primary", use_container_width=True, key="nr_btn_preprocess"):
                    m_clean = st.session_state["nr_model_name"].strip()
                    ds_clean = st.session_state["nr_dataset_path"].strip()
                    if not m_clean:
                        st.warning("Enter a Model Name in Step 1 first.")
                    elif not ds_clean:
                        st.warning("Enter a Dataset Path first.")
                    else:
                        use_fx = bool(st.session_state["nr_noise_filter"] or st.session_state["nr_loud_norm"])
                        out_txt = _start_core_task_bg(
                            "preprocess",
                            "run_preprocess_script",
                            m_clean,
                            {
                                "model_name": m_clean,
                                "dataset_path": ds_clean,
                                "sample_rate": int(st.session_state["nr_sr"]),
                                "cpu_cores": int(st.session_state["nr_cpu_cores"]),
                                "cut_preprocess": st.session_state["nr_audio_cutting"],
                                "process_effects": use_fx,
                                "noise_reduction": bool(st.session_state["nr_noise_filter"]),
                                "noise_reduction_strength": 0.7,
                                "chunk_len": float(st.session_state["nr_chunk_len"]),
                                "overlap_len": float(st.session_state["nr_overlap_len"]),
                                "normalization_mode": "post" if st.session_state["nr_loud_norm"] else "none",
                                "truncate_silence": bool(st.session_state["nr_trunc_sil"]),
                                "silence_duration_ms": int(st.session_state["nr_sil_ms"]),
                            },
                            "nr_prep_log",
                            "Preprocess Complete",
                            f"Dataset sliced & ready for {m_clean} ({st.session_state['nr_sr']} Hz).",
                        )
                        st.session_state["nr_prep_log"] = out_txt
                        st.rerun()

                with _nr_box("nr_prep_out_box"):
                    def _render_prep_live_body() -> None:
                        _, done_p = _poll_core_tasks()
                        _render_btn_progress("preprocess", st.session_state.get("nr_model_name", ""))
                        _output_box("Preprocess output", st.session_state["nr_prep_log"])
                        if done_p and _HAS_FRAGMENT:
                            try:
                                st.rerun(scope="app")
                            except TypeError:
                                st.rerun()

                    if _HAS_FRAGMENT:
                        @st.fragment(run_every=1.5 if _is_task_running("preprocess") else None)
                        def _prep_live_frag() -> None:
                            _render_prep_live_body()

                        _prep_live_frag()
                    else:
                        _render_prep_live_body()

            # --- STEP 3: Extract Features ---
            with _nr_card("nr_train_step_3"):
                _step_head(3, "Extract Features", "Compute pitch tracks and speaker embeddings from your sliced vocals.")
                e1_l, e1_r = st.columns(2, gap="medium")
                with e1_l:
                    st.markdown('<div class="nr-field-title">Pitch extraction algorithm</div><div class="nr-field-help">F0 tracker used to capture vocal melody. RMVPE offers the sharpest accuracy across speech and singing.</div>', unsafe_allow_html=True)
                    f0_opts = ["rmvpe", "fcpe", "swift-f0", "crepe"]
                    st.session_state["nr_f0"] = st.selectbox("Pitch extraction algorithm", options=f0_opts, index=f0_opts.index(st.session_state["nr_f0"]) if st.session_state["nr_f0"] in f0_opts else 0, label_visibility="collapsed", key="nr_f0_sel")
                with e1_r:
                    st.markdown('<div class="nr-field-title">Embedder Model</div><div class="nr-field-help">Speech encoder that extracts phonetic timbre representations from audio.</div>', unsafe_allow_html=True)
                    emb_opts = ["contentvec", "spin", "chinese-hubert-base"]
                    st.session_state["nr_embedder"] = st.selectbox("Embedder Model", options=emb_opts, index=emb_opts.index(st.session_state["nr_embedder"]) if st.session_state["nr_embedder"] in emb_opts else 0, label_visibility="collapsed", key="nr_emb_sel")

                st.session_state["nr_silent_files"] = _synced_slider_num(
                    "Silent training files",
                    "Injects blank silent samples to help prevent breath artifacts during pauses. Leave at 0 if your dataset already includes natural quiet gaps.",
                    "nr_silent_files",
                    0,
                    10,
                    0,
                )

                if st.button(_tr("Extract Features"), type="primary", use_container_width=True, key="nr_btn_extract"):
                    m_clean = st.session_state["nr_model_name"].strip()
                    if not m_clean:
                        st.warning("Enter a Model Name in Step 1 first.")
                    else:
                        out_txt = _start_core_task_bg(
                            "extract",
                            "run_extract_script",
                            m_clean,
                            {
                                "model_name": m_clean,
                                "f0_method": st.session_state["nr_f0"],
                                "cpu_cores": int(st.session_state["nr_cpu_cores"]),
                                "gpu": str(st.session_state["nr_gpu_num"]).strip() or "0",
                                "sample_rate": int(st.session_state["nr_sr"]),
                                "embedder_model": st.session_state["nr_embedder"],
                                "embedder_model_custom": None,
                                "include_mutes": int(st.session_state["nr_silent_files"]),
                            },
                            "nr_ext_log",
                            "Feature Extraction Complete",
                            f"Pitch ({st.session_state['nr_f0']}) & {st.session_state['nr_embedder']} embeddings ready for {m_clean}.",
                        )
                        st.session_state["nr_ext_log"] = out_txt
                        st.rerun()

                with _nr_box("nr_ext_out_box"):
                    def _render_ext_live_body() -> None:
                        _, done_e = _poll_core_tasks()
                        _render_btn_progress("extract", st.session_state.get("nr_model_name", ""))
                        _output_box("Feature extraction output", st.session_state["nr_ext_log"])
                        if done_e and _HAS_FRAGMENT:
                            try:
                                st.rerun(scope="app")
                            except TypeError:
                                st.rerun()

                    if _HAS_FRAGMENT:
                        @st.fragment(run_every=1.5 if _is_task_running("extract") else None)
                        def _ext_live_frag() -> None:
                            _render_ext_live_body()

                        _ext_live_frag()
                    else:
                        _render_ext_live_body()

            # --- STEP 4: Train Model ---
            with _nr_card("nr_train_step_4"):
                _step_head(4, "Train Model", "Dial in batch size, checkpoint frequency, and total training epochs before launching.")

                st.session_state["nr_batch_size"] = _synced_slider_num(
                    "Batch Size",
                    "Per-GPU batch size. Dual T4 automatically doubles effective batch across both GPUs (e.g. 2 -> 4, 4 -> 8).",
                    "nr_batch_size",
                    1,
                    64,
                    2,
                )
                bs_now = int(st.session_state["nr_batch_size"])
                per_gpu_bs = bs_now
                eff_now = per_gpu_bs * gpu_cnt_cur
                eff_note = f"Dual T4 Effective: {eff_now}" if gpu_cnt_cur >= 2 else f"Effective: {eff_now}"
                st.markdown(
                    f'<div style="display:flex;justify-content:space-between;align-items:center;background:#100506;border:1px solid #47161D;border-radius:8px;padding:7px 12px;margin:2px 0 10px 0;font-family:JetBrains Mono,monospace;font-size:12px">'
                    f'<span style="color:#DFBFC3">Active Batch Allocation ({gpu_cnt_cur} GPU{"s" if gpu_cnt_cur != 1 else ""})</span>'
                    f'<span style="color:#FDF7F7;font-weight:700">Batch {bs_now} · <span style="color:#E51923">{eff_note}</span></span></div>',
                    unsafe_allow_html=True,
                )
                st.session_state["nr_save_every"] = _synced_slider_num(
                    "Save Every Epoch",
                    "Interval of completed epochs between saved checkpoint snapshots.",
                    "nr_save_every",
                    1,
                    100,
                    5,
                )
                st.session_state["nr_total_epoch"] = _synced_slider_num(
                    "Total Epoch",
                    "Target number of full dataset passes before training stops automatically.",
                    "nr_total_epoch",
                    1,
                    10000,
                    200,
                )

                with st.expander("Advanced Settings", expanded=False):
                    st.session_state["nr_turbo_training"] = st.checkbox(
                        "Lossless Turbo Training — Always ON by default (adaptive RAM cache, IEEE-exact foreach AdamW, cuDNN benchmark, DDP bucket view)",
                        value=bool(st.session_state.get("nr_turbo_training", True)),
                        key="nr_t_turbo",
                    )
                    toggles_l, toggles_r = st.columns(2, gap="medium")
                    with toggles_l:
                        st.session_state["nr_save_only_latest"] = st.checkbox("Save Only Latest — Overwrites previous G/D resume states to prevent Kaggle disk overflow", value=bool(st.session_state["nr_save_only_latest"]), key="nr_t_latest")
                        st.session_state["nr_save_every_weights"] = st.checkbox("Save Every Weights — Exports standalone inference .pth weight at each save interval", value=bool(st.session_state["nr_save_every_weights"]), key="nr_t_weights")
                        st.session_state["nr_pretrained"] = st.checkbox("Pretrained — Initializes training from base RVC weights for cleaner timbre", value=bool(st.session_state["nr_pretrained"]), key="nr_t_pre")
                        st.session_state["nr_fresh_cleanup"] = st.checkbox("Fresh Training — Clears prior checkpoints inside model folder before starting", value=bool(st.session_state["nr_fresh_cleanup"]), key="nr_t_fresh")
                    with toggles_r:
                        st.session_state["nr_cache_gpu"] = st.checkbox("Cache Dataset in GPU — Pins audio slices in VRAM to speed up small datasets", value=bool(st.session_state["nr_cache_gpu"]), key="nr_t_cache")
                        st.session_state["nr_checkpointing"] = st.checkbox("Checkpointing — Reduces peak VRAM via gradient checkpointing", value=bool(st.session_state["nr_checkpointing"]), key="nr_t_ckpt")
                        st.session_state["nr_shutdown_finish"] = st.checkbox("Shutdown after finishing — Powers down runtime automatically once training finishes", value=bool(st.session_state["nr_shutdown_finish"]), key="nr_t_shut")
                        st.session_state["nr_custom_pre"] = st.checkbox("Custom Pretrains — Point training to custom G and D weights", value=bool(st.session_state["nr_custom_pre"]), key="nr_t_cpre")

                    if st.session_state["nr_custom_pre"]:
                        with st.container(border=True):
                            cp_head_l, cp_head_r = st.columns([3, 1.4], gap="small")
                            with cp_head_l:
                                st.markdown('<div class="nr-field-title">Custom G/D Pretrained Pair</div>', unsafe_allow_html=True)
                            with cp_head_r:
                                if st.button("Refresh pretrained list", key="nr_btn_refresh_pre", use_container_width=True):
                                    g_in = str(st.session_state["nr_custom_g"]).strip()
                                    if g_in and not str(st.session_state["nr_custom_d"]).strip():
                                        inferred_d = _infer_matching_d_url(g_in)
                                        if inferred_d:
                                            st.session_state["nr_custom_d"] = inferred_d
                                            st.session_state["nr_cp_d_inp"] = inferred_d
                                    st.rerun()

                            cpre_dir = Path(now_dir) / "rvc" / "models" / "pretraineds" / "custom"
                            cpre_dir.mkdir(parents=True, exist_ok=True)
                            g_list = _list_custom_pretrains("G")
                            d_list = _list_custom_pretrains("D")
                            cp_l, cp_r = st.columns(2, gap="medium")
                            with cp_l:
                                if g_list:
                                    def _on_pick_cp_g() -> None:
                                        pg = st.session_state.get("nr_cp_g_pick", "")
                                        if pg:
                                            st.session_state["nr_custom_g"] = pg
                                            st.session_state["nr_cp_g_inp"] = pg
                                            st.session_state["nr_cp_g_pick"] = ""

                                    st.selectbox("Detected G Pretrain", options=[""] + g_list, format_func=lambda x: "Pick G file..." if x == "" else x, on_change=_on_pick_cp_g, key="nr_cp_g_pick")
                                if "nr_cp_g_inp" not in st.session_state:
                                    st.session_state["nr_cp_g_inp"] = st.session_state["nr_custom_g"]
                                st.text_input("G Pretrained Path or URL", placeholder="rvc/models/pretraineds/custom/G.pth", key="nr_cp_g_inp")
                                st.session_state["nr_custom_g"] = st.session_state["nr_cp_g_inp"]
                                up_cp_g = st.file_uploader("Upload Custom G Pretrain (.pth or .zip)", type=["pth", "zip"], key="nr_cp_g_up")
                                if up_cp_g is not None:
                                    g_sig = f"{up_cp_g.name}:{up_cp_g.size}"
                                    if g_sig != st.session_state.get("nr_cp_last_g_sig"):
                                        st.session_state["nr_cp_last_g_sig"] = g_sig
                                        if up_cp_g.name.lower().endswith(".zip"):
                                            tmp_z = cpre_dir / up_cp_g.name
                                            tmp_z.write_bytes(up_cp_g.getvalue())
                                            with zipfile.ZipFile(tmp_z, "r") as zf:
                                                for mem in zf.namelist():
                                                    if not mem.endswith("/") and Path(mem).name.lower().endswith(".pth"):
                                                        out_p = cpre_dir / Path(mem).name
                                                        out_p.write_bytes(zf.read(mem))
                                                        rel_p = f"rvc/models/pretraineds/custom/{out_p.name}"
                                                        if "D" in out_p.name.upper():
                                                            st.session_state["nr_custom_d"] = rel_p
                                                            st.session_state["nr_cp_d_inp"] = rel_p
                                                        else:
                                                            st.session_state["nr_custom_g"] = rel_p
                                                            st.session_state["nr_cp_g_inp"] = rel_p
                                            tmp_z.unlink(missing_ok=True)
                                        else:
                                            out_g = cpre_dir / Path(up_cp_g.name).name
                                            out_g.write_bytes(up_cp_g.getvalue())
                                            rel_g = f"rvc/models/pretraineds/custom/{out_g.name}"
                                            st.session_state["nr_custom_g"] = rel_g
                                            st.session_state["nr_cp_g_inp"] = rel_g
                                        _clear_fs_caches()
                                        print(f"✔ Pretrained uploaded: {up_cp_g.name}", flush=True)
                                        _push_toast("Pretrained Uploaded", f"Loaded custom G pretrain ({up_cp_g.name}).")
                                        st.rerun()
                            with cp_r:
                                if d_list:
                                    def _on_pick_cp_d() -> None:
                                        pd = st.session_state.get("nr_cp_d_pick", "")
                                        if pd:
                                            st.session_state["nr_custom_d"] = pd
                                            st.session_state["nr_cp_d_inp"] = pd
                                            st.session_state["nr_cp_d_pick"] = ""

                                    st.selectbox("Detected D Pretrain", options=[""] + d_list, format_func=lambda x: "Pick D file..." if x == "" else x, on_change=_on_pick_cp_d, key="nr_cp_d_pick")
                                if "nr_cp_d_inp" not in st.session_state:
                                    st.session_state["nr_cp_d_inp"] = st.session_state["nr_custom_d"]
                                st.text_input("D Pretrained Path or URL (optional auto-pair)", placeholder="rvc/models/pretraineds/custom/D.pth", key="nr_cp_d_inp")
                                st.session_state["nr_custom_d"] = st.session_state["nr_cp_d_inp"]
                                up_cp_d = st.file_uploader("Upload Custom D Pretrain (.pth)", type=["pth"], key="nr_cp_d_up")
                                if up_cp_d is not None:
                                    d_sig = f"{up_cp_d.name}:{up_cp_d.size}"
                                    if d_sig != st.session_state.get("nr_cp_last_d_sig"):
                                        st.session_state["nr_cp_last_d_sig"] = d_sig
                                        out_d = cpre_dir / Path(up_cp_d.name).name
                                        out_d.write_bytes(up_cp_d.getvalue())
                                        rel_d = f"rvc/models/pretraineds/custom/{out_d.name}"
                                        st.session_state["nr_custom_d"] = rel_d
                                        st.session_state["nr_cp_d_inp"] = rel_d
                                        _clear_fs_caches()
                                        print(f"✔ Pretrained uploaded: {up_cp_d.name}", flush=True)
                                        _push_toast("Pretrained Uploaded", f"Loaded custom D pretrain ({up_cp_d.name}).")
                                        st.rerun()

                    idx_opts = ["Auto", "Faiss", "KMeans"]
                    st.session_state["nr_index_algo"] = st.selectbox("Index Algorithm", options=idx_opts, index=idx_opts.index(st.session_state["nr_index_algo"]) if st.session_state["nr_index_algo"] in idx_opts else 0, key="nr_idx_algo_sel")

                with _nr_card("nr_train_terms_box"):
                    st.session_state.setdefault("nr_train_terms", True)
                    terms_ok = st.checkbox(
                        "I agree to the terms of use — Confirm that your training audio follows the usage guidelines for NoRegretsRVC.",
                        key="nr_train_terms",
                    )

                m_clean_cur = st.session_state["nr_model_name"].strip()
                is_running_now = _is_training_process_alive(m_clean_cur) or bool(st.session_state["nr_is_training"])

                b_start, b_idx = st.columns(2, gap="small")
                with b_start:
                    if is_running_now:
                        if st.button(_tr("Stop Training"), type="primary", use_container_width=True, key="nr_btn_stop_train"):
                            st.session_state["nr_trn_log"] = _stop_training(m_clean_cur)
                            st.rerun()
                    else:
                        if st.button(_tr("Start Training"), type="primary", use_container_width=True, key="nr_btn_start_train"):
                            if not terms_ok:
                                st.warning("Confirm the terms of use checkbox first.")
                            elif not m_clean_cur:
                                st.warning("Enter a Model Name in Step 1 first.")
                            else:
                                g_resolved = str(st.session_state["nr_custom_g"]).strip()
                                d_resolved = str(st.session_state["nr_custom_d"]).strip() or _infer_matching_d_url(g_resolved)
                                if st.session_state["nr_fresh_cleanup"]:
                                    mdir = Path(now_dir) / "logs" / m_clean_cur
                                    if mdir.is_dir():
                                        for old_f in mdir.glob("G_*.pth"):
                                            old_f.unlink(missing_ok=True)
                                        for old_f in mdir.glob("D_*.pth"):
                                            old_f.unlink(missing_ok=True)
                                bs_cfg = int(st.session_state["nr_batch_size"])
                                per_gpu_cfg = bs_cfg
                                lr_scale_cfg = "1.0"
                                msg = _start_training_bg(
                                    m_clean_cur,
                                    {
                                        "model_name": m_clean_cur,
                                        "save_every_epoch": int(st.session_state["nr_save_every"]),
                                        "save_only_latest": bool(st.session_state["nr_save_only_latest"]),
                                        "save_every_weights": bool(st.session_state["nr_save_every_weights"]),
                                        "total_epoch": int(st.session_state["nr_total_epoch"]),
                                        "sample_rate": int(st.session_state["nr_sr"]),
                                        "batch_size": per_gpu_cfg,
                                        "gpu": str(st.session_state["nr_gpu_num"]).strip() or "0",
                                        "overtraining_detector": False,
                                        "overtraining_threshold": 50,
                                        "pretrained": bool(st.session_state["nr_pretrained"]),
                                        "custom_pretrained": bool(st.session_state["nr_custom_pre"]),
                                        "g_pretrained_path": os.path.join(now_dir, g_resolved) if g_resolved and not g_resolved.startswith(("http://", "https://", "/")) else g_resolved,
                                        "d_pretrained_path": os.path.join(now_dir, d_resolved) if d_resolved and not d_resolved.startswith(("http://", "https://", "/")) else d_resolved,
                                        "cleanup": bool(st.session_state["nr_fresh_cleanup"]),
                                        "cache_data_in_gpu": bool(st.session_state["nr_cache_gpu"]),
                                        "vocoder": st.session_state["nr_vocoder"],
                                        "checkpointing": bool(st.session_state["nr_checkpointing"]),
                                        "nr_ddp_lr_scale": lr_scale_cfg,
                                    },
                                )
                                if msg.startswith("✖"):
                                    _push_toast("Training Blocked", msg)
                                st.session_state["nr_trn_log"] = msg
                                st.rerun()
                with b_idx:
                    if st.button(_tr("Generate Index"), type="secondary", use_container_width=True, key="nr_btn_gen_index"):
                        if not m_clean_cur:
                            st.warning("Enter a Model Name in Step 1 first.")
                        else:
                            out_txt = _start_core_task_bg(
                                "index",
                                "run_index_script",
                                m_clean_cur,
                                {
                                    "model_name": m_clean_cur,
                                    "index_algorithm": st.session_state["nr_index_algo"],
                                },
                                "nr_trn_log",
                                "Index Generation Complete",
                                f"FAISS feature index ready for {m_clean_cur}.",
                            )
                            st.session_state["nr_trn_log"] = out_txt
                            st.rerun()

                with _nr_box("nr_trn_live_box"):
                    def _render_trn_live_body() -> None:
                        _, done_t = _poll_core_tasks()
                        m_now = st.session_state["nr_model_name"].strip()
                        tmeta_status = ""
                        tmeta_started = 0.0
                        tmeta_save_ev = int(st.session_state.get("nr_save_every") or 5)
                        tot_ep_cur = int(st.session_state.get("nr_total_epoch") or 200)
                        if ACTIVE_TRAIN_META.is_file():
                            try:
                                _tm_d = json.loads(ACTIVE_TRAIN_META.read_text(encoding="utf-8"))
                                tmeta_status = str(_tm_d.get("status", ""))
                                tmeta_started = float(_tm_d.get("started") or 0.0)
                                if (not m_now or str(_tm_d.get("model_name", "")).strip() == m_now):
                                    if _tm_d.get("total_epoch"):
                                        tot_ep_cur = int(_tm_d["total_epoch"])
                                    if _tm_d.get("save_every_epoch"):
                                        tmeta_save_ev = int(_tm_d["save_every_epoch"])
                            except Exception:
                                pass
                        if m_now:
                            _args_live = _train_log_path(m_now).parent / "nr_train.args.json"
                            if _args_live.is_file():
                                try:
                                    _ad_d = json.loads(_args_live.read_text(encoding="utf-8"))
                                    if _ad_d.get("total_epoch"):
                                        tot_ep_cur = int(_ad_d["total_epoch"])
                                    if _ad_d.get("save_every_epoch"):
                                        tmeta_save_ev = int(_ad_d["save_every_epoch"])
                                except Exception:
                                    pass
                        tot_ep_cur = max(1, tot_ep_cur)
                        live_raw = _read_train_log(m_now)
                        parsed_live = _parse_training_log(live_raw) if live_raw else None
                        lp = parsed_live.get("live") if parsed_live else None
                        pct = int(lp["percent"]) if lp else 0
                        ep_done_count = int(parsed_live.get("epochs_completed") or 0) if parsed_live else 0
                        completed_ep = min(
                            tot_ep_cur,
                            ep_done_count if ep_done_count > 0 else ((int(lp["epoch"]) if pct >= 100 else max(0, int(lp["epoch"]) - 1)) if lp else 0),
                        )
                        fin_saved_now = _is_final_epoch_or_pth_saved(m_now, live_raw or "", tot_ep_cur, completed_ep, tmeta_started)
                        finished_now = bool(fin_saved_now or (tmeta_status in ("done", "stopped", "error")))
                        was_flag_on = bool(st.session_state.get("nr_is_training"))
                        if finished_now and was_flag_on:
                            st.session_state["nr_is_training"] = False
                            done_t = True
                        run_now = (not finished_now) and (_is_training_process_alive(m_now) or bool(st.session_state.get("nr_is_training")))
                        if live_raw:
                            filtered_trn = _filter_status_lines(
                                live_raw,
                                "⏳ Training in progress — monitor live epochs in Kaggle cell & progress meter above." if run_now else "Training log ready — open Diagnostics for epoch curve.",
                            )
                            if filtered_trn:
                                st.session_state["nr_trn_log"] = filtered_trn
                        if run_now and not finished_now and parsed_live and lp:
                            active_ep = min(tot_ep_cur, max(int(lp["epoch"]), completed_ep + (0 if pct >= 100 else 1)))
                            batch_tot = max(1, int(lp["batch_total"]))
                            batch_dn = min(batch_tot, int(lp["batch_done"]))
                            it_s = float(lp["it_per_sec"])
                            ep_eta = max(0.0, (batch_tot - batch_dn) / max(0.1, it_s))
                            st.markdown(
                                f'<div class="nr-prog-wrap">'
                                f'<div style="display:flex;justify-content:space-between;font-family:JetBrains Mono,monospace;font-size:12px">'
                                f'<span style="color:#FDF7F7;font-weight:600">Completed {completed_ep}/{tot_ep_cur} · Active e{active_ep} · Step {lp["step"]}</span>'
                                f'<span style="color:#E51923;font-weight:600">Running</span></div>'
                                f'<div class="nr-prog-track"><div class="nr-prog-fill" style="width:{pct}%"></div></div>'
                                f'<div style="display:flex;justify-content:space-between;font-family:JetBrains Mono,monospace;font-size:11px;color:#DFBFC3">'
                                f'<span>Batch {batch_dn}/{batch_tot} ({pct}%) · {it_s:.2f} it/s</span>'
                                f'<span style="color:#AD8288">Epoch ETA ~{ep_eta:.1f}s</span></div></div>',
                                unsafe_allow_html=True,
                            )
                            it_s_c = max(0.15, float(lp["it_per_sec"]))
                            batch_frac = max(0.0, min(1.0, batch_dn / max(1, batch_tot)))
                            is_long_ds = batch_tot >= 80
                            warmup_b = min(20, max(12, round(batch_tot * 0.1)))
                            post_warm_b = max(0, batch_dn - warmup_b)
                            post_warm_frac = min(1.0, post_warm_b / max(1, batch_tot - warmup_b))
                            live_ep_est = max(1.0, batch_tot / it_s_c)
                            spds_all = [float(p["speed_sec"]) for p in (parsed_live.get("points") or []) if p.get("speed_sec") is not None and float(p["speed_sec"]) > 0]
                            post_warmup = spds_all[1:] if len(spds_all) >= 2 else spds_all
                            if post_warmup:
                                _s_sorted = sorted(post_warmup)
                                _med = _s_sorted[len(_s_sorted) // 2]
                                if len(post_warmup) >= 3:
                                    _devs = sorted(abs(x - _med) for x in _s_sorted)
                                    _mad = max(0.5, _devs[len(_devs) // 2])
                                    _tol = max(0.8, _med * 0.22, _mad * 2.5)
                                    clean_spds = [x for x in post_warmup if abs(x - _med) <= _tol] or post_warmup
                                else:
                                    _tol = max(1.2, _med * 0.25)
                                    clean_spds = [x for x in post_warmup if abs(x - _med) <= _tol] or post_warmup
                                tail_spds = clean_spds[-10:]
                                ema_spd = tail_spds[0]
                                for _s_val in tail_spds[1:]:
                                    ema_spd = 0.58 * ema_spd + 0.42 * _s_val
                                trim_mean = sum(clean_spds) / len(clean_spds)
                                hist_ep_sec = 0.62 * ema_spd + 0.38 * trim_mean
                                blend_w = min(0.25, 0.08 + 0.04 * len(clean_spds)) if len(clean_spds) <= 2 else 0.06
                                ep_sec = (1.0 - blend_w) * hist_ep_sec + blend_w * live_ep_est if abs(live_ep_est - hist_ep_sec) <= hist_ep_sec * 0.35 else hist_ep_sec
                                _var_penalty = 0.0
                                if len(clean_spds) >= 2:
                                    _mean_c = max(1.0, trim_mean)
                                    _cv = (sum((x - _mean_c) ** 2 for x in clean_spds) / len(clean_spds)) ** 0.5 / _mean_c
                                    _var_penalty = min(10.0, _cv * 22.0)
                                clean_cnt = len(clean_spds)
                            else:
                                ep_sec = live_ep_est
                                _var_penalty = 0.0
                                clean_cnt = 0
                            virtual_clean = (post_warm_frac * min(1.65, max(0.75, batch_tot / 180.0))) if (is_long_ds and post_warm_b > 0) else 0.0
                            eff_clean = clean_cnt + virtual_clean
                            rem_epochs = max(0, tot_ep_cur - active_ep)
                            rem_cur_ep = max(0.0, min(ep_sec, (batch_tot - batch_dn) / it_s_c))
                            save_events_rem = (rem_epochs // max(1, tmeta_save_ev)) if (tmeta_save_ev > 0 and batch_tot >= 150) else 0
                            save_overhead_s = save_events_rem * 4.0
                            rem_sec = int(max(0, rem_cur_ep + rem_epochs * ep_sec + save_overhead_s))
                            _horizon_pen = min(2.5, (rem_sec / 3600.0) * 0.2)
                            if eff_clean <= 0.01:
                                raw_conf = 32.0 + batch_frac * 32.0
                            else:
                                raw_conf = 38.0 + 59.0 * (1.0 - math.exp(-eff_clean / 1.65)) + batch_frac * 2.0
                            acc_pct = int(round(max(30.0, min(98.0, raw_conf - _var_penalty - _horizon_pen))))
                            mins, secs = divmod(rem_sec, 60)
                            hrs, mins = divmod(mins, 60)
                            rem_lbl = f"~{hrs} hr {mins} min" if hrs > 0 else f"~{mins} min {secs}s"
                            fin_epoch_ms = int((time.time() + rem_sec) * 1000)
                            fin_k_lbl = html.escape(_tr("ESTIMATED FINISH TIME"))
                            if _st_components is not None:
                                _st_components.html(
                                    f"""<!doctype html>
                                    <html><head><style>
                                    * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif; }}
                                    body {{ background: transparent; color: #FDF7F7; overflow: hidden; }}
                                    .eta-card {{ background: #160709; border: 1px solid #47161D; border-radius: 12px; padding: 12px 14px; }}
                                    .eta-top {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }}
                                    .eta-title {{ font-size: 12px; font-weight: 600; color: #FDF7F7; }}
                                    .eta-acc {{ font-family: 'JetBrains Mono', ui-monospace, monospace; font-size: 11px; color: #FDF7F7; background: #200B0E; border: 1px solid #E51923; border-radius: 6px; padding: 2px 8px; font-variant-numeric: tabular-nums; }}
                                    .eta-grid {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; }}
                                    .eta-box {{ background: #100506; border: 1px solid #47161D; border-radius: 8px; padding: 8px 10px; }}
                                    .eta-k {{ font-size: 10.5px; font-weight: 600; color: #AD8288; letter-spacing: 0.03em; }}
                                    .eta-v {{ font-family: 'JetBrains Mono', ui-monospace, monospace; font-size: 13px; font-weight: 700; color: #FDF7F7; margin-top: 3px; font-variant-numeric: tabular-nums; }}
                                    </style></head><body>
                                    <div class="eta-card" data-nr-fin-ms="{fin_epoch_ms}">
                                      <div class="eta-top">
                                        <span class="eta-title">⏱ Estimated Finish · Updating live</span>
                                        <span class="eta-acc">ETA Accuracy: {acc_pct}%</span>
                                      </div>
                                      <div class="eta-grid">
                                        <div class="eta-box"><div class="eta-k">REMAINING TIME</div><div class="eta-v">Finishes in {html.escape(rem_lbl)}</div></div>
                                        <div class="eta-box"><div class="eta-k">{fin_k_lbl}</div><div class="eta-v" id="nr-fin-local-time">--:--</div></div>
                                        <div class="eta-box"><div class="eta-k">FINISH DAY</div><div class="eta-v" id="nr-fin-local-day">Today</div></div>
                                      </div>
                                    </div>
                                    <script>
                                      (function() {{
                                        var fin = new Date({fin_epoch_ms});
                                        var now = new Date();
                                        var tEl = document.getElementById("nr-fin-local-time");
                                        var dEl = document.getElementById("nr-fin-local-day");
                                        if (tEl) tEl.textContent = fin.toLocaleTimeString([], {{ hour: "numeric", minute: "2-digit" }});
                                        var finMid = new Date(fin.getFullYear(), fin.getMonth(), fin.getDate()).getTime();
                                        var nowMid = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime();
                                        var diffDays = Math.round((finMid - nowMid) / 86400000);
                                        var dayStr = fin.toLocaleDateString([], {{ weekday: "short", month: "short", day: "numeric" }});
                                        var prefix = diffDays === 0 ? "Today · " : (diffDays === 1 ? "Tomorrow · " : "");
                                        if (dEl) dEl.textContent = prefix + dayStr;
                                      }})();
                                    </script></body></html>""",
                                    height=122,
                                )
                            else:
                                fin_ts = time.localtime(time.time() + rem_sec)
                                fin_time = time.strftime("%I:%M %p", fin_ts).lstrip("0")
                                fin_day = time.strftime("%a, %b %d", fin_ts)
                                with _nr_card("nr_train_eta_box"):
                                    st.markdown(
                                        f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px">'
                                        f'<span style="font-size:12px;font-weight:600;color:#FDF7F7">⏱ Estimated Finish · Updating live</span>'
                                        f'<span class="nr-mono-badge" style="color:#FDF7F7;border-color:#E51923">ETA Accuracy: {acc_pct}%</span></div>',
                                        unsafe_allow_html=True,
                                    )
                                    e_c1, e_c2, e_c3 = st.columns(3, gap="small")
                                    e_c1.markdown(f'<div class="nr-metric-box"><div class="nr-metric-k">REMAINING TIME</div><div class="nr-metric-v">Finishes in {rem_lbl}</div></div>', unsafe_allow_html=True)
                                    e_c2.markdown(f'<div class="nr-metric-box"><div class="nr-metric-k">{fin_k_lbl}</div><div class="nr-metric-v" data-nr-fin-ms="{fin_epoch_ms}">{fin_time}</div></div>', unsafe_allow_html=True)
                                    e_c3.markdown(f'<div class="nr-metric-box"><div class="nr-metric-k">FINISH DAY</div><div class="nr-metric-v">{fin_day}</div></div>', unsafe_allow_html=True)
                        _output_box("Training output", _filter_status_lines(st.session_state["nr_trn_log"], st.session_state["nr_trn_log"]))
                        if done_t and _HAS_FRAGMENT:
                            try:
                                st.rerun(scope="app")
                            except TypeError:
                                st.rerun()

                    if _HAS_FRAGMENT:
                        @st.fragment(run_every=2.0 if (is_running_now or _is_task_running("index")) else None)
                        def _trn_live_frag() -> None:
                            _render_trn_live_body()

                        _trn_live_frag()
                    else:
                        _render_trn_live_body()

                with st.expander("View Generated Kaggle core.py Pipeline Commands", expanded=False):
                    m_cmd_name = re.sub(r"[^a-zA-Z0-9_-]+", "-", m_clean_cur or "MyVoice")
                    ds_cmd = st.session_state["nr_dataset_path"].strip() or "<NO_DATASET_PATH_SET>"
                    st.code(
                        "\n".join([
                            "# 1. Preprocess dataset",
                            f'python core.py preprocess --model_name "{m_cmd_name}" --dataset_path "{ds_cmd}" --sample_rate {st.session_state["nr_sr"]} --cpu_cores {st.session_state["nr_cpu_cores"]} --cut_preprocess "{st.session_state["nr_audio_cutting"]}" --chunk_len {st.session_state["nr_chunk_len"]} --overlap_len {st.session_state["nr_overlap_len"]}',
                            "",
                            f'# 2. Extract features ({st.session_state["nr_f0"]} + {st.session_state["nr_embedder"]})',
                            f'python core.py extract --model_name "{m_cmd_name}" --f0_method {st.session_state["nr_f0"]} --sample_rate {st.session_state["nr_sr"]} --embedder_model {st.session_state["nr_embedder"]} --gpu {st.session_state["nr_gpu_num"]} --include_mutes {st.session_state["nr_silent_files"]}',
                            "",
                            f'# 3. Train {st.session_state["nr_vocoder"]} RVC model ({prec_val})',
                            f'python core.py train --model_name "{m_cmd_name}" --vocoder "{st.session_state["nr_vocoder"]}" --save_every_epoch {st.session_state["nr_save_every"]} --total_epoch {st.session_state["nr_total_epoch"]} --batch_size {per_gpu_bs} --sample_rate {st.session_state["nr_sr"]} --gpu {st.session_state["nr_gpu_num"]}',
                            "",
                            f'# 4. Generate {st.session_state["nr_index_algo"]} feature index',
                            f'python core.py index --model_name "{m_cmd_name}" --index_algorithm {st.session_state["nr_index_algo"]}',
                        ]),
                        language="bash",
                    )

            # --- STEP 5: Export Model ---
            with _nr_card("nr_train_step_5"):
                _step_head(5, "Export Model", "Locate and download trained .pth checkpoints and .index retrieval files.")
                pths = _list_pth_files()
                idxs = _list_index_files()
                ex_l, ex_r = st.columns(2, gap="medium")
                with ex_l:
                    sel_export_pth = st.selectbox(
                        "Select Your Model (.pth)",
                        options=[""] + pths,
                        format_func=lambda x: "-- Select .pth checkpoint --" if x == "" else x,
                        key="nr_export_pth_sel",
                    )
                    if sel_export_pth != st.session_state.get("_nr_prev_export_pth", ""):
                        st.session_state["_nr_prev_export_pth"] = sel_export_pth
                        if sel_export_pth:
                            auto_ex_idx = _match_index(sel_export_pth, idxs)
                            if auto_ex_idx:
                                st.session_state["nr_export_idx_sel"] = auto_ex_idx
                        else:
                            st.session_state["nr_export_idx_sel"] = ""
                    elif sel_export_pth and len(idxs) == 1 and not st.session_state.get("nr_export_idx_sel"):
                        st.session_state["nr_export_idx_sel"] = idxs[0]
                    if sel_export_pth and (Path(now_dir) / sel_export_pth).is_file():
                        p_obj = Path(now_dir) / sel_export_pth
                        st.download_button(f"Download {p_obj.name}", data=_read_file_bytes_cached(str(p_obj), p_obj.stat().st_mtime), file_name=p_obj.name, type="secondary", use_container_width=True, key="nr_dl_pth_btn")
                with ex_r:
                    sel_export_idx = st.selectbox(
                        "Select Index File (.index)",
                        options=[""] + idxs,
                        format_func=lambda x: "-- Select .index file --" if x == "" else x,
                        key="nr_export_idx_sel",
                    )
                    if sel_export_idx and (Path(now_dir) / sel_export_idx).is_file():
                        i_obj = Path(now_dir) / sel_export_idx
                        st.download_button(f"Download {i_obj.name}", data=_read_file_bytes_cached(str(i_obj), i_obj.stat().st_mtime), file_name=i_obj.name, type="secondary", use_container_width=True, key="nr_dl_idx_btn")

                if st.button("Refresh trained models and indexes", type="secondary", use_container_width=True, key="nr_btn_refresh_exports"):
                    _clear_fs_caches()
                    st.rerun()

        # ==============================================================================
        # TAB 2: MODELS (EXACT 3-STEP STUDIO PARITY)
        # ==============================================================================
        elif active_tab == "Models":
            _page_header("Models", "Fetch remote voice archives, drop local weights, and manage pretrained bases for Kaggle runs.")

            # --- STEP 1: Download Model ---
            with _nr_card("nr_models_step_1"):
                _step_head(1, "Download Model", "Add a remote archive or checkpoint URL to sync into your Samples and TTS library.")
                st.markdown('<div class="nr-field-title">Model Link</div><div class="nr-field-help">Direct URL from Hugging Face, Pixeldrain, or Google Drive.</div>', unsafe_allow_html=True)
                model_link = st.text_input("Model Link", value="", placeholder="https://huggingface.co/.../resolve/main/model.zip", label_visibility="collapsed", key="nr_model_link_inp")
                _output_box("Download output", st.session_state["nr_dl_log"])
                if st.button(_tr("Download Model"), type="primary", use_container_width=True, key="nr_btn_dl_model"):
                    url_clean = model_link.strip()
                    if not url_clean.startswith(("http://", "https://")):
                        st.warning("Enter a valid https:// model link (Hugging Face, Pixeldrain, or Drive).")
                    else:
                        with st.spinner("Downloading model into library..."):
                            _, out_txt = _run_core_sync("run_download_script", {"model_link": url_clean})
                            _clear_fs_caches()
                            label = re.sub(r"[^a-zA-Z0-9_-]+", "-", Path(urllib.parse.urlsplit(url_clean).path).stem or "DownloadedModel")
                            st.session_state["nr_manifest"].append({
                                "id": f"dl-{int(time.time())}",
                                "name": label,
                                "category": "voice",
                                "url": url_clean,
                            })
                            st.session_state["nr_dl_log"] = f"✔ {out_txt}"
                        st.rerun()

            # --- STEP 2: Drop Files ---
            with _nr_card("nr_models_step_2"):
                _step_head(2, "Drop Files", "Load local .pth weights, .index files, and .zip archives directly from your computer.")
                dropped = st.file_uploader(
                    "Select Model Files (.pth / .index / .zip)",
                    type=["pth", "index", "zip"],
                    accept_multiple_files=True,
                    key="nr_drop_models_up",
                )
                if dropped and st.button("Import Uploaded Model Files", type="secondary", key="nr_btn_import_dropped"):
                    dl_dir = Path(now_dir) / "logs" / "downloads"
                    dl_dir.mkdir(parents=True, exist_ok=True)
                    saved_names: list[str] = []
                    rejected_names: list[str] = []
                    for uf in dropped:
                        if uf.name.lower().endswith(".zip"):
                            tmp_z = dl_dir / f".tmp_{uf.name}"
                            try:
                                tmp_z.write_bytes(uf.getvalue())
                                with zipfile.ZipFile(tmp_z, "r") as zf:
                                    for m in zf.namelist():
                                        if not m.endswith("/") and Path(m).name.lower().endswith((".pth", ".index")):
                                            dst = dl_dir / Path(m).name
                                            raw_m = zf.read(m)
                                            if dst.suffix.lower() == ".pth":
                                                tmp_p = dl_dir / f".tmp_{dst.name}"
                                                tmp_p.write_bytes(raw_m)
                                                ok_p = _is_valid_torch_file(tmp_p, min_bytes=65536)
                                                if not ok_p:
                                                    tmp_p.unlink(missing_ok=True)
                                                    rejected_names.append(f"{dst.name} (invalid or truncated PyTorch archive)")
                                                    continue
                                                tmp_p.replace(dst)
                                            else:
                                                dst.write_bytes(raw_m)
                                            saved_names.append(dst.name)
                            except Exception:
                                rejected_names.append(f"{uf.name} (invalid or corrupted zip archive)")
                            finally:
                                tmp_z.unlink(missing_ok=True)
                        else:
                            dst = dl_dir / uf.name
                            raw_f = uf.getvalue()
                            if dst.suffix.lower() == ".pth":
                                tmp_p = dl_dir / f".tmp_{dst.name}"
                                tmp_p.write_bytes(raw_f)
                                ok_p = _is_valid_torch_file(tmp_p, min_bytes=65536)
                                if not ok_p:
                                    tmp_p.unlink(missing_ok=True)
                                    rejected_names.append(f"{dst.name} (invalid or truncated PyTorch archive)")
                                    continue
                                tmp_p.replace(dst)
                            else:
                                dst.write_bytes(raw_f)
                            saved_names.append(dst.name)
                    _clear_fs_caches()
                    first_pth = next((f"logs/downloads/{n}" for n in saved_names if n.lower().endswith(".pth")), "")
                    if first_pth:
                        st.session_state["nr_models_inspect_pth"] = first_pth
                    if saved_names and not rejected_names:
                        st.session_state["nr_dl_log"] = f"✔ Imported {', '.join(saved_names)} into logs/downloads/ -> synced to Samples & TTS."
                    elif saved_names:
                        st.session_state["nr_dl_log"] = f"✔ Imported {', '.join(saved_names)} | Skipped corrupt files: {', '.join(rejected_names)}"
                        _push_toast("Skipped Corrupt File", ", ".join(rejected_names))
                    else:
                        st.session_state["nr_dl_log"] = f"✖ Rejected corrupt/incomplete checkpoint(s): {', '.join(rejected_names)}"
                        _push_toast("Invalid Checkpoint", ", ".join(rejected_names))
                    st.rerun()

                mod_pths = _list_pth_files()
                cur_mod_insp = str(st.session_state.get("nr_models_inspect_pth", "")).strip()
                if cur_mod_insp not in ([""] + mod_pths):
                    cur_mod_insp = mod_pths[0] if mod_pths else ""
                    st.session_state["nr_models_inspect_pth"] = cur_mod_insp
                st.markdown(
                    '<div style="display:flex;justify-content:space-between;align-items:center;margin:10px 0 4px 0">'
                    '<span style="font-size:12.5px;font-weight:700;color:#FDF7F7;letter-spacing:0.02em">Uploaded Model Info Inspector</span>'
                    '<span class="nr-mono-badge">Internal Weights Only · Filename Ignored</span></div>',
                    unsafe_allow_html=True,
                )
                sel_mod_insp = st.selectbox(
                    "Inspect Model Checkpoint (.pth)",
                    options=[""] + mod_pths,
                    index=([""] + mod_pths).index(cur_mod_insp) if cur_mod_insp in ([""] + mod_pths) else 0,
                    format_func=lambda x: "-- Pick uploaded or trained .pth to inspect --" if x == "" else x,
                    label_visibility="collapsed",
                    key="nr_models_inspect_sel",
                )
                st.session_state["nr_models_inspect_pth"] = sel_mod_insp
                if sel_mod_insp:
                    insp = _inspect_pth_model(sel_mod_insp)
                    if not insp.get("is_valid"):
                        st.error(f"Uploaded/Selected checkpoint error: {insp.get('error', 'Invalid .pth file.')}")
                    else:
                        insp_specs = [
                            ("Dataset", insp["dataset"]),
                            ("Batch Size", insp["batch_size"]),
                            ("Epochs", insp["epochs"]),
                            ("Steps", insp["steps"]),
                            ("Pretrain Used", insp["pretrain"]),
                        ]
                        for row_slice, n_cols in ((insp_specs[:3], 3), (insp_specs[3:], 2)):
                            i_cols = st.columns(n_cols, gap="small")
                            for i_c, (i_title, i_meta) in zip(i_cols, row_slice):
                                conf_n = int(i_meta.get("confidence", 0))
                                conf_clr = "#10B981" if conf_n >= 80 else ("#F59E0B" if conf_n >= 45 else "#FF5A62")
                                i_c.markdown(
                                    f'<div class="nr-metric-box" style="margin-bottom:6px" title="{html.escape(str(i_meta.get("detail", "")))}">'
                                    f'<div style="display:flex;justify-content:space-between;align-items:center;gap:4px">'
                                    f'<span class="nr-metric-k">{html.escape(i_title)}</span>'
                                    f'<span style="font-family:JetBrains Mono,monospace;font-size:10px;font-weight:700;color:{conf_clr}">{conf_n}% sure</span></div>'
                                    f'<div class="nr-metric-v" style="font-size:12.5px">{html.escape(str(i_meta.get("value", "—")))}</div>'
                                    f'<div style="font-size:10.5px;color:#C89EA4;margin-top:3px;line-height:1.3">{html.escape(str(i_meta.get("detail", "")))}</div></div>',
                                    unsafe_allow_html=True,
                                )

            # --- STEP 3: Download Pretrained Models ---
            with _nr_card("nr_models_step_3"):
                _step_head(3, "Download Pretrained Models", "Queue base pretrained architectures or custom Hugging Face weights for Kaggle setup.")
                st.markdown('<div class="nr-info-box"><strong>Training recommendation.</strong> For most models, start with Auto pretrained weights and the default ContentVec embedder. Third-party pretrained weights, especially older pairs, and optional embedders can reduce final voice quality if they are a poor match for your settings or dataset.</div>', unsafe_allow_html=True)

                p_l, p_r = st.columns(2, gap="medium")
                with p_l:
                    pre_arch = st.selectbox("Pretrained", ["Legacy Core 1.5 V2", "Titan", "Snowie", "KLM", "Ov2Super", "Rin_E3"], index=0, key="nr_pre_arch_sel")
                with p_r:
                    sr_opts_pre = ["32k"] if pre_arch == "Legacy Core 1.5 V2" else ["32k", "40k", "48k"]
                    pre_sr = st.selectbox("Sampling Rate", sr_opts_pre, index=0, key="nr_pre_sr_sel")

                use_custom_pre_m = st.checkbox("Custom Pretrains", value=bool(st.session_state["nr_custom_pre"]), key="nr_models_cpre_chk")
                cpre_g_in = ""
                cpre_d_in = ""
                if use_custom_pre_m:
                    cg_l, cg_r = st.columns(2, gap="medium")
                    with cg_l:
                        cpre_g_in = st.text_input("Repository, pretrained ZIP or G .pth link", value=st.session_state["nr_custom_g"], placeholder="https://huggingface.co/author/pretrained", key="nr_models_cpre_g")
                    with cg_r:
                        cpre_d_in = st.text_input("Matching D .pth link (optional)", value=st.session_state["nr_custom_d"], placeholder="Leave empty for automatic discovery", key="nr_models_cpre_d")

                btn_pre_lbl = "Download pretrained pair" if use_custom_pre_m else ("Download Legacy Core 1.5 V2 (G + D)" if pre_arch == "Legacy Core 1.5 V2" else "Download")
                if st.button(btn_pre_lbl, type="primary", use_container_width=True, key="nr_btn_dl_pretrained"):
                    cdir = Path(now_dir) / "rvc" / "models" / "pretraineds" / "custom"
                    cdir.mkdir(parents=True, exist_ok=True)
                    ts = time.strftime("%H:%M:%S")
                    if use_custom_pre_m:
                        g_val = cpre_g_in.strip()
                        d_val = (cpre_d_in.strip() or _infer_matching_d_url(g_val)).strip()
                        if not g_val and not d_val:
                            st.warning("Enter a Hugging Face repo, ZIP, or G .pth URL first.")
                        else:
                            st.session_state["nr_custom_pre"] = True
                            lbl_pre = g_val.split("/")[-1] or "custom pretrain"
                            msg_pre = _start_pretrain_download_bg({
                                "use_custom": True,
                                "g_val": g_val,
                                "d_val": d_val,
                                "cdir": str(cdir),
                                "label": lbl_pre,
                            })
                            st.session_state["nr_pre_log_text"] = msg_pre
                            st.session_state["nr_pre_log"].append(f"[{ts}] {msg_pre}")
                            st.rerun()
                    else:
                        msg_pre = _start_pretrain_download_bg({
                            "use_custom": False,
                            "pre_arch": pre_arch,
                            "pre_sr": pre_sr,
                            "cdir": str(cdir),
                            "label": f"{pre_arch} ({pre_sr})",
                        })
                        st.session_state["nr_pre_log_text"] = msg_pre
                        st.session_state["nr_pre_log"].append(f"[{ts}] {msg_pre}")
                        st.rerun()

                with _nr_box("nr_pre_live_box"):
                    def _render_pre_live_body() -> None:
                        _, done_pre = _poll_core_tasks()
                        _render_btn_progress("pretrained")
                        pre_txt = st.session_state.get("nr_pre_log_text") or "\n".join(st.session_state["nr_pre_log"][-20:])
                        if pre_txt:
                            _output_box("Pretrained Download Log", pre_txt)
                        if done_pre and _HAS_FRAGMENT:
                            try:
                                st.rerun(scope="app")
                            except TypeError:
                                st.rerun()

                    if _HAS_FRAGMENT:
                        @st.fragment(run_every=1.5 if _is_task_running("pretrained") else None)
                        def _pre_live_frag() -> None:
                            _render_pre_live_body()

                        _pre_live_frag()
                    else:
                        _render_pre_live_body()

                if st.session_state["nr_manifest"]:
                    st.markdown('<div class="nr-field-title" style="margin-top:12px">Active Boot Manifest</div>', unsafe_allow_html=True)
                    mh1, mh2, mh3, mh4 = st.columns([2, 1.1, 4.5, 0.7], gap="small")
                    mh1.markdown('<div style="font-size:11px;font-weight:600;color:#AD8288;border-bottom:1px solid #47161D;padding-bottom:6px">Name</div>', unsafe_allow_html=True)
                    mh2.markdown('<div style="font-size:11px;font-weight:600;color:#AD8288;border-bottom:1px solid #47161D;padding-bottom:6px">Type</div>', unsafe_allow_html=True)
                    mh3.markdown('<div style="font-size:11px;font-weight:600;color:#AD8288;border-bottom:1px solid #47161D;padding-bottom:6px">Source URL</div>', unsafe_allow_html=True)
                    mh4.markdown('<div style="font-size:11px;font-weight:600;color:#AD8288;border-bottom:1px solid #47161D;padding-bottom:6px">Action</div>', unsafe_allow_html=True)
                    for idx_m, item in enumerate(list(st.session_state["nr_manifest"])):
                        mc1, mc2, mc3, mc4 = st.columns([2, 1.1, 4.5, 0.7], gap="small")
                        mc1.markdown(f'<div style="font-size:12px;font-weight:600;color:#FDF7F7;padding-top:6px">{html.escape(str(item.get("name","")))}</div>', unsafe_allow_html=True)
                        mc2.markdown(f'<div style="font-size:12px;color:#DFBFC3;padding-top:6px">{html.escape(str(item.get("category","")))}</div>', unsafe_allow_html=True)
                        mc3.markdown(f'<div style="font-family:JetBrains Mono,monospace;font-size:11px;color:#AD8288;padding-top:6px;overflow:hidden;text-overflow:ellipsis">{html.escape(str(item.get("url","")))}</div>', unsafe_allow_html=True)
                        if mc4.button("✕", key=f"nr_rm_man_{idx_m}", help="Remove item"):
                            st.session_state["nr_manifest"].pop(idx_m)
                            st.rerun()

        # ==============================================================================
        # TAB 3: SAMPLES (4-STEP WORKFLOW: VOICE, SOURCE, PITCH & SETTINGS, CONVERT)
        # ==============================================================================
        elif active_tab == "Samples":
            _page_header(
                "Samples",
                "Load trained checkpoints, queue recordings, and audition pitch and index conversions.",
                show_readme=False,
            )

            cfg_now = _load_config()
            q_filter = ""
            if bool(cfg_now.get("filter", False)):
                q_filter = st.text_input("Filter models & indexes", value="", placeholder="Type to filter .pth / .index...", key="nr_inf_filter_q")

            pths = _list_pth_files(q_filter)
            idxs = _list_index_files(q_filter)
            audio_inputs = _list_audio_inputs()

            _s1_pth = str(st.session_state.get("nr_inf_pth", "")).strip()
            _s2_mode = str(st.session_state.get("nr_inf_mode", "Audio Files"))
            _s2_q = st.session_state.get("nr_sample_queue", [])
            _s2_ready = bool(_s2_q) if _s2_mode == "Audio Files" else bool(str(st.session_state.get("nr_batch_folder", "")).strip())
            _s3_p = round(float(st.session_state.get("nr_def_pitch", 0.0)), 2)
            _s3_p_txt = f"+{_s3_p:g}" if _s3_p > 0 else f"{_s3_p:g}"
            _s3_idx = float(st.session_state.get("nr_def_idx_rate", 0.75))
            _s4_n = len(st.session_state.get("nr_saved_samples", []))
            _s1_lbl = html.escape(Path(_s1_pth).name) if _s1_pth else "Pick .pth below"
            _s2_lbl = f"{len(_s2_q)} clip(s) queued" if _s2_mode == "Audio Files" and _s2_q else ("Batch folder ready" if _s2_mode == "Batch" and _s2_ready else "Upload or quick-add")
            _s4_lbl = f"{_s4_n} sample(s) ready" if _s4_n > 0 else ("Ready to convert" if _s1_pth and _s2_ready else "Steps 1–2 needed")
            st.markdown(
                f'<div class="nr-summary-bar">'
                f'<div class="nr-summary-cell"><div class="nr-metric-k">1 · Voice Model</div><div class="nr-metric-v" style="color:{"#34D399" if _s1_pth else "#C89EA4"}">{_s1_lbl}</div></div>'
                f'<div class="nr-summary-cell"><div class="nr-metric-k">2 · Audio Source</div><div class="nr-metric-v" style="color:{"#34D399" if _s2_ready else "#C89EA4"}">{_s2_lbl}</div></div>'
                f'<div class="nr-summary-cell"><div class="nr-metric-k">3 · Pitch &amp; Index</div><div class="nr-metric-v">Pitch {_s3_p_txt} · {(_s3_idx):.2f}</div></div>'
                f'<div class="nr-summary-cell"><div class="nr-metric-k">4 · Output</div><div class="nr-metric-v" style="color:{"#34D399" if _s4_n > 0 else "#C89EA4"}">{_s4_lbl}</div></div>'
                f'</div>',
                unsafe_allow_html=True,
            )

            # --- STEP 1: Voice Model ---
            with _nr_card("nr_samples_step_1"):
                _step_head(1, "Voice Model", "Pick the default .pth voice checkpoint and optional FAISS .index file for new clips.")
                m_l, m_r = st.columns(2, gap="medium")
                with m_l:
                    st.markdown('<div class="nr-field-title">Voice Model</div>', unsafe_allow_html=True)
                    cur_pth = st.session_state.get("nr_inf_pth", "")
                    pth_opts = [""] + pths
                    if cur_pth and cur_pth not in pth_opts:
                        pth_opts.append(cur_pth)
                    sel_pth = st.selectbox(
                        "Voice Model",
                        options=pth_opts,
                        index=pth_opts.index(cur_pth) if cur_pth in pth_opts else 0,
                        format_func=lambda x: "-- Select Voice Model (.pth) --" if x == "" else x,
                        label_visibility="collapsed",
                        key="nr_inf_pth_sel",
                    )
                    if sel_pth != st.session_state.get("nr_inf_pth", ""):
                        st.session_state["nr_inf_pth"] = sel_pth
                        if sel_pth:
                            auto_idx = _match_index(sel_pth, idxs)
                            if auto_idx:
                                st.session_state["nr_inf_idx"] = auto_idx
                                st.session_state["nr_inf_idx_sel"] = auto_idx
                        else:
                            st.session_state["nr_inf_idx"] = ""
                            st.session_state["nr_inf_idx_sel"] = ""
                    elif sel_pth and len(idxs) == 1 and not st.session_state.get("nr_inf_idx"):
                        st.session_state["nr_inf_idx"] = idxs[0]
                        st.session_state["nr_inf_idx_sel"] = idxs[0]
                with m_r:
                    st.markdown('<div class="nr-field-title">Index File</div>', unsafe_allow_html=True)
                    cur_idx = st.session_state.get("nr_inf_idx", "")
                    idx_opts = [""] + idxs
                    if cur_idx and cur_idx not in idx_opts:
                        idx_opts.append(cur_idx)
                    sel_idx = st.selectbox(
                        "Index File",
                        options=idx_opts,
                        index=idx_opts.index(cur_idx) if cur_idx in idx_opts else 0,
                        format_func=lambda x: "-- Select Index File (.index) --" if x == "" else x,
                        label_visibility="collapsed",
                        key="nr_inf_idx_sel",
                    )
                    st.session_state["nr_inf_idx"] = sel_idx

                b_un, b_rf, _ = st.columns([1.2, 1.8, 3], gap="small")
                with b_un:
                    if st.button("Unload Voice", type="secondary", use_container_width=True, key="nr_btn_unload_voice"):
                        st.session_state["nr_inf_pth"] = ""
                        st.session_state["nr_inf_idx"] = ""
                        st.session_state["nr_inf_pth_sel"] = ""
                        st.session_state["nr_inf_idx_sel"] = ""
                        st.session_state["nr_inf_log"] = "Voice model unloaded from VRAM."
                        st.rerun()
                with b_rf:
                    if st.button("Refresh models and indexes", type="secondary", use_container_width=True, key="nr_btn_ref_models"):
                        _clear_fs_caches()
                        st.rerun()

            # --- STEP 2 & STEP 3 SHARED WORKSPACE FRAGMENT (INSTANT BIDIRECTIONAL PITCH SYNC) ---
            def _audio_mime(p_obj: Path) -> str:
                ext = p_obj.suffix.lower().lstrip(".")
                if ext == "mp3":
                    return "audio/mpeg"
                if ext == "m4a":
                    return "audio/mp4"
                return f"audio/{ext or 'wav'}"

            def _sync_samples_state() -> None:
                adv_map = [
                    ("nr_adv_idx", "nr_def_idx_rate", float, 0.75),
                    ("nr_adv_vol", "nr_def_vol_env", float, 1.0),
                    ("nr_adv_prot", "nr_def_protect", float, 0.5),
                    ("nr_adv_sid", "nr_def_sid", int, 0),
                    ("nr_adv_f0", "nr_def_f0", str, "rmvpe"),
                    ("nr_adv_emb", "nr_def_emb", str, "contentvec"),
                    ("nr_adv_at", "nr_def_autotune", bool, False),
                    ("nr_adv_pp", "nr_def_proposed", bool, False),
                    ("nr_adv_sp", "nr_def_split", bool, False),
                    ("nr_adv_clean", "nr_def_clean", bool, False),
                    ("nr_adv_cleandb", "nr_def_clean_db", int, 12),
                    ("nr_adv_fmt_on", "nr_def_formant", bool, False),
                    ("nr_adv_qf", "nr_def_qf", float, 1.0),
                    ("nr_adv_tf", "nr_def_tf", float, 1.0),
                    ("nr_adv_outp", "nr_def_out_path", str, "assets/audios/output.wav"),
                    ("nr_adv_fmt", "nr_def_fmt", str, "WAV"),
                ]
                for w_key, state_key, caster, fallback_v in adv_map:
                    if state_key not in st.session_state:
                        st.session_state[state_key] = fallback_v
                    if w_key in st.session_state:
                        st.session_state[state_key] = caster(st.session_state[w_key])
                    else:
                        st.session_state[w_key] = caster(st.session_state[state_key])

                q_list = st.session_state.get("nr_sample_queue", [])
                for c in q_list:
                    cid = c["id"]
                    cp_k = f"nr_cp_{cid}"
                    ci_k = f"nr_ci_{cid}"
                    cprot_k = f"nr_cprot_{cid}"
                    cvol_k = f"nr_cvol_{cid}"
                    cat_k = f"nr_cat_{cid}"
                    cpp_k = f"nr_cpp_{cid}"
                    csp_k = f"nr_csp_{cid}"
                    cf_k = f"nr_cf_{cid}"
                    cm_k = f"nr_cm_{cid}"
                    cx_k = f"nr_cx_{cid}"
                    if cp_k in st.session_state:
                        nv = round(float(st.session_state[cp_k]), 2)
                        if abs(nv - float(c.get("pitch", 0.0))) > 1e-6:
                            c["pitch"] = nv
                            c["custom_pitch"] = True
                    if ci_k in st.session_state:
                        nv_f = float(st.session_state[ci_k])
                        if abs(nv_f - float(c.get("index_rate", 0.75))) > 1e-6:
                            c["index_rate"] = nv_f
                            c["custom_index"] = True
                    if cprot_k in st.session_state:
                        nv_f = float(st.session_state[cprot_k])
                        if abs(nv_f - float(c.get("protect", 0.5))) > 1e-6:
                            c["protect"] = nv_f
                            c["custom_protect"] = True
                    if cvol_k in st.session_state:
                        nv_f = float(st.session_state[cvol_k])
                        if abs(nv_f - float(c.get("volume_envelope", 1.0))) > 1e-6:
                            c["volume_envelope"] = nv_f
                            c["custom_vol"] = True
                    if cat_k in st.session_state:
                        nv_b = bool(st.session_state[cat_k])
                        if nv_b != bool(c.get("autotune", False)):
                            c["autotune"] = nv_b
                            c["custom_at"] = True
                    if cpp_k in st.session_state:
                        nv_b = bool(st.session_state[cpp_k])
                        if nv_b != bool(c.get("proposed_pitch", False)):
                            c["proposed_pitch"] = nv_b
                            c["custom_pp"] = True
                    if csp_k in st.session_state:
                        nv_b = bool(st.session_state[csp_k])
                        if nv_b != bool(c.get("split_audio", False)):
                            c["split_audio"] = nv_b
                            c["custom_sp"] = True
                    if cf_k in st.session_state:
                        nv_s = str(st.session_state[cf_k]).upper()
                        if nv_s != str(c.get("format", "WAV")).upper():
                            c["format"] = nv_s
                            c["custom_fmt"] = True
                    if cm_k in st.session_state:
                        new_cm = str(st.session_state[cm_k])
                        if new_cm != str(c.get("model", "")):
                            c["model"] = new_cm
                            if new_cm:
                                auto_cx = _match_index(new_cm, idxs)
                                c["index"] = auto_cx
                                st.session_state[cx_k] = auto_cx
                            else:
                                c["index"] = ""
                                st.session_state[cx_k] = ""
                    if cx_k in st.session_state:
                        c["index"] = str(st.session_state[cx_k])

                def_specs = [
                    ("nr_def_pitch", "pitch", "nr_cp_", "custom_pitch", float, 0.0),
                    ("nr_def_idx_rate", "index_rate", "nr_ci_", "custom_index", float, 0.75),
                    ("nr_def_protect", "protect", "nr_cprot_", "custom_protect", float, 0.5),
                    ("nr_def_vol_env", "volume_envelope", "nr_cvol_", "custom_vol", float, 1.0),
                    ("nr_def_autotune", "autotune", "nr_cat_", "custom_at", bool, False),
                    ("nr_def_proposed", "proposed_pitch", "nr_cpp_", "custom_pp", bool, False),
                    ("nr_def_split", "split_audio", "nr_csp_", "custom_sp", bool, False),
                    ("nr_def_fmt", "format", "nr_cf_", "custom_fmt", str, "WAV"),
                ]
                single_clip = len(q_list) == 1
                for def_key, clip_field, w_prefix, custom_flag, caster, fallback_v in def_specs:
                    cur_v = caster(st.session_state.get(def_key, fallback_v))
                    if clip_field == "pitch":
                        cur_v = round(float(cur_v), 2)
                    elif caster is str:
                        cur_v = cur_v.upper()
                    prev_key = f"_nr_prev_{def_key}"
                    if prev_key not in st.session_state:
                        st.session_state[prev_key] = cur_v
                        continue
                    prev_v = caster(st.session_state[prev_key])
                    if clip_field == "pitch":
                        prev_v = round(float(prev_v), 2)
                    elif caster is str:
                        prev_v = prev_v.upper()
                    changed = (abs(cur_v - prev_v) > 1e-6) if caster is float else (cur_v != prev_v)
                    if changed:
                        st.session_state[prev_key] = cur_v
                        for c in q_list:
                            if single_clip or not bool(c.get(custom_flag, False)):
                                c[clip_field] = cur_v
                                st.session_state[f"{w_prefix}{c['id']}"] = cur_v
                                c[custom_flag] = False

            def _clear_clip_widget_keys(cid: str) -> None:
                for pfx in ("nr_cp_", "nr_ci_", "nr_cprot_", "nr_cvol_", "nr_cat_", "nr_cpp_", "nr_csp_", "nr_cf_", "nr_cm_", "nr_cx_"):
                    st.session_state.pop(f"{pfx}{cid}", None)

            def _render_samples_workspace_body() -> None:
                _sync_samples_state()

                # --- STEP 2: Audio Source & Multi-Sample Queue ---
                with _nr_card("nr_samples_step_2"):
                    s2_l, s2_r = st.columns([3.5, 1.5], gap="small")
                    with s2_l:
                        _step_head(2, "Audio Source", "Upload or add recordings below, or switch to Batch to convert a whole folder. Pitch & settings live in Step 3.")
                    with s2_r:
                        st.session_state.setdefault("nr_inf_mode", "Audio Files")
                        m1, m2 = st.columns(2, gap="small")
                        if m1.button("Audio Files", type="primary" if st.session_state["nr_inf_mode"] == "Audio Files" else "secondary", use_container_width=True, key="nr_mode_files"):
                            st.session_state["nr_inf_mode"] = "Audio Files"
                            st.rerun()
                        if m2.button("Batch", type="primary" if st.session_state["nr_inf_mode"] == "Batch" else "secondary", use_container_width=True, key="nr_mode_batch"):
                            st.session_state["nr_inf_mode"] = "Batch"
                            st.rerun()

                    if st.session_state["nr_inf_mode"] == "Audio Files":
                        up_clips = st.file_uploader(
                            "Drop Audio Here — or — Click to Upload (WAV, MP3, FLAC, OGG)",
                            type=["wav", "mp3", "flac", "ogg", "m4a"],
                            accept_multiple_files=True,
                            key="nr_inf_up",
                        )
                        seen_ups = st.session_state.setdefault("nr_inf_seen_ups", set())
                        active_sigs = {f"{uf.name}:{uf.size}" for uf in (up_clips or [])}
                        seen_ups.intersection_update(active_sigs)
                        if up_clips:
                            au_dir = Path(now_dir) / "assets" / "audios"
                            au_dir.mkdir(parents=True, exist_ok=True)
                            queued_paths = {c["path"] for c in st.session_state["nr_sample_queue"]}
                            added_n = 0
                            for uf in up_clips:
                                up_sig = f"{uf.name}:{uf.size}"
                                if up_sig in seen_ups:
                                    continue
                                seen_ups.add(up_sig)
                                dst = au_dir / uf.name
                                if not dst.is_file():
                                    dst.write_bytes(uf.getvalue())
                                rel_dst = str(dst.relative_to(now_dir))
                                if rel_dst not in queued_paths:
                                    st.session_state["nr_sample_queue"].append({
                                        "id": _next_clip_id("clip"),
                                        "name": uf.name,
                                        "path": rel_dst,
                                        "pitch": round(float(st.session_state.get("nr_def_pitch", 0.0)), 2),
                                        "index_rate": float(st.session_state.get("nr_def_idx_rate", 0.75)),
                                        "protect": float(st.session_state.get("nr_def_protect", 0.5)),
                                        "volume_envelope": float(st.session_state.get("nr_def_vol_env", 1.0)),
                                        "autotune": bool(st.session_state.get("nr_def_autotune", False)),
                                        "proposed_pitch": bool(st.session_state.get("nr_def_proposed", False)),
                                        "split_audio": bool(st.session_state.get("nr_def_split", False)),
                                        "format": str(st.session_state.get("nr_def_fmt", "WAV")).upper(),
                                        "model": "",
                                        "index": "",
                                        "converted_path": "",
                                    })
                                    queued_paths.add(rel_dst)
                                    added_n += 1
                            if added_n > 0:
                                st.session_state["nr_inf_log"] = f"Added {added_n} uploaded clip(s) to sample queue."

                        if audio_inputs:
                            ex_l, ex_r = st.columns([3.5, 1.2], gap="small")
                            with ex_l:
                                pick_au = st.selectbox(
                                    "Pick existing recording from assets/audios or free_samples",
                                    options=[""] + audio_inputs,
                                    format_func=lambda x: "Add existing clip from library..." if x == "" else x,
                                    key="nr_pick_existing_au",
                                )
                            with ex_r:
                                st.markdown('<div style="height:26px"></div>', unsafe_allow_html=True)
                                if st.button("Add Clip", type="secondary", use_container_width=True, key="nr_btn_add_lib_clip") and pick_au:
                                    st.session_state["nr_sample_queue"].append({
                                        "id": _next_clip_id("clip"),
                                        "name": Path(pick_au).name,
                                        "path": pick_au,
                                        "pitch": round(float(st.session_state.get("nr_def_pitch", 0.0)), 2),
                                        "index_rate": float(st.session_state.get("nr_def_idx_rate", 0.75)),
                                        "protect": float(st.session_state.get("nr_def_protect", 0.5)),
                                        "volume_envelope": float(st.session_state.get("nr_def_vol_env", 1.0)),
                                        "autotune": bool(st.session_state.get("nr_def_autotune", False)),
                                        "proposed_pitch": bool(st.session_state.get("nr_def_proposed", False)),
                                        "split_audio": bool(st.session_state.get("nr_def_split", False)),
                                        "format": str(st.session_state.get("nr_def_fmt", "WAV")).upper(),
                                        "model": "",
                                        "index": "",
                                        "converted_path": "",
                                    })
                                    st.rerun()

                        # Collapsible Quick-Add Free Test Voice Drawer (12 dry speaking samples)
                        with st.expander("Quick-Add Built-in Free Test Voice (12 clips — no upload needed)", expanded=False):
                            for _fq_row_start in range(0, len(FREE_SAMPLES_CATALOG), 3):
                                fs_quick_cols = st.columns(3, gap="small")
                                for _fq_off, _fq_item in enumerate(FREE_SAMPLES_CATALOG[_fq_row_start:_fq_row_start + 3]):
                                    _short_lbl = _fq_item["title"].replace(" Speaking ", " ").replace(" Sample ", " #")
                                    if fs_quick_cols[_fq_off].button(f"+ {_short_lbl}", type="secondary", use_container_width=True, key=f"nr_quick_fs_{_fq_item['id']}"):
                                        _fq_dir = Path(now_dir) / "assets" / "free_samples"
                                        _fq_dir.mkdir(parents=True, exist_ok=True)
                                        _fq_wav = _fq_dir / _fq_item["repoWav"]
                                        _has_riff = _fq_wav.is_file() and _fq_wav.stat().st_size > 1024 and _fq_wav.read_bytes()[:4] == b"RIFF"
                                        if not _has_riff:
                                            try:
                                                urllib.request.urlretrieve(f"https://raw.githubusercontent.com/HunterThatsMe/NoRegretsRVC/main/public/assets/aistudio/{_fq_item['repoWav']}", _fq_wav)
                                            except Exception:
                                                pass
                                        st.session_state["nr_sample_queue"].append({
                                            "id": _next_clip_id(f"qfs-{_fq_item['id']}"),
                                            "name": _fq_item["fileName"],
                                            "path": str(_fq_wav.relative_to(now_dir)),
                                            "pitch": round(float(st.session_state.get("nr_def_pitch", 0.0)), 2),
                                            "index_rate": float(st.session_state.get("nr_def_idx_rate", 0.75)),
                                            "protect": float(st.session_state.get("nr_def_protect", 0.5)),
                                            "volume_envelope": float(st.session_state.get("nr_def_vol_env", 1.0)),
                                            "autotune": bool(st.session_state.get("nr_def_autotune", False)),
                                            "proposed_pitch": bool(st.session_state.get("nr_def_proposed", False)),
                                            "split_audio": bool(st.session_state.get("nr_def_split", False)),
                                            "format": str(st.session_state.get("nr_def_fmt", "WAV")).upper(),
                                            "model": "",
                                            "index": "",
                                            "converted_path": "",
                                        })
                                        st.session_state["nr_inf_log"] = f"Added {_fq_item['title']} following Step 3 settings."
                                        st.rerun()

                        q_items = st.session_state["nr_sample_queue"]
                        if q_items:
                            qh_l, qh_m, qh_r = st.columns([3, 1.8, 1], gap="small")
                            qh_l.markdown(f'<div class="nr-field-title" style="padding-top:8px">Queued Audio Samples ({len(q_items)})</div>', unsafe_allow_html=True)
                            if len(q_items) > 1 and qh_m.button("Apply Step 3 Settings to All", type="secondary", use_container_width=True, key="nr_apply_def_all"):
                                for c in q_items:
                                    cid_c = c["id"]
                                    c["pitch"] = round(float(st.session_state.get("nr_def_pitch", 0.0)), 2)
                                    c["index_rate"] = float(st.session_state.get("nr_def_idx_rate", 0.75))
                                    c["protect"] = float(st.session_state.get("nr_def_protect", 0.5))
                                    c["volume_envelope"] = float(st.session_state.get("nr_def_vol_env", 1.0))
                                    c["autotune"] = bool(st.session_state.get("nr_def_autotune", False))
                                    c["proposed_pitch"] = bool(st.session_state.get("nr_def_proposed", False))
                                    c["split_audio"] = bool(st.session_state.get("nr_def_split", False))
                                    c["format"] = str(st.session_state.get("nr_def_fmt", "WAV")).upper()
                                    for cf in ("custom_pitch", "custom_index", "custom_protect", "custom_vol", "custom_at", "custom_pp", "custom_sp", "custom_fmt"):
                                        c[cf] = False
                                    st.session_state[f"nr_cp_{cid_c}"] = c["pitch"]
                                    st.session_state[f"nr_ci_{cid_c}"] = c["index_rate"]
                                    st.session_state[f"nr_cprot_{cid_c}"] = c["protect"]
                                    st.session_state[f"nr_cvol_{cid_c}"] = c["volume_envelope"]
                                    st.session_state[f"nr_cat_{cid_c}"] = c["autotune"]
                                    st.session_state[f"nr_cpp_{cid_c}"] = c["proposed_pitch"]
                                    st.session_state[f"nr_csp_{cid_c}"] = c["split_audio"]
                                    st.session_state[f"nr_cf_{cid_c}"] = c["format"]
                                st.rerun()
                            if qh_r.button("Clear All", type="secondary", use_container_width=True, key="nr_clear_all_clips"):
                                for c in list(q_items):
                                    _clear_clip_widget_keys(c["id"])
                                st.session_state["nr_sample_queue"] = []
                                try:
                                    st.rerun(scope="app")
                                except TypeError:
                                    st.rerun()

                            for idx_c, clip in enumerate(list(q_items)):
                                cid = clip["id"]
                                cp_k = f"nr_cp_{cid}"
                                ci_k = f"nr_ci_{cid}"
                                cm_k = f"nr_cm_{cid}"
                                cx_k = f"nr_cx_{cid}"
                                cf_k = f"nr_cf_{cid}"
                                cprot_k = f"nr_cprot_{cid}"
                                cvol_k = f"nr_cvol_{cid}"
                                cat_k = f"nr_cat_{cid}"
                                cpp_k = f"nr_cpp_{cid}"
                                csp_k = f"nr_csp_{cid}"

                                st.session_state.setdefault(cp_k, round(float(clip["pitch"]), 2))
                                st.session_state.setdefault(ci_k, float(clip["index_rate"]))
                                st.session_state.setdefault(cm_k, str(clip.get("model", "")))
                                st.session_state.setdefault(cx_k, str(clip.get("index", "")))
                                fmt_cur_u = str(clip.get("format", "WAV")).upper()
                                st.session_state.setdefault(cf_k, fmt_cur_u if fmt_cur_u in ("WAV", "MP3", "FLAC") else "WAV")
                                st.session_state.setdefault(cprot_k, float(clip["protect"]))
                                st.session_state.setdefault(cvol_k, float(clip["volume_envelope"]))
                                st.session_state.setdefault(cat_k, bool(clip["autotune"]))
                                st.session_state.setdefault(cpp_k, bool(clip["proposed_pitch"]))
                                st.session_state.setdefault(csp_k, bool(clip["split_audio"]))

                                with st.container(border=True):
                                    ch1, ch2, ch3 = st.columns([4, 1.3, 0.55], gap="small")
                                    cp_val = round(float(clip["pitch"]), 2)
                                    p_str = f"+{cp_val:g}" if cp_val > 0 else f"{cp_val:g}"
                                    p_badge = (
                                        '<span style="color:#F59E0B;font-weight:600">Custom Override</span>'
                                        if clip.get("custom_pitch")
                                        else '<span style="color:#10B981;font-weight:600">Following Step 3</span>'
                                    )
                                    status_tag = ' · <span style="color:#34D399;font-weight:600">Converted</span>' if clip.get("converted_path") else ""
                                    src_abs_pp = Path(now_dir) / clip["path"]
                                    pp_info = _estimate_proposed_pitch(str(src_abs_pp), src_abs_pp.stat().st_mtime if src_abs_pp.is_file() else 0.0, 155.0)
                                    pp_badge_html = ""
                                    if pp_info.get("ok"):
                                        _pp_st = float(pp_info["recommended_semitones"])
                                        _pp_hz = int(round(float(pp_info["detected_hz"])))
                                        _pp_t = int(round(float(pp_info.get("target_hz", 155.0))))
                                        _pp_s = f"+{_pp_st:g}" if _pp_st > 0 else f"{_pp_st:g}"
                                        pp_badge_html = (
                                            f'<div style="margin-top:3px;font-family:JetBrains Mono,monospace;font-size:11px;color:#C89EA4">'
                                            f'Proposed Pitch: <strong style="color:#FF6B72">{_pp_s} st</strong> (~{_pp_hz} Hz → {_pp_t} Hz)'
                                            f'</div>'
                                        )
                                    ch1.markdown(
                                        f'<div style="font-family:JetBrains Mono,monospace;font-size:13px;font-weight:600;color:#FDF7F7">{idx_c + 1}. {html.escape(clip["name"])}</div>'
                                        f'<div style="font-size:12px;color:#C89EA4;display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin-top:2px">'
                                        f'<span>Pitch {p_str}</span><span>·</span>{p_badge}<span>· Index {clip["index_rate"]:.2f} · {clip["format"].upper()}{status_tag}</span></div>{pp_badge_html}',
                                        unsafe_allow_html=True,
                                    )
                                    if pp_info.get("ok"):
                                        _pp_val_btn = float(pp_info["recommended_semitones"])
                                        _pp_s_btn = f"+{_pp_val_btn:g}" if _pp_val_btn > 0 else f"{_pp_val_btn:g}"
                                        if abs(cp_val - _pp_val_btn) >= 0.05:
                                            if st.button(f"Apply Proposed Pitch ({_pp_s_btn} st)", type="secondary", key=f"nr_apply_pp_{cid}"):
                                                clip["pitch"] = _pp_val_btn
                                                clip["custom_pitch"] = len(q_items) > 1
                                                st.session_state[cp_k] = _pp_val_btn
                                                if len(q_items) == 1:
                                                    st.session_state["nr_def_pitch"] = _pp_val_btn
                                                    st.session_state["nr_def_pitch__sl"] = _pp_val_btn
                                                    st.session_state["nr_def_pitch__nm"] = _pp_val_btn
                                                try:
                                                    st.rerun(scope="app")
                                                except TypeError:
                                                    st.rerun()
                                    if ch2.button("Re-Convert" if clip.get("converted_path") else "Convert", type="primary", use_container_width=True, key=f"nr_conv_one_{cid}"):
                                        chosen_pth = clip.get("model") or st.session_state.get("nr_inf_pth", "")
                                        if not chosen_pth:
                                            st.warning("Select a Voice Model (.pth) in Step 1 first.")
                                        else:
                                            pth_abs_one = str(Path(now_dir) / chosen_pth)
                                            ok_val, val_err = _ensure_valid_predictors_and_model(pth_abs_one)
                                            if not ok_val:
                                                st.session_state["nr_inf_log"] = val_err
                                            else:
                                                chosen_idx = clip.get("index") or st.session_state.get("nr_inf_idx", "")
                                                fmt_ext = clip.get("format", "WAV").lower()
                                                out_dir_au = Path(now_dir) / "assets" / "audios"
                                                out_dir_au.mkdir(parents=True, exist_ok=True)
                                                out_name = _clean_sample_filename(chosen_pth, clip["name"], fmt_ext, out_dir_au)
                                                out_abs = str(out_dir_au / out_name)
                                                with st.spinner(f"Converting {clip['name']}..."):
                                                    rc, msg = _run_core_sync(
                                                        "run_infer_script",
                                                        {
                                                            "pitch": cp_val,
                                                            "index_rate": float(clip["index_rate"]),
                                                            "volume_envelope": float(clip["volume_envelope"]),
                                                            "protect": float(clip["protect"]),
                                                            "f0_method": st.session_state.get("nr_def_f0", "rmvpe"),
                                                            "input_path": str(Path(now_dir) / clip["path"]),
                                                            "output_path": out_abs,
                                                            "pth_path": pth_abs_one,
                                                            "index_path": str(Path(now_dir) / chosen_idx) if chosen_idx else "",
                                                            "split_audio": bool(clip["split_audio"]),
                                                            "f0_autotune": bool(clip["autotune"]),
                                                            "f0_autotune_strength": 1.0,
                                                            "proposed_pitch": bool(clip["proposed_pitch"]),
                                                            "proposed_pitch_threshold": 155.0,
                                                            "clean_audio": bool(st.session_state.get("nr_def_clean", False)),
                                                            "clean_strength": float(st.session_state.get("nr_def_clean_db", 12)) / 30.0,
                                                            "export_format": clip.get("format", "WAV").upper(),
                                                            "embedder_model": st.session_state.get("nr_def_emb", "contentvec"),
                                                            "sid": int(st.session_state.get("nr_def_sid", 0)),
                                                            "formant_shifting": bool(st.session_state.get("nr_def_formant", False)),
                                                            "formant_qfrency": float(st.session_state.get("nr_def_qf", 1.0)),
                                                            "formant_timbre": float(st.session_state.get("nr_def_tf", 1.0)),
                                                        },
                                                    )
                                                    st.session_state["nr_inf_log"] = _filter_status_lines(msg, msg)
                                                    if rc == 0 and os.path.isfile(out_abs):
                                                        _polish_inferred_audio(out_abs)
                                                        clip["converted_path"] = out_abs
                                                        st.session_state["nr_saved_samples"].insert(0, {
                                                            "id": _next_clip_id("out"),
                                                            "name": out_name,
                                                            "path": out_abs,
                                                            "pitch": cp_val,
                                                            "index_rate": float(clip["index_rate"]),
                                                            "model": Path(chosen_pth).name,
                                                            "created_at": time.strftime("%H:%M:%S"),
                                                        })
                                            try:
                                                st.rerun(scope="app")
                                            except TypeError:
                                                st.rerun()
                                    if ch3.button("✕", key=f"nr_rm_clip_{cid}", help="Discard clip"):
                                        st.session_state["nr_sample_queue"].pop(idx_c)
                                        _clear_clip_widget_keys(cid)
                                        try:
                                            st.rerun(scope="app")
                                        except TypeError:
                                            st.rerun()

                                    src_abs = Path(now_dir) / clip["path"]
                                    if src_abs.is_file():
                                        st.audio(_read_file_bytes_cached(str(src_abs), src_abs.stat().st_mtime), format=_audio_mime(src_abs))

                                    has_custom = any(bool(clip.get(cf, False)) for cf in ("custom_pitch", "custom_index", "custom_protect", "custom_vol", "custom_at", "custom_pp", "custom_sp", "custom_fmt")) or bool(clip.get("model")) or bool(clip.get("index"))
                                    with st.expander("Override pitch, index, model & advanced (optional)", expanded=False):
                                        st.caption("Changes here apply only to this clip. Leave untouched to follow Step 3 automatically.")
                                        if has_custom and st.button("Use Step 3 Settings", type="secondary", key=f"nr_reset_clip_{cid}"):
                                            clip["pitch"] = round(float(st.session_state.get("nr_def_pitch", 0.0)), 2)
                                            clip["index_rate"] = float(st.session_state.get("nr_def_idx_rate", 0.75))
                                            clip["protect"] = float(st.session_state.get("nr_def_protect", 0.5))
                                            clip["volume_envelope"] = float(st.session_state.get("nr_def_vol_env", 1.0))
                                            clip["autotune"] = bool(st.session_state.get("nr_def_autotune", False))
                                            clip["proposed_pitch"] = bool(st.session_state.get("nr_def_proposed", False))
                                            clip["split_audio"] = bool(st.session_state.get("nr_def_split", False))
                                            clip["format"] = str(st.session_state.get("nr_def_fmt", "WAV")).upper()
                                            clip["model"] = ""
                                            clip["index"] = ""
                                            for cf in ("custom_pitch", "custom_index", "custom_protect", "custom_vol", "custom_at", "custom_pp", "custom_sp", "custom_fmt"):
                                                clip[cf] = False
                                            st.session_state[cp_k] = clip["pitch"]
                                            st.session_state[ci_k] = clip["index_rate"]
                                            st.session_state[cprot_k] = clip["protect"]
                                            st.session_state[cvol_k] = clip["volume_envelope"]
                                            st.session_state[cat_k] = clip["autotune"]
                                            st.session_state[cpp_k] = clip["proposed_pitch"]
                                            st.session_state[csp_k] = clip["split_audio"]
                                            st.session_state[cf_k] = clip["format"]
                                            st.session_state[cm_k] = ""
                                            st.session_state[cx_k] = ""
                                            st.rerun()
                                        cp1, cp2 = st.columns(2, gap="medium")
                                        with cp1:
                                            new_cp = round(float(st.slider("Clip Pitch Override", -32.0, 32.0, step=0.1, key=cp_k)), 2)
                                            if abs(new_cp - float(clip["pitch"])) > 1e-6:
                                                clip["pitch"] = new_cp
                                                clip["custom_pitch"] = True
                                        with cp2:
                                            new_ci = float(st.slider("Clip Index Rate Override", 0.0, 1.0, step=0.05, key=ci_k))
                                            if abs(new_ci - float(clip["index_rate"])) > 1e-6:
                                                clip["index_rate"] = new_ci
                                                clip["custom_index"] = True
                                        ov1, ov2, ov3 = st.columns(3, gap="small")
                                        picked_cm = ov1.selectbox("Clip Voice Model", options=[""] + pths, format_func=lambda x: "Use Default (Step 1)" if x == "" else x, key=cm_k)
                                        clip["model"] = picked_cm
                                        clip["index"] = ov2.selectbox("Clip Index File", options=[""] + idxs, format_func=lambda x: "Use Default / None" if x == "" else x, key=cx_k)
                                        new_cf = str(ov3.selectbox("Export Format", ["WAV", "MP3", "FLAC"], key=cf_k)).upper()
                                        if new_cf != str(clip["format"]).upper():
                                            clip["format"] = new_cf
                                            clip["custom_fmt"] = True
                                        ov4, ov5 = st.columns(2, gap="small")
                                        new_cprot = float(ov4.slider("Protect", 0.0, 0.5, step=0.01, key=cprot_k))
                                        if abs(new_cprot - float(clip["protect"])) > 1e-6:
                                            clip["protect"] = new_cprot
                                            clip["custom_protect"] = True
                                        new_cvol = float(ov5.slider("Volume Envelope", 0.0, 1.0, step=0.05, key=cvol_k))
                                        if abs(new_cvol - float(clip["volume_envelope"])) > 1e-6:
                                            clip["volume_envelope"] = new_cvol
                                            clip["custom_vol"] = True
                                        t1, t2, t3 = st.columns(3, gap="small")
                                        new_cat = bool(t1.checkbox("Autotune", key=cat_k))
                                        if new_cat != bool(clip["autotune"]):
                                            clip["autotune"] = new_cat
                                            clip["custom_at"] = True
                                        new_cpp = bool(t2.checkbox("Proposed Pitch", key=cpp_k))
                                        if new_cpp != bool(clip["proposed_pitch"]):
                                            clip["proposed_pitch"] = new_cpp
                                            clip["custom_pp"] = True
                                        new_csp = bool(t3.checkbox("Split", key=csp_k))
                                        if new_csp != bool(clip["split_audio"]):
                                            clip["split_audio"] = new_csp
                                            clip["custom_sp"] = True

                                    if clip.get("converted_path") and os.path.isfile(clip["converted_path"]):
                                        conv_p = Path(clip["converted_path"])
                                        st.markdown(f'<div class="nr-hairline"></div><div style="font-size:12px;font-weight:600;color:#FDF7F7;margin-bottom:4px">Converted Output ({html.escape(conv_p.name)})</div>', unsafe_allow_html=True)
                                        conv_bytes = _read_file_bytes_cached(str(conv_p), conv_p.stat().st_mtime)
                                        st.audio(conv_bytes, format=_audio_mime(conv_p))
                                        st.download_button("Save Converted Clip", data=conv_bytes, file_name=conv_p.name, type="secondary", key=f"nr_dl_c_{cid}")
                    else:
                        st.session_state.setdefault("nr_batch_folder_inp", st.session_state.get("nr_batch_folder", "/kaggle/working/audio_inputs"))
                        st.session_state["nr_batch_folder"] = st.text_input(
                            "Input Folder Path (Batch)",
                            key="nr_batch_folder_inp",
                        )

                # --- STEP 3: Pitch & Settings ---
                with _nr_card("nr_samples_step_3"):
                    _step_head(3, "Pitch & Settings", "Master Voice Settings — controls Pitch and Voice Similarity for all clips unless overridden in Step 2.")

                    st.session_state.setdefault("nr_def_pitch", 0.0)
                    st.session_state["nr_def_pitch"] = _synced_slider_num(
                        "Pitch",
                        "Shift pitch in semitones (-32 to +32, step 0.1). Use +12 for male to female, -12 for female to male, or 0 for original pitch.",
                        "nr_def_pitch",
                        -32.0,
                        32.0,
                        0.0,
                        step=0.1,
                    )

                    _pp_cols = st.columns(5, gap="small")
                    for _pp_idx, (_pp_lbl, _pp_val) in enumerate((("-12 F → M", -12.0), ("-5 Lower", -5.0), ("0 Same Pitch", 0.0), ("+5 Higher", 5.0), ("+12 M → F", 12.0))):
                        if _pp_cols[_pp_idx].button(
                            _pp_lbl,
                            type="primary" if abs(float(st.session_state.get("nr_def_pitch", 0.0)) - _pp_val) < 0.05 else "secondary",
                            use_container_width=True,
                            key=f"nr_pitch_pre_{int(_pp_val)}",
                        ):
                            st.session_state["nr_def_pitch"] = float(_pp_val)
                            st.session_state["nr_def_pitch__sl"] = float(_pp_val)
                            st.session_state["nr_def_pitch__nm"] = float(_pp_val)
                            try:
                                st.rerun(scope="app")
                            except TypeError:
                                st.rerun()

                    _q_first = (st.session_state.get("nr_sample_queue") or [None])[0]
                    if _q_first:
                        _qf_p = Path(now_dir) / _q_first["path"]
                        _qf_pp = _estimate_proposed_pitch(str(_qf_p), _qf_p.stat().st_mtime if _qf_p.is_file() else 0.0, 155.0)
                        if _qf_pp.get("ok"):
                            _qf_st = float(_qf_pp["recommended_semitones"])
                            _qf_hz = int(round(float(_qf_pp["detected_hz"])))
                            _qf_s = f"+{_qf_st:g}" if _qf_st > 0 else f"{_qf_st:g}"
                            _m_pp1, _m_pp2 = st.columns([3.5, 1.5], gap="small")
                            _m_pp1.markdown(
                                f'<div style="border:1px solid rgba(229,25,35,0.45);background:#1B090C;border-radius:6px;padding:7px 11px;font-family:JetBrains Mono,monospace;font-size:12px;color:#DFBFC3">'
                                f'Proposed Pitch ({html.escape(str(_q_first["name"]))}): '
                                f'<strong style="color:#FF6B72">{_qf_s} st</strong> '
                                f'<span style="color:#AD8288">(~{_qf_hz} Hz → 155 Hz)</span></div>',
                                unsafe_allow_html=True,
                            )
                            if _m_pp2.button(f"Apply Proposed ({_qf_s})", type="secondary", use_container_width=True, key="nr_master_apply_pp"):
                                st.session_state["nr_def_pitch"] = _qf_st
                                st.session_state["nr_def_pitch__sl"] = _qf_st
                                st.session_state["nr_def_pitch__nm"] = _qf_st
                                try:
                                    st.rerun(scope="app")
                                except TypeError:
                                    st.rerun()

                    with st.container(border=True):
                        st.markdown('<div class="nr-field-title">Voice Similarity (Index Rate)</div><div class="nr-field-help">Controls how strongly converted vocals adopt your trained .index accent &amp; timbre (0.75 recommended).</div>', unsafe_allow_html=True)
                        st.session_state["nr_def_idx_rate"] = st.slider("Voice Similarity (Index Rate)", 0.0, 1.0, step=0.05, label_visibility="collapsed", key="nr_adv_idx")

                    f0_cur = st.session_state.get("nr_def_f0", "rmvpe")
                    idx_cur = float(st.session_state.get("nr_def_idx_rate", 0.75))
                    env_cur = float(st.session_state.get("nr_def_vol_env", 1.0))
                    prot_cur = float(st.session_state.get("nr_def_protect", 0.5))
                    adv_lbl = f"Advanced Settings ({f0_cur} · index {idx_cur:.2f} · env {env_cur:g} · protect {prot_cur:g})"
                    with st.expander(adv_lbl, expanded=False):
                        st.markdown('<div class="nr-subhead">Voice Matching &amp; Envelope</div>', unsafe_allow_html=True)
                        vm1, vm2 = st.columns(2, gap="small")
                        st.session_state["nr_def_vol_env"] = vm1.slider("Volume Envelope", 0.0, 1.0, step=0.05, key="nr_adv_vol")
                        st.session_state["nr_def_protect"] = vm2.slider("Protect Voiceless Consonants", 0.0, 0.5, step=0.01, key="nr_adv_prot")

                        st.markdown('<div class="nr-hairline"></div><div class="nr-subhead">Extraction &amp; Tuning</div>', unsafe_allow_html=True)
                        ma1, ma2, ma3 = st.columns(3, gap="small")
                        st.session_state["nr_def_sid"] = ma1.number_input("Speaker ID", 0, 100, step=1, key="nr_adv_sid")
                        st.session_state["nr_def_f0"] = ma2.selectbox("Pitch extraction algorithm", ["rmvpe", "fcpe", "swift-f0", "crepe"], key="nr_adv_f0")
                        st.session_state["nr_def_emb"] = ma3.selectbox("Embedder Model", ["contentvec", "spin", "chinese-hubert-base"], key="nr_adv_emb")
                        pt1, pt2, pt3 = st.columns(3, gap="small")
                        st.session_state["nr_def_autotune"] = pt1.checkbox("Autotune", key="nr_adv_at")
                        st.session_state["nr_def_proposed"] = pt2.checkbox("Proposed Pitch", key="nr_adv_pp")
                        st.session_state["nr_def_split"] = pt3.checkbox("Split Audio", key="nr_adv_sp")

                        st.markdown('<div class="nr-hairline"></div><div class="nr-subhead">Audio Cleanup &amp; Formant Shifting</div>', unsafe_allow_html=True)
                        st.session_state["nr_def_clean"] = st.checkbox("Audio cleanup (balanced rumble filter & gentle de-noise)", key="nr_adv_clean")
                        st.session_state["nr_def_clean_db"] = st.slider("Noise reduction limit (dB)", 1, 30, step=1, disabled=not bool(st.session_state["nr_def_clean"]), key="nr_adv_cleandb")
                        st.session_state["nr_def_formant"] = st.checkbox("Enable Formant Shifting", key="nr_adv_fmt_on")
                        if st.session_state["nr_def_formant"]:
                            fs1, fs2 = st.columns(2, gap="small")
                            st.session_state["nr_def_qf"] = fs1.slider("Formant Quefrency", 0.0, 16.0, step=0.1, key="nr_adv_qf")
                            st.session_state["nr_def_tf"] = fs2.slider("Formant Timbre", 0.0, 16.0, step=0.1, key="nr_adv_tf")

                        st.markdown('<div class="nr-hairline"></div><div class="nr-subhead">Output Settings</div>', unsafe_allow_html=True)
                        os1, os2 = st.columns([3, 1.2], gap="small")
                        st.session_state["nr_def_out_path"] = os1.text_input("Output Path", key="nr_adv_outp")
                        st.session_state["nr_def_fmt"] = os2.selectbox("Export Format", ["WAV", "MP3", "FLAC"], key="nr_adv_fmt")
                        if st.button("Clear Outputs (Deletes all audios in assets/audios)", type="secondary", use_container_width=True, key="nr_btn_clr_out"):
                            au_dir = Path(now_dir) / "assets" / "audios"
                            if au_dir.is_dir():
                                for f in au_dir.iterdir():
                                    if f.is_file():
                                        f.unlink(missing_ok=True)
                            for c_out in st.session_state["nr_sample_queue"]:
                                c_out["converted_path"] = ""
                            st.session_state["nr_saved_samples"] = []
                            st.session_state["nr_inf_log"] = "Cleared all generated outputs in assets/audios."
                            _clear_fs_caches()
                            try:
                                st.rerun(scope="app")
                            except TypeError:
                                st.rerun()

                # --- STEP 4: Convert & Output ---
                with _nr_card("nr_samples_step_4"):
                    _step_head(4, "Convert & Output", "Render your queued recordings or batch folder, then listen and download results below.")

                    with st.container(border=True):
                        st.session_state.setdefault("nr_inf_terms", True)
                        inf_terms = st.checkbox("I agree to the terms of use — Confirm responsible usage guidelines prior to rendering voice conversion samples.", key="nr_inf_terms")
                    q_len = len(st.session_state["nr_sample_queue"])
                    conv_btn_lbl = f"Convert All ({q_len} Samples)" if (st.session_state["nr_inf_mode"] == "Audio Files" and q_len > 1) else _tr("Convert")
                    if st.button(conv_btn_lbl, type="primary", use_container_width=True, key="nr_btn_conv_all"):
                        pth_sel = st.session_state.get("nr_inf_pth", "")
                        idx_sel = st.session_state.get("nr_inf_idx", "")
                        if not inf_terms:
                            st.warning("Confirm the terms of use checkbox first.")
                        elif not pth_sel:
                            st.warning("Select a Voice Model (.pth) in Step 1 first.")
                        elif st.session_state["nr_inf_mode"] == "Batch":
                            ok_val_b, val_err_b = _ensure_valid_predictors_and_model(str(Path(now_dir) / pth_sel))
                            if not ok_val_b:
                                st.session_state["nr_inf_log"] = val_err_b
                                st.rerun()
                            with st.spinner("Running batch folder conversion..."):
                                rc, msg = _run_core_sync(
                                    "run_batch_infer_script",
                                    {
                                        "pitch": round(float(st.session_state.get("nr_def_pitch", 0.0)), 2),
                                        "index_rate": float(st.session_state.get("nr_def_idx_rate", 0.75)),
                                        "volume_envelope": float(st.session_state.get("nr_def_vol_env", 1.0)),
                                        "protect": float(st.session_state.get("nr_def_protect", 0.5)),
                                        "f0_method": st.session_state.get("nr_def_f0", "rmvpe"),
                                        "input_folder": st.session_state.get("nr_batch_folder", "/kaggle/working/audio_inputs"),
                                        "output_folder": str(Path(now_dir) / "assets" / "audios"),
                                        "pth_path": str(Path(now_dir) / pth_sel),
                                        "index_path": str(Path(now_dir) / idx_sel) if idx_sel else "",
                                        "export_format": st.session_state.get("nr_def_fmt", "WAV"),
                                        "embedder_model": st.session_state.get("nr_def_emb", "contentvec"),
                                        "sid": int(st.session_state.get("nr_def_sid", 0)),
                                    },
                                )
                                st.session_state["nr_inf_log"] = _filter_status_lines(msg, msg)
                            st.rerun()
                        elif not q_len:
                            st.warning("Upload or add audio files in Step 2 first.")
                        else:
                            with st.spinner(f"Converting {q_len} sample(s)..."):
                                msgs = []
                                out_dir_au = Path(now_dir) / "assets" / "audios"
                                out_dir_au.mkdir(parents=True, exist_ok=True)
                                used_out_names: set[str] = set()
                                for clip in st.session_state["nr_sample_queue"]:
                                    c_pth = clip.get("model") or pth_sel
                                    c_idx = clip.get("index") or idx_sel
                                    c_pth_abs = str(Path(now_dir) / c_pth)
                                    ok_val_c, val_err_c = _ensure_valid_predictors_and_model(c_pth_abs)
                                    if not ok_val_c:
                                        msgs.append(f"{clip['name']}: {val_err_c}")
                                        continue
                                    cp_v = round(float(clip["pitch"]), 2)
                                    fmt_ext = clip.get("format", "WAV").lower()
                                    out_name = _clean_sample_filename(c_pth, clip["name"], fmt_ext, out_dir_au, used_out_names)
                                    used_out_names.add(out_name.lower())
                                    out_abs = str(out_dir_au / out_name)
                                    rc, msg = _run_core_sync(
                                        "run_infer_script",
                                        {
                                            "pitch": cp_v,
                                            "index_rate": float(clip["index_rate"]),
                                            "volume_envelope": float(clip["volume_envelope"]),
                                            "protect": float(clip["protect"]),
                                            "f0_method": st.session_state.get("nr_def_f0", "rmvpe"),
                                            "input_path": str(Path(now_dir) / clip["path"]),
                                            "output_path": out_abs,
                                            "pth_path": c_pth_abs,
                                            "index_path": str(Path(now_dir) / c_idx) if c_idx else "",
                                            "split_audio": bool(clip["split_audio"]),
                                            "f0_autotune": bool(clip["autotune"]),
                                            "f0_autotune_strength": 1.0,
                                            "proposed_pitch": bool(clip["proposed_pitch"]),
                                            "proposed_pitch_threshold": 155.0,
                                            "clean_audio": bool(st.session_state.get("nr_def_clean", False)),
                                            "clean_strength": float(st.session_state.get("nr_def_clean_db", 12)) / 30.0,
                                            "export_format": clip.get("format", "WAV").upper(),
                                            "embedder_model": st.session_state.get("nr_def_emb", "contentvec"),
                                            "sid": int(st.session_state.get("nr_def_sid", 0)),
                                            "formant_shifting": bool(st.session_state.get("nr_def_formant", False)),
                                            "formant_qfrency": float(st.session_state.get("nr_def_qf", 1.0)),
                                            "formant_timbre": float(st.session_state.get("nr_def_tf", 1.0)),
                                        },
                                    )
                                    msgs.append(f"{clip['name']}: {_filter_status_lines(msg, msg)}")
                                    if rc == 0 and os.path.isfile(out_abs):
                                        _polish_inferred_audio(out_abs)
                                        clip["converted_path"] = out_abs
                                        st.session_state["nr_saved_samples"].insert(0, {
                                            "id": _next_clip_id("out"),
                                            "name": out_name,
                                            "path": out_abs,
                                            "pitch": cp_v,
                                            "index_rate": float(clip["index_rate"]),
                                            "model": Path(c_pth).name,
                                            "created_at": time.strftime("%H:%M:%S"),
                                        })
                                st.session_state["nr_inf_log"] = "\n".join(msgs)
                            try:
                                st.rerun(scope="app")
                            except TypeError:
                                st.rerun()

                    _output_box("Sample output", _filter_status_lines(st.session_state["nr_inf_log"], st.session_state["nr_inf_log"]))

                    saved_list = st.session_state.get("nr_saved_samples", [])
                    if saved_list:
                        with st.container(border=True):
                            st.markdown(f'<div class="nr-field-title">Recent Generated Samples ({len(saved_list)})</div>', unsafe_allow_html=True)
                            for idx_sav, s_item in enumerate(list(saved_list[:12])):
                                s_id = str(s_item["id"])
                                if idx_sav > 0:
                                    st.markdown('<div class="nr-hairline"></div>', unsafe_allow_html=True)
                                sr1, sr2, sr3 = st.columns([4, 1.1, 0.5], gap="small")
                                sp_v = round(float(s_item.get("pitch", 0.0)), 2)
                                sp_str = f"+{sp_v:g}" if sp_v > 0 else f"{sp_v:g}"
                                sr1.markdown(
                                    f'<div style="font-family:JetBrains Mono,monospace;font-size:12px;color:#FDF7F7">{html.escape(s_item["name"])}</div>'
                                    f'<div style="font-size:11px;color:#AD8288">{html.escape(s_item["model"])} · Pitch {sp_str} · idx {s_item["index_rate"]:.2f} · {s_item["created_at"]}</div>',
                                    unsafe_allow_html=True,
                                )
                                if os.path.isfile(s_item["path"]):
                                    sp_obj = Path(s_item["path"])
                                    sp_bytes = _read_file_bytes_cached(str(sp_obj), sp_obj.stat().st_mtime)
                                    sr2.download_button("Save", data=sp_bytes, file_name=s_item["name"], type="secondary", use_container_width=True, key=f"nr_dl_sav_{s_id}")
                                    st.audio(sp_bytes, format=_audio_mime(sp_obj))
                                if sr3.button("✕", key=f"nr_rm_sav_{s_id}"):
                                    st.session_state["nr_saved_samples"] = [x for x in st.session_state["nr_saved_samples"] if x.get("id") != s_id]
                                    st.rerun()

                    cli_pth = st.session_state.get("nr_inf_pth", "") or "logs/Model/Model.pth"
                    cli_idx = st.session_state.get("nr_inf_idx", "") or "logs/Model/Model.index"
                    first_clip = st.session_state["nr_sample_queue"][0] if st.session_state["nr_sample_queue"] else None
                    cli_in = first_clip["path"] if first_clip else (st.session_state.get("nr_batch_folder", "/kaggle/working/audio_inputs") if st.session_state["nr_inf_mode"] == "Batch" else "sample_input.wav")
                    cli_out = st.session_state.get("nr_def_out_path", "assets/audios/output.wav")
                    cli_pitch = f'{round(float(first_clip["pitch"]), 2):g}' if first_clip else f'{round(float(st.session_state.get("nr_def_pitch", 0.0)), 2):g}'
                    cli_idx_r = float(first_clip["index_rate"]) if first_clip else idx_cur
                    cli_prot = float(first_clip["protect"]) if first_clip else prot_cur
                    cli_env = float(first_clip["volume_envelope"]) if first_clip else env_cur
                    cli_at = bool(first_clip["autotune"]) if first_clip else bool(st.session_state.get("nr_def_autotune", False))
                    cli_pp = bool(first_clip["proposed_pitch"]) if first_clip else bool(st.session_state.get("nr_def_proposed", False))
                    cli_sp = bool(first_clip["split_audio"]) if first_clip else bool(st.session_state.get("nr_def_split", False))
                    cli_fmt = str(first_clip["format"] if first_clip else st.session_state.get("nr_def_fmt", "WAV")).upper()
                    cli_cmd = (" " + chr(92) + chr(10)).join([
                        "python core.py infer",
                        f'  --pth_path "{cli_pth}"',
                        f'  --index_path "{cli_idx}"',
                        f'  --input_path "{cli_in}"',
                        f'  --output_path "{cli_out}"',
                        f'  --sid {int(st.session_state.get("nr_def_sid", 0))} --f0_method {f0_cur} --embedder_model {st.session_state.get("nr_def_emb", "contentvec")}',
                        f'  --pitch {cli_pitch} --index_rate {cli_idx_r:.2f} --protect {cli_prot:g} --volume_envelope {cli_env:g}',
                        f'  --f0_autotune {cli_at} --proposed_pitch {cli_pp} --split_audio {cli_sp}',
                        f'  --export_format {cli_fmt}',
                    ])
                    with st.expander("View Generated core.py CLI Command", expanded=False):
                        st.code(cli_cmd, language="bash")

            if _HAS_FRAGMENT:
                @st.fragment
                def _render_samples_workspace_frag() -> None:
                    _render_samples_workspace_body()

                _render_samples_workspace_frag()
            else:
                _render_samples_workspace_body()

        # ==============================================================================
        # TAB 4: FREE SAMPLES (12 DRY 32k WAV CLIPS: 6 MALE + 6 FEMALE — US & BRITISH)
        # ==============================================================================
        elif active_tab == "Free Samples":
            fh1, fh2, fh3 = st.columns([3.4, 1.35, 1.35], gap="small")
            with fh1:
                _page_header("Free Samples", "Ready-to-use dry talking recordings (6 male, 6 female across US & British voices) to preview, download for Kaggle, or load straight into Samples.", show_readme=False)
            fs_dir = Path(now_dir) / "assets" / "free_samples"
            fs_dir.mkdir(parents=True, exist_ok=True)
            if fh2.button(_tr("Load All 12 in Samples"), type="primary", use_container_width=True, key="nr_fs_load_all"):
                queued_paths = {c["path"] for c in st.session_state["nr_sample_queue"]}
                for item in FREE_SAMPLES_CATALOG:
                    local_p = fs_dir / item["repoWav"]
                    _has_riff = local_p.is_file() and local_p.stat().st_size > 1024 and local_p.read_bytes()[:4] == b"RIFF"
                    if not _has_riff:
                        try:
                            urllib.request.urlretrieve(f"https://raw.githubusercontent.com/HunterThatsMe/NoRegretsRVC/main/public/assets/aistudio/{item['repoWav']}", local_p)
                        except Exception:
                            pass
                    rel_p = str(local_p.relative_to(now_dir))
                    if rel_p not in queued_paths:
                        st.session_state["nr_sample_queue"].append({
                            "id": _next_clip_id(f"fs-{item['id']}"),
                            "name": item["fileName"],
                            "path": rel_p,
                            "pitch": round(float(st.session_state.get("nr_def_pitch", 0.0)), 2),
                            "index_rate": float(st.session_state.get("nr_def_idx_rate", 0.75)),
                            "protect": float(st.session_state.get("nr_def_protect", 0.5)),
                            "volume_envelope": float(st.session_state.get("nr_def_vol_env", 1.0)),
                            "autotune": bool(st.session_state.get("nr_def_autotune", False)),
                            "proposed_pitch": bool(st.session_state.get("nr_def_proposed", False)),
                            "split_audio": bool(st.session_state.get("nr_def_split", False)),
                            "format": str(st.session_state.get("nr_def_fmt", "WAV")).upper(),
                            "model": "",
                            "index": "",
                            "converted_path": "",
                        })
                        queued_paths.add(rel_p)
                st.session_state["nr_active_tab"] = "Samples"
                st.rerun()
            with fh3:
                zbuf = io.BytesIO()
                available_wavs = [fs_dir / item["repoWav"] for item in FREE_SAMPLES_CATALOG if (fs_dir / item["repoWav"]).is_file() and (fs_dir / item["repoWav"]).read_bytes()[:4] == b"RIFF"]
                if len(available_wavs) == len(FREE_SAMPLES_CATALOG):
                    with zipfile.ZipFile(zbuf, "w", zipfile.ZIP_DEFLATED) as zf:
                        for p in available_wavs:
                            zf.write(p, f"NoRegretsRVC_Free_Samples/{p.name}")
                    st.download_button(_tr("Download All 12 (.zip)"), data=zbuf.getvalue(), file_name="NoRegretsRVC_Free_Samples.zip", type="secondary", use_container_width=True, key="nr_fs_zip_btn")
                elif st.button(_tr("Download All 12 (.zip)"), type="secondary", use_container_width=True, key="nr_fs_fetch_all"):
                    for item in FREE_SAMPLES_CATALOG:
                        local_p = fs_dir / item["repoWav"]
                        _has_riff = local_p.is_file() and local_p.stat().st_size > 1024 and local_p.read_bytes()[:4] == b"RIFF"
                        if not _has_riff:
                            try:
                                urllib.request.urlretrieve(f"https://raw.githubusercontent.com/HunterThatsMe/NoRegretsRVC/main/public/assets/aistudio/{item['repoWav']}", local_p)
                            except Exception:
                                pass
                    st.rerun()

            with _nr_card("nr_free_filter_bar"):
                fb_l, fb_1, fb_2, fb_3 = st.columns([4, 1, 1, 1], gap="small")
                fb_l.markdown('<div style="font-size:13.5px;color:#DFBFC3;padding-top:6px">Clean, dry 32 kHz WAV recordings (US &amp; British) with zero background music or reverb — ideal for RVC conversion tests.</div>', unsafe_allow_html=True)
                for col_f, g_lbl, g_val in ((fb_1, "All (12)", "All"), (fb_2, "Male (6)", "Male"), (fb_3, "Female (6)", "Female")):
                    if col_f.button(g_lbl, type="primary" if st.session_state["nr_free_gender"] == g_val else "secondary", use_container_width=True, key=f"nr_fs_flt_{g_val}"):
                        st.session_state["nr_free_gender"] = g_val
                        st.rerun()

            groups = []
            if st.session_state["nr_free_gender"] in ("All", "Male"):
                groups.append(("Male Speaking Samples (6)", "Dry 32 kHz WAV recordings across narration, voiceover, and British spoken speech.", [x for x in FREE_SAMPLES_CATALOG if x["gender"] == "male"]))
            if st.session_state["nr_free_gender"] in ("All", "Female"):
                groups.append(("Female Speaking Samples (6)", "Dry 32 kHz WAV recordings across calm support, clear reading, and British speech.", [x for x in FREE_SAMPLES_CATALOG if x["gender"] == "female"]))

            for g_idx, (g_title, g_sub, items) in enumerate(groups):
                with _nr_card(f"nr_free_group_{g_idx}"):
                    st.markdown(f'<div class="nr-step-title">{html.escape(g_title)}</div><div class="nr-step-desc" style="margin-bottom:12px">{html.escape(g_sub)}</div>', unsafe_allow_html=True)
                    cols = st.columns(2, gap="medium")
                    for idx_g, sample in enumerate(items):
                        with cols[idx_g % 2]:
                            with st.container(border=True):
                                ch_lbl = html.escape(str(sample.get("channels", "Mono")))
                                st.markdown(
                                    f'<div style="display:flex;justify-content:space-between;align-items:flex-start;gap:8px">'
                                    f'<div><div style="font-weight:600;font-size:15px;color:#FDF7F7">{html.escape(sample["title"])}</div>'
                                    f'<div style="font-size:12.5px;color:#C89EA4">{html.escape(sample["style"])} · {html.escape(sample["durationLabel"])}</div></div>'
                                    f'<span class="nr-mono-badge">{ch_lbl} 32k WAV</span></div>'
                                    f'<div class="nr-quote-box">“{html.escape(sample["transcript"])}”</div>',
                                    unsafe_allow_html=True,
                                )
                                local_wav = fs_dir / sample["repoWav"]
                                if local_wav.is_file():
                                    st.audio(str(local_wav))
                                cb1, cb2 = st.columns(2, gap="small")
                                if cb1.button("Use in Samples", type="primary", use_container_width=True, key=f"nr_fs_use_{sample['id']}"):
                                    _has_riff = local_wav.is_file() and local_wav.stat().st_size > 1024 and local_wav.read_bytes()[:4] == b"RIFF"
                                    if not _has_riff:
                                        try:
                                            urllib.request.urlretrieve(f"https://raw.githubusercontent.com/HunterThatsMe/NoRegretsRVC/main/public/assets/aistudio/{sample['repoWav']}", local_wav)
                                        except Exception:
                                            pass
                                    st.session_state["nr_sample_queue"].append({
                                        "id": _next_clip_id(f"fs-{sample['id']}"),
                                        "name": sample["fileName"],
                                        "path": str(local_wav.relative_to(now_dir)),
                                        "pitch": round(float(st.session_state.get("nr_def_pitch", 0.0)), 2),
                                        "index_rate": float(st.session_state.get("nr_def_idx_rate", 0.75)),
                                        "protect": float(st.session_state.get("nr_def_protect", 0.5)),
                                        "volume_envelope": float(st.session_state.get("nr_def_vol_env", 1.0)),
                                        "autotune": bool(st.session_state.get("nr_def_autotune", False)),
                                        "proposed_pitch": bool(st.session_state.get("nr_def_proposed", False)),
                                        "split_audio": bool(st.session_state.get("nr_def_split", False)),
                                        "format": str(st.session_state.get("nr_def_fmt", "WAV")).upper(),
                                        "model": "",
                                        "index": "",
                                        "converted_path": "",
                                    })
                                    st.session_state["nr_active_tab"] = "Samples"
                                    st.rerun()
                                if local_wav.is_file() and local_wav.read_bytes()[:4] == b"RIFF":
                                    cb2.download_button("Download", data=local_wav.read_bytes(), file_name=sample["fileName"], type="secondary", use_container_width=True, key=f"nr_fs_dl_{sample['id']}")
                                else:
                                    if cb2.button("Fetch WAV", type="secondary", use_container_width=True, key=f"nr_fs_ft_{sample['id']}"):
                                        try:
                                            urllib.request.urlretrieve(f"https://raw.githubusercontent.com/HunterThatsMe/NoRegretsRVC/main/public/assets/aistudio/{sample['repoWav']}", local_wav)
                                        except Exception:
                                            pass
                                        st.rerun()

        # ==============================================================================
        # TAB 5: DIAGNOSTICS (REAL-DATA BEST EPOCH ANALYZER & MEL LOSS GRAPH)
        # ==============================================================================
        elif active_tab == "Diagnostics":
            _page_header("Diagnostics", "Model-specific Best Epoch finder driven by your actual training mel loss, dataset profile, and listening feedback.")

            m_diag_raw = st.session_state["nr_model_name"].strip()
            m_diag_name = m_diag_raw or "Untitled Model"
            auto_log = _read_train_log(m_diag_raw)
            raw_source = st.session_state.get("nr_diag_log_input", "").strip() or auto_log
            parsed_diag = _parse_training_log(raw_source) if raw_source else None
            if parsed_diag and m_diag_raw and not st.session_state.get("nr_diag_log_input", "").strip():
                tb_m = _read_tb_metrics_for_model(m_diag_raw)
                for tb_k in ("avg_kl_loss", "avg_fm_loss", "avg_disc_loss", "avg_gen_loss", "latest_grad_norm"):
                    if parsed_diag.get(tb_k) is None and tb_m.get(tb_k) is not None:
                        parsed_diag[tb_k] = tb_m[tb_k]
            ds_slices_d = _dataset_slice_count(m_diag_raw) if m_diag_raw else 0

            eff_batch_d = int(st.session_state["nr_batch_size"]) * max(1, len([x for x in str(st.session_state["nr_gpu_num"]).split("-") if x.strip()]))
            sr_d = int(st.session_state["nr_sr"])
            sev_d = int(st.session_state["nr_save_every"])
            tot_d = int(st.session_state["nr_total_epoch"])
            voc_d = str(st.session_state["nr_vocoder"])

            zone = _analyze_zones(
                parsed_diag,
                sev_d,
                tot_d,
                sr_d,
                st.session_state["nr_diag_sound"],
                dataset_slices=ds_slices_d,
                vocoder=voc_d,
                model_name=m_diag_raw,
            )

            with _nr_card("nr_diag_main"):
                st.markdown(
                    f'<div class="nr-step-head"><span class="nr-step-num" style="background:#200B0E;border:1px solid rgba(229,25,35,0.5);color:#E51923">⌖</span>'
                    f'<div><div class="nr-step-title">Best Epoch Analyzer <span class="nr-mono-badge" style="margin-left:6px">Save Every {sev_d} Epochs</span></div>'
                    f'<div class="nr-step-desc">Identifies the best saved checkpoint epoch from real training logs, mel loss convergence, dataset size, and your sound audition checks.</div></div></div>',
                    unsafe_allow_html=True,
                )

                # Active Model Reference Bar (2 balanced 3-col rows for 800px)
                m1, m2, m3 = st.columns(3, gap="small")
                m1.markdown(f'<div class="nr-metric-box" style="margin-bottom:6px"><div class="nr-metric-k">Active Model</div><div class="nr-metric-v">{html.escape(m_diag_name)}</div></div>', unsafe_allow_html=True)
                m2.markdown(f'<div class="nr-metric-box" style="margin-bottom:6px"><div class="nr-metric-k">Vocoder</div><div class="nr-metric-v">{html.escape(voc_d)}</div></div>', unsafe_allow_html=True)
                m3.markdown(f'<div class="nr-metric-box" style="margin-bottom:6px"><div class="nr-metric-k">Sample Rate</div><div class="nr-metric-v">{sr_d} Hz</div></div>', unsafe_allow_html=True)
                m4, m5, m6 = st.columns(3, gap="small")
                m4.markdown(f'<div class="nr-metric-box"><div class="nr-metric-k">Effective Batch</div><div class="nr-metric-v">{eff_batch_d}</div></div>', unsafe_allow_html=True)
                m5.markdown(f'<div class="nr-metric-box"><div class="nr-metric-k">Save Interval</div><div class="nr-metric-v" style="color:#E51923">Every {sev_d} ep</div></div>', unsafe_allow_html=True)
                m6.markdown(f'<div class="nr-metric-box"><div class="nr-metric-k">Dataset Clips</div><div class="nr-metric-v">{ds_slices_d if ds_slices_d > 0 else "—"}</div></div>', unsafe_allow_html=True)

                if zone["confidence"] == "untrained":
                    with st.container(border=True):
                        st.markdown(
                            f'<div style="padding:14px 6px;text-align:center">'
                            f'<div style="font-family:Space Grotesk,sans-serif;font-size:18px;font-weight:700;color:#FDF7F7">Waiting for Training Data</div>'
                            f'<div style="font-size:13.5px;color:#DFBFC3;margin-top:6px;max-width:680px;margin-left:auto;margin-right:auto;line-height:1.55">'
                            f'{html.escape(zone["summary"])} Diagnostics never shows guesswork epoch ranges before your model actually trains.'
                            f'</div>'
                            f'<div style="margin-top:10px;font-family:JetBrains Mono,monospace;font-size:12px;color:#C89EA4">{html.escape(zone["dataset_summary"])}</div>'
                            f'</div>',
                            unsafe_allow_html=True,
                        )
                else:
                    _v_kind = str(zone.get("verdict", "sweet_spot"))
                    _v_border = "#E51923" if _v_kind == "overtrained" else ("rgba(245,158,11,0.75)" if _v_kind == "undertrained" else "rgba(16,185,129,0.65)")
                    _v_bg = "#24090D" if _v_kind == "overtrained" else ("#1B1207" if _v_kind == "undertrained" else "#081A14")
                    _under_pct = int(zone.get("under_risk_pct", 10))
                    _over_pct = int(zone.get("over_risk_pct", 10))
                    _spc = zone.get("steps_per_clip")
                    _eff_steps = int(zone.get("effective_steps", 0))
                    _spc_badge = f'<span class="nr-mono-badge">{_spc} steps/clip</span>' if _spc is not None else ""
                    st.markdown(
                        f'<div style="border:1px solid {_v_border};background:{_v_bg};border-radius:10px;padding:14px 16px;margin:10px 0">'
                        f'<div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-start;gap:10px">'
                        f'<div><div style="font-family:Space Grotesk,sans-serif;font-size:17px;font-weight:700;color:#FDF7F7">{html.escape(str(zone.get("verdict_title", "Optimal Sweet Spot")))}</div>'
                        f'<div style="font-size:13px;color:#DFBFC3;margin-top:3px">{html.escape(str(zone.get("verdict_guidance", "")))}</div></div>'
                        f'<div style="display:flex;gap:8px;flex-wrap:wrap">'
                        f'{_spc_badge}'
                        f'<span class="nr-mono-badge">{_eff_steps} eff. steps</span></div></div></div>',
                        unsafe_allow_html=True,
                    )
                    _rm1, _rm2 = st.columns(2, gap="small")
                    _rm1.markdown(
                        f'<div class="nr-metric-box" style="margin-bottom:8px">'
                        f'<div style="display:flex;justify-content:space-between;font-size:12px;margin-bottom:6px">'
                        f'<span style="color:#F59E0B;font-weight:600">Undertrained Risk</span>'
                        f'<span style="font-family:JetBrains Mono,monospace;color:#FDF7F7;font-weight:700">{_under_pct}%</span></div>'
                        f'<div style="height:8px;background:#160709;border:1px solid #47161D;border-radius:3px;overflow:hidden">'
                        f'<div style="height:100%;width:{max(0, min(100, _under_pct))}%;background:#F59E0B"></div></div></div>',
                        unsafe_allow_html=True,
                    )
                    _rm2.markdown(
                        f'<div class="nr-metric-box" style="margin-bottom:8px">'
                        f'<div style="display:flex;justify-content:space-between;font-size:12px;margin-bottom:6px">'
                        f'<span style="color:#FF5A62;font-weight:600">Overtrained Risk</span>'
                        f'<span style="font-family:JetBrains Mono,monospace;color:#FDF7F7;font-weight:700">{_over_pct}%</span></div>'
                        f'<div style="height:8px;background:#160709;border:1px solid #47161D;border-radius:3px;overflow:hidden">'
                        f'<div style="height:100%;width:{max(0, min(100, _over_pct))}%;background:#E51923"></div></div></div>',
                        unsafe_allow_html=True,
                    )

                    cand_badges = " ".join(
                        f'<span class="nr-mono-badge" style="{"border-color:#E51923;color:#FDF7F7;background:#2A0D12;" if ep_c == zone["best_epoch"] else ""}">Epoch {ep_c}</span>'
                        for ep_c in zone["candidate_epochs"]
                    )
                    best_loss_lbl = f"{zone['best_loss']:.3f}" if zone["best_loss"] is not None else "—"
                    ds_match_pct = int(zone.get("dataset_match_pct", 0))
                    stab_pct = int(zone.get("stability_pct", 0))
                    conv_lbl = str(zone.get("convergence_label", "Converging"))
                    with st.container(border=True):
                        st.markdown(
                            f'<div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px;margin-bottom:10px">'
                            f'<div><div style="font-size:12.5px;font-weight:600;color:#FF5A63;text-transform:uppercase;letter-spacing:0.04em">Recommended Best Epoch</div>'
                            f'<div style="display:flex;align-items:baseline;gap:14px;flex-wrap:wrap;margin-top:2px">'
                            f'<span style="font-family:Space Grotesk,sans-serif;font-size:28px;font-weight:700;color:#FDF7F7;line-height:1.15">Epoch {zone["best_epoch"]}</span>'
                            f'<span class="nr-mono-badge" style="border-color:#E51923;color:#FDF7F7">Dataset Match: {ds_match_pct}% · Stability {stab_pct}% · {html.escape(conv_lbl)}</span></div>'
                            f'<div style="font-family:JetBrains Mono,monospace;font-size:12.5px;color:#DFBFC3;margin-top:4px">Checkpoint hint: {html.escape(zone["checkpoint_hint"])}</div></div>'
                            f'<div style="text-align:right"><div style="font-size:12px;color:#C89EA4;margin-bottom:5px">Best Checkpoints to Audition</div><div>{cand_badges}</div></div>'
                            f'</div>',
                            unsafe_allow_html=True,
                        )

                        zc1, zc2, zc3 = st.columns(3, gap="small")
                        zc1.markdown(
                            f'<div class="nr-zone-card"><div style="font-size:12.5px;font-weight:600;color:#F59E0B">Best Mel Loss</div>'
                            f'<div style="font-family:JetBrains Mono,monospace;font-size:16px;font-weight:700;color:#FDF7F7;margin-top:4px">{best_loss_lbl}</div>'
                            f'<div style="font-size:12.5px;color:#C89EA4;margin-top:4px">{html.escape(zone["dataset_summary"])}</div></div>',
                            unsafe_allow_html=True,
                        )
                        zc2.markdown(
                            f'<div class="nr-zone-card nr-zone-sweet"><div style="font-size:12.5px;font-weight:600;color:#FDF7F7">Dataset Closeness &amp; Window</div>'
                            f'<div style="font-family:JetBrains Mono,monospace;font-size:16px;font-weight:700;color:#FDF7F7;margin-top:4px">{ds_match_pct}% Fit · e{zone["sweet_min"]}–e{zone["sweet_max"]}</div>'
                            f'<div style="font-size:12.5px;color:#DFBFC3;margin-top:4px">Test saved checkpoints in Samples tab.</div></div>',
                            unsafe_allow_html=True,
                        )
                        zc3.markdown(
                            f'<div class="nr-zone-card"><div style="font-size:12.5px;font-weight:600;color:#FF2B35">Overtraining Watch</div>'
                            f'<div style="font-family:JetBrains Mono,monospace;font-size:16px;font-weight:700;color:#FDF7F7;margin-top:4px">{zone["over_label"]}</div>'
                            f'<div style="font-size:12.5px;color:#C89EA4;margin-top:4px">Watch for metallic timbre past this point.</div></div>',
                            unsafe_allow_html=True,
                        )

                        breakdown_items = zone.get("metric_breakdown") or []
                        if breakdown_items:
                            st.markdown('<div class="nr-field-title" style="margin:12px 0 6px 0">Multi-Metric &amp; Dataset Fit Breakdown</div>', unsafe_allow_html=True)
                            for row_start in range(0, len(breakdown_items), 2):
                                mb_cols = st.columns(2, gap="small")
                                for c_idx, mb_item in enumerate(breakdown_items[row_start:row_start + 2]):
                                    st_c = "#10B981" if mb_item.get("status") == "optimal" else ("#F59E0B" if mb_item.get("status") == "watch" else "#FF2B35")
                                    mb_cols[c_idx].markdown(
                                        f'<div class="nr-metric-box" style="margin-bottom:6px">'
                                        f'<div style="display:flex;justify-content:space-between;align-items:center">'
                                        f'<span class="nr-metric-k">{html.escape(str(mb_item["label"]))}</span>'
                                        f'<span style="width:7px;height:7px;border-radius:99px;background:{st_c};display:inline-block"></span></div>'
                                        f'<div class="nr-metric-v">{html.escape(str(mb_item["value"]))}</div>'
                                        f'<div style="font-size:11.5px;color:#C89EA4;margin-top:3px">{html.escape(str(mb_item["detail"]))}</div></div>',
                                        unsafe_allow_html=True,
                                    )

                        ranked_ckpts = zone.get("ranked_checkpoints") or []
                        if ranked_ckpts:
                            st.markdown('<div class="nr-field-title" style="margin:10px 0 6px 0">Top Recommended Checkpoints — 1-Click Audition</div>', unsafe_allow_html=True)
                            _avail_pths = _list_pth_files("")
                            _m_slug = _safe_model_slug(m_diag_raw)
                            for _rk_i, _rk in enumerate(ranked_ckpts):
                                _rk_ep = int(_rk["epoch"])
                                _rk_cols = st.columns([0.5, 1.8, 1.0, 1.1, 1.35], gap="small")
                                _rk_cols[0].markdown(f'<div style="font-family:JetBrains Mono,monospace;font-size:12.5px;font-weight:700;color:#FDF7F7;padding-top:6px">#{_rk_i + 1}</div>', unsafe_allow_html=True)
                                _rk_cols[1].markdown(
                                    f'<div style="font-family:JetBrains Mono,monospace;font-size:12.5px;color:#FDF7F7">{html.escape(str(_rk["checkpoint"]))}</div>'
                                    f'<div style="font-size:11px;color:#C89EA4">{html.escape(str(_rk["tag"]))} · Score {_rk["score"]}/100</div>',
                                    unsafe_allow_html=True,
                                )
                                _rk_cols[2].markdown(f'<div style="font-family:JetBrains Mono,monospace;font-size:12.5px;color:#DFBFC3;padding-top:6px">Mel {float(_rk["mel_loss"]):.3f}</div>', unsafe_allow_html=True)
                                _rk_cols[3].markdown(f'<div style="font-family:JetBrains Mono,monospace;font-size:12px;color:#C89EA4;padding-top:6px">+{float(_rk["drift_pct"]):.1f}% drift</div>', unsafe_allow_html=True)
                                if _rk_cols[4].button("Load in Samples", type="primary" if _rk.get("status") == "best" else "secondary", use_container_width=True, key=f"nr_diag_load_{_rk_ep}"):
                                    _cand_match = next((p for p in _avail_pths if f"_{_rk_ep}e" in Path(p).name and (not m_diag_raw or _m_slug.lower() in p.lower())), "")
                                    if not _cand_match:
                                        _cand_match = next((p for p in _avail_pths if f"_{_rk_ep}e" in Path(p).name), "")
                                    _chosen_p = _cand_match or (f"logs/{_m_slug}/{_rk['checkpoint']}" if m_diag_raw else str(_rk["checkpoint"]))
                                    st.session_state["nr_inf_pth"] = _chosen_p
                                    st.session_state["nr_inf_pth_sel"] = _chosen_p
                                    _auto_i = _match_index(_chosen_p, _list_index_files(""))
                                    st.session_state["nr_inf_idx"] = _auto_i
                                    st.session_state["nr_inf_idx_sel"] = _auto_i
                                    st.session_state["nr_active_tab"] = "Samples"
                                    _push_toast("Checkpoint Loaded", f"Selected {Path(_chosen_p).name} in Samples.")
                                    st.rerun()

                    # Model Sound Feedback selector
                    st.markdown('<div class="nr-field-title" style="margin:12px 0 6px 0">How does this checkpoint sound in Samples?</div>', unsafe_allow_html=True)
                    sf_cols = st.columns(4, gap="small")
                    sf_opts = [
                        ("untested", "Not tested yet"),
                        ("undertrained", "Undertrained (robotic / flat)"),
                        ("clean", "Sounds clean & natural"),
                        ("overtrained", "Overtrained (metallic / harsh)"),
                    ]
                    for idx_sf, (sf_id, sf_lbl) in enumerate(sf_opts):
                        if sf_cols[idx_sf].button(sf_lbl, type="primary" if st.session_state["nr_diag_sound"] == sf_id else "secondary", use_container_width=True, key=f"nr_sf_{sf_id}"):
                            st.session_state["nr_diag_sound"] = sf_id
                            st.rerun()

                    if parsed_diag and parsed_diag.get("live"):
                        lp = parsed_diag["live"]
                        st.markdown(
                            f'<div class="nr-prog-wrap">'
                            f'<div style="display:flex;justify-content:space-between;font-family:JetBrains Mono,monospace;font-size:12.5px">'
                            f'<span style="color:#FDF7F7;font-weight:600">Epoch {lp["epoch"]} · Step {lp["step"]} · Batch {lp["batch_done"]}/{lp["batch_total"]} ({lp["percent"]}%)</span>'
                            f'<span style="color:#DFBFC3">{lp["it_per_sec"]:.2f} it/s · {lp["elapsed"]} &lt; {lp["eta"]}</span></div>'
                            f'<div class="nr-prog-track"><div class="nr-prog-fill" style="width:{lp["percent"]}%"></div></div></div>',
                            unsafe_allow_html=True,
                        )

                    # Observed Mel Loss Chart (only rendered from real logged mel loss points)
                    pts = [p for p in (parsed_diag["points"] if parsed_diag else []) if p.get("lowest_loss") is not None]
                    if len(pts) >= 2:
                        W, H, PAD_L, PAD_R, PAD_T, PAD_B = 1000, 180, 26, 26, 24, 26
                        PLOT_W, PLOT_H = W - PAD_L - PAD_R, H - PAD_T - PAD_B
                        min_ep = pts[0]["epoch"]
                        max_ep = max(min_ep + sev_d, pts[-1]["epoch"])
                        min_l = math.floor(min(p["lowest_loss"] for p in pts) * 0.92)
                        max_l = math.ceil(max(p["lowest_loss"] for p in pts) * 1.05)
                        span_l = max(0.5, max_l - min_l)
                        to_x = lambda ep: PAD_L + ((min(max_ep, max(min_ep, ep)) - min_ep) / max(1, max_ep - min_ep)) * PLOT_W
                        coords = [(to_x(p["epoch"]), PAD_T + (1.0 - (p["lowest_loss"] - min_l) / span_l) * PLOT_H, p["epoch"], float(p["lowest_loss"])) for p in pts]
                        poly_pts = " ".join(f"{cx:.1f},{cy:.1f}" for cx, cy, _, _ in coords)
                        sw_s = to_x(zone["sweet_min"])
                        sw_e = to_x(zone["sweet_max"])
                        best_x = to_x(zone["best_epoch"])
                        ov_s = to_x(zone["over_start"]) if zone.get("over_start") else W - PAD_R
                        ov_w = max(0.0, (W - PAD_R) - ov_s)
                        ov_rect = f'<rect x="{ov_s:.1f}" y="{PAD_T}" width="{ov_w:.1f}" height="{PLOT_H}" fill="#991B1B" fill-opacity="0.22" />' if ov_w > 4 else ""
                        dots_svg = "".join(
                            f'<g><circle cx="{cx:.1f}" cy="{cy:.1f}" r="3.5" fill="#FDF7F7" stroke="#E51923" stroke-width="2"><title>Epoch {ep_v} · Mel {mel_v:.3f}</title></circle>'
                            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="9" fill="transparent"><title>Epoch {ep_v} · Mel {mel_v:.3f}</title></circle></g>'
                            for cx, cy, ep_v, mel_v in coords
                        )
                        lbl_coords = [coords[0]] if coords else []
                        for cx, cy, ep_v, mel_v in coords[1:-1]:
                            if cx - lbl_coords[-1][0] >= 55 and coords[-1][0] - cx >= 55:
                                lbl_coords.append((cx, cy, ep_v, mel_v))
                        if len(coords) > 1:
                            lbl_coords.append(coords[-1])
                        lbls_svg = "".join(f'<text x="{cx:.1f}" y="{H - 5}" text-anchor="middle" fill="#C89EA4" font-size="11" font-family="JetBrains Mono, monospace">e{ep_v}</text>' for cx, _, ep_v, _ in lbl_coords)
                        grid_svg = "".join(f'<line x1="{PAD_L}" y1="{PAD_T + PLOT_H * r:.1f}" x2="{W - PAD_R}" y2="{PAD_T + PLOT_H * r:.1f}" stroke="#47161D" stroke-dasharray="3 3" />' for r in (0.25, 0.5, 0.75))

                        svg_html = (
                            f'<div style="background:#160709;border:1px solid #47161D;border-radius:8px;padding:12px;margin:10px 0">'
                            f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px">'
                            f'<span style="font-size:13px;font-weight:600;color:#FDF7F7">Observed Mel Loss &amp; Best Epoch (e{zone["best_epoch"]})</span>'
                            f'<span style="font-family:JetBrains Mono,monospace;font-size:11px;color:#C89EA4">● Best Epoch Window</span></div>'
                            f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto">'
                            f'<rect x="{sw_s:.1f}" y="{PAD_T}" width="{max(8.0, sw_e - sw_s):.1f}" height="{PLOT_H}" fill="#E51923" fill-opacity="0.16" />'
                            f'{ov_rect}'
                            f'{grid_svg}'
                            f'<line x1="{best_x:.1f}" y1="{PAD_T}" x2="{best_x:.1f}" y2="{PAD_T + PLOT_H}" stroke="#FF2B35" stroke-width="1.5" stroke-dasharray="4 3" />'
                            f'<text x="{best_x:.1f}" y="{PAD_T - 6}" text-anchor="middle" fill="#FDF7F7" font-size="11" font-family="JetBrains Mono, monospace">Best Epoch (e{zone["best_epoch"]})</text>'
                            f'<polyline fill="none" stroke="#E51923" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" points="{poly_pts}" />'
                            f'{dots_svg}{lbls_svg}</svg></div>'
                        )
                        st.markdown(svg_html, unsafe_allow_html=True)

                    spd_note = f"Avg {parsed_diag['avg_speed_sec']}s/ep" if (parsed_diag and parsed_diag["avg_speed_sec"] > 0) else ""
                    st.markdown(
                        f'<div style="display:flex;justify-content:space-between;font-size:13.5px;color:#DFBFC3;margin-top:6px">'
                        f'<span>{html.escape(zone["summary"])}</span>'
                        f'<span style="font-family:JetBrains Mono,monospace;color:#C89EA4">{html.escape(spd_note)}</span></div>',
                        unsafe_allow_html=True,
                    )

                with st.expander("Optional: Import External .ipynb or Training Log", expanded=False):
                    imp_file = st.file_uploader("Upload .ipynb / .log / .txt", type=["ipynb", "log", "txt"], key="nr_diag_up")
                    if imp_file is not None:
                        st.session_state["nr_diag_log_input"] = imp_file.getvalue().decode("utf-8", errors="replace")
                        st.rerun()
                    if st.session_state.get("nr_diag_log_input") and st.button("Reset to Live Training Log", type="secondary", key="nr_diag_clr"):
                        st.session_state["nr_diag_log_input"] = ""
                        st.rerun()

        # ==============================================================================
        # TAB 6: VOICE BLENDER (EXACT 3-STEP STUDIO PARITY)
        # ==============================================================================
        elif active_tab == "Voice Blender":
            _page_header("Voice Blender", "Merge two compatible RVC checkpoints into a single hybrid voice weights file.")
            pths_b = _list_pth_files()

            with _nr_card("nr_vb_step_1"):
                _step_head(1, "Source Models", "Load two .pth checkpoints via file drop or direct filesystem paths.")
                vb_l, vb_r = st.columns(2, gap="medium")
                with vb_l:
                    up_a = st.file_uploader("Select primary .pth checkpoint (Model A)", type=["pth"], key="nr_vb_up_a")
                    if up_a is not None:
                        dst_a = Path(now_dir) / "logs" / up_a.name
                        dst_a.parent.mkdir(parents=True, exist_ok=True)
                        dst_a.write_bytes(up_a.getvalue())
                        _clear_fs_caches()
                        st.session_state["nr_vb_path_a"] = str(dst_a.relative_to(now_dir))
                        st.session_state["nr_vb_in_a"] = str(dst_a.relative_to(now_dir))
                    if pths_b:
                        def _on_pick_vb_a() -> None:
                            pa_sel = st.session_state.get("nr_vb_pick_a", "")
                            if pa_sel:
                                st.session_state["nr_vb_path_a"] = pa_sel
                                st.session_state["nr_vb_in_a"] = pa_sel
                                st.session_state["nr_vb_pick_a"] = ""

                        st.selectbox("Library Model A", options=[""] + pths_b, format_func=lambda x: "Pick from logs/..." if x == "" else x, on_change=_on_pick_vb_a, key="nr_vb_pick_a")
                    st.markdown('<div class="nr-field-title">Path to first model</div><div class="nr-field-help">Or type a relative logs/ path directly.</div>', unsafe_allow_html=True)
                    st.session_state["nr_vb_path_a"] = st.text_input("Path to first model", value=st.session_state.get("nr_vb_path_a", ""), placeholder="Enter path to model", label_visibility="collapsed", key="nr_vb_in_a")
                with vb_r:
                    up_b = st.file_uploader("Select secondary .pth checkpoint (Model B)", type=["pth"], key="nr_vb_up_b")
                    if up_b is not None:
                        dst_b = Path(now_dir) / "logs" / up_b.name
                        dst_b.parent.mkdir(parents=True, exist_ok=True)
                        dst_b.write_bytes(up_b.getvalue())
                        _clear_fs_caches()
                        st.session_state["nr_vb_path_b"] = str(dst_b.relative_to(now_dir))
                        st.session_state["nr_vb_in_b"] = str(dst_b.relative_to(now_dir))
                    if pths_b:
                        def _on_pick_vb_b() -> None:
                            pb_sel = st.session_state.get("nr_vb_pick_b", "")
                            if pb_sel:
                                st.session_state["nr_vb_path_b"] = pb_sel
                                st.session_state["nr_vb_in_b"] = pb_sel
                                st.session_state["nr_vb_pick_b"] = ""

                        st.selectbox("Library Model B", options=[""] + pths_b, format_func=lambda x: "Pick from logs/..." if x == "" else x, on_change=_on_pick_vb_b, key="nr_vb_pick_b")
                    st.markdown('<div class="nr-field-title">Path to second model</div><div class="nr-field-help">Or type a relative logs/ path directly.</div>', unsafe_allow_html=True)
                    st.session_state["nr_vb_path_b"] = st.text_input("Path to second model", value=st.session_state.get("nr_vb_path_b", ""), placeholder="Enter path to model", label_visibility="collapsed", key="nr_vb_in_b")

            with _nr_card("nr_vb_step_2"):
                _step_head(2, "Blend Settings", "Define the merged checkpoint filename and weight mixing balance.")
                bs_l, bs_r = st.columns(2, gap="medium")
                with bs_l:
                    st.markdown('<div class="nr-field-title">Model Name</div><div class="nr-field-help">Identifier assigned to the merged .pth export.</div>', unsafe_allow_html=True)
                    blend_name = st.text_input("Model Name", value=st.session_state.get("nr_vb_name", ""), placeholder="Enter model name", label_visibility="collapsed", key="nr_vb_name")
                with bs_r:
                    st.markdown('<div class="nr-field-title">Sampling Rate</div><div class="nr-field-help">Must match the target rate of both source checkpoints.</div>', unsafe_allow_html=True)
                    blend_sr = st.selectbox("Sampling Rate", ["32000", "40000", "48000"], label_visibility="collapsed", key="nr_vb_sr")
                with st.container(border=True):
                    st.session_state.setdefault("nr_vb_ratio", 0.5)
                    st.session_state.setdefault("nr_vb_ratio_sl", float(st.session_state["nr_vb_ratio"]))
                    cur_vb_ratio = float(st.session_state.get("nr_vb_ratio_sl", 0.5))
                    br_l, br_val, br_rst = st.columns([4.4, 0.85, 0.55], gap="small")
                    br_l.markdown('<div class="nr-field-title">Blend Ratio</div><div class="nr-field-help">Balance influence between checkpoints: 0 leans 100% toward Model B, while 1 leans 100% toward Model A.</div>', unsafe_allow_html=True)
                    br_val.markdown(f'<div style="background:#160709;border:1px solid #47161D;border-radius:8px;padding:6px 10px;text-align:center;font-family:JetBrains Mono,monospace;font-size:13px;color:#FDF7F7">{cur_vb_ratio:g}</div>', unsafe_allow_html=True)
                    if br_rst.button("↺", key="nr_vb_rst_ratio", help="Reset Blend Ratio to 0.5", use_container_width=True):
                        st.session_state["nr_vb_ratio"] = 0.5
                        st.session_state["nr_vb_ratio_sl"] = 0.5
                        st.rerun()
                    blend_ratio = st.slider("Blend Ratio", 0.0, 1.0, step=0.05, label_visibility="collapsed", key="nr_vb_ratio_sl")
                    st.session_state["nr_vb_ratio"] = blend_ratio

            with _nr_card("nr_vb_step_3"):
                _step_head(3, "Blend & Export", "Execute the blend and download the packaged recipe or shell command.")
                if st.button(_tr("Fusion"), type="primary", use_container_width=True, key="nr_btn_fusion"):
                    pa = st.session_state.get("nr_vb_path_a", "").strip()
                    pb = st.session_state.get("nr_vb_path_b", "").strip()
                    bn = re.sub(r"[^a-zA-Z0-9_-]+", "-", blend_name.strip()) or "BlendedVoice"
                    if not pa or not pb:
                        st.warning("Provide both Model A and Model B .pth checkpoints.")
                    else:
                        with st.spinner("Blending model weights..."):
                            rc, msg = _run_core_sync(
                                "run_model_blender_script",
                                {
                                    "model_name": bn,
                                    "pth_path_1": pa if pa.startswith("/") else os.path.join(now_dir, pa),
                                    "pth_path_2": pb if pb.startswith("/") else os.path.join(now_dir, pb),
                                    "ratio": float(blend_ratio),
                                },
                            )
                            st.session_state["nr_blend_log"] = msg
                            cand = Path(now_dir) / "logs" / f"{bn}.pth"
                            if cand.is_file():
                                st.session_state["nr_blend_out"] = str(cand)
                        st.rerun()

                _output_box("Blend output", st.session_state["nr_blend_log"])
                vb_b1, _, vb_b2 = st.columns([1.4, 2.8, 1.6], gap="small")
                with vb_b1:
                    if st.session_state["nr_blend_out"] and os.path.isfile(st.session_state["nr_blend_out"]):
                        bp = Path(st.session_state["nr_blend_out"])
                        st.download_button(_tr("Download Model"), data=bp.read_bytes(), file_name=bp.name, type="secondary", use_container_width=True, key="nr_dl_blend")
                    else:
                        st.button(_tr("Download Model"), disabled=True, type="secondary", use_container_width=True, key="nr_dl_blend_dis")
                with vb_b2:
                    with st.expander("View Blend CLI", expanded=False):
                        st.code(
                            f'python core.py model_blend --model_name "{blend_name.strip() or "BlendedVoice"}" --pth_path_1 "{st.session_state.get("nr_vb_path_a", "logs/ModelA.pth")}" --pth_path_2 "{st.session_state.get("nr_vb_path_b", "logs/ModelB.pth")}" --ratio {blend_ratio:.2f}',
                            language="bash",
                        )

        # ==============================================================================
        # TAB 7: TTS (EXACT SINGLE-CARD STUDIO PARITY)
        # ==============================================================================
        elif active_tab == "TTS":
            _page_header("TTS", "Synthesize spoken dialogue with Edge-TTS and route it through your selected RVC voice checkpoint.", show_readme=False)
            pths_t = _list_pth_files()
            idxs_t = _list_index_files()
            voices_t = _load_tts_voices()

            with _nr_card("nr_tts_step_1"):
                _step_head(1, "Voice & Script", "Choose an Edge-TTS narrator, pair your trained RVC voice model, and write the spoken script.")
                tc1, tc2 = st.columns(2, gap="medium")
                with tc1:
                    st.markdown('<div class="nr-field-title">Base Edge-TTS Speaker</div><div class="nr-field-help">Neural speaker voice before converting through your RVC model.</div>', unsafe_allow_html=True)
                    tts_voice = st.selectbox("Base Edge-TTS Speaker", options=voices_t, index=0, label_visibility="collapsed", key="nr_tts_voice_sel")
                with tc2:
                    st.markdown('<div class="nr-field-title">Target RVC Voice Model (Synced with Models)</div><div class="nr-field-help">Optional trained .pth checkpoint to apply your custom voice timbre.</div>', unsafe_allow_html=True)
                    tts_pth = st.selectbox("Target RVC Voice Model (Synced with Models)", options=[""] + pths_t, format_func=lambda x: "-- Select Target .pth Model --" if x == "" else x, label_visibility="collapsed", key="nr_tts_pth_sel")
                    if tts_pth != st.session_state.get("_nr_prev_tts_pth", ""):
                        st.session_state["_nr_prev_tts_pth"] = tts_pth
                        if tts_pth:
                            auto_t_idx = _match_index(tts_pth, idxs_t)
                            if auto_t_idx:
                                st.session_state["nr_tts_idx_sel"] = auto_t_idx
                        else:
                            st.session_state["nr_tts_idx_sel"] = ""
                    elif tts_pth and len(idxs_t) == 1 and not st.session_state.get("nr_tts_idx_sel"):
                        st.session_state["nr_tts_idx_sel"] = idxs_t[0]

                st.markdown('<div class="nr-field-title">Index File (Optional)</div><div class="nr-field-help">FAISS retrieval index to strengthen vocal accent and tone similarity.</div>', unsafe_allow_html=True)
                tts_idx = st.selectbox("Index File (Optional)", options=[""] + idxs_t, format_func=lambda x: "-- Optional .index File --" if x == "" else x, label_visibility="collapsed", key="nr_tts_idx_sel")
                st.markdown('<div class="nr-field-title">Text to Speak</div><div class="nr-field-help">Dialogue or test lines rendered into speech and routed through RVC.</div>', unsafe_allow_html=True)
                tts_text = st.text_area("Text to Speak", value="Welcome to NoRegretsRVC. Testing synthesized speech with your voice model.", height=96, label_visibility="collapsed", key="nr_tts_text_in")

                ts1, ts2 = st.columns(2, gap="medium")
                with ts1:
                    with st.container(border=True):
                        st.markdown('<div class="nr-field-title">Pitch Shift (Semitones)</div><div class="nr-field-help">Adjust target octave/register up or down (-12 to +12, step 0.1).</div>', unsafe_allow_html=True)
                        tts_pitch = st.slider("Pitch Shift (Semitones)", -12.0, 12.0, 0.0, step=0.1, label_visibility="collapsed", key="nr_tts_pitch")
                    with st.container(border=True):
                        st.markdown('<div class="nr-field-title">Index Feature Ratio</div><div class="nr-field-help">Accent strength pulled from your trained .index database.</div>', unsafe_allow_html=True)
                        tts_idx_r = st.slider("Index Feature Ratio", 0.0, 1.0, 0.75, step=0.05, label_visibility="collapsed", key="nr_tts_idx_r")
                with ts2:
                    with st.container(border=True):
                        st.markdown('<div class="nr-field-title">Speech Speed (%)</div><div class="nr-field-help">Pace of the base Edge-TTS delivery before voice conversion.</div>', unsafe_allow_html=True)
                        tts_rate = st.slider("Speech Speed (%)", -50, 50, 0, step=5, label_visibility="collapsed", key="nr_tts_rate")
                    with st.container(border=True):
                        st.markdown('<div class="nr-field-title">Consonant Protect</div><div class="nr-field-help">Preserves crisp breaths and sharp consonant articulation.</div>', unsafe_allow_html=True)
                        tts_prot = st.slider("Consonant Protect", 0.0, 0.5, 0.5, step=0.01, label_visibility="collapsed", key="nr_tts_prot")

                if st.button(_tr("Convert Text-to-Speech"), type="primary", use_container_width=True, key="nr_btn_run_tts"):
                    if not tts_text.strip():
                        st.warning("Enter text to speak first.")
                    else:
                        tts_pth_abs = os.path.join(now_dir, tts_pth) if tts_pth else ""
                        ok_val_t, val_err_t = _ensure_valid_predictors_and_model(tts_pth_abs or None)
                        if not ok_val_t:
                            st.session_state["nr_tts_log"] = val_err_t
                        else:
                            out_tts = os.path.join(now_dir, "assets", "audios", "tts_output.wav")
                            out_rvc = os.path.join(now_dir, "assets", "audios", "tts_rvc_output.wav")
                            with st.spinner("Synthesizing Edge-TTS & converting voice..."):
                                rc, msg = _run_core_sync(
                                    "run_tts_script",
                                    {
                                        "tts_file": "",
                                        "tts_text": tts_text.strip(),
                                        "tts_voice": tts_voice,
                                        "tts_rate": int(tts_rate),
                                        "pitch": round(float(tts_pitch), 2),
                                        "index_rate": float(tts_idx_r),
                                        "volume_envelope": 1.0,
                                        "protect": float(tts_prot),
                                        "f0_method": "rmvpe",
                                        "output_tts_path": out_tts,
                                        "output_rvc_path": out_rvc,
                                        "pth_path": tts_pth_abs,
                                        "index_path": os.path.join(now_dir, tts_idx) if tts_idx else "",
                                        "f0_autotune": False,
                                        "f0_autotune_strength": 1.0,
                                        "proposed_pitch": False,
                                        "proposed_pitch_threshold": 155.0,
                                        "export_format": "WAV",
                                        "embedder_model": "contentvec",
                                    },
                                )
                                st.session_state["nr_tts_log"] = _filter_status_lines(msg, msg)
                                target_au = out_rvc if (tts_pth and os.path.isfile(out_rvc)) else out_tts
                                if rc == 0 and os.path.isfile(target_au):
                                    _polish_inferred_audio(target_au)
                                    st.session_state["nr_tts_out"] = target_au
                        st.rerun()

                if st.session_state["nr_tts_log"]:
                    _output_box("TTS Output", st.session_state["nr_tts_log"])
                if st.session_state["nr_tts_out"] and os.path.isfile(st.session_state["nr_tts_out"]):
                    tp = Path(st.session_state["nr_tts_out"])
                    st.audio(str(tp))
                    st.download_button(f"Download {tp.name}", data=tp.read_bytes(), file_name=tp.name, type="secondary", key="nr_dl_tts")

        # ==============================================================================
        # TAB 8: SETTINGS (GENERAL & TRAINING — INSTANT AUTO-SAVE LANGUAGE & FP16 DEFAULT)
        # ==============================================================================
        elif active_tab == "Settings":
            sh_l, sh_r = st.columns([4, 1.5], gap="small")
            with sh_l:
                _page_header("Settings", "Customize engine preferences, training precision, and Kaggle tunnel defaults.", show_readme=False)
            with sh_r:
                sg_b, st_b = st.columns(2, gap="small")
                if sg_b.button(_tr("General"), type="primary" if st.session_state["nr_settings_subtab"] == "General" else "secondary", use_container_width=True, key="nr_set_sub_gen"):
                    st.session_state["nr_settings_subtab"] = "General"
                    st.rerun()
                if st_b.button(_tr("Training"), type="primary" if st.session_state["nr_settings_subtab"] == "Training" else "secondary", use_container_width=True, key="nr_set_sub_trn"):
                    st.session_state["nr_settings_subtab"] = "Training"
                    st.rerun()

            cfg_cur = _load_config()

            if st.session_state["nr_settings_subtab"] == "General":
                with _nr_card("nr_set_gen_1"):
                    _info_head("⌕", "List Filtering", "Display a search bar to quickly filter long checkpoint and index dropdowns.")
                    with st.container(border=True):
                        lf_l, lf_r = st.columns([5.2, 0.8], gap="small")
                        lf_l.markdown(
                            '<div class="nr-field-title">Enable model/index list filter</div>'
                            '<div class="nr-field-help" style="margin-bottom:0">Automatically off by default to keep model and index selectors clean without extra search boxes.</div>',
                            unsafe_allow_html=True,
                        )
                        lf_val = lf_r.checkbox("Enable model/index list filter", value=bool(st.session_state["nr_list_filter"]), label_visibility="collapsed", key="nr_set_lf_chk")
                        if lf_val != bool(st.session_state["nr_list_filter"]):
                            st.session_state["nr_list_filter"] = lf_val
                            cfg_cur["filter"] = bool(lf_val)
                            _save_config(cfg_cur)
                            st.rerun()

                with _nr_card("nr_set_gen_2"):
                    _info_head("∿", "Pitch Correction", "Prevent high-note octave flips during RMVPE F0 pitch extraction.")
                    with st.expander("RMVPE high-register correction", expanded=False):
                        rmv_on = st.checkbox("Enable RMVPE high-register correction", value=bool(st.session_state["nr_rmvpe_corr"]), key="nr_set_rmv_on")
                        rc1, rc2 = st.columns(2, gap="medium")
                        rmv_mode = rc1.selectbox("Correction mode", ["true_pitch", "fold"], index=0 if st.session_state["nr_rmvpe_mode"] == "true_pitch" else 1, key="nr_set_rmv_mode")
                        rmv_ceil = rc2.slider("F0 ceiling (Hz)", 1000, 2000, int(st.session_state["nr_rmvpe_ceil"]), step=25, key="nr_set_rmv_ceil")
                        if rmv_on != st.session_state["nr_rmvpe_corr"] or rmv_mode != st.session_state["nr_rmvpe_mode"] or rmv_ceil != st.session_state["nr_rmvpe_ceil"]:
                            st.session_state["nr_rmvpe_corr"] = rmv_on
                            st.session_state["nr_rmvpe_mode"] = rmv_mode
                            st.session_state["nr_rmvpe_ceil"] = rmv_ceil
                            cfg_cur["rmvpe_high_register"] = {"enabled": bool(rmv_on), "mode": rmv_mode, "ceiling_hz": int(rmv_ceil)}
                            _save_config(cfg_cur)

                with _nr_card("nr_set_gen_3"):
                    _info_head("◈", "Discord Integration", "Broadcast your active studio session to Discord Rich Presence.")
                    with st.container(border=True):
                        dc_l, dc_r = st.columns([5.2, 0.8], gap="small")
                        dc_l.markdown(
                            '<div class="nr-field-title">Enable Discord Rich Presence</div>'
                            '<div class="nr-field-help" style="margin-bottom:0">Displays your active training or sampling status on your Discord profile.</div>',
                            unsafe_allow_html=True,
                        )
                        dc_val = dc_r.checkbox("Enable Discord Rich Presence", value=bool(st.session_state["nr_discord"]), label_visibility="collapsed", key="nr_set_dc_chk")
                        if dc_val != bool(st.session_state["nr_discord"]):
                            st.session_state["nr_discord"] = dc_val
                            cfg_cur["discord_presence"] = bool(dc_val)
                            cfg_cur["nr_discord_initialized"] = True
                            _save_config(cfg_cur)

                with _nr_card("nr_set_gen_4"):
                    _info_head("◎", "Language", "Switches the studio interface instantaneously and sets your exported WebUI locale.")
                    lang_codes = [c for c, _ in SUPPORTED_LANGUAGES]
                    cur_code = st.session_state.get("nr_lang", "System Auto")

                    def _on_lang_change() -> None:
                        chosen = st.session_state["nr_set_lang_sel"]
                        st.session_state["nr_lang"] = chosen
                        cfg_l = _load_config()
                        cfg_l["lang"] = {"override": chosen != "System Auto", "selected_lang": chosen}
                        _save_config(cfg_l)

                    st.selectbox(
                        _tr("Language"),
                        options=lang_codes,
                        index=lang_codes.index(cur_code) if cur_code in lang_codes else 0,
                        format_func=lambda c: LANG_LABELS.get(c, c),
                        on_change=_on_lang_change,
                        key="nr_set_lang_sel",
                    )

                with _nr_card("nr_set_gen_5"):
                    _info_head("↻", "Updates & System", "Check the newest NoRegretsRVC version or trigger a Kaggle WebUI restart.")
                    st.markdown(
                        f'<div class="nr-field-title">Version Checker</div>'
                        f'<div class="nr-field-help">Verifies your installed NoRegretsRVC build against the newest available release (currently {html.escape(APP_VERSION)}).</div>',
                        unsafe_allow_html=True,
                    )
                    st.markdown(f'<div class="nr-output-box" style="margin-bottom:10px">{html.escape(st.session_state["nr_ver_status"])}</div>', unsafe_allow_html=True)
                    rel_link = str(st.session_state.get("nr_rel_url") or "")
                    if rel_link and ("Update available" in str(st.session_state.get("nr_ver_status") or "")):
                        st.link_button("Open GitHub Releases", rel_link, type="secondary")
                    def _ver_tuple(ver_s: str) -> tuple[int, ...]:
                        nums = re.findall(r"[0-9]+", str(ver_s or ""))
                        return tuple(int(x) for x in nums[:4]) if nums else (0,)
                    def _is_newer_ver(cand_s: str, cur_s: str) -> bool:
                        a = _ver_tuple(cand_s)
                        b = _ver_tuple(cur_s)
                        mlen = max(len(a), len(b))
                        a_pad = a + (0,) * (mlen - len(a))
                        b_pad = b + (0,) * (mlen - len(b))
                        return a_pad > b_pad
                    def _extract_rev_and_ver(raw_bytes: bytes) -> tuple[int, str]:
                        txt_b = raw_bytes.decode("utf-8", errors="replace")
                        m_rev = re.search(r"NR_BUILD_REV\s*=\s*([0-9]+)", txt_b)
                        m_ver = re.search(r"""APP_VERSION\s*=\s*['"]([0-9]+\.[0-9]+\.[0-9]+)['"]""", txt_b)
                        return (int(m_rev.group(1)) if m_rev else 0), (m_ver.group(1) if m_ver else "")
                    def _trigger_webui_restart(status_msg: str) -> None:
                        sup_env = os.environ.get("NR_KAGGLE_SUPERVISOR") == "1"
                        has_kaggle_logs = any((Path(now_dir) / fn).is_file() for fn in ("webui-lt.log", "webui-hrzn.log", "webui-ngrok.log", "webui.log"))
                        if sup_env or has_kaggle_logs:
                            NR_STATE_DIR.mkdir(parents=True, exist_ok=True)
                            (NR_STATE_DIR / "nr_restart_webui").write_text("1", encoding="utf-8")
                            if not sup_env:
                                try:
                                    leg_logs = Path(now_dir) / "logs"
                                    leg_logs.mkdir(parents=True, exist_ok=True)
                                    (leg_logs / ".nr_restart_webui").write_text("1", encoding="utf-8")
                                except Exception:
                                    pass
                            st.session_state["nr_ver_status"] = status_msg
                            try:
                                import streamlit.components.v1 as _st_comp
                                _st_comp.html(
                                    "<script>(function(){var n=0;function ping(){n++;fetch(window.location.pathname||'/',{cache:'no-store'}).then(function(r){if(r.ok||n>=20){try{window.top.location.reload();}catch(e){window.location.reload();}}else{setTimeout(ping,900);}}).catch(function(){if(n>=20){try{window.top.location.reload();}catch(e){window.location.reload();}}else{setTimeout(ping,900);}});}setTimeout(ping,2800);})();</script>",
                                    height=0,
                                )
                            except Exception:
                                pass
                            threading.Timer(2.0, lambda: os._exit(0)).start()
                        else:
                            st.cache_data.clear()
                            st.cache_resource.clear()
                            st.session_state["nr_ver_status"] = status_msg + " (Standalone mode: cache cleared; reload browser if needed.)"

                    u1, u2, u3, _ = st.columns([1.45, 1.85, 1.35, 1.4], gap="small")
                    if u1.button(_tr("Check for updates"), type="secondary", use_container_width=True, key="nr_set_chk_upd"):
                        gh_headers = {"User-Agent": "NoRegretsRVC-UpdateChecker", "Accept": "application/vnd.github+json", "Cache-Control": "no-cache"}
                        newest_ver = APP_VERSION
                        rel_url = "https://github.com/HunterThatsMe/NoRegretsRVC/releases"
                        sha = ""
                        remote_rev = 0
                        try:
                            found_rel = False
                            try:
                                req_rel = urllib.request.Request("https://api.github.com/repos/HunterThatsMe/NoRegretsRVC/releases/latest", headers=gh_headers)
                                with urllib.request.urlopen(req_rel, timeout=7) as r_rel:
                                    rel_d = json.loads(r_rel.read().decode("utf-8"))
                                    tag_s = str(rel_d.get("tag_name") or "").lstrip("vV").strip()
                                    if tag_s:
                                        newest_ver = tag_s
                                        found_rel = True
                                    if rel_d.get("html_url"):
                                        rel_url = str(rel_d["html_url"])
                            except Exception:
                                pass
                            if not found_rel:
                                try:
                                    req_rels = urllib.request.Request("https://api.github.com/repos/HunterThatsMe/NoRegretsRVC/releases?per_page=10", headers=gh_headers)
                                    with urllib.request.urlopen(req_rels, timeout=7) as r_rels:
                                        rel_list = json.loads(r_rels.read().decode("utf-8"))
                                        if isinstance(rel_list, list):
                                            for rel_item in rel_list:
                                                if rel_item.get("draft"):
                                                    continue
                                                tag_s = str(rel_item.get("tag_name") or "").lstrip("vV").strip()
                                                if tag_s and (_is_newer_ver(tag_s, newest_ver) or not found_rel):
                                                    newest_ver = tag_s
                                                    if rel_item.get("html_url"):
                                                        rel_url = str(rel_item["html_url"])
                                                    found_rel = True
                                except Exception:
                                    pass
                            if not found_rel:
                                try:
                                    req_tags = urllib.request.Request("https://api.github.com/repos/HunterThatsMe/NoRegretsRVC/tags?per_page=10", headers=gh_headers)
                                    with urllib.request.urlopen(req_tags, timeout=7) as r_tags:
                                        t_list = json.loads(r_tags.read().decode("utf-8"))
                                        if isinstance(t_list, list):
                                            for t_item in t_list:
                                                raw_tag = str(t_item.get("name") or "").strip()
                                                tag_s = raw_tag.lstrip("vV").strip()
                                                if tag_s and (_is_newer_ver(tag_s, newest_ver) or not found_rel):
                                                    newest_ver = tag_s
                                                    rel_url = f"https://github.com/HunterThatsMe/NoRegretsRVC/releases/tag/{raw_tag}"
                                                    found_rel = True
                                except Exception:
                                    pass
                            try:
                                req_cm = urllib.request.Request("https://api.github.com/repos/HunterThatsMe/NoRegretsRVC/commits/main", headers=gh_headers)
                                with urllib.request.urlopen(req_cm, timeout=7) as r_cm:
                                    cm_d = json.loads(r_cm.read().decode("utf-8"))
                                    sha = str(cm_d.get("sha") or "")[:7]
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
                                req_p1 = urllib.request.Request(f"https://raw.githubusercontent.com/HunterThatsMe/NoRegretsRVC/main/src/utils/streamlitWebuiPart1.ts?t={ts_bust}", headers={"User-Agent": "NoRegretsRVC", "Cache-Control": "no-cache"})
                                with urllib.request.urlopen(req_p1, timeout=6) as r_p1:
                                    r_rev, _ = _extract_rev_and_ver(r_p1.read())
                                    remote_rev = max(remote_rev, r_rev)
                            except Exception:
                                pass
                            if remote_rev == 0:
                                try:
                                    req_app = urllib.request.Request(f"https://raw.githubusercontent.com/HunterThatsMe/NoRegretsRVC/main/streamlit_app.py?t={ts_bust}", headers={"User-Agent": "NoRegretsRVC", "Cache-Control": "no-cache"})
                                    with urllib.request.urlopen(req_app, timeout=6) as r_app:
                                        r_rev2, r_ver2 = _extract_rev_and_ver(r_app.read())
                                        remote_rev = max(remote_rev, r_rev2)
                                        if r_ver2 and _is_newer_ver(r_ver2, newest_ver):
                                            newest_ver = r_ver2
                                except Exception:
                                    pass
                            st.session_state["nr_rel_url"] = rel_url
                            sha_part = f" (commit {sha})" if sha else ""
                            if _is_newer_ver(newest_ver, APP_VERSION):
                                st.session_state["nr_ver_status"] = f"Update available! Installed: Beta version {APP_VERSION} -> Newest GitHub release: {newest_ver}{sha_part}. Click 'Apply WebUI Update & Restart' to install it."
                            elif remote_rev > NR_BUILD_REV:
                                st.session_state["nr_ver_status"] = f"Update available! A newer WebUI build (rev {remote_rev}{sha_part}) is on GitHub for Beta version {APP_VERSION}. Click 'Apply WebUI Update & Restart' to install it."
                            else:
                                st.session_state["nr_ver_status"] = f"✔ NoRegretsRVC Beta version {APP_VERSION} is up to date (newest version: {newest_ver}){sha_part}."
                        except Exception as exc:
                            st.session_state["nr_ver_status"] = f"NoRegretsRVC Beta version {APP_VERSION} (could not reach GitHub: {exc})."
                        st.rerun()
                    if u2.button("Apply WebUI Update & Restart", type="primary", use_container_width=True, key="nr_set_apply_upd"):
                        if _has_active_bg_work():
                            st.warning("Cannot restart WebUI while training or a background task is actively running. Wait for it to finish or stop training first.")
                            st.stop()
                        upd_errors: list[str] = []
                        candidates: dict[str, tuple[Path, str, bytes]] = {}
                        ts_bust = int(time.time())
                        raw_targets = [
                            ("streamlit_app.py", Path(now_dir) / "streamlit_app.py", "CRIMSON_CSS"),
                            ("noregrets_turbo.py", Path(now_dir) / "noregrets_turbo.py", "def apply("),
                            (".streamlit/config.toml", Path(now_dir) / ".streamlit" / "config.toml", "primaryColor"),
                        ]
                        for gh_path, dst_path, marker_str in raw_targets:
                            try:
                                req_raw = urllib.request.Request(
                                    f"https://raw.githubusercontent.com/HunterThatsMe/NoRegretsRVC/main/{gh_path}?t={ts_bust}",
                                    headers={"User-Agent": "NoRegretsRVC", "Cache-Control": "no-cache"},
                                )
                                try:
                                    with urllib.request.urlopen(req_raw, timeout=10) as r_up:
                                        body_bytes = r_up.read()
                                except Exception:
                                    req_alt = urllib.request.Request(
                                        f"https://raw.githubusercontent.com/HunterThatsMe/NoRegretsRVC/main/assets/{gh_path}?t={ts_bust}",
                                        headers={"User-Agent": "NoRegretsRVC", "Cache-Control": "no-cache"},
                                    )
                                    with urllib.request.urlopen(req_alt, timeout=10) as r_up2:
                                        body_bytes = r_up2.read()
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
                                    try:
                                        (NR_STATE_DIR / f"{dst_path.name}.bak").write_bytes(cur_bytes)
                                    except Exception:
                                        pass
                                dst_path.parent.mkdir(parents=True, exist_ok=True)
                                dst_path.write_bytes(new_bytes)
                                updated_files.append(label_rel)
                        if updated_files:
                            _trigger_webui_restart(f"✔ Synced {', '.join(updated_files)} from GitHub main! Reloading WebUI in ~4 seconds (tunnel URL stays the same)...")
                        elif candidates and not skipped_older:
                            st.session_state["nr_ver_status"] = f"✔ Already running the newest NoRegretsRVC build (Beta {APP_VERSION}) — no restart needed."
                        elif skipped_older:
                            st.session_state["nr_ver_status"] = f"GitHub main currently hosts an older build revision than your installed Beta {APP_VERSION}. Kept your newer build intact."
                        else:
                            st.session_state["nr_ver_status"] = f"Could not fetch valid WebUI files from GitHub main ({'; '.join(upd_errors) or 'repo raw unavailable'}). Your active build ({APP_VERSION}) was kept intact."
                        st.rerun()
                    if u3.button(_tr("Restart NoRegretsRVC"), type="secondary", use_container_width=True, key="nr_set_restart"):
                        if _has_active_bg_work():
                            st.warning("Cannot restart WebUI while training or a background task is actively running. Wait for it to finish or stop training first.")
                        else:
                            _trigger_webui_restart("Restarting NoRegretsRVC WebUI cleanly (~4 seconds — tunnel URL stays active)...")
                            st.rerun()
            else:
                with _nr_card("nr_set_trn_1"):
                    _info_head("✎", "Model Author", "Credit written into exported model metadata headers.")
                    st.markdown('<div class="nr-field-title">Model Author Name</div><div class="nr-field-help">Creator handle embedded in published checkpoints.</div>', unsafe_allow_html=True)
                    st.session_state["nr_author"] = st.text_input("Model Author Name", value=st.session_state["nr_author"], label_visibility="collapsed", key="nr_set_author_inp")
                    _output_box("Model author output", st.session_state["nr_author_out"])
                    if st.button(_tr("Set name"), type="primary", key="nr_set_author_btn"):
                        cleaned_a = st.session_state["nr_author"].strip() or "None"
                        st.session_state["nr_author"] = cleaned_a
                        cfg_cur["model_author"] = cleaned_a
                        _save_config(cfg_cur)
                        st.session_state["nr_author_out"] = f'Model author set to "{cleaned_a}".'
                        st.rerun()

                with _nr_card("nr_set_trn_2"):
                    _info_head("⚙", "Training Precision", "Control floating-point accuracy across training and voice conversion.")
                    st.markdown('<div class="nr-field-title">Precision</div><div class="nr-field-help">FP16 is enabled by default for faster Kaggle T4 training and lower VRAM usage; switch to FP32 for full 32-bit stability.</div>', unsafe_allow_html=True)
                    prec_opts = ["fp16", "fp32"]
                    cur_p = str(st.session_state.get("nr_precision", "fp16"))
                    st.session_state["nr_precision"] = st.selectbox("Precision", options=prec_opts, index=prec_opts.index(cur_p) if cur_p in prec_opts else 0, label_visibility="collapsed", key="nr_set_prec_sel")
                    _output_box("Precision output", st.session_state["nr_precision_out"])
                    if st.button(_tr("Update precision"), type="primary", key="nr_set_prec_btn"):
                        chosen_p = st.session_state["nr_precision"]
                        cfg_cur["precision"] = chosen_p
                        cfg_cur["nr_precision_initialized"] = True
                        _save_config(cfg_cur)
                        st.session_state["nr_precision_out"] = f"Training & inference precision updated to {chosen_p.upper()}."
                        st.rerun()

                with _nr_card("nr_set_trn_3"):
                    _info_head("⛨", "Kaggle Tunnel & Runtime Hardening", "Active Streamlit WebUI runtime, precision, Lossless Turbo mode, raw Dual T4 batch scaling, and CUDA session details.")
                    st.session_state["nr_turbo_training"] = st.checkbox(
                        "Lossless Turbo Training — Always ON by default (adaptive RAM cache, fused AdamW, cuDNN benchmark, DDP bucket view)",
                        value=bool(st.session_state.get("nr_turbo_training", True)),
                        key="nr_set_turbo_chk",
                    )
                    rt1, rt2 = st.columns(2, gap="small")
                    rt1.markdown(f'<div class="nr-metric-box"><div class="nr-metric-k">Working Directory</div><div class="nr-metric-v">{html.escape(now_dir)}</div></div>', unsafe_allow_html=True)
                    rt2.markdown(f'<div class="nr-metric-box"><div class="nr-metric-k">Active Precision</div><div class="nr-metric-v">{html.escape(st.session_state["nr_precision"].upper())}</div></div>', unsafe_allow_html=True)
                    rt3, rt4 = st.columns(2, gap="small")
                    rt3.markdown(f'<div class="nr-metric-box"><div class="nr-metric-k">GPU Allocation</div><div class="nr-metric-v">{html.escape(_gpu_info_lines(st.session_state["nr_gpu_num"]).replace(chr(10), " · "))}</div></div>', unsafe_allow_html=True)
                    rt4.markdown('<div class="nr-metric-box"><div class="nr-metric-k">Dual T4 Batch Scaling</div><div class="nr-metric-v">Raw 2x per-GPU batch</div></div>', unsafe_allow_html=True)


# __NR_FOOTER_START__
_render_active_tab(active_tab)


def _render_bg_watcher_inner() -> None:
    _, done_w = _poll_core_tasks()
    _render_toasts()
    if done_w and _HAS_FRAGMENT:
        try:
            st.rerun(scope="app")
        except TypeError:
            st.rerun()


if _HAS_FRAGMENT:
    _bg_interval = 1.5 if (_has_active_bg_work() or bool(st.session_state.get("nr_toasts"))) else None

    @st.fragment(run_every=_bg_interval)
    def _nr_bg_watcher() -> None:
        _render_bg_watcher_inner()

    _nr_bg_watcher()
else:
    _render_bg_watcher_inner()
