"""NoRegretsRVC Gradio Theme & Crimson Obsidian CSS (Beta 0.4.0)."""
from __future__ import annotations

NR_BUILD_REV = 2026120601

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
