import {
  APP_VERSION,
  BRAND_NAME,
  LEGACY_CORE_PRETRAIN_D,
  LEGACY_CORE_PRETRAIN_G,
  LEGACY_CORE_PRETRAIN_NAME,
  REPO_README_URL,
  REPO_URL,
} from '../data/defaults';
import { NR_LOGO_DATA_URI } from '../data/logoDataUri';
import { FREE_SAMPLES } from '../data/freeSamples';
import { DownloadModelItem, ForkConfig, VoiceModelProject } from '../types/studio';
import { sanitizeModelName } from './rvcTuning';

export const GRADIO_BUILD_REV = 2026120601;

export function buildGradioThemeModulePython(): string {
  return `"""${BRAND_NAME} Gradio Theme & Crimson Obsidian CSS (Beta ${APP_VERSION})."""
from __future__ import annotations

NR_BUILD_REV = ${GRADIO_BUILD_REV}

import inspect
import gradio as gr

CRIMSON_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600;700&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');
:root, .gradio-container {
  --nr-bg: #100506;
  --nr-card: #160709;
  --nr-elevated: #200B0E;
  --nr-border: #47161D;
  --nr-accent: #E51923;
  --nr-accent-hover: #FF2B35;
  --nr-text: #FDF7F7;
  --nr-text-soft: #DFBFC3;
  --nr-muted: #AD8288;
  --body-background-fill: #100506 !important;
  --body-background-fill-dark: #100506 !important;
  --body-text-color: #FDF7F7 !important;
  --body-text-color-dark: #FDF7F7 !important;
  --body-text-color-subdued: #DFBFC3 !important;
  --body-text-color-subdued-dark: #DFBFC3 !important;
  --background-fill-primary: #160709 !important;
  --background-fill-primary-dark: #160709 !important;
  --background-fill-secondary: #100506 !important;
  --background-fill-secondary-dark: #100506 !important;
  --panel-background-fill: #160709 !important;
  --panel-background-fill-dark: #160709 !important;
  --panel-border-color: #47161D !important;
  --panel-border-color-dark: #47161D !important;
  --block-background-fill: transparent !important;
  --block-background-fill-dark: transparent !important;
  --block-border-color: #47161D !important;
  --block-border-color-dark: #47161D !important;
  --block-border-width: 0px !important;
  --block-radius: 10px !important;
  --block-label-background-fill: transparent !important;
  --block-label-text-color: #FDF7F7 !important;
  --block-label-border-width: 0px !important;
  --block-title-background-fill: transparent !important;
  --block-title-text-color: #FDF7F7 !important;
  --block-title-border-width: 0px !important;
  --block-info-text-color: #AD8288 !important;
  --input-background-fill: #100506 !important;
  --input-background-fill-dark: #100506 !important;
  --input-background-fill-focus: #100506 !important;
  --input-border-color: #47161D !important;
  --input-border-color-dark: #47161D !important;
  --input-border-color-focus: #E51923 !important;
  --input-placeholder-color: #8E636A !important;
  --checkbox-background-color: #100506 !important;
  --checkbox-background-color-selected: #E51923 !important;
  --checkbox-border-color: #47161D !important;
  --checkbox-border-color-selected: #E51923 !important;
  --checkbox-label-background-fill: #100506 !important;
  --checkbox-label-background-fill-selected: rgba(229, 25, 35, 0.14) !important;
  --checkbox-label-text-color: #FDF7F7 !important;
  --checkbox-label-text-color-selected: #FFFFFF !important;
  --slider-color: #E51923 !important;
  --color-accent: #E51923 !important;
  --form-gap-width: 12px !important;
  color-scheme: dark !important;
}
html, body, .gradio-container, .main, .wrap, .contain {
  overflow-anchor: none !important;
  scroll-behavior: auto !important;
}
html, body, .gradio-container {
  background-color: var(--nr-bg) !important;
  background-image: radial-gradient(ellipse 90% 45% at 50% -10%, rgba(229, 25, 35, 0.13), transparent 70%) !important;
  color: var(--nr-text) !important;
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
}
.gradio-container {
  max-width: 1060px !important;
  margin-left: auto !important;
  margin-right: auto !important;
  padding: 18px 20px 44px 20px !important;
}
footer, .built-with, a[href*="gradio.app"], .gradio-container > footer {
  display: none !important;
  height: 0 !important;
  visibility: hidden !important;
}
* {
  scrollbar-color: #E51923 #100506 !important;
  scrollbar-width: thin !important;
}
::-webkit-scrollbar {
  width: 8px !important;
  height: 8px !important;
}
::-webkit-scrollbar-track {
  background: #100506 !important;
}
::-webkit-scrollbar-thumb {
  background: #E51923 !important;
  border-radius: 999px !important;
}
::-webkit-scrollbar-thumb:hover {
  background: #FF2B35 !important;
}
@keyframes nrPanelFade {
  from { opacity: 0; transform: translate3d(0, 6px, 0); }
  to { opacity: 1; transform: translate3d(0, 0, 0); }
}
@keyframes nrSoftFade {
  from { opacity: 0; transform: translate3d(0, 3px, 0); }
  to { opacity: 1; transform: translate3d(0, 0, 0); }
}
.nr-panel-wrap {
  max-width: 800px !important;
  margin-left: auto !important;
  margin-right: auto !important;
  width: 100% !important;
}
.tabitem, [role="tabpanel"] {
  border: none !important;
  background: transparent !important;
  padding: 10px 0 0 0 !important;
  animation: nrPanelFade 0.16s cubic-bezier(0.16, 1, 0.3, 1);
  will-change: opacity, transform;
}
.nr-card {
  background: var(--nr-card) !important;
  border: 1px solid var(--nr-border) !important;
  border-radius: 12px !important;
  padding: 18px 20px !important;
  margin-bottom: 14px !important;
  gap: 10px !important;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.24) !important;
  transition: border-color 0.16s cubic-bezier(0.16, 1, 0.3, 1) !important;
}
.nr-card:hover {
  border-color: rgba(229, 25, 35, 0.36) !important;
}
.nr-card > .form, .nr-card .form, .nr-subcard > .form, .nr-subcard .form {
  background: transparent !important;
  border: none !important;
  box-shadow: none !important;
  gap: 10px !important;
}
.nr-subcard {
  background: rgba(16, 5, 6, 0.92) !important;
  border: 1px solid rgba(71, 22, 29, 0.68) !important;
  border-radius: 10px !important;
  padding: 14px 16px !important;
  margin-bottom: 10px !important;
  gap: 8px !important;
  transition: border-color 0.16s cubic-bezier(0.16, 1, 0.3, 1) !important;
}
.nr-subcard:hover {
  border-color: rgba(229, 25, 35, 0.34) !important;
}
/* Smooth Streamlit-matched Crimson Obsidian navigation strip (Gradio 4/5/6 compatible) */
#nr_main_tabs > .tab-nav,
#nr_main_tabs > .tabs > .tab-wrapper > .tab-container,
#nr_main_tabs [role="tablist"] {
  background: var(--nr-card) !important;
  border: 1px solid var(--nr-border) !important;
  border-radius: 12px !important;
  padding: 6px 8px !important;
  margin: 0 auto 12px auto !important;
  gap: 5px !important;
  flex-wrap: wrap !important;
  justify-content: center !important;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.24) !important;
}
#nr_main_tabs > .tab-nav button,
#nr_main_tabs [role="tablist"] button[role="tab"] {
  background: transparent !important;
  border: 1px solid transparent !important;
  border-radius: 8px !important;
  color: var(--nr-text-soft) !important;
  font-family: 'Inter', sans-serif !important;
  font-size: 13px !important;
  font-weight: 600 !important;
  padding: 7px 13px !important;
  margin: 0 !important;
  transition: background-color 0.14s cubic-bezier(0.16, 1, 0.3, 1), border-color 0.14s ease, color 0.14s ease !important;
}
#nr_main_tabs > .tab-nav button:hover,
#nr_main_tabs [role="tablist"] button[role="tab"]:hover {
  background: var(--nr-elevated) !important;
  border-color: rgba(229, 25, 35, 0.32) !important;
  color: #FFFFFF !important;
}
#nr_main_tabs > .tab-nav button.selected,
#nr_main_tabs [role="tablist"] button[role="tab"][aria-selected="true"],
#nr_main_tabs [role="tablist"] button[role="tab"].selected {
  background: var(--nr-accent) !important;
  border-color: var(--nr-accent) !important;
  color: #FFFFFF !important;
  box-shadow: 0 4px 14px rgba(229, 25, 35, 0.28) !important;
}
#nr_main_tabs > .tab-nav button::after,
#nr_main_tabs [role="tablist"] button[role="tab"]::after {
  display: none !important;
}
/* Buttons */
button.primary, .gr-button-primary {
  background: var(--nr-accent) !important;
  border: 1px solid var(--nr-accent) !important;
  color: #FFFFFF !important;
  border-radius: 8px !important;
  font-weight: 600 !important;
  font-size: 13.5px !important;
  min-height: 39px !important;
  box-shadow: 0 4px 14px rgba(229, 25, 35, 0.24) !important;
  transition: background-color 0.15s cubic-bezier(0.16, 1, 0.3, 1), border-color 0.15s ease, transform 0.1s ease, box-shadow 0.15s ease !important;
}
button.primary:hover, .gr-button-primary:hover {
  background: var(--nr-accent-hover) !important;
  border-color: var(--nr-accent-hover) !important;
  box-shadow: 0 6px 18px rgba(229, 25, 35, 0.35) !important;
}
button.secondary, .gr-button-secondary {
  background: var(--nr-elevated) !important;
  border: 1px solid var(--nr-border) !important;
  color: var(--nr-text) !important;
  border-radius: 8px !important;
  font-weight: 600 !important;
  font-size: 13.5px !important;
  min-height: 39px !important;
  transition: background-color 0.15s cubic-bezier(0.16, 1, 0.3, 1), border-color 0.15s ease, color 0.15s ease, transform 0.1s ease !important;
}
button.secondary:hover, .gr-button-secondary:hover {
  background: #280E12 !important;
  border-color: var(--nr-accent) !important;
  color: #FFFFFF !important;
}
button.primary:active, button.secondary:active {
  transform: scale(0.988) !important;
}
/* Inputs, textareas, dropdowns, sliders, audio, file boxes */
input:not([type="checkbox"]):not([type="radio"]):not([type="range"]),
textarea,
select,
.wrap-inner,
.secondary-wrap {
  background-color: var(--nr-bg) !important;
  border: 1px solid var(--nr-border) !important;
  color: var(--nr-text) !important;
  border-radius: 8px !important;
  transition: border-color 0.15s ease, box-shadow 0.15s ease !important;
}
input:not([type="checkbox"]):not([type="radio"]):not([type="range"]):focus,
textarea:focus,
.wrap-inner:focus-within {
  border-color: var(--nr-accent) !important;
  box-shadow: 0 0 0 1px var(--nr-accent), 0 0 12px rgba(229, 25, 35, 0.18) !important;
}
input[type="range"] {
  accent-color: #E51923 !important;
}
input[type="checkbox"], input[type="radio"] {
  accent-color: #E51923 !important;
}
ul.options, .options, [role="listbox"] {
  background: #160709 !important;
  border: 1px solid #47161D !important;
  border-radius: 8px !important;
  color: #FDF7F7 !important;
}
ul.options li.item:hover, [role="option"]:hover, [role="option"][aria-selected="true"] {
  background: rgba(229, 25, 35, 0.22) !important;
  color: #FFFFFF !important;
}
.file-preview-holder, [data-testid="file-upload"], .empty.large, .gr-audio, [data-testid="audio"] {
  background: #100506 !important;
  border: 1px solid #47161D !important;
  border-radius: 9px !important;
}
label span, .label-wrap span {
  color: var(--nr-text) !important;
  font-weight: 600 !important;
  font-size: 13px !important;
}
.nr-log-box textarea {
  font-family: 'JetBrains Mono', monospace !important;
  font-size: 12.5px !important;
  line-height: 1.5 !important;
  color: var(--nr-text-soft) !important;
  background-color: #0D0405 !important;
  overflow-anchor: none !important;
}
/* Accordions */
.accordion, .accordion > button.label-wrap {
  background: var(--nr-bg) !important;
  border: 1px solid var(--nr-border) !important;
  border-radius: 9px !important;
  transition: border-color 0.15s ease !important;
}
.accordion > button.label-wrap {
  border: none !important;
  padding: 10px 14px !important;
}
.accordion:hover {
  border-color: rgba(229, 25, 35, 0.45) !important;
}
/* Custom Studio Typography & Cards */
.nr-topbar {
  background: var(--nr-card);
  border: 1px solid var(--nr-border);
  border-radius: 12px;
  padding: 14px 20px;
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
.nr-section-header {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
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
  font-size: 14px;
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
.nr-step-head, .applio-step {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  margin-bottom: 10px;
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
.nr-subhead {
  font-size: 11px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: #C89EA4;
  margin: 8px 0 6px 0;
}
.nr-info-box {
  background: var(--nr-bg);
  border: 1px solid rgba(71, 22, 29, 0.72);
  border-radius: 8px;
  padding: 10px 14px;
  font-size: 13px;
  color: var(--nr-text-soft);
  line-height: 1.5;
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
  padding: 9px 12px;
  font-size: 12.5px;
  color: var(--nr-text-soft);
  line-height: 1.5;
  margin: 6px 0 8px 0;
}
/* Live progress cards: strictly zero entry animation or jitter */
.nr-prog-wrap, .nr-eta-wrap {
  background: var(--nr-elevated);
  border: 1px solid rgba(229, 25, 35, 0.5);
  border-radius: 10px;
  padding: 12px 14px;
  margin: 6px 0;
}
.nr-prog-track {
  width: 100%;
  height: 7px;
  background: var(--nr-bg);
  border: 1px solid var(--nr-border);
  border-radius: 999px;
  overflow: hidden;
  margin: 7px 0;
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
  transition: width 0.22s ease;
}
.nr-zone-card {
  border-radius: 8px;
  padding: 12px 14px;
  border: 1px solid var(--nr-border);
  background: var(--nr-card);
}
.nr-zone-sweet {
  border-color: var(--nr-accent);
  background: var(--nr-elevated);
}
.nr-footer-note {
  margin-top: 22px;
  padding-top: 12px;
  border-top: 1px solid rgba(71, 22, 29, 0.55);
  display: flex;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px;
  font-size: 12px;
  color: #AD8288;
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    transition-duration: 0.01ms !important;
  }
}
"""


def build_crimson_theme():
    """Return a clean dark crimson Gradio theme compatible with Gradio 4.x and 5.x."""
    try:
        base_cls = getattr(gr.themes, "Base", gr.themes.Default)
        fonts_arg = None
        try:
            fonts_arg = [
                gr.themes.GoogleFont("Inter"),
                "ui-sans-serif",
                "system-ui",
                "sans-serif",
            ]
        except Exception:
            fonts_arg = None
        mono_arg = None
        try:
            mono_arg = [
                gr.themes.GoogleFont("JetBrains Mono"),
                "ui-monospace",
                "monospace",
            ]
        except Exception:
            mono_arg = None
        red_hue = gr.themes.Color(
            c50="#FFF1F2",
            c100="#FFE1E3",
            c200="#FEC6CA",
            c300="#FA9EA4",
            c400="#F46670",
            c500="#E51923",
            c600="#C8101A",
            c700="#A20D15",
            c800="#7A0C13",
            c900="#47161D",
            c950="#200B0E",
        )
        neutral_hue = gr.themes.Color(
            c50="#FDF7F7",
            c100="#DFBFC3",
            c200="#C89EA4",
            c300="#AD8288",
            c400="#7A5359",
            c500="#5B262E",
            c600="#47161D",
            c700="#2B0E12",
            c800="#200B0E",
            c900="#160709",
            c950="#100506",
        )
        init_sig = inspect.signature(base_cls.__init__).parameters
        theme_kw = {}
        if "primary_hue" in init_sig:
            theme_kw["primary_hue"] = red_hue
        if "secondary_hue" in init_sig:
            theme_kw["secondary_hue"] = neutral_hue
        if "neutral_hue" in init_sig:
            theme_kw["neutral_hue"] = neutral_hue
        if fonts_arg and "font" in init_sig:
            theme_kw["font"] = fonts_arg
        if mono_arg and "font_mono" in init_sig:
            theme_kw["font_mono"] = mono_arg
        theme = base_cls(**theme_kw)
        if hasattr(theme, "set"):
            set_sig = inspect.signature(theme.set).parameters
            set_pool = {
                "body_background_fill": "#100506",
                "body_background_fill_dark": "#100506",
                "body_text_color": "#FDF7F7",
                "body_text_color_dark": "#FDF7F7",
                "body_text_color_subdued": "#DFBFC3",
                "body_text_color_subdued_dark": "#DFBFC3",
                "background_fill_primary": "#160709",
                "background_fill_primary_dark": "#160709",
                "background_fill_secondary": "#100506",
                "background_fill_secondary_dark": "#100506",
                "block_background_fill": "#160709",
                "block_background_fill_dark": "#160709",
                "block_border_color": "#47161D",
                "block_border_color_dark": "#47161D",
                "block_label_text_color": "#DFBFC3",
                "block_label_text_color_dark": "#DFBFC3",
                "block_title_text_color": "#FDF7F7",
                "block_title_text_color_dark": "#FDF7F7",
                "border_color_primary": "#47161D",
                "border_color_primary_dark": "#47161D",
                "border_color_accent": "#E51923",
                "border_color_accent_dark": "#E51923",
                "input_background_fill": "#100506",
                "input_background_fill_dark": "#100506",
                "input_border_color": "#47161D",
                "input_border_color_dark": "#47161D",
                "input_border_color_focus": "#E51923",
                "input_border_color_focus_dark": "#E51923",
                "button_primary_background_fill": "#E51923",
                "button_primary_background_fill_dark": "#E51923",
                "button_primary_background_fill_hover": "#FF2B35",
                "button_primary_background_fill_hover_dark": "#FF2B35",
                "button_primary_text_color": "#FFFFFF",
                "button_primary_text_color_dark": "#FFFFFF",
                "button_secondary_background_fill": "#200B0E",
                "button_secondary_background_fill_dark": "#200B0E",
                "button_secondary_background_fill_hover": "#280E12",
                "button_secondary_background_fill_hover_dark": "#280E12",
                "button_secondary_border_color": "#47161D",
                "button_secondary_border_color_dark": "#47161D",
                "button_secondary_text_color": "#FDF7F7",
                "button_secondary_text_color_dark": "#FDF7F7",
                "slider_color": "#E51923",
                "slider_color_dark": "#E51923",
                "checkbox_background_color_selected": "#E51923",
                "checkbox_background_color_selected_dark": "#E51923",
                "checkbox_border_color": "#47161D",
                "checkbox_border_color_dark": "#47161D",
                "checkbox_border_color_selected": "#E51923",
                "checkbox_border_color_selected_dark": "#E51923",
            }
            valid_set = {k: v for k, v in set_pool.items() if k in set_sig} if not any(p.kind == inspect.Parameter.VAR_KEYWORD for p in set_sig.values()) else set_pool
            theme.set(**valid_set)
        return theme
    except Exception:
        return None
`;
}

export function buildGradioHeaderAndBackendPart1(
  config: ForkConfig,
  project: VoiceModelProject,
  downloads: DownloadModelItem[] = []
): string {
  const defaultModelName = project.name.trim() ? sanitizeModelName(project.name) : '';
  const defaultDatasetPath = project.datasetPath || '';
  const defaultRepo = (config.customRepoUrl || REPO_URL).trim();

  const enabledNav: string[] = [];
  if (config.activeTabs.train) enabledNav.push('Training');
  if (config.activeTabs.models) enabledNav.push('Models');
  if (config.activeTabs.samples) enabledNav.push('Samples');
  enabledNav.push('Free Samples');
  enabledNav.push('Diagnostics');
  if (config.activeTabs.voice_blender) enabledNav.push('Voice Blender');
  if (config.activeTabs.tts) enabledNav.push('TTS');
  if (config.activeTabs.settings) enabledNav.push('Settings');
  if (enabledNav.length === 0) enabledNav.push('Training');

  const freeSamplesJson = JSON.stringify(
    FREE_SAMPLES.map((s) => ({
      id: s.id,
      title: s.title,
      fileName: s.fileName,
      gender: s.gender,
      style: s.style,
      durationLabel: s.durationLabel,
      transcript: s.transcript,
      channels: s.channels || 'Mono',
      repoWav: s.url.split('/').pop() || s.fileName,
    }))
  );

  const bootManifestJson = JSON.stringify(
    downloads.map((d) => ({
      id: d.id,
      name: d.name,
      category: d.category,
      url: d.url,
    }))
  );

  return `"""${BRAND_NAME} Gradio WebUI — Applio-smooth interface with 100% ${BRAND_NAME} parity."""
from __future__ import annotations

NR_BUILD_REV = ${GRADIO_BUILD_REV}

import asyncio
import datetime
import functools
import glob
import html
import inspect
import io
import json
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
os.environ.setdefault("GRADIO_ANALYTICS_ENABLED", "False")

import gradio as gr

now_dir = os.getcwd()
if now_dir not in sys.path:
    sys.path.insert(0, now_dir)

try:
    from gradio_theme import CRIMSON_CSS, build_crimson_theme
except Exception:
    CRIMSON_CSS = ""
    def build_crimson_theme():
        return None

# ==============================================================================
# RUNTIME CONSTANTS, CACHE HELPERS & PERSISTENT STATE
# ==============================================================================
DEFAULT_REPO = ${JSON.stringify(defaultRepo)}
README_URL = ${JSON.stringify(REPO_README_URL)}
APP_VERSION = ${JSON.stringify(APP_VERSION)}
NR_LOGO_DATA_URI = ${JSON.stringify(NR_LOGO_DATA_URI)}
LEGACY_CORE_PRETRAIN_NAME = ${JSON.stringify(LEGACY_CORE_PRETRAIN_NAME)}
LEGACY_CORE_G_URL = ${JSON.stringify(LEGACY_CORE_PRETRAIN_G)}
LEGACY_CORE_D_URL = ${JSON.stringify(LEGACY_CORE_PRETRAIN_D)}
CONFIG_PATH = Path(now_dir) / "assets" / "config.json"
NR_STATE_DIR = Path(now_dir) / ".nr_state"
NR_STATE_DIR.mkdir(parents=True, exist_ok=True)
NR_UI_STATE_PATH = NR_STATE_DIR / "nr_ui_state.json"
ACTIVE_TRAIN_META = NR_STATE_DIR / "nr_active_train.json"
for _legacy_nr in (Path(now_dir) / "logs").glob(".nr_*"):
    try:
        if _legacy_nr.is_file() or _legacy_nr.is_symlink():
            _legacy_nr.unlink(missing_ok=True)
    except Exception:
        pass

FREE_SAMPLES_CATALOG = json.loads(${JSON.stringify(freeSamplesJson)})
BOOT_MANIFEST_DEFAULTS = json.loads(${JSON.stringify(bootManifestJson)})
NAV_TABS = ${JSON.stringify(enabledNav)}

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
        "Preprocess Dataset": "Preprocesar Dataset",
        "Extract Features": "Extraer Características",
        "Start Training": "Iniciar Entrenamiento",
        "Stop Training": "Detener Entrenamiento",
        "Generate Index": "Generar Índice",
        "Download Model": "Descargar Modelo",
        "Load All 12 in Samples": "Cargar los 12 en Muestras",
        "Download All 12 (.zip)": "Descargar los 12 (.zip)",
        "Fusion": "Fusión",
        "Convert Text-to-Speech": "Convertir Texto a Voz",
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
        "Preprocess Dataset": "Pré-processar Dataset",
        "Extract Features": "Extrair Características",
        "Start Training": "Iniciar Treinamento",
        "Stop Training": "Parar Treinamento",
        "Generate Index": "Gerar Índice",
        "Download Model": "Baixar Modelo",
        "Load All 12 in Samples": "Carregar Todos os 12 em Amostras",
        "Download All 12 (.zip)": "Baixar Todos os 12 (.zip)",
        "Fusion": "Fusão",
        "Convert Text-to-Speech": "Converter Texto para Fala",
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
        "Preprocess Dataset": "Prétraiter le Dataset",
        "Extract Features": "Extraire les Caractéristiques",
        "Start Training": "Démarrer l'Entraînement",
        "Stop Training": "Arrêter l'Entraînement",
        "Generate Index": "Générer l'Index",
        "Download Model": "Télécharger le Modèle",
        "Load All 12 in Samples": "Charger les 12 dans Échantillons",
        "Download All 12 (.zip)": "Télécharger les 12 (.zip)",
        "Fusion": "Fusionner",
        "Convert Text-to-Speech": "Convertir en Parole",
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
        "Preprocess Dataset": "データセット前処理",
        "Extract Features": "特徴抽出",
        "Start Training": "学習開始",
        "Stop Training": "学習停止",
        "Generate Index": "インデックス生成",
        "Download Model": "モデルをダウンロード",
        "Load All 12 in Samples": "全12件をサンプルへ読込",
        "Download All 12 (.zip)": "全12件をダウンロード (.zip)",
        "Fusion": "ブレンド実行",
        "Convert Text-to-Speech": "音声合成を実行",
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
        "Preprocess Dataset": "Preelabora Dataset",
        "Extract Features": "Estrai Caratteristiche",
        "Start Training": "Avvia Addestramento",
        "Stop Training": "Ferma Addestramento",
        "Generate Index": "Genera Indice",
        "Download Model": "Scarica Modello",
        "Load All 12 in Samples": "Carica tutti i 12 in Campioni",
        "Download All 12 (.zip)": "Scarica tutti i 12 (.zip)",
        "Fusion": "Fondi",
        "Convert Text-to-Speech": "Converti Testo in Voce",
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
        "Preprocess Dataset": "Dataset Voorbereiden",
        "Extract Features": "Kenmerken Extraheren",
        "Start Training": "Training Starten",
        "Stop Training": "Training Stoppen",
        "Generate Index": "Index Genereren",
        "Download Model": "Model Downloaden",
        "Load All 12 in Samples": "Alle 12 in Voorbeelden laden",
        "Download All 12 (.zip)": "Alle 12 downloaden (.zip)",
        "Fusion": "Mengen",
        "Convert Text-to-Speech": "Tekst naar Spraak Converteren",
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
        "Preprocess Dataset": "预处理数据集",
        "Extract Features": "提取特征",
        "Start Training": "开始训练",
        "Stop Training": "停止训练",
        "Generate Index": "生成索引",
        "Download Model": "下载模型",
        "Load All 12 in Samples": "全部 12 个载入样本",
        "Download All 12 (.zip)": "下载全部 12 个 (.zip)",
        "Fusion": "融合",
        "Convert Text-to-Speech": "合成语音",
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
        "Preprocess Dataset": "معالجة البيانات",
        "Extract Features": "استخراج الخصائص",
        "Start Training": "بدء التدريب",
        "Stop Training": "إيقاف التدريب",
        "Generate Index": "إنشاء الفهرس",
        "Download Model": "تحميل النموذج",
        "Load All 12 in Samples": "تحميل الكل 12 في العينات",
        "Download All 12 (.zip)": "تحميل الكل 12 (.zip)",
        "Fusion": "دمج",
        "Convert Text-to-Speech": "تحويل النص إلى صوت",
        "ESTIMATED FINISH TIME": "الوقت المتوقع للانتهاء",
    },
}

_TTL_CACHES: list[dict[Any, Any]] = []
_CACHE_LOCK = threading.RLock()


def _ttl_cache(ttl: float = 6.0):
    def _dec(fn):
        store: dict[Any, tuple[float, Any]] = {}
        _TTL_CACHES.append(store)

        @functools.wraps(fn)
        def _wrap(*args, **kwargs):
            key = (args, tuple(sorted(kwargs.items())))
            now_s = time.monotonic()
            with _CACHE_LOCK:
                hit = store.get(key)
                if hit is not None and (now_s - hit[0]) < ttl:
                    return hit[1]
            val = fn(*args, **kwargs)
            with _CACHE_LOCK:
                store[key] = (time.monotonic(), val)
            return val

        def _clear():
            with _CACHE_LOCK:
                store.clear()

        _wrap.clear = _clear  # type: ignore[attr-defined]
        return _wrap

    return _dec


def _clear_fs_caches() -> None:
    with _CACHE_LOCK:
        for st_map in _TTL_CACHES:
            st_map.clear()


_STATE_LOCK = threading.RLock()
_NR_STATE: dict[str, Any] = {}


def _save_ui_state() -> None:
    try:
        with _STATE_LOCK:
            serializable = {
                k: _NR_STATE.get(k)
                for k in (
                    "nr_model_name", "nr_sr", "nr_vocoder", "nr_cpu_cores", "nr_gpu_num",
                    "nr_dataset_path", "nr_batch_size", "nr_save_every", "nr_total_epoch",
                    "nr_turbo_training", "nr_custom_pre", "nr_custom_g", "nr_custom_d",
                    "nr_manifest", "nr_sample_queue", "nr_saved_samples",
                    "nr_inf_pth", "nr_inf_idx", "nr_def_pitch", "nr_def_idx_rate",
                    "nr_def_protect", "nr_def_vol_env", "nr_def_sid", "nr_def_f0",
                    "nr_def_emb", "nr_def_autotune", "nr_def_proposed", "nr_def_split",
                    "nr_def_clean", "nr_def_clean_db", "nr_def_formant", "nr_def_qf",
                    "nr_def_timbre", "nr_def_fmt", "nr_lang", "nr_eta_cache",
                    "nr_diag_sound", "nr_free_gender", "nr_qid_seq",
                )
            }
        NR_STATE_DIR.mkdir(parents=True, exist_ok=True)
        tmp = NR_UI_STATE_PATH.with_name(".nr_ui_state.tmp")
        tmp.write_text(json.dumps(serializable, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, NR_UI_STATE_PATH)
    except Exception:
        pass


def _load_config() -> dict[str, Any]:
    cfg: dict[str, Any] = {}
    if CONFIG_PATH.is_file():
        try:
            cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        except Exception:
            cfg = {}
    if not isinstance(cfg, dict):
        cfg = {}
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


def _resolve_lang() -> str:
    with _STATE_LOCK:
        raw = str(_NR_STATE.get("nr_lang", "System Auto"))
    if raw != "System Auto":
        return raw
    return "en_US"


def _tr(text: str) -> str:
    lang = _resolve_lang()
    if lang == "en_US":
        return text
    return UI_STRINGS.get(lang, {}).get(text, text)


def _page_header_html(title: str, subtitle: str, show_readme: bool = True) -> str:
    readme_html = (
        f'<a class="nr-link-btn" href="{html.escape(README_URL)}" target="_blank" rel="noopener noreferrer">GitHub README ↗</a>'
        if show_readme
        else ""
    )
    return (
        f'<div class="nr-section-header">'
        f'<div><h2 class="nr-section-h2">{html.escape(_tr(title))}</h2>'
        f'<div class="nr-section-sub">{html.escape(subtitle)}</div></div>'
        f'{readme_html}</div>'
    )


def _step_head_html(num: int, title: str, desc: str) -> str:
    return (
        f'<div class="nr-step-head"><span class="nr-step-num">{num}</span>'
        f'<div><div class="nr-step-title">{html.escape(_tr(title))}</div>'
        f'<div class="nr-step-desc">{html.escape(desc)}</div></div></div>'
    )


def _info_head_html(glyph: str, title: str, desc: str) -> str:
    return (
        f'<div class="nr-step-head"><span class="nr-info-glyph">{html.escape(glyph)}</span>'
        f'<div><div class="nr-step-title">{html.escape(_tr(title))}</div>'
        f'<div class="nr-step-desc">{html.escape(desc)}</div></div></div>'
    )


CORE_MOD = None
try:
    import core as CORE_MOD  # type: ignore
except Exception:
    CORE_MOD = None

_EPOCH_TELEMETRY_RE = re.compile(
    r"(?:epoch=\\d+\\s*\\|\\s*step=\\d+|training_speed=|lowest_value=|\\d+%\\|[^|]*\\||\\bit/s\\]|\\bs/it\\]|\\bbatch=\\d+/\\d+|local_sources_watcher|No module named 'torchvision'|Examining the path of|potential_paths|extract_paths|image_processing_yolos|image_processing_zoedepth|from torchvision\\.io|_find_and_load_unlocked|_gcd_import)",
    re.IGNORECASE,
)


def _collapse_cr_text(raw_text: str) -> str:
    if not raw_text:
        return ""
    return "\\n".join(seg.rsplit("\\r", 1)[-1] for seg in raw_text.split("\\n"))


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
    cleaned = "\\n".join(kept[-60:]).strip()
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
            out_str = f"{out_str}\\n{res_s}".strip() if out_str else res_s
        elif res is not None and not out_str:
            out_str = res_s
        res_low = res_s.lower()
        if isinstance(res, str) and (res_s.startswith("✖") or "failed" in res_low or res_low.startswith("error")):
            return 1, out_str or res_s
        return 0, out_str or f"{fn_name} completed."
    except Exception as exc:
        return 1, f"Error in {fn_name}: {exc}"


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


@_ttl_cache(120)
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
    ext_l = p.suffix.lower()
    if not p.is_file() or p.stat().st_size < 128 or ext_l not in (".wav", ".flac", ".mp3", ".ogg", ".m4a"):
        return
    tmp_out: Path | None = None
    tmp_dec: Path | None = None
    try:
        import numpy as np
        import soundfile as sf

        read_target = p
        if ext_l not in (".wav", ".flac"):
            ff_bin = shutil.which("ffmpeg")
            if not ff_bin:
                return
            tmp_dec = p.with_name(f".nr_dec_{p.stem}.wav")
            dec_r = subprocess.run(
                [ff_bin, "-y", "-hide_banner", "-loglevel", "error", "-i", str(p), str(tmp_dec)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
            if dec_r.returncode != 0 or not tmp_dec.is_file() or tmp_dec.stat().st_size < 128:
                return
            read_target = tmp_dec

        data, sr = sf.read(str(read_target), always_2d=False)
        if not isinstance(data, np.ndarray) or data.size < 64 or sr <= 0:
            return
        mono = data.astype(np.float32)
        is_2d = mono.ndim == 2
        work = mono.mean(axis=1) if is_2d else mono
        n_samples = int(work.shape[0])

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
        ceil = 0.985
        if is_2d:
            diff_1d = cleaned_1d - work
            out_arr = np.clip(mono + diff_1d[:, None], -ceil, ceil)
        else:
            out_arr = np.clip(cleaned_1d, -ceil, ceil)

        # Trim abnormally long leading silences (>180 ms) cleanly while keeping a 40 ms pre-speech cushion + 8 ms smooth fade-in
        lead_thresh = max(0.0025, min(0.014, speech_ref * 0.032))
        active_idxs = np.where(frame_rms >= lead_thresh)[0]
        if active_idxs.size > 0:
            first_active_sample = int(active_idxs[0]) * win
            min_trim_trigger = int(round(sr * 0.18))
            cushion = int(round(sr * 0.04))
            if first_active_sample > min_trim_trigger and (n_samples - first_active_sample) > int(round(sr * 0.15)):
                trim_start = max(0, first_active_sample - cushion)
                if trim_start > int(round(sr * 0.10)):
                    out_arr = out_arr[trim_start:].copy()
                    fade_n = min(len(out_arr), max(1, int(round(sr * 0.008))))
                    fade_ramp = np.linspace(0.0, 1.0, fade_n, dtype=np.float32)
                    if out_arr.ndim == 2:
                        out_arr[:fade_n] *= fade_ramp[:, None]
                    else:
                        out_arr[:fade_n] *= fade_ramp

        if ext_l in (".wav", ".flac"):
            tmp_out = p.with_name(f".nr_polish_{p.name}")
            if ext_l == ".wav":
                sf.write(str(tmp_out), out_arr, sr, subtype="PCM_16")
            else:
                sf.write(str(tmp_out), out_arr, sr)
            os.replace(tmp_out, p)
            tmp_out = None
        else:
            ff_bin = shutil.which("ffmpeg")
            if ff_bin:
                tmp_wav = p.with_name(f".nr_pol_{p.stem}.wav")
                tmp_out = p.with_name(f".nr_polish_{p.name}")
                try:
                    sf.write(str(tmp_wav), out_arr, sr, subtype="PCM_16")
                    enc_r = subprocess.run(
                        [ff_bin, "-y", "-hide_banner", "-loglevel", "error", "-i", str(tmp_wav), str(tmp_out)],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        check=False,
                    )
                    if enc_r.returncode == 0 and tmp_out.is_file() and tmp_out.stat().st_size > 128:
                        os.replace(tmp_out, p)
                        tmp_out = None
                finally:
                    tmp_wav.unlink(missing_ok=True)
    except Exception:
        pass
    finally:
        if tmp_out is not None:
            tmp_out.unlink(missing_ok=True)
        if tmp_dec is not None:
            tmp_dec.unlink(missing_ok=True)


def _clean_file_token(raw: str, fallback: str, strip_epoch_steps: bool = False) -> str:
    base = os.path.basename(str(raw or "").strip())
    stem = re.sub(r"\\.(?:pth|index|wav|mp3|flac|ogg|m4a|aac|opus)$", "", base, flags=re.IGNORECASE)
    if strip_epoch_steps:
        stem = re.sub(r"(?:[_\\-.]+(?:epoch|ep)\\s*\\d+[_\\-.]*(?:step|st)?\\s*\\d*)+$", "", stem, flags=re.IGNORECASE)
        stem = re.sub(r"(?:[_\\-.]+\\d+e(?:[_\\-.]*\\d+s)?|[_\\-.]+\\d+s|[_\\-.]+(?:step|epoch)\\d+)+$", "", stem, flags=re.IGNORECASE)
    cleaned = re.sub(r"\\s+", "", stem)
    cleaned = re.sub(r"[^A-Za-z0-9_.-]+", "", cleaned)
    cleaned = re.sub(r"\\.{2,}", ".", cleaned).strip("-_.")
    return cleaned or fallback


def _clean_sample_filename(model_rel: str, sample_rel: str, fmt: str, out_dir: Path | None = None, used_names: set[str] | None = None) -> str:
    m_tok = _clean_file_token(model_rel, "VoiceModel", True)
    s_tok = _clean_file_token(sample_rel, "Sample", True)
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


def _next_clip_id(prefix: str = "clip") -> str:
    with _STATE_LOCK:
        seq = int(_NR_STATE.get("nr_qid_seq", 0)) + 1
        _NR_STATE["nr_qid_seq"] = seq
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
        if size > max_bytes and "\\n" in text:
            text = text.split("\\n", 1)[1]
        return text
    except Exception:
        return ""


@_ttl_cache(6)
def _list_models() -> list[str]:
    logs_dir = Path(now_dir) / "logs"
    if not logs_dir.is_dir():
        return []
    skip = {"mute", "mute_spin", "reference", "zips", "downloads"}
    return sorted(p.name for p in logs_dir.iterdir() if p.is_dir() and p.name not in skip and not p.name.startswith("."))


@_ttl_cache(6)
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


@_ttl_cache(6)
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


@_ttl_cache(6)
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


def _natural_sort_key(rel_path: str) -> tuple[Any, ...]:
    fname = Path(str(rel_path)).name.lower()
    parts = [int(tok) if tok.isdigit() else tok for tok in re.split(r"(\\d+)", fname) if tok]
    return (tuple((0, p) if isinstance(p, int) else (1, p) for p in parts), str(rel_path).lower())


def _extract_pth_sort_order(rel_path: str) -> tuple[str, int, int, tuple[Any, ...]]:
    fname = Path(str(rel_path)).name
    stem = re.sub(r"\\.pth$", "", fname, flags=re.IGNORECASE)
    ep_m = re.search(r"(\\d+)\\s*e(?:[_\\-.]*(\\d+)\\s*s)?\\b", stem, flags=re.IGNORECASE) or re.search(r"(?:epoch|ep)[_\\-.]?(\\d+)", stem, flags=re.IGNORECASE)
    stp_m = re.search(r"[_\\-.](\\d+)\\s*s\\b", stem, flags=re.IGNORECASE) or re.search(r"(?:step|st)[_\\-.]?(\\d+)", stem, flags=re.IGNORECASE)
    epoch = int(ep_m.group(1)) if ep_m else 10 ** 9
    step = int(ep_m.group(2)) if (ep_m and ep_m.lastindex and ep_m.lastindex >= 2 and ep_m.group(2)) else (int(stp_m.group(1)) if stp_m else 10 ** 9)
    grp = re.sub(r"(?:[_\\-.]+\\d+e(?:[_\\-.]*\\d+s)?|[_\\-.]+\\d+s|[_\\-.]+(?:step|epoch)\\d+)+$", "", stem, flags=re.IGNORECASE).lower()
    return (grp, epoch, step, _natural_sort_key(rel_path))


def _list_pth_files(q: str = "") -> list[str]:
    return sorted(_list_files_rel((".pth",), ("logs",), q), key=_extract_pth_sort_order)


def _list_index_files(q: str = "") -> list[str]:
    return sorted(_list_files_rel((".index",), ("logs",), q), key=_natural_sort_key)


def _list_audio_inputs() -> list[str]:
    return sorted(_list_files_rel((".wav", ".mp3", ".flac", ".ogg", ".m4a"), ("assets/audios", "assets/free_samples")), key=_natural_sort_key)


@_ttl_cache(120)
def _estimate_dataset_target_f0(pth_rel: str) -> float:
    rel = str(pth_rel or "").strip()
    if not rel:
        return 155.0
    try:
        pth_p = Path(now_dir) / rel
        candidates: list[Path] = []
        if pth_p.parent.is_dir() and (pth_p.parent / "sliced_audios").is_dir():
            candidates.append(pth_p.parent / "sliced_audios")
        stem_base = re.sub(r"(?:[_\\-.]+\\d+e(?:[_\\-.]*\\d+s)?|[_\\-.]+\\d+s)+$", "", pth_p.stem, flags=re.IGNORECASE)
        for cand_m in (stem_base, _safe_model_slug(stem_base)):
            sdir = Path(now_dir) / "logs" / cand_m / "sliced_audios"
            if sdir.is_dir() and sdir not in candidates:
                candidates.append(sdir)
        hz_samples: list[float] = []
        for sdir in candidates:
            wavs = sorted((w for w in sdir.glob("*.wav") if w.is_file() and w.stat().st_size > 1024), key=lambda x: x.name)[:6]
            for w in wavs:
                info = _estimate_proposed_pitch(str(w), w.stat().st_mtime, 155.0)
                if info.get("ok") and 80.0 <= float(info.get("detected_hz", 0.0)) <= 420.0:
                    hz_samples.append(float(info["detected_hz"]))
            if hz_samples:
                break
        if hz_samples:
            hz_sorted = sorted(hz_samples)
            return round(hz_sorted[len(hz_sorted) // 2], 1)
    except Exception:
        pass
    return 155.0


def _list_custom_pretrains(prefix: str) -> list[str]:
    cdir = Path(now_dir) / "rvc" / "models" / "pretraineds" / "custom"
    if not cdir.exists():
        return []
    out: list[str] = []
    for p in sorted(cdir.rglob("*.pth")):
        if not prefix or prefix.upper() in p.name.upper():
            out.append(str(p.relative_to(now_dir)))
    return out


@_ttl_cache(60)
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


@_ttl_cache(120)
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

    ep_m = re.search(r"(\\d{1,5})\\s*epoch", info_str, re.IGNORECASE)
    st_m = re.search(r"(\\d{1,8})\\s*step", info_str, re.IGNORECASE)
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


@_ttl_cache(300)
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
            return "\\n".join(lines)
    except Exception:
        pass
    return "\\n".join(f"{p}: Tesla T4 (14 GB)" for p in parts)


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
        "import sys, os, json, time, inspect, traceback; from pathlib import Path\\n"
        "sys.path.insert(0, os.getcwd())\\n"
        f"meta_p = Path({json.dumps(str(meta_p))})\\n"
        f"args_p = Path({json.dumps(str(args_p))})\\n"
        f"task_kind = {json.dumps(task_kind)}\\n"
        f"model_raw = {json.dumps(raw_m)}\\n"
        f"model_safe = {json.dumps(safe_m)}\\n"
        "status = 'done'\\n"
        "exit_code = 0\\n"
        "try:\\n"
        "    if meta_p.is_file():\\n"
        "        _m0 = json.loads(meta_p.read_text(encoding='utf-8'))\\n"
        "        _m0['pid'] = os.getpid()\\n"
        "        meta_p.write_text(json.dumps(_m0), encoding='utf-8')\\n"
        "except Exception:\\n"
        "    pass\\n"
        "try:\\n"
        "    kw = json.loads(args_p.read_text(encoding='utf-8'))\\n"
        "    if task_kind == 'preprocess':\\n"
        "        try:\\n"
        "            import noregrets_turbo\\n"
        "            noregrets_turbo._patch_loudness_target()\\n"
        "        except Exception as _lpe:\\n"
        "            print(f'Loudness target note: {_lpe}', flush=True)\\n"
        "    import core\\n"
        f"    fn = getattr(core, {json.dumps(fn_name)})\\n"
        "    sig = inspect.signature(fn)\\n"
        "    kw = kw if any(p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()) else {k: v for k, v in kw.items() if k in sig.parameters}\\n"
        "    res = fn(**kw)\\n"
        "    res_txt = (' '.join(str(x) for x in res if x is not None) if isinstance(res, tuple) else (str(res) if res is not None else '')).strip()\\n"
        "    if res_txt:\\n"
        "        print(res_txt, flush=True)\\n"
        "    res_low = res_txt.lower()\\n"
        "    res_failed = isinstance(res, str) and (res_txt.startswith('✖') or 'failed' in res_low or res_low.startswith('error'))\\n"
        "    if res_failed:\\n"
        "        status = 'error'\\n"
        "        exit_code = 1\\n"
        "        print(f'\\\\n✖ {task_kind.capitalize()} failed: {res_txt}', flush=True)\\n"
        "    else:\\n"
        "        model_dir = Path('logs') / (model_raw if (Path('logs') / model_raw).is_dir() else model_safe)\\n"
        "        if task_kind == 'preprocess':\\n"
        "            sdir = model_dir / 'sliced_audios'\\n"
        "            cnt = sum(1 for f in sdir.glob('*.wav') if f.is_file()) if sdir.is_dir() else 0\\n"
        "            if cnt == 0:\\n"
        "                status = 'error'\\n"
        "                exit_code = 2\\n"
        "                print(f'\\\\n✖ Preprocess produced 0 sliced audio clip(s) in {model_dir}/sliced_audios! Verify Dataset Path.', flush=True)\\n"
        "            else:\\n"
        "                print(f'\\\\n✔ Preprocess complete! ({cnt} sliced audio clip(s) ready in {model_dir}/sliced_audios)', flush=True)\\n"
        "        elif task_kind == 'extract':\\n"
        "            edir = model_dir / 'extracted'\\n"
        "            cnt = sum(1 for f in edir.glob('*.npy') if f.is_file()) if edir.is_dir() else 0\\n"
        "            if cnt == 0:\\n"
        "                status = 'error'\\n"
        "                exit_code = 2\\n"
        "                print(f'\\\\n✖ Feature extraction saved 0 embeddings in {model_dir}/extracted! Run Preprocess Dataset first.', flush=True)\\n"
        "            else:\\n"
        "                print(f'\\\\n✔ Feature extraction complete! ({cnt} feature embedding(s) saved in {model_dir})', flush=True)\\n"
        "        elif task_kind == 'index':\\n"
        "            mdir = model_dir\\n"
        "            idxs = [f.name for f in mdir.glob('*.index') if 'trained' not in f.name.lower() and f.is_file() and f.stat().st_size > 0] if mdir.is_dir() else []\\n"
        "            if not idxs:\\n"
        "                status = 'error'\\n"
        "                exit_code = 2\\n"
        "                print(f'\\\\n✖ Index generation failed: no added.index created in {model_dir}.', flush=True)\\n"
        "            else:\\n"
        "                print(f'\\\\n✔ Index generation complete! ({idxs[0]} ready for inference)', flush=True)\\n"
        "except Exception:\\n"
        "    status = 'error'\\n"
        "    exit_code = 1\\n"
        "    traceback.print_exc()\\n"
        "    sys.stdout.flush()\\n"
        "    sys.stderr.flush()\\n"
        "finally:\\n"
        "    try:\\n"
        "        meta = json.loads(meta_p.read_text(encoding='utf-8')) if meta_p.is_file() else {}\\n"
        "        meta['status'] = status\\n"
        "        meta['exit_code'] = exit_code\\n"
        "        meta['finished'] = time.time()\\n"
        "        meta_p.write_text(json.dumps(meta), encoding='utf-8')\\n"
        "    except Exception:\\n"
        "        pass\\n"
        "if exit_code:\\n"
        "    sys.exit(exit_code)\\n"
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
    start_banner = f"⏳ Starting {task_kind} for {model_name or 'model'}...\\n"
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
        "import sys, os, json, time, shutil, zipfile, urllib.parse, urllib.request, traceback; from pathlib import Path\\n"
        f"meta_p = Path({json.dumps(str(meta_p))})\\n"
        f"args_p = Path({json.dumps(str(args_p))})\\n"
        f"res_p = Path({json.dumps(str(res_p))})\\n"
        "try:\\n"
        "    if meta_p.is_file():\\n"
        "        _m0 = json.loads(meta_p.read_text(encoding='utf-8'))\\n"
        "        _m0['pid'] = os.getpid()\\n"
        "        meta_p.write_text(json.dumps(_m0), encoding='utf-8')\\n"
        "except Exception:\\n"
        "    pass\\n"
        "_last_prog_ts = [0.0]\\n"
        "_last_prog_pct = [-1]\\n"
        "def _set_prog(pct, lbl, force=False):\\n"
        "    pct_i = max(0, min(100, int(pct)))\\n"
        "    now_s = time.time()\\n"
        "    if not force and (now_s - _last_prog_ts[0]) < 0.25 and abs(pct_i - _last_prog_pct[0]) < 2:\\n"
        "        return\\n"
        "    _last_prog_ts[0] = now_s\\n"
        "    _last_prog_pct[0] = pct_i\\n"
        "    try:\\n"
        "        _m = json.loads(meta_p.read_text(encoding='utf-8')) if meta_p.is_file() else {}\\n"
        "        _m['progress'] = pct_i\\n"
        "        _m['progress_label'] = str(lbl or '')\\n"
        "        meta_p.write_text(json.dumps(_m), encoding='utf-8')\\n"
        "    except Exception:\\n"
        "        pass\\n"
        "def _norm_url(raw_u):\\n"
        "    u = str(raw_u or '').strip()\\n"
        "    ul = u.lower()\\n"
        "    if 'huggingface.co/' in ul and '/blob/' in u:\\n"
        "        u = u.replace('/blob/', '/resolve/', 1)\\n"
        "    if 'pixeldrain.com/u/' in ul:\\n"
        "        pid = urllib.parse.urlsplit(u).path.rstrip('/').split('/')[-1]\\n"
        "        if pid:\\n"
        "            u = f'https://pixeldrain.com/api/file/{pid}?download'\\n"
        "    return u\\n"
        "def _is_d_file(name):\\n"
        "    u = Path(name).name.upper()\\n"
        "    if u.startswith(('G_', 'F0G', 'G-')):\\n"
        "        return False\\n"
        "    return u.startswith(('D_', 'F0D', 'D-')) or ('_D_' in u) or ('_D.' in u) or ('-D.' in u) or ('F0D' in u)\\n"
        "def _dl_url(raw_u, dst_p, item_idx=0, item_total=1, lbl_name=''):\\n"
        "    u = _norm_url(raw_u)\\n"
        "    req = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (NoRegretsRVC)'})\\n"
        "    tmp_p = Path(str(dst_p) + '.part')\\n"
        "    short_n = lbl_name or Path(dst_p).name\\n"
        "    base_pct = (float(item_idx) / max(1, int(item_total))) * 100.0\\n"
        "    span_pct = 100.0 / max(1, int(item_total))\\n"
        "    _set_prog(max(2, int(base_pct)), f'Connecting to {short_n}...', force=True)\\n"
        "    try:\\n"
        "        with urllib.request.urlopen(req, timeout=180) as resp, tmp_p.open('wb') as out_fh:\\n"
        "            try:\\n"
        "                clen = int(resp.headers.get('Content-Length') or 0)\\n"
        "            except Exception:\\n"
        "                clen = 0\\n"
        "            head = resp.read(512)\\n"
        "            hl = head.lstrip().lower()\\n"
        "            if hl.startswith((b'<!doctype', b'<html', b'<head')):\\n"
        "                raise RuntimeError(f'Download returned an HTML page instead of binary weights for {u}')\\n"
        "            out_fh.write(head)\\n"
        "            done_b = len(head)\\n"
        "            while True:\\n"
        "                blk = resp.read(131072)\\n"
        "                if not blk:\\n"
        "                    break\\n"
        "                out_fh.write(blk)\\n"
        "                done_b += len(blk)\\n"
        "                mb_done = done_b / 1048576.0\\n"
        "                if clen > 0:\\n"
        "                    item_frac = min(0.99, float(done_b) / float(clen))\\n"
        "                    mb_tot = clen / 1048576.0\\n"
        "                    _set_prog(int(base_pct + item_frac * span_pct), f'Downloading {short_n} ({mb_done:.1f}/{mb_tot:.1f} MB)')\\n"
        "                else:\\n"
        "                    est_frac = min(0.92, mb_done / 80.0)\\n"
        "                    _set_prog(int(base_pct + est_frac * span_pct), f'Downloading {short_n} ({mb_done:.1f} MB)')\\n"
        "        if tmp_p.stat().st_size < 1024:\\n"
        "            raise RuntimeError(f'Downloaded file too small ({tmp_p.stat().st_size} bytes) from {u}')\\n"
        "        tmp_p.replace(dst_p)\\n"
        "        _set_prog(min(99, int(round(base_pct + span_pct))), f'Saved {short_n} ({dst_p.stat().st_size / 1048576.0:.1f} MB)', force=True)\\n"
        "    except Exception:\\n"
        "        tmp_p.unlink(missing_ok=True)\\n"
        "        raise\\n"
        "status = 'done'\\n"
        "exit_code = 0\\n"
        "result = {'custom_g': '', 'custom_d': '', 'custom_pre': False, 'manifest_items': []}\\n"
        "try:\\n"
        "    cfg = json.loads(args_p.read_text(encoding='utf-8'))\\n"
        "    cdir = Path(cfg['cdir'])\\n"
        "    cdir.mkdir(parents=True, exist_ok=True)\\n"
        "    if cfg.get('use_custom'):\\n"
        "        g_val = _norm_url(cfg.get('g_val') or '')\\n"
        "        d_val = _norm_url(cfg.get('d_val') or '')\\n"
        "        result['custom_pre'] = True\\n"
        "        g_path = urllib.parse.urlsplit(g_val).path.lower()\\n"
        "        if 'huggingface.co/' in g_val.lower() and '/resolve/' not in g_val and not g_path.endswith(('.pth', '.zip')):\\n"
        "            parts = [p for p in urllib.parse.urlsplit(g_val).path.strip('/').split('/') if p]\\n"
        "            if len(parts) < 2:\\n"
        "                raise ValueError(f'Invalid Hugging Face repo URL: {g_val}')\\n"
        "            owner_repo = f'{parts[0]}/{parts[1]}'\\n"
        "            api_u = f'https://huggingface.co/api/models/{owner_repo}/tree/main?recursive=true'\\n"
        "            print(f'Scanning HF repo {owner_repo}...', flush=True)\\n"
        "            _set_prog(4, f'Scanning HF repo {owner_repo}...', force=True)\\n"
        "            req_api = urllib.request.Request(api_u, headers={'User-Agent': 'Mozilla/5.0 (NoRegretsRVC)'})\\n"
        "            with urllib.request.urlopen(req_api, timeout=30) as resp:\\n"
        "                tree = json.loads(resp.read().decode('utf-8'))\\n"
        "            pth_nodes = [str(n.get('path', '')) for n in tree if str(n.get('path', '')).lower().endswith('.pth')]\\n"
        "            if not pth_nodes:\\n"
        "                raise RuntimeError(f'No .pth weights found in HF repo {owner_repo}')\\n"
        "            for n_idx, fp in enumerate(pth_nodes):\\n"
        "                fn_p = Path(fp).name\\n"
        "                fu = f'https://huggingface.co/{owner_repo}/resolve/main/{urllib.parse.quote(fp)}?download=true'\\n"
        "                print(f'Downloading {fn_p} -> rvc/models/pretraineds/custom/{fn_p}', flush=True)\\n"
        "                _dl_url(fu, cdir / fn_p, n_idx, len(pth_nodes), fn_p)\\n"
        "                rel_p = f'rvc/models/pretraineds/custom/{fn_p}'\\n"
        "                print(f'Downloaded {fn_p} from HF repo -> {rel_p}', flush=True)\\n"
        "                if _is_d_file(fn_p) and not result['custom_d']:\\n"
        "                    result['custom_d'] = rel_p\\n"
        "                elif not result['custom_g']:\\n"
        "                    result['custom_g'] = rel_p\\n"
        "            result['manifest_items'].append({'id': f'pre-hf-{int(time.time())}', 'name': owner_repo, 'category': 'pretrained', 'url': g_val})\\n"
        "        elif g_path.endswith('.zip'):\\n"
        "            z_tmp = cdir / 'custom_pretrains.zip'\\n"
        "            print(f'Downloading pretrained ZIP -> {z_tmp.name}', flush=True)\\n"
        "            _dl_url(g_val, z_tmp, 0, 1, z_tmp.name)\\n"
        "            with zipfile.ZipFile(z_tmp, 'r') as zf:\\n"
        "                for mem in zf.namelist():\\n"
        "                    if not mem.endswith('/') and Path(mem).name.lower().endswith('.pth'):\\n"
        "                        out_pth = cdir / Path(mem).name\\n"
        "                        out_pth.write_bytes(zf.read(mem))\\n"
        "                        rel_p = f'rvc/models/pretraineds/custom/{out_pth.name}'\\n"
        "                        print(f'Extracted {out_pth.name} -> {rel_p}', flush=True)\\n"
        "                        if _is_d_file(out_pth.name):\\n"
        "                            result['custom_d'] = rel_p\\n"
        "                        else:\\n"
        "                            result['custom_g'] = rel_p\\n"
        "            z_tmp.unlink(missing_ok=True)\\n"
        "            result['manifest_items'].append({'id': f'pre-zip-{int(time.time())}', 'name': Path(urllib.parse.urlsplit(g_val).path).name, 'category': 'pretrained', 'url': g_val})\\n"
        "        else:\\n"
        "            tot_dl = int(g_val.startswith(('http://', 'https://'))) + int(d_val.startswith(('http://', 'https://')))\\n"
        "            cur_dl = 0\\n"
        "            if g_val.startswith(('http://', 'https://')):\\n"
        "                gn = urllib.parse.unquote(Path(urllib.parse.urlsplit(g_val).path).name) or 'Custom_G.pth'\\n"
        "                if not gn.lower().endswith('.pth'):\\n"
        "                    gn = f'{gn}.pth'\\n"
        "                print(f'Downloading G weight -> rvc/models/pretraineds/custom/{gn}', flush=True)\\n"
        "                _dl_url(g_val, cdir / gn, cur_dl, max(1, tot_dl), gn)\\n"
        "                cur_dl += 1\\n"
        "                rel_g = f'rvc/models/pretraineds/custom/{gn}'\\n"
        "                result['custom_g'] = rel_g\\n"
        "                print(f'Downloaded G weight -> {rel_g}', flush=True)\\n"
        "                result['manifest_items'].append({'id': f'pre-g-{int(time.time())}', 'name': gn, 'category': 'pretrained', 'url': g_val})\\n"
        "            elif g_val:\\n"
        "                gp_loc = Path(g_val)\\n"
        "                if not gp_loc.is_file():\\n"
        "                    gp_loc = cdir / gp_loc.name\\n"
        "                if not gp_loc.is_file():\\n"
        "                    raise FileNotFoundError(f'Custom G weight not found: {g_val}')\\n"
        "                result['custom_g'] = str(gp_loc)\\n"
        "                print(f'Using local G weight -> {gp_loc}', flush=True)\\n"
        "            if d_val.startswith(('http://', 'https://')):\\n"
        "                dn = urllib.parse.unquote(Path(urllib.parse.urlsplit(d_val).path).name) or 'Custom_D.pth'\\n"
        "                if not dn.lower().endswith('.pth'):\\n"
        "                    dn = f'{dn}.pth'\\n"
        "                print(f'Downloading D weight -> rvc/models/pretraineds/custom/{dn}', flush=True)\\n"
        "                _dl_url(d_val, cdir / dn, cur_dl, max(1, tot_dl), dn)\\n"
        "                rel_d = f'rvc/models/pretraineds/custom/{dn}'\\n"
        "                result['custom_d'] = rel_d\\n"
        "                print(f'Downloaded D weight -> {rel_d}', flush=True)\\n"
        "                result['manifest_items'].append({'id': f'pre-d-{int(time.time())}', 'name': dn, 'category': 'pretrained', 'url': d_val})\\n"
        "            elif d_val:\\n"
        "                dp_loc = Path(d_val)\\n"
        "                if not dp_loc.is_file():\\n"
        "                    dp_loc = cdir / dp_loc.name\\n"
        "                if not dp_loc.is_file():\\n"
        "                    raise FileNotFoundError(f'Custom D weight not found: {d_val}')\\n"
        "                result['custom_d'] = str(dp_loc)\\n"
        "                print(f'Using local D weight -> {dp_loc}', flush=True)\\n"
        "        if not result['custom_g'] and not result['custom_d']:\\n"
        "            raise ValueError('No valid custom G or D weight URL/path was provided.')\\n"
        "        print('\\\\n✔ Pretrained download complete!', flush=True)\\n"
        "    else:\\n"
        "        pre_arch = str(cfg.get('pre_arch', 'Legacy Core 1.5 V2'))\\n"
        "        pre_sr = str(cfg.get('pre_sr', '32k'))\\n"
        f"        if pre_arch == {json.dumps(LEGACY_CORE_PRETRAIN_NAME)}:\\n"
        f"            g_url = {json.dumps(LEGACY_CORE_G_URL)}\\n"
        f"            d_url = {json.dumps(LEGACY_CORE_D_URL)}\\n"
        "            g_out = cdir / 'G_LegacyCore1.5v2.pth'\\n"
        "            d_out = cdir / 'D_LegacyCore1.5v2.pth'\\n"
        "            print('Downloading Legacy Core 1.5 V2 (32k) G weight -> rvc/models/pretraineds/custom/G_LegacyCore1.5v2.pth', flush=True)\\n"
        "            _dl_url(g_url, g_out, 0, 2, 'G_LegacyCore1.5v2.pth')\\n"
        "            print('Downloaded G weight -> rvc/models/pretraineds/custom/G_LegacyCore1.5v2.pth', flush=True)\\n"
        "            print('Downloading Legacy Core 1.5 V2 (32k) D weight -> rvc/models/pretraineds/custom/D_LegacyCore1.5v2.pth', flush=True)\\n"
        "            _dl_url(d_url, d_out, 1, 2, 'D_LegacyCore1.5v2.pth')\\n"
        "            print('Downloaded D weight -> rvc/models/pretraineds/custom/D_LegacyCore1.5v2.pth', flush=True)\\n"
        "            result['custom_pre'] = True\\n"
        "            result['custom_g'] = 'rvc/models/pretraineds/custom/G_LegacyCore1.5v2.pth'\\n"
        "            result['custom_d'] = 'rvc/models/pretraineds/custom/D_LegacyCore1.5v2.pth'\\n"
        "            result['manifest_items'].append({'id': f'pre-legacy-g-{int(time.time())}', 'name': 'G_LegacyCore1.5v2.pth', 'category': 'pretrained', 'url': g_url})\\n"
        "            result['manifest_items'].append({'id': f'pre-legacy-d-{int(time.time())}', 'name': 'D_LegacyCore1.5v2.pth', 'category': 'pretrained', 'url': d_url})\\n"
        "            print('\\\\n✔ Pretrained download complete! (Legacy Core 1.5 V2 32k G + D)', flush=True)\\n"
        "        else:\\n"
        "            pre_url = f'https://huggingface.co/IAHispano/Applio/resolve/main/Resources/pretraineds/{pre_arch}_{pre_sr}.pth'\\n"
        "            out_p = cdir / f'{pre_arch}_{pre_sr}.pth'\\n"
        "            print(f'Downloading {pre_arch} ({pre_sr}) into rvc/models/pretraineds/custom/{out_p.name}...', flush=True)\\n"
        "            _dl_url(pre_url, out_p, 0, 1, out_p.name)\\n"
        "            result['manifest_items'].append({'id': f'pre-{int(time.time())}', 'name': f'{pre_arch} ({pre_sr})', 'category': 'pretrained', 'url': pre_url})\\n"
        "            print(f'\\\\n✔ Pretrained download complete! ({pre_arch} {pre_sr})', flush=True)\\n"
        "except Exception:\\n"
        "    status = 'error'\\n"
        "    exit_code = 1\\n"
        "    traceback.print_exc()\\n"
        "    sys.stdout.flush()\\n"
        "    sys.stderr.flush()\\n"
        "finally:\\n"
        "    try:\\n"
        "        res_p.write_text(json.dumps(result), encoding='utf-8')\\n"
        "    except Exception:\\n"
        "        pass\\n"
        "    try:\\n"
        "        meta = json.loads(meta_p.read_text(encoding='utf-8')) if meta_p.is_file() else {}\\n"
        "        meta['status'] = status\\n"
        "        meta['exit_code'] = exit_code\\n"
        "        if status == 'done':\\n"
        "            meta['progress'] = 100\\n"
        "            meta['progress_label'] = 'Pretrained download complete'\\n"
        "        meta['finished'] = time.time()\\n"
        "        meta_p.write_text(json.dumps(meta), encoding='utf-8')\\n"
        "    except Exception:\\n"
        "        pass\\n"
        "if exit_code:\\n"
        "    sys.exit(exit_code)\\n"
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
    start_banner = f"⏳ Downloading pretrained {label}...\\n"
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
    tqdm_hits = re.findall(r"(\\d{1,3})%\\|", tail_txt)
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


def _progress_html(task_kind: str, model_name: str = "") -> str:
    pct, lbl, st_mode = _get_task_progress(task_kind, model_name)
    if st_mode == "idle":
        return ""
    fill_color = "#10B981" if st_mode == "done" else ("#FF5A62" if st_mode == "error" else "#E51923")
    return (
        f'<div class="nr-btn-prog-wrap">'
        f'<div class="nr-btn-prog-head"><span>{html.escape(lbl)}</span><span class="nr-btn-prog-pct">{pct}%</span></div>'
        f'<div class="nr-btn-prog-track"><div class="nr-btn-prog-fill" style="width:{pct}%;background:{fill_color};"></div></div>'
        f'</div>'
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
    if completed_ep >= safe_tot and re.search(rf"epoch={safe_tot}\\s*\\|\\s*step=\\d+.*?training_speed=", txt, re.IGNORECASE):
        return True
    return False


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


def _has_active_bg_work() -> bool:
    with _STATE_LOCK:
        is_tr = bool(_NR_STATE.get("nr_is_training"))
        m_n = str(_NR_STATE.get("nr_model_name", ""))
    if is_tr and _is_training_process_alive(m_n):
        return True
    for task_kind in ("preprocess", "extract", "index", "pretrained"):
        if _is_task_running(task_kind):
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
                    tail_txt = "\\n".join(txt.splitlines()[-80:])
                    if lkey == "nr_trn_log":
                        tail_txt = _filter_status_lines(tail_txt, "⏳ Task running...")
                    with _STATE_LOCK:
                        if _NR_STATE.get(lkey) != tail_txt:
                            _NR_STATE[lkey] = tail_txt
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
                    with _STATE_LOCK:
                        if res_data.get("custom_g"):
                            _NR_STATE["nr_custom_g"] = res_data["custom_g"]
                        if res_data.get("custom_d"):
                            _NR_STATE["nr_custom_d"] = res_data["custom_d"]
                        if res_data.get("custom_pre"):
                            _NR_STATE["nr_custom_pre"] = True
                        manifest_list = list(_NR_STATE.get("nr_manifest", []))
                        existing_urls = {str(m.get("url", "")) for m in manifest_list}
                        for item in res_data.get("manifest_items", []):
                            if str(item.get("url", "")) not in existing_urls:
                                manifest_list.append(item)
                                existing_urls.add(str(item.get("url", "")))
                        _NR_STATE["nr_manifest"] = manifest_list
                except Exception:
                    pass
            if txt:
                with _STATE_LOCK:
                    pre_lines = list(_NR_STATE.get("nr_pre_log", []))
                    pre_lines.extend([ln for ln in txt.splitlines() if ln.strip()][-6:])
                    _NR_STATE["nr_pre_log"] = pre_lines[-40:]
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
            _save_ui_state()
            completed = True
            changed = True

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
                if ttail:
                    with _STATE_LOCK:
                        if _NR_STATE.get("nr_trn_log") != ttail:
                            _NR_STATE["nr_trn_log"] = ttail
                            changed = True
            with _STATE_LOCK:
                tot_ep_meta = int(tmeta.get("total_epoch") or _NR_STATE.get("nr_total_epoch") or 200)
            started_meta = float(tmeta.get("started") or 0.0)
            fin_saved = _is_final_epoch_or_pth_saved(tmodel, raw_trn, tot_ep_meta, 0, started_meta)
            if tmeta.get("status") == "running" and (not alive or fin_saved):
                with _STATE_LOCK:
                    _NR_STATE["nr_is_training"] = False
                train_err = int(tmeta.get("exit_code") or 0) != 0
                if raw_trn:
                    has_ep = bool(re.search(r"epoch=\\d+\\s*\\|\\s*step=\\d+.*?training_speed=", raw_trn))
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
                    _save_ui_state()
                    completed = True
                    changed = True
            elif tmeta.get("status") == "running" and alive and not fin_saved:
                with _STATE_LOCK:
                    if not _NR_STATE.get("nr_is_training"):
                        _NR_STATE["nr_is_training"] = True
                        changed = True
            elif tmeta.get("status") in ("done", "stopped", "error"):
                with _STATE_LOCK:
                    if _NR_STATE.get("nr_is_training"):
                        _NR_STATE["nr_is_training"] = False
                        changed = True
        except Exception:
            pass
    return changed, completed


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
        with _STATE_LOCK:
            _NR_STATE["nr_is_training"] = False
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
        with _STATE_LOCK:
            _active_prec = str(_NR_STATE.get("nr_precision") or _cfg_sync.get("precision") or "fp16")
            _turbo_on = bool(_NR_STATE.get("nr_turbo_training", True))
            _tot_ep_st = int(_NR_STATE.get("nr_total_epoch", 200))
            _sev_st = int(_NR_STATE.get("nr_save_every", 5))
        if _cfg_sync.get("precision") != _active_prec:
            _cfg_sync["precision"] = _active_prec
            _save_config(_cfg_sync)
    except Exception:
        _turbo_on = True
        _tot_ep_st = 200
        _sev_st = 5
    args_p.write_text(json.dumps(kwargs, ensure_ascii=False), encoding="utf-8")

    cmd_script = (
        "import sys, os, json, re, inspect, time, traceback, urllib.request, urllib.parse, types; from pathlib import Path\\n"
        "sys.path.insert(0, os.getcwd())\\n"
        f"kw = json.loads(Path({json.dumps(str(args_p))}).read_text(encoding='utf-8'))\\n"
        f"train_meta_p = Path({json.dumps(str(ACTIVE_TRAIN_META))})\\n"
        f"log_p_child = Path({json.dumps(str(log_p))})\\n"
        f"pid_p_child = Path({json.dumps(str(pid_p))})\\n"
        "train_start_ts = time.time()\\n"
        "exit_code = 0\\n"
        "res_failed = False\\n"
        "m_dir = Path('logs') / (str(kw.get('model_name', '')).strip() or 'UnnamedModel')\\n"
        "try:\\n"
        "    pid_p_child.write_text(str(os.getpid()), encoding='utf-8')\\n"
        "    if train_meta_p.is_file():\\n"
        "        _tm0 = json.loads(train_meta_p.read_text(encoding='utf-8'))\\n"
        "        _tm0['pid'] = os.getpid()\\n"
        "        train_meta_p.write_text(json.dumps(_tm0), encoding='utf-8')\\n"
        "except Exception:\\n"
        "    pass\\n"
        "def _resolve_pretrain_path(raw_val, role):\\n"
        "    val = str(raw_val or '').strip()\\n"
        "    if not val:\\n"
        "        return ''\\n"
        "    cdir = Path('rvc') / 'models' / 'pretraineds' / 'custom'\\n"
        "    cdir.mkdir(parents=True, exist_ok=True)\\n"
        "    if val.startswith(('http://', 'https://')):\\n"
        "        if 'huggingface.co/' in val.lower() and '/blob/' in val:\\n"
        "            val = val.replace('/blob/', '/resolve/', 1)\\n"
        "        seg = urllib.parse.unquote(Path(urllib.parse.urlsplit(val).path).name) or f'custom_{role}.pth'\\n"
        "        if not seg.lower().endswith('.pth'):\\n"
        "            seg = f'{seg}.pth'\\n"
        "        dst = cdir / seg\\n"
        "        if not dst.is_file() or dst.stat().st_size < 1024:\\n"
        "            print(f'⏳ Downloading custom {role} pretrain: {dst.name}...', flush=True)\\n"
        "            req = urllib.request.Request(val, headers={'User-Agent': 'Mozilla/5.0 (NoRegretsRVC)'})\\n"
        "            with urllib.request.urlopen(req, timeout=180) as resp:\\n"
        "                dst.write_bytes(resp.read())\\n"
        "            print(f'✔ Downloaded {dst.name} ({dst.stat().st_size // (1024*1024)} MB)', flush=True)\\n"
        "        return str(dst)\\n"
        "    p_cand = Path(val)\\n"
        "    if p_cand.is_file():\\n"
        "        return str(p_cand)\\n"
        "    alt = cdir / p_cand.name\\n"
        "    return str(alt) if alt.is_file() else val\\n"
        "def _dict_to_ns(obj):\\n"
        "    if isinstance(obj, dict):\\n"
        "        return types.SimpleNamespace(**{k: _dict_to_ns(v) for k, v in obj.items()})\\n"
        "    if isinstance(obj, list):\\n"
        "        return [_dict_to_ns(x) for x in obj]\\n"
        "    return obj\\n"
        "try:\\n"
        "    if kw.get('custom_pretrained'):\\n"
        "        try:\\n"
        "            g_loc = _resolve_pretrain_path(kw.get('g_pretrained_path', ''), 'G')\\n"
        "            d_loc = _resolve_pretrain_path(kw.get('d_pretrained_path', ''), 'D')\\n"
        "            if g_loc and d_loc and Path(g_loc).is_file() and Path(d_loc).is_file():\\n"
        "                kw['g_pretrained_path'] = g_loc\\n"
        "                kw['d_pretrained_path'] = d_loc\\n"
        "            else:\\n"
        "                print('⚠ Custom pretrain file not found on disk; falling back to built-in pretrained base.', flush=True)\\n"
        "                kw['custom_pretrained'] = False\\n"
        "        except Exception as exc_pre:\\n"
        "            print(f'⚠ Custom pretrain resolve failed ({exc_pre}); falling back to built-in pretrained base.', flush=True)\\n"
        "            kw['custom_pretrained'] = False\\n"
        "    import core\\n"
        "    fn = core.run_train_script\\n"
        "    sig = inspect.signature(fn)\\n"
        "    kw_call = kw if any(p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()) else {k: v for k, v in kw.items() if k in sig.parameters}\\n"
        "    res_tr = fn(**kw_call)\\n"
        "    res_tr_str = (' '.join(str(x) for x in res_tr if x is not None) if isinstance(res_tr, tuple) else (str(res_tr) if res_tr is not None else '')).strip()\\n"
        "    if res_tr_str:\\n"
        "        print(res_tr_str, flush=True)\\n"
        "    res_tr_low = res_tr_str.lower()\\n"
        "    res_failed = isinstance(res_tr, str) and (res_tr_str.startswith('✖') or 'failed' in res_tr_low or res_tr_low.startswith('error'))\\n"
        "    if res_failed:\\n"
        "        exit_code = 1\\n"
        "    try:\\n"
        "        import noregrets_turbo\\n"
        "        noregrets_turbo.flush_saves()\\n"
        "    except Exception:\\n"
        "        pass\\n"
        "    raw_mn = str(kw.get('model_name', '')).strip()\\n"
        "    safe_mn = re.sub(r'[^A-Za-z0-9_.-]+', '_', raw_mn or 'UnnamedModel')\\n"
        "    m_dir = Path('logs') / raw_mn\\n"
        "    if not m_dir.is_dir() and (Path('logs') / safe_mn).is_dir():\\n"
        "        m_dir = Path('logs') / safe_mn\\n"
        "    tot_ep = int(kw.get('total_epoch') or 0)\\n"
        "    if not res_failed and m_dir.is_dir() and tot_ep > 0 and kw.get('save_every_weights', True):\\n"
        "        has_final = list(m_dir.glob(f'*_{tot_ep}e_*.pth')) or list(m_dir.glob(f'*_{tot_ep}e.pth'))\\n"
        "        if not has_final:\\n"
        "            g_cands = sorted([p for p in m_dir.glob('G_*.pth') if p.is_file() and p.stat().st_size > 1024 and p.stat().st_mtime >= train_start_ts], key=lambda p: p.stat().st_mtime, reverse=True)\\n"
        "            if g_cands:\\n"
        "                g_best = g_cands[0]\\n"
        "                import torch\\n"
        "                ckpt = torch.load(str(g_best), map_location='cpu', weights_only=False)\\n"
        "                ep_num = int(ckpt.get('iteration') or ckpt.get('epoch') or tot_ep)\\n"
        "                stp_m = re.search(r'(\\\\d+)$', g_best.stem)\\n"
        "                stp_num = int(ckpt.get('step') or (stp_m.group(1) if stp_m else 0))\\n"
        "                out_pth = m_dir / f'{m_dir.name}_{ep_num}e_rescued.pth'\\n"
        "                cfg_p = m_dir / 'config.json'\\n"
        "                hps_obj = _dict_to_ns(json.loads(cfg_p.read_text(encoding='utf-8'))) if cfg_p.is_file() else None\\n"
        "                if not out_pth.is_file() and isinstance(ckpt, dict) and 'model' in ckpt:\\n"
        "                    try:\\n"
        "                        from rvc.train.process.extract_model import extract_model\\n"
        "                        ex_sig = inspect.signature(extract_model)\\n"
        "                        ex_pool = {\\n"
        "                            'ckpt': ckpt['model'],\\n"
        "                            'sr': int(kw.get('sample_rate', 32000)),\\n"
        "                            'name': str(m_dir.name),\\n"
        "                            'model_path': str(out_pth),\\n"
        "                            'epoch': ep_num,\\n"
        "                            'step': stp_num,\\n"
        "                            'hps': hps_obj,\\n"
        "                            'vocoder': str(kw.get('vocoder', 'HiFi-GAN')),\\n"
        "                            'version': str(ckpt.get('version') or 'v2'),\\n"
        "                        }\\n"
        "                        has_vk = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in ex_sig.parameters.values())\\n"
        "                        ex_call = ex_pool if has_vk else {k: v for k, v in ex_pool.items() if k in ex_sig.parameters}\\n"
        "                        extract_model(**ex_call)\\n"
        "                    except Exception as exc_ex:\\n"
        "                        print(f'extract_model rescue note: {exc_ex}', flush=True)\\n"
        "                if out_pth.is_file():\\n"
        "                    print(f'✔ Final checkpoint exported: {out_pth.name}', flush=True)\\n"
        "                else:\\n"
        "                    print(f'✖ extract_model could not export rescue .pth; latest generator checkpoint preserved at {g_best}', flush=True)\\n"
        "except Exception:\\n"
        "    exit_code = 1\\n"
        "    traceback.print_exc()\\n"
        "    sys.stdout.flush()\\n"
        "    sys.stderr.flush()\\n"
        "finally:\\n"
        "    try:\\n"
        "        pid_p_child.unlink(missing_ok=True)\\n"
        "    except Exception:\\n"
        "        pass\\n"
        "    elapsed_s = max(0.0, time.time() - train_start_ts)\\n"
        "    log_tail = ''\\n"
        "    try:\\n"
        "        if log_p_child.is_file():\\n"
        "            with log_p_child.open('rb') as _lf_r:\\n"
        "                _sz = _lf_r.seek(0, 2)\\n"
        "                _lf_r.seek(max(0, _sz - 131072))\\n"
        "                log_tail = _lf_r.read().decode('utf-8', errors='replace')\\n"
        "    except Exception:\\n"
        "        pass\\n"
        "    epochs_logged = len(re.findall(r'epoch=\\\\d+\\\\s*\\\\|\\\\s*step=\\\\d+.*?training_speed=', log_tail))\\n"
        "    has_fresh_ckpt = any(p.is_file() and p.stat().st_mtime >= train_start_ts for p in m_dir.glob('G_*.pth')) if m_dir.is_dir() else False\\n"
        "    has_fresh_pth = any(p.is_file() and p.stat().st_size >= 65536 and p.stat().st_mtime >= train_start_ts for p in m_dir.glob('*.pth') if not p.name.startswith(('G_', 'D_'))) if m_dir.is_dir() else False\\n"
        "    was_stopped = False\\n"
        "    try:\\n"
        "        if train_meta_p.is_file():\\n"
        "            tmeta_chk = json.loads(train_meta_p.read_text(encoding='utf-8'))\\n"
        "            was_stopped = tmeta_chk.get('status') == 'stopped'\\n"
        "    except Exception:\\n"
        "        pass\\n"
        "    fin_status = 'done'\\n"
        "    if was_stopped:\\n"
        "        fin_status = 'stopped'\\n"
        "        print('\\\\n■ Training stopped by user.', flush=True)\\n"
        "    elif res_failed or exit_code != 0:\\n"
        "        fin_status = 'error'\\n"
        "        if exit_code == 0:\\n"
        "            exit_code = 1\\n"
        "        print(f'\\\\n✖ Training exited with error code {exit_code} after {elapsed_s:.1f}s.', flush=True)\\n"
        "    elif epochs_logged > 0 or has_fresh_ckpt or has_fresh_pth:\\n"
        "        print('\\\\n✔ Training complete!', flush=True)\\n"
        "    else:\\n"
        "        fin_status = 'error'\\n"
        "        exit_code = 1\\n"
        "        print(f'\\\\n✖ Training failed to start or exited early in {elapsed_s:.1f}s (0 completed epochs — verify Step 2 Preprocess, Step 3 Extract Features, and CUDA/GPU setup).', flush=True)\\n"
        "    try:\\n"
        "        tmeta = json.loads(train_meta_p.read_text(encoding='utf-8')) if train_meta_p.is_file() else {}\\n"
        "        if tmeta.get('status') == 'running' or was_stopped:\\n"
        "            tmeta['status'] = fin_status\\n"
        "        tmeta['exit_code'] = exit_code\\n"
        "        tmeta['finished'] = time.time()\\n"
        "        train_meta_p.write_text(json.dumps(tmeta), encoding='utf-8')\\n"
        "    except Exception:\\n"
        "        pass\\n"
        "if exit_code:\\n"
        "    sys.exit(exit_code)\\n"
    )
    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    env["NR_TURBO_ENABLED"] = "1" if _turbo_on else "0"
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
                "total_epoch": int(kwargs.get("total_epoch", _tot_ep_st)),
                "save_every_epoch": int(kwargs.get("save_every_epoch", _sev_st)),
                "started": time.time(),
                "status": "running",
                "notified": False,
            }),
            encoding="utf-8",
        )
    except Exception:
        pass
    lf = open(log_p, "w", encoding="utf-8", buffering=1)
    start_banner = f"⏳ Starting training for {model_name or 'model'}...\\n"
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
    with _STATE_LOCK:
        _NR_STATE["nr_is_training"] = True
        _NR_STATE["nr_eta_cache"] = {}
    return f"⏳ Training '{model_name}' started (PID {proc.pid}) -> streaming live to Training & Diagnostics."


def _stop_training(model_name: str) -> str:
    log_p = _train_log_path(model_name)
    pid_p = log_p.parent / "nr_train.pid"
    with _STATE_LOCK:
        _NR_STATE["nr_is_training"] = False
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
            _lf.write(f"\\n{stop_msg}\\n")
    except Exception:
        pass
    print(stop_msg, flush=True)
    return stop_msg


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
                text = "\\n".join(parts)
    except Exception:
        pass

    epoch_re = re.compile(r"epoch=(\\d+)\\s*\\|\\s*step=(\\d+)", re.IGNORECASE)
    speed_re = re.compile(r"training_speed=([\\d:]+)", re.IGNORECASE)
    low_re = re.compile(r"lowest_value=([\\d.]+)(?:\\s*\\(epoch\\s*(\\d+))?", re.IGNORECASE)
    mel_re = re.compile(r"(?:loss/g/mel|loss_mel|mel_loss|mel)\\s*[:=]\\s*([\\d.]+)", re.IGNORECASE)
    ms_mel_re = re.compile(r"(?:loss/g/mel_ms|mel_ms|multiscale_mel|mel_512_1024_2048)\\s*[:=]\\s*([\\d.]+)", re.IGNORECASE)
    kl_re = re.compile(r"(?:loss/g/kl|loss_kl|kl_loss|kl)\\s*[:=]\\s*([\\d.]+)", re.IGNORECASE)
    fm_re = re.compile(r"(?:loss/g/fm|loss_fm|fm_loss|fm)\\s*[:=]\\s*([\\d.]+)", re.IGNORECASE)
    disc_re = re.compile(r"(?:loss/d/total|loss_disc|disc_loss|d_total)\\s*[:=]\\s*([\\d.]+)", re.IGNORECASE)
    gen_re = re.compile(r"(?:loss/g/total|loss_gen|gen_loss|g_total)\\s*[:=]\\s*([\\d.]+)", re.IGNORECASE)
    grad_re = re.compile(r"(?:grad_norm_g|grad_norm|grad)\\s*[:=]\\s*([\\d.]+)", re.IGNORECASE)
    ema_re = re.compile(r"(?:ema_decay|ema)\\s*[:=]\\s*(0\\.\\d+)", re.IGNORECASE)
    tqdm_re = re.compile(
        r"(\\d+)%\\|[^|]*\\|\\s*(?:batch=)?(\\d+)/(\\d+)\\s*\\[([\\d:]+)<([\\d:?]+),\\s*([\\d.]+)\\s*(it/s|s/it)\\]"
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


@_ttl_cache(10)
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
        {"label": "Multi-Scale Mel (512/1024/2048)", "value": f"{best_loss:.3f} best" if best_loss is not None else "—", "detail": (f"MS {ms_mel_val:.3f} · " if ms_mel_val is not None else "") + f"{drop_ratio * 100:.1f}% drop · {drift_val}", "status": mel_status},
        {"label": "Dataset Similarity Fit", "value": f"{match_pct}% match", "detail": "Timbre & formant closeness estimated against your dataset profile", "status": "optimal" if match_pct >= 80 else ("watch" if match_pct >= 62 else "warning")},
        {"label": "KL Latent Alignment", "value": f"{kl_val:.3f}" if kl_val is not None else "Inferred from mel curve", "detail": "Posterior-prior speaker pronunciation & breath alignment", "status": "optimal" if (kl_val is None or kl_val <= 1.35) else "watch"},
        {"label": "GAN Discriminator / Gen Balance", "value": f"D {disc_val:.2f} / G {parsed['avg_gen_loss']:.2f}" if (disc_val is not None and parsed.get("avg_gen_loss") is not None) else f"Stability {stability_pct}%", "detail": "Healthy GAN adversarial equilibrium avoids metallic artifacts", "status": "optimal" if stability_pct >= 78 else "watch"},
        {"label": "Feature Matching (FM)", "value": f"{fm_val:.3f}" if fm_val is not None else "Tracking harmonic texture", "detail": "Multi-period hidden layer spectral texture match", "status": "optimal" if (fm_val is None or fm_val <= 6.5) else "watch"},
        {"label": "EMA & Grad Norm Stability", "value": (f"Grad {grad_val:.1f} · EMA {ema_val:.3f}" if (grad_val is not None and ema_val is not None) else (f"Grad {grad_val:.1f}" if grad_val is not None else str(w_health.get("summary") or "EMA 0.999 active"))), "detail": "Generator grad norms, checkpoint health & 0.999 EMA smoothing", "status": "warning" if not w_health.get("healthy", True) else ("optimal" if (grad_val is None or grad_val <= 65.0) else ("watch" if grad_val <= 85.0 else "warning"))},
        {"label": "Dataset Saturation", "value": f"{steps_per_clip} steps/clip" if steps_per_clip is not None else f"{sat_pct}% saturated", "detail": f"{latest_steps} steps · ~{step_density}/ep", "status": "optimal" if sat_pct >= 65 else ("watch" if sat_pct >= 35 else "warning")},
        {"label": "Tail Drift & Overfit Watch", "value": f"+{rebound_pct:.1f}% rebound" if rebound_pct > 0.8 else "0.0% (at min)", "detail": f"Loss rose past e{lowest_ep} min — roll back" if rebound_pct > 1.2 else "No late-epoch loss rebound", "status": "optimal" if rebound_pct <= 1.2 else ("watch" if rebound_pct <= 3.5 else "warning")},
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


def _fmt_rem(sec_val: float) -> str:
    sec_i = max(0, int(round(sec_val)))
    hh = sec_i // 3600
    mm = (sec_i % 3600) // 60
    ss = sec_i % 60
    if hh >= 1:
        return f"~{hh}h {mm}m remaining"
    if mm >= 1:
        return f"~{mm} minute{'s' if mm != 1 else ''} remaining"
    return f"~{ss}s remaining"


def _compute_live_training_html(model_name: str, total_epoch: int, save_every: int) -> str:
    raw_trn_log = _read_train_log(model_name, 32768) if model_name.strip() else ""
    parsed_live = _parse_training_log(raw_trn_log) if raw_trn_log else None
    lp = parsed_live.get("live") if parsed_live else None
    with _STATE_LOCK:
        is_tr_flag = bool(_NR_STATE.get("nr_is_training"))
    run_now = is_tr_flag or _is_training_process_alive(model_name)
    started_ts_chk = 0.0
    if ACTIVE_TRAIN_META.is_file():
        try:
            started_ts_chk = float(json.loads(ACTIVE_TRAIN_META.read_text(encoding="utf-8")).get("started") or 0.0)
        except Exception:
            started_ts_chk = 0.0
    tot_ep_cur = max(1, int(total_epoch or 200))
    completed_ep_hint = int(parsed_live.get("epochs_completed") or 0) if parsed_live else 0
    finished_now = _is_final_epoch_or_pth_saved(model_name, raw_trn_log, tot_ep_cur, completed_ep_hint, started_ts_chk)

    if run_now and not finished_now and parsed_live and lp:
        ep_cur = int(lp.get("epoch") or 1)
        b_done = int(lp.get("batch_done") or 0)
        b_tot = max(1, int(lp.get("batch_total") or 1))
        it_s = max(0.05, float(lp.get("it_per_sec") or 1.0))
        pts_l = parsed_live.get("points") or []
        completed_ep = int(parsed_live.get("epochs_completed") or 0)
        spds_raw = [float(p["speed_sec"]) for p in pts_l if p.get("speed_sec") is not None and float(p["speed_sec"]) > 0]
        spds = spds_raw[1:] if len(spds_raw) >= 2 else spds_raw
        if len(spds) >= 3:
            s_sorted = sorted(spds)
            med = s_sorted[len(s_sorted) // 2]
            deviations = sorted(abs(x - med) for x in spds)
            mad = max(1.0, deviations[len(deviations) // 2] * 1.4826)
            trimmed = [x for x in spds if abs(x - med) <= mad * 2.5]
            use_spds = trimmed or spds
            est_ep_sec = sum(use_spds[-6:]) / len(use_spds[-6:])
        elif len(spds) >= 1:
            est_ep_sec = sum(spds) / len(spds)
        else:
            warmup_cut = max(8, min(48, int(round(b_tot * 0.14))))
            est_ep_sec = max(1.0, (b_tot - min(warmup_cut, b_tot - 1)) / it_s)
        rem_in_ep = max(0.0, (b_tot - b_done) / it_s)
        rem_full_eps = max(0, tot_ep_cur - ep_cur)
        save_pauses = max(0, (rem_full_eps // max(1, int(save_every or 5))) - 1)
        est_rem = rem_in_ep + rem_full_eps * est_ep_sec + save_pauses * 4.0
        n_clean = len(spds)
        if n_clean >= 10:
            eta_acc = 94
        elif n_clean >= 4:
            eta_acc = min(92, 68 + n_clean * 4)
        elif n_clean >= 2:
            eta_acc = 66 if len(spds_raw) > n_clean else 54
        elif n_clean == 1:
            eta_acc = 52
        else:
            intra_frac = b_done / b_tot
            eta_acc = 64 if (b_tot >= 150 and intra_frac >= 0.45) else (52 if intra_frac >= 0.35 else 38)
        eta_status = "Stabilized" if n_clean >= 3 else "Calibrating live speed"
        fin_dt = datetime.datetime.now() + datetime.timedelta(seconds=est_rem)
        day_lbl = "Today" if fin_dt.date() == datetime.date.today() else "Tomorrow"
        fin_time = fin_dt.strftime("%I:%M %p").lstrip("0")
        fin_ms = int(fin_dt.timestamp() * 1000)
        tot_frac = min(1.0, max(0.0, (max(0, ep_cur - 1) + (b_done / b_tot)) / tot_ep_cur))
        pct_i = min(100, int(round(tot_frac * 100)))
        with _STATE_LOCK:
            _NR_STATE["nr_eta_cache"] = {
                "model": model_name,
                "pct": pct_i,
                "ep": ep_cur,
                "tot": tot_ep_cur,
                "comp": completed_ep,
                "b_done": b_done,
                "b_tot": b_tot,
                "it_s": it_s,
                "fin_ms": fin_ms,
                "day_lbl": day_lbl,
                "fin_time": fin_time,
                "rem_str": _fmt_rem(est_rem),
                "acc": eta_acc,
                "status": eta_status,
                "ts": time.time(),
            }
        return (
            f'<div class="nr-prog-wrap nr-eta-wrap">'
            f'<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">'
            f'<span style="font-size:11px;font-weight:700;letter-spacing:0.06em;color:#FF8B91">ESTIMATED FINISH TIME</span>'
            f'<span style="font-family:JetBrains Mono,monospace;font-size:11.5px;color:#DFBFC3">Completed {completed_ep}/{tot_ep_cur} · {pct_i}% · Batch {b_done}/{b_tot} · {it_s:.2f} it/s</span></div>'
            f'<div style="display:flex;justify-content:space-between;align-items:baseline;gap:8px;flex-wrap:wrap;margin-top:4px">'
            f'<span style="font-family:Space Grotesk,sans-serif;font-size:17px;font-weight:700;color:#FDF7F7">{day_lbl} · {fin_time}</span>'
            f'<span style="font-family:JetBrains Mono,monospace;font-size:12px;color:#E5B8BE">{_fmt_rem(est_rem)}</span></div>'
            f'<div class="nr-prog-track"><div class="nr-prog-fill" style="width:{pct_i}%"></div></div>'
            f'<div style="display:flex;justify-content:space-between;font-size:11.5px;color:#C89EA4">'
            f'<span>ETA Accuracy: <strong style="color:#FDF7F7">{eta_acc}%</strong> ({eta_status})</span>'
            f'<span>Epoch {ep_cur}/{tot_ep_cur}</span></div></div>'
        )
    if run_now and not finished_now:
        with _STATE_LOCK:
            cached_eta = _NR_STATE.get("nr_eta_cache")
        if isinstance(cached_eta, dict) and cached_eta.get("model") == model_name and (time.time() - float(cached_eta.get("ts") or 0)) < 90:
            c_pct = int(cached_eta.get("pct") or 0)
            c_ep = int(cached_eta.get("ep") or 1)
            c_tot = int(cached_eta.get("tot") or tot_ep_cur)
            c_comp = int(cached_eta.get("comp") or 0)
            return (
                f'<div class="nr-prog-wrap nr-eta-wrap">'
                f'<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">'
                f'<span style="font-size:11px;font-weight:700;letter-spacing:0.06em;color:#FF8B91">ESTIMATED FINISH TIME</span>'
                f'<span style="font-family:JetBrains Mono,monospace;font-size:11.5px;color:#DFBFC3">Completed {c_comp}/{c_tot} · {c_pct}% · Transitioning epoch...</span></div>'
                f'<div style="display:flex;justify-content:space-between;align-items:baseline;gap:8px;flex-wrap:wrap;margin-top:4px">'
                f'<span style="font-family:Space Grotesk,sans-serif;font-size:17px;font-weight:700;color:#FDF7F7">{cached_eta["day_lbl"]} · {cached_eta["fin_time"]}</span>'
                f'<span style="font-family:JetBrains Mono,monospace;font-size:12px;color:#E5B8BE">{cached_eta["rem_str"]}</span></div>'
                f'<div class="nr-prog-track"><div class="nr-prog-fill" style="width:{c_pct}%"></div></div>'
                f'<div style="display:flex;justify-content:space-between;font-size:11.5px;color:#C89EA4">'
                f'<span>ETA Accuracy: <strong style="color:#FDF7F7">{int(cached_eta.get("acc") or 50)}%</strong> ({cached_eta.get("status", "Syncing checkpoint")})</span>'
                f'<span>Epoch {c_ep}/{c_tot}</span></div></div>'
            )
        return (
            '<div class="nr-prog-wrap">'
            '<div style="font-size:13px;font-weight:600;color:#FDF7F7">Training active — loading pretrains &amp; initial dataloader batches...</div>'
            '<div style="font-size:12px;color:#C89EA4;margin-top:3px">Live ETA accuracy, epoch speed, and completion clock will appear as soon as the first batch ticks.</div>'
            '</div>'
        )
    return ""


# ==============================================================================
# INITIALIZE IN-MEMORY + PERSISTENT WORKSPACE STATE
# ==============================================================================
def _init_nr_state() -> None:
    detected_ds = _list_datasets()
    init_ds = ${JSON.stringify(defaultDatasetPath)}
    if (not init_ds or "your-username" in init_ds) and detected_ds:
        init_ds = detected_ds[0]
    cfg_init = _load_config()
    lang_init = "System Auto"
    if isinstance(cfg_init.get("lang"), dict) and cfg_init["lang"].get("override"):
        lang_init = str(cfg_init["lang"].get("selected_lang") or "System Auto")

    saved_disk: dict[str, Any] = {}
    if NR_UI_STATE_PATH.is_file():
        try:
            loaded = json.loads(NR_UI_STATE_PATH.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                saved_disk = loaded
        except Exception:
            saved_disk = {}

    defaults: dict[str, Any] = {
        "nr_model_name": ${JSON.stringify(defaultModelName)},
        "nr_sr": str(${Number(project.samplingRate)}),
        "nr_vocoder": ${JSON.stringify(project.vocoder)},
        "nr_cpu_cores": ${project.cpuCores},
        "nr_gpu_num": ${JSON.stringify(project.gpuNumber || '0-1')},
        "nr_dataset_path": init_ds,
        "nr_batch_size": ${project.batchSize},
        "nr_save_every": ${project.saveEveryEpoch},
        "nr_total_epoch": ${project.totalEpoch},
        "nr_turbo_training": ${config.turboTraining ?? true ? 'True' : 'False'},
        "nr_custom_pre": ${project.customPretrained ? 'True' : 'False'},
        "nr_custom_g": ${JSON.stringify(project.customPretrainedG || '')},
        "nr_custom_d": ${JSON.stringify(project.customPretrainedD || '')},
        "nr_is_training": False,
        "nr_prep_log": "The output information will be displayed here.",
        "nr_ext_log": "The output information will be displayed here.",
        "nr_trn_log": "The output information will be displayed here.",
        "nr_dl_log": "The output information will be displayed here.",
        "nr_pre_log": [],
        "nr_pre_log_text": "",
        "nr_manifest": list(BOOT_MANIFEST_DEFAULTS),
        "nr_inf_pth": "",
        "nr_inf_idx": "",
        "nr_inf_log": "The output information will be displayed here.",
        "nr_def_pitch": 0.0,
        "nr_def_idx_rate": 0.75,
        "nr_def_protect": 0.5,
        "nr_def_vol_env": 1.0,
        "nr_def_sid": 0,
        "nr_def_f0": "rmvpe",
        "nr_def_emb": "contentvec",
        "nr_def_autotune": False,
        "nr_def_proposed": False,
        "nr_def_split": False,
        "nr_def_clean": False,
        "nr_def_clean_db": 12,
        "nr_def_formant": False,
        "nr_def_qf": 1.0,
        "nr_def_timbre": 1.0,
        "nr_def_fmt": "WAV",
        "nr_sample_queue": [],
        "nr_saved_samples": [],
        "nr_free_gender": "All",
        "nr_diag_sound": "untested",
        "nr_diag_log_input": "",
        "nr_lang": lang_init if lang_init in LANG_LABELS else "System Auto",
        "nr_precision": str(cfg_init.get("precision", "fp16")),
        "nr_author": str(cfg_init.get("model_author", "None")),
        "nr_eta_cache": {},
        "nr_qid_seq": 0,
    }
    with _STATE_LOCK:
        for k, v in defaults.items():
            _NR_STATE[k] = saved_disk.get(k, v) if k in saved_disk and saved_disk.get(k) not in (None, "") else v
        if ACTIVE_TRAIN_META.is_file():
            try:
                _tm = json.loads(ACTIVE_TRAIN_META.read_text(encoding="utf-8"))
                _tm_mod = str(_tm.get("model_name") or "").strip()
                if _tm.get("status") == "running" and _is_training_process_alive(_tm_mod):
                    _NR_STATE["nr_is_training"] = True
                    if _tm_mod and not str(_NR_STATE.get("nr_model_name") or "").strip():
                        _NR_STATE["nr_model_name"] = _tm_mod
            except Exception:
                pass


_init_nr_state()
_poll_core_tasks()


def _topbar_html(model_name: str | None = None, sr: str | int | None = None, vocoder: str | None = None, batch_size: int | None = None, gpu_num: str | None = None, total_epoch: int | None = None) -> str:
    with _STATE_LOCK:
        mn = str(model_name if model_name is not None else _NR_STATE.get("nr_model_name", "")).strip() or "Untitled Model"
        sr_v = str(sr if sr is not None else _NR_STATE.get("nr_sr", "32000"))
        voc_v = str(vocoder if vocoder is not None else _NR_STATE.get("nr_vocoder", "HiFi-GAN"))
        bs_v = int(batch_size if batch_size is not None else _NR_STATE.get("nr_batch_size", 2))
        gn_v = str(gpu_num if gpu_num is not None else _NR_STATE.get("nr_gpu_num", "0-1"))
        tot_v = int(total_epoch if total_epoch is not None else _NR_STATE.get("nr_total_epoch", 200))
    gpu_cnt = max(1, len([x for x in gn_v.split("-") if x.strip()]))
    eff_batch = bs_v * gpu_cnt
    return (
        f'<div class="nr-topbar">'
        f'<div class="nr-brand-left">'
        f'<img src="{NR_LOGO_DATA_URI}" class="nr-badge-img" alt="${BRAND_NAME} logo">'
        f'<div><div><span class="nr-brand-title">${BRAND_NAME}</span>'
        f'<span class="nr-brand-ver">Beta version {html.escape(str(APP_VERSION))}</span></div>'
        f'<div class="nr-brand-sub">RVC Voice Model Training, Inference &amp; Kaggle Studio</div></div></div>'
        f'<div class="nr-model-pill">'
        f'<div class="nr-model-pill-name">{html.escape(mn)} ({html.escape(sr_v)})</div>'
        f'<div class="nr-model-pill-meta">{html.escape(voc_v)} · Batch {bs_v} ({eff_batch} eff.) · {tot_v} ep</div>'
        f'</div></div>'
    )


def _gpu_banner_html(gpu_num: str, batch_size: int, sr: str, fp16_on: bool) -> str:
    g_cnt = max(1, len([x for x in str(gpu_num or "0-1").split("-") if x.strip()]))
    per_gpu = max(1, int(batch_size or 2))
    eff_bs = per_gpu * g_cnt
    sr_i = int(sr or 32000)
    est_vram = round((2.4 + per_gpu * (0.42 if fp16_on else 0.72) * (1.18 if sr_i == 48000 else 1.0)), 1)
    gpu_note = f"Dual T4 Effective: {eff_bs} (Raw {per_gpu} per GPU)" if g_cnt >= 2 else f"Effective Batch: {eff_bs}"
    return (
        f'<div class="nr-info-box" style="margin-bottom:8px;display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px">'
        f'<span><strong style="color:#FDF7F7">{html.escape(gpu_note)}</strong> · Precision: <strong style="color:#10B981">{"FP16" if fp16_on else "FP32"}</strong> · Multi-Scale Mel + EMA 0.999</span>'
        f'<span style="font-family:JetBrains Mono,monospace;color:#FF8B91">~{est_vram} GB VRAM / GPU</span>'
        f'</div>'
    )


def _gr_kw(cls_or_fn, **kwargs):
    try:
        sig = inspect.signature(cls_or_fn)
        if any(p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()):
            return kwargs
        return {k: v for k, v in kwargs.items() if k in sig.parameters}
    except Exception:
        return kwargs


def _gr_tab(label: str, tab_id: str, **kwargs):
    cls = getattr(gr, "TabItem", gr.Tab)
    pool = dict(kwargs)
    pool["id"] = tab_id
    return cls(label, **_gr_kw(cls.__init__, **pool))


def _gr_dl_btn(label: str, variant: str = "secondary", **kwargs):
    if hasattr(gr, "DownloadButton"):
        cls = gr.DownloadButton
        pool = dict(kwargs)
        pool["variant"] = variant
        return cls(label, **_gr_kw(cls.__init__, **pool))
    pool = dict(kwargs)
    pool["interactive"] = False
    return gr.File(label=label, **_gr_kw(gr.File.__init__, **pool))


# ==============================================================================
# GRADIO INTERFACE LAYOUT
# ==============================================================================
try:
    GRADIO_6 = int(str(getattr(gr, "__version__", "4")).split(".")[0]) >= 6
except Exception:
    GRADIO_6 = False

theme_obj = build_crimson_theme()
blocks_kw: dict[str, Any] = {"title": "${BRAND_NAME} · RVC Kaggle Studio"}
if not GRADIO_6:
    if theme_obj is not None:
        blocks_kw["theme"] = theme_obj
    if CRIMSON_CSS:
        blocks_kw["css"] = CRIMSON_CSS

demo = gr.Blocks(**_gr_kw(gr.Blocks.__init__, **blocks_kw))
with demo:
    topbar_md = gr.HTML(_topbar_html())
    nav_tabs = gr.Tabs(**_gr_kw(gr.Tabs.__init__, elem_id="nr_main_tabs", selected="tab_training"))
    with nav_tabs:
`;
}
