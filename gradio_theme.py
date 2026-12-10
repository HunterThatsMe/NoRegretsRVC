from __future__ import annotations

NR_BUILD_REV = 2026120910

import inspect

import gradio as gr

NR_FONT_LINKS = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">'
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
    '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600;700&display=swap">'
)

CRIMSON_CSS = r"""
:root, .gradio-container, .dark {
  --nr-bg: #0F0506;
  --nr-surface: #160809;
  --nr-surface-2: #1C0A0D;
  --nr-surface-3: #241014;
  --nr-border: #3A1319;
  --nr-border-strong: #57202A;
  --nr-accent: #E51923;
  --nr-accent-hover: #FF2B35;
  --nr-accent-soft: rgba(229, 25, 35, 0.12);
  --nr-accent-ring: rgba(229, 25, 35, 0.35);
  --nr-text: #FBF4F4;
  --nr-text-soft: #D9BBBF;
  --nr-muted: #A47C82;
  --nr-ok: #22C55E;
  --nr-warn: #F59E0B;
  --nr-bad: #F04452;
  --nr-radius: 12px;
  --nr-radius-sm: 8px;
  --nr-ease: cubic-bezier(.2, .8, .2, 1);
  --nr-fast: 140ms;
  --nr-med: 220ms;
  --nr-display: 'Space Grotesk', 'Inter', ui-sans-serif, system-ui, sans-serif;
  --nr-mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}

html { background: var(--nr-bg); color-scheme: dark; }
body, gradio-app { background: var(--nr-bg) !important; }
.gradio-container {
  max-width: 1200px !important;
  margin: 0 auto !important;
  padding: 0 20px 40px !important;
  background: transparent !important;
}
footer { display: none !important; }

* { scrollbar-width: thin; scrollbar-color: var(--nr-border-strong) transparent; }
*::-webkit-scrollbar { width: 9px; height: 9px; }
*::-webkit-scrollbar-track { background: transparent; }
*::-webkit-scrollbar-thumb { background: var(--nr-border-strong); border-radius: 99px; border: 2px solid var(--nr-bg); }
*::-webkit-scrollbar-thumb:hover { background: var(--nr-accent); }
::selection { background: rgba(229, 25, 35, 0.45); color: #fff; }

/* top bar */
.nr-topbar {
  position: sticky; top: 0; z-index: 50;
  display: flex; align-items: center; justify-content: space-between; gap: 16px;
  padding: 14px 4px 12px;
  margin-bottom: 4px;
  background: linear-gradient(180deg, var(--nr-bg) 78%, rgba(15, 5, 6, 0));
}
.nr-brand { display: flex; align-items: center; gap: 12px; min-width: 0; }
.nr-logo {
  width: 40px; height: 40px; border-radius: 10px; flex: none; object-fit: cover;
  box-shadow: 0 0 0 1px var(--nr-border), 0 6px 18px rgba(229, 25, 35, 0.18);
}
.nr-logo-fallback {
  display: grid; place-items: center; background: #150607; border: 2px solid var(--nr-accent);
  color: var(--nr-accent); font: 700 15px/1 var(--nr-display); letter-spacing: .02em;
}
.nr-wordmark { font: 700 21px/1.1 var(--nr-display); color: var(--nr-text); letter-spacing: -.01em; white-space: nowrap; }
.nr-wordmark b { color: var(--nr-accent); font-weight: 700; }
.nr-sub { font-size: 12px; color: var(--nr-muted); margin-top: 2px; white-space: nowrap; }
.nr-top-right { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; justify-content: flex-end; }
.nr-chip {
  display: inline-flex; align-items: center; gap: 7px;
  padding: 5px 11px; border-radius: 99px;
  background: var(--nr-surface); border: 1px solid var(--nr-border);
  color: var(--nr-text-soft); font-size: 12px; font-weight: 500; white-space: nowrap;
  transition: border-color var(--nr-fast) var(--nr-ease), color var(--nr-fast) var(--nr-ease), background var(--nr-fast) var(--nr-ease);
}
a.nr-chip { text-decoration: none; }
a.nr-chip:hover { border-color: var(--nr-accent); color: var(--nr-text); }
.nr-dot { width: 7px; height: 7px; border-radius: 99px; background: var(--nr-muted); flex: none; }
.nr-dot.ok { background: var(--nr-ok); }
.nr-dot.busy { background: var(--nr-accent); animation: nrPulse 1.6s ease-in-out infinite; }
.nr-dot.warn { background: var(--nr-warn); }
.nr-dot.bad { background: var(--nr-bad); }
@keyframes nrPulse { 0%, 100% { opacity: 1; transform: scale(1); } 50% { opacity: .45; transform: scale(.8); } }

/* tabs */
.nr-tabs [role="tablist"] {
  gap: 4px !important; border: none !important; padding: 4px !important;
  background: var(--nr-surface) !important; border: 1px solid var(--nr-border) !important;
  border-radius: 12px !important; flex: 0 1 auto !important; width: auto !important; min-width: 0 !important; max-width: 100%;
  overflow-x: auto; scrollbar-width: none; margin-bottom: 14px !important;
}
.nr-tabs, .nr-tabs .tab-wrapper { min-width: 0 !important; max-width: 100%; }
.nr-tabs [role="tablist"]::-webkit-scrollbar { display: none; }
.nr-tabs [role="tab"] {
  border: none !important; border-radius: 9px !important;
  padding: 8px 18px !important; margin: 0 !important;
  font-weight: 600 !important; font-size: 14px !important;
  color: var(--nr-text-soft) !important; background: transparent !important;
  transition: background var(--nr-fast) var(--nr-ease), color var(--nr-fast) var(--nr-ease) !important;
  white-space: nowrap;
}
.nr-tabs [role="tab"]:hover { color: var(--nr-text) !important; background: var(--nr-surface-3) !important; }
.nr-tabs [role="tab"][aria-selected="true"] {
  color: #fff !important; background: var(--nr-accent) !important;
  box-shadow: 0 4px 14px rgba(229, 25, 35, 0.28);
}
.nr-tabs [role="tab"][aria-selected="true"]::after, .nr-tabs [role="tab"]::after { display: none !important; }
.nr-tabs [role="tabpanel"], .nr-tabs .tabitem { border: none !important; padding: 0 !important; background: transparent !important; animation: nrIn var(--nr-med) var(--nr-ease); }
@keyframes nrIn { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }

/* cards */
.nr-card {
  background: var(--nr-surface) !important;
  border: 1px solid var(--nr-border) !important;
  border-radius: var(--nr-radius) !important;
  padding: 16px !important;
  gap: 12px !important;
  box-shadow: 0 1px 0 rgba(255, 255, 255, 0.02) inset;
}
.nr-card > .form, .nr-card .form { border: none !important; background: transparent !important; box-shadow: none !important; gap: 12px !important; }
.nr-card .form > .block { padding: 0 !important; background: transparent !important; }
.nr-sticky { position: sticky; top: 76px; align-self: flex-start; }
.nr-head { display: flex; align-items: flex-start; gap: 12px; margin: 0 0 2px; }
.nr-num {
  flex: none; width: 26px; height: 26px; border-radius: 8px;
  display: grid; place-items: center;
  background: var(--nr-accent-soft); color: var(--nr-accent);
  font: 700 13px/1 var(--nr-display); border: 1px solid rgba(229, 25, 35, 0.35);
}
.nr-title { font: 600 16px/1.3 var(--nr-display); color: var(--nr-text); }
.nr-desc { font-size: 13px; line-height: 1.5; color: var(--nr-muted); margin-top: 2px; }
.nr-page-intro { font-size: 13.5px; color: var(--nr-text-soft); margin: 0 2px 12px; line-height: 1.55; }
.nr-note { font-size: 12.5px; color: var(--nr-muted); line-height: 1.5; }
.nr-note b { color: var(--nr-text-soft); }
.nr-note.warn { color: var(--nr-warn); }

/* buttons */
.gradio-container button { transition: background var(--nr-fast) var(--nr-ease), border-color var(--nr-fast) var(--nr-ease), color var(--nr-fast) var(--nr-ease), box-shadow var(--nr-fast) var(--nr-ease), transform 90ms var(--nr-ease), opacity var(--nr-fast) var(--nr-ease) !important; }
.gradio-container button:active:not(:disabled) { transform: translateY(1px) scale(.985); }
.gradio-container button:focus-visible { outline: 2px solid var(--nr-accent-ring) !important; outline-offset: 2px; }
.gradio-container button:disabled, .gradio-container button[disabled] { opacity: .45; cursor: not-allowed; }
.gradio-container button.primary:hover:not(:disabled) { box-shadow: 0 6px 20px rgba(229, 25, 35, 0.32); }
.nr-icon-btn { flex: 0 0 44px !important; width: 44px !important; min-width: 44px !important; max-width: 44px !important; height: 42px !important; align-self: flex-end !important; padding: 0 !important; font-size: 17px !important; line-height: 1 !important; }
.nr-inline { align-items: flex-end !important; flex-wrap: nowrap !important; }
.nr-inline > button { align-self: flex-end !important; height: 42px !important; min-height: 42px !important; max-height: 42px; }
.nr-headrow { align-items: center !important; flex-wrap: nowrap !important; }
.nr-headrow > button { flex: 0 0 auto !important; align-self: center !important; }
.nr-headrow > .block { flex: 1 1 auto !important; }
.gradio-container .html-container { padding: 0 !important; }
.gradio-container .block:has(> .html-container > div:empty) { display: none !important; }
.nr-btn-row { gap: 8px !important; flex-wrap: wrap; }
.nr-btn-row > button { flex: 1 1 140px; }

/* inputs */
.gradio-container input, .gradio-container textarea, .gradio-container select { transition: border-color var(--nr-fast) var(--nr-ease), box-shadow var(--nr-fast) var(--nr-ease) !important; }
.gradio-container input[type="range"] { accent-color: var(--nr-accent); }
.gradio-container .secondary-wrap > input { padding-right: 26px !important; text-overflow: ellipsis !important; }
.gradio-container .block.padded, .gradio-container .block { transition: border-color var(--nr-fast) var(--nr-ease); }
.gradio-container label > span, .gradio-container [data-testid="block-info"] { font-weight: 500; }

/* accordions */
.nr-acc { border: 1px solid var(--nr-border) !important; border-radius: var(--nr-radius-sm) !important; background: var(--nr-surface-2) !important; }
.nr-card .nr-acc.padded { padding: 2px 4px !important; }
.nr-acc > button, .nr-acc .label-wrap { padding: 10px 12px !important; }
.nr-acc .label-wrap span, .nr-acc > button span { font-weight: 600 !important; color: var(--nr-text-soft) !important; }

/* status + monitor */
.nr-status { font-size: 13px; line-height: 1.5; padding: 10px 12px; border-radius: var(--nr-radius-sm); border: 1px solid var(--nr-border); background: var(--nr-surface-2); color: var(--nr-text-soft); animation: nrIn var(--nr-med) var(--nr-ease); }
.nr-status.ok { border-color: rgba(34, 197, 94, 0.45); background: rgba(34, 197, 94, 0.07); color: #BBF7D0; }
.nr-status.bad { border-color: rgba(240, 68, 82, 0.55); background: rgba(240, 68, 82, 0.08); color: #FECDD3; }
.nr-status.warn { border-color: rgba(245, 158, 11, 0.5); background: rgba(245, 158, 11, 0.07); color: #FDE68A; }
.nr-status:empty { display: none; }

.nr-monitor { display: flex; flex-direction: column; gap: 12px; min-height: 320px; }
.nr-mon-head { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
.nr-mon-title { font: 600 16px/1.2 var(--nr-display); color: var(--nr-text); }
.nr-pill { display: inline-flex; align-items: center; gap: 6px; padding: 3px 10px; border-radius: 99px; font-size: 12px; font-weight: 600; border: 1px solid var(--nr-border); color: var(--nr-text-soft); background: var(--nr-surface-2); white-space: nowrap; }
.nr-pill.busy { color: #fff; border-color: rgba(229, 25, 35, 0.6); background: rgba(229, 25, 35, 0.16); }
.nr-pill.ok { color: #BBF7D0; border-color: rgba(34, 197, 94, 0.5); background: rgba(34, 197, 94, 0.08); }
.nr-pill.bad { color: #FECDD3; border-color: rgba(240, 68, 82, 0.6); background: rgba(240, 68, 82, 0.1); }
.nr-pill.warn { color: #FDE68A; border-color: rgba(245, 158, 11, 0.5); background: rgba(245, 158, 11, 0.08); }
.nr-steps { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 6px; }
.nr-step { padding: 7px 8px; border-radius: 8px; border: 1px solid var(--nr-border); background: var(--nr-surface-2); font-size: 11.5px; color: var(--nr-muted); text-align: center; transition: all var(--nr-med) var(--nr-ease); }
.nr-step b { display: block; font-size: 12.5px; color: var(--nr-text-soft); margin-bottom: 1px; }
.nr-step.done { border-color: rgba(34, 197, 94, 0.4); }
.nr-step.done b { color: #86EFAC; }
.nr-step.active { border-color: var(--nr-accent); background: var(--nr-accent-soft); }
.nr-step.active b { color: #fff; }
.nr-step.fail { border-color: rgba(240, 68, 82, 0.6); }
.nr-step.fail b { color: #FDA4AF; }
.nr-bar { height: 10px; border-radius: 99px; background: var(--nr-surface-3); overflow: hidden; border: 1px solid var(--nr-border); }
.nr-bar-fill { height: 100%; border-radius: 99px; background: linear-gradient(90deg, #B3101A, var(--nr-accent) 60%, var(--nr-accent-hover)); transition: width 700ms var(--nr-ease); min-width: 0; }
.nr-bar.indet .nr-bar-fill { width: 35% !important; animation: nrSlide 1.3s ease-in-out infinite; }
@keyframes nrSlide { 0% { transform: translateX(-110%); } 100% { transform: translateX(310%); } }
.nr-bar-meta { display: flex; justify-content: space-between; font-size: 12px; color: var(--nr-muted); margin-top: 5px; font-variant-numeric: tabular-nums; }
.nr-stats { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }
.nr-stat { padding: 9px 11px; border-radius: 9px; background: var(--nr-surface-2); border: 1px solid var(--nr-border); min-width: 0; }
.nr-stat-k { font-size: 11px; text-transform: uppercase; letter-spacing: .05em; color: var(--nr-muted); font-weight: 600; }
.nr-stat-v { font: 600 17px/1.3 var(--nr-display); color: var(--nr-text); margin-top: 2px; font-variant-numeric: tabular-nums; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.nr-stat-s { font-size: 11.5px; color: var(--nr-muted); margin-top: 1px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.nr-eta .nr-stat-v { color: #fff; }
.nr-stat.wrap .nr-stat-s { white-space: normal; overflow: visible; text-overflow: clip; }
.nr-monitor .nr-stats > .nr-stat:last-child:nth-child(odd) { grid-column: 1 / -1; }
.nr-log {
  font: 12px/1.55 var(--nr-mono); color: var(--nr-text-soft);
  background: #0B0304; border: 1px solid var(--nr-border); border-radius: 9px;
  padding: 10px 12px; height: 200px; overflow: auto; white-space: pre-wrap; word-break: break-word;
  overscroll-behavior: contain;
}
.nr-log .e { color: #FDA4AF; }
.nr-log .m { color: #fff; }
.nr-log .s { color: #86EFAC; }
.nr-log-empty { color: var(--nr-muted); font-style: italic; }
.nr-mini-btn { background: transparent; border: 1px solid var(--nr-border); color: var(--nr-text-soft); border-radius: 7px; font-size: 11.5px; padding: 3px 9px; cursor: pointer; }
.nr-mini-btn:hover { border-color: var(--nr-accent); color: #fff; }

/* lists + tables */
.nr-list { display: flex; flex-direction: column; gap: 8px; }
.nr-scroll { max-height: 460px; overflow-y: auto; padding-right: 4px; overscroll-behavior: contain; }
.nr-item { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 10px 12px; border-radius: 10px; background: var(--nr-surface-2); border: 1px solid var(--nr-border); transition: border-color var(--nr-fast) var(--nr-ease); flex-wrap: wrap; }
.nr-item:hover { border-color: var(--nr-border-strong); }
.nr-item-main { min-width: 0; flex: 1 1 220px; }
.nr-item-title { font-weight: 600; color: var(--nr-text); font-size: 13.5px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.nr-item-sub { font-size: 12px; color: var(--nr-muted); margin-top: 2px; }
.nr-item audio { height: 34px; max-width: 100%; flex: 1 1 260px; }
.nr-links { display: flex; gap: 6px; flex-wrap: wrap; }
.nr-link { display: inline-flex; align-items: center; gap: 5px; padding: 5px 10px; border-radius: 7px; border: 1px solid var(--nr-border-strong); color: var(--nr-text) !important; text-decoration: none !important; font-size: 12.5px; font-weight: 500; background: var(--nr-surface-3); transition: all var(--nr-fast) var(--nr-ease); white-space: nowrap; }
.nr-link:hover { border-color: var(--nr-accent); background: var(--nr-accent-soft); }
.nr-link.primary { background: var(--nr-accent); border-color: var(--nr-accent); color: #fff !important; }
.nr-link.primary:hover { background: var(--nr-accent-hover); }
.nr-empty { padding: 22px; text-align: center; color: var(--nr-muted); font-size: 13px; border: 1px dashed var(--nr-border-strong); border-radius: 10px; }
.nr-table { width: 100%; border-collapse: collapse; font-size: 13px; }
.nr-table th { text-align: left; font-size: 11px; text-transform: uppercase; letter-spacing: .05em; color: var(--nr-muted); font-weight: 600; padding: 6px 8px; border-bottom: 1px solid var(--nr-border); }
.nr-table td { padding: 8px; border-bottom: 1px solid rgba(58, 19, 25, 0.6); color: var(--nr-text-soft); vertical-align: middle; }
.nr-table tr:last-child td { border-bottom: none; }
.nr-kv { display: grid; grid-template-columns: repeat(auto-fill, minmax(170px, 1fr)); gap: 8px; }
.nr-badge { display: inline-block; padding: 2px 8px; border-radius: 6px; font: 600 11.5px/1.5 var(--nr-mono); border: 1px solid var(--nr-border-strong); color: var(--nr-text-soft); background: var(--nr-surface-3); }
.nr-badge.hot { border-color: var(--nr-accent); color: #fff; background: rgba(229, 25, 35, 0.18); }

/* diagnostics */
.nr-verdict { border-radius: 12px; padding: 14px 16px; border: 1px solid var(--nr-border); background: var(--nr-surface-2); }
.nr-verdict.ok { border-color: rgba(34, 197, 94, 0.55); background: rgba(34, 197, 94, 0.06); }
.nr-verdict.warn { border-color: rgba(245, 158, 11, 0.55); background: rgba(245, 158, 11, 0.06); }
.nr-verdict.bad { border-color: rgba(240, 68, 82, 0.6); background: rgba(240, 68, 82, 0.07); }
.nr-verdict-t { font: 700 18px/1.3 var(--nr-display); color: var(--nr-text); }
.nr-verdict-d { font-size: 13px; color: var(--nr-text-soft); margin-top: 4px; line-height: 1.5; }
.nr-big { font: 700 30px/1.1 var(--nr-display); color: var(--nr-text); }
.nr-subhead { font: 600 13px/1.3 var(--nr-display); color: var(--nr-text); margin: 14px 0 8px; text-transform: uppercase; letter-spacing: .04em; }
.nr-chart { border: 1px solid var(--nr-border); border-radius: 10px; background: #0B0304; padding: 6px; overflow-x: auto; }
.nr-chart svg { width: 100%; height: auto; display: block; }
.nr-reason { font-size: 13px; color: var(--nr-text-soft); margin: 3px 0; line-height: 1.5; }
.nr-reason.w { color: #FCD34D; }

/* free voices */
.nr-voice-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(250px, 1fr)); gap: 8px; }
.nr-voice { padding: 10px 12px; border-radius: 10px; background: var(--nr-surface-2); border: 1px solid var(--nr-border); }
.nr-voice audio { width: 100%; height: 32px; margin-top: 6px; }

/* gradio component polish */
.gradio-container .wrap.default, .gradio-container .progress-text { font-variant-numeric: tabular-nums; }
.gradio-container .prose h1, .gradio-container .prose h2, .gradio-container .prose h3 { font-family: var(--nr-display); }
.gradio-container .toast-body { border-radius: 10px !important; }
.gradio-container .gap { gap: 12px; }
.nr-flat, .nr-flat > .form { background: transparent !important; border: none !important; box-shadow: none !important; padding: 0 !important; }
.nr-hide { display: none !important; }

@media (max-width: 900px) {
  .gradio-container { padding: 0 10px 30px !important; }
  .nr-sticky { position: static; }
  .nr-steps { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .nr-sub { display: none; }
  .nr-topbar { position: static; }
}
@media (max-width: 640px) {
  .nr-topbar { flex-wrap: wrap; row-gap: 10px; }
  .nr-top-right { justify-content: flex-start; }
  .nr-tabs [role="tablist"] { contain: inline-size; flex: 1 1 auto !important; }
  .nr-tabs [role="tab"] { padding: 8px 13px !important; }
  .nr-card { padding: 12px !important; }
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation-duration: 1ms !important; animation-iteration-count: 1 !important; transition-duration: 1ms !important; scroll-behavior: auto !important; }
}
"""

NR_HEAD_JS = r"""
<script>
(function () {
  if (window.__nrLive) return;
  window.__nrLive = true;
  var skewMs = 0, lastNow = 0, widths = {}, stuck = {}, queued = false;
  function pad(n) { return n < 10 ? '0' + n : '' + n; }
  function dur(s) {
    s = Math.max(0, Math.round(s));
    var h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), sec = s % 60;
    if (h > 0) return h + 'h ' + pad(m) + 'm';
    if (m > 0) return m + 'm ' + pad(sec) + 's';
    return sec + 's';
  }
  function clock(ms) {
    var d = new Date(ms), now = new Date();
    var t = d.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });
    var a = new Date(d.getFullYear(), d.getMonth(), d.getDate());
    var b = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    var days = Math.round((a - b) / 86400000);
    if (days === 0) return t;
    if (days === 1) return t + ' tomorrow';
    if (days === -1) return 'yesterday ' + t;
    if (days > 1 && days < 7) return d.toLocaleDateString([], { weekday: 'short' }) + ' ' + t;
    return d.toLocaleDateString([], { month: 'short', day: 'numeric' }) + ' ' + t;
  }
  function put(el, text) { if (el.textContent !== text) el.textContent = text; }
  function tick() {
    var now = Date.now() + skewMs;
    document.querySelectorAll('[data-nr-deadline]').forEach(function (el) {
      var dl = parseFloat(el.getAttribute('data-nr-deadline')) * 1000;
      if (!dl) return;
      if (el.getAttribute('data-nr-mode') === 'clock') { put(el, clock(dl - skewMs)); return; }
      var left = (dl - now) / 1000;
      put(el, left > 5 ? (el.getAttribute('data-nr-pre') || '') + dur(left) : (el.getAttribute('data-nr-past') || 'finishing up'));
    });
    document.querySelectorAll('[data-nr-since]').forEach(function (el) {
      var t = parseFloat(el.getAttribute('data-nr-since')) * 1000;
      if (t) put(el, dur((now - t) / 1000));
    });
    document.querySelectorAll('[data-nr-clock]').forEach(function (el) {
      var t = parseFloat(el.getAttribute('data-nr-clock')) * 1000;
      if (t) put(el, clock(t - skewMs));
    });
  }
  function scan() {
    queued = false;
    document.querySelectorAll('[data-nr-now]').forEach(function (el) {
      var v = el.getAttribute('data-nr-now');
      if (el.__nrNow === v) return;
      el.__nrNow = v;
      var s = parseFloat(v);
      if (s > lastNow) { lastNow = s; skewMs = s * 1000 - Date.now(); }
    });
    document.querySelectorAll('.nr-bar-fill[data-nr-key]').forEach(function (el) {
      var key = el.getAttribute('data-nr-key'), target = el.getAttribute('data-nr-w') || el.style.width;
      if (el.__nrW === target) return;
      var fresh = el.__nrW === undefined, prev = widths[key];
      el.__nrW = target;
      widths[key] = target;
      if (fresh && prev && prev !== target) {
        el.style.transition = 'none';
        el.style.width = prev;
        void el.offsetWidth;
        el.style.transition = '';
        el.style.width = target;
      }
    });
    document.querySelectorAll('.nr-log[data-nr-key]').forEach(function (el) {
      var key = el.getAttribute('data-nr-key');
      if (!el.__nrBound) {
        el.__nrBound = true;
        el.addEventListener('scroll', function () {
          stuck[key] = el.scrollHeight - el.scrollTop - el.clientHeight < 24;
        }, { passive: true });
      }
      if (stuck[key] !== false && el.scrollHeight - el.scrollTop - el.clientHeight > 1) el.scrollTop = el.scrollHeight;
    });
    tick();
  }
  function queue() { if (!queued) { queued = true; requestAnimationFrame(scan); } }
  document.addEventListener('click', function (ev) {
    var btn = ev.target.closest && ev.target.closest('[data-nr-copy]');
    if (!btn) return;
    var src = document.getElementById(btn.getAttribute('data-nr-copy'));
    if (!src) return;
    var text = src.innerText || src.textContent || '';
    var done = function () { if (btn.__nrBusy) return; btn.__nrBusy = true; var o = btn.textContent; btn.textContent = 'Copied'; setTimeout(function () { btn.textContent = o; btn.__nrBusy = false; }, 1200); };
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(done, function () {});
  });
  function boot() {
    new MutationObserver(queue).observe(document.body, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ['data-nr-now', 'data-nr-w', 'data-nr-deadline'] });
    queue();
    setInterval(tick, 1000);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
})();
</script>
"""

NR_HEAD = NR_FONT_LINKS + NR_HEAD_JS


def build_crimson_theme():
    try:
        theme = gr.themes.Base(
            primary_hue=gr.themes.Color(
                c50="#FFF1F2", c100="#FFE1E3", c200="#FEC6CA", c300="#FA9EA4", c400="#F46670",
                c500="#E51923", c600="#C8101A", c700="#A20D15", c800="#7A0C13", c900="#47161D", c950="#200B0E",
            ),
            secondary_hue=gr.themes.Color(
                c50="#FBF4F4", c100="#D9BBBF", c200="#C09AA0", c300="#A47C82", c400="#7A5359",
                c500="#57202A", c600="#3A1319", c700="#2B0E12", c800="#1C0A0D", c900="#160809", c950="#0F0506",
            ),
            neutral_hue=gr.themes.Color(
                c50="#FBF4F4", c100="#D9BBBF", c200="#C09AA0", c300="#A47C82", c400="#7A5359",
                c500="#57202A", c600="#3A1319", c700="#2B0E12", c800="#1C0A0D", c900="#160809", c950="#0F0506",
            ),
            radius_size=gr.themes.sizes.radius_md,
            font=[gr.themes.GoogleFont("Inter"), "ui-sans-serif", "system-ui", "sans-serif"],
            font_mono=[gr.themes.GoogleFont("JetBrains Mono"), "ui-monospace", "monospace"],
        )
    except Exception:
        return None
    pool = {
        "body_background_fill": "#0F0506",
        "body_text_color": "#FBF4F4",
        "body_text_color_subdued": "#A47C82",
        "background_fill_primary": "#160809",
        "background_fill_secondary": "#0F0506",
        "border_color_primary": "#3A1319",
        "border_color_accent": "#E51923",
        "color_accent": "#E51923",
        "color_accent_soft": "rgba(229,25,35,0.12)",
        "link_text_color": "#FF5A63",
        "link_text_color_hover": "#FF8A90",
        "link_text_color_visited": "#FF5A63",
        "shadow_drop": "none",
        "shadow_drop_lg": "0 10px 30px rgba(0,0,0,0.35)",
        "shadow_spread": "3px",
        "block_background_fill": "#160809",
        "block_border_color": "#3A1319",
        "block_border_width": "1px",
        "block_radius": "10px",
        "block_shadow": "none",
        "block_padding": "12px",
        "block_label_background_fill": "transparent",
        "block_label_border_width": "0px",
        "block_label_text_color": "#D9BBBF",
        "block_label_text_weight": "500",
        "block_label_text_size": "13px",
        "block_label_padding": "0 0 6px 0",
        "block_label_margin": "0",
        "block_title_text_color": "#FBF4F4",
        "block_title_text_weight": "600",
        "block_info_text_color": "#A47C82",
        "block_info_text_size": "12px",
        "panel_background_fill": "#160809",
        "panel_border_color": "#3A1319",
        "panel_border_width": "1px",
        "layout_gap": "12px",
        "form_gap_width": "0px",
        "container_radius": "12px",
        "embed_radius": "10px",
        "input_background_fill": "#0F0506",
        "input_background_fill_focus": "#0F0506",
        "input_background_fill_hover": "#0F0506",
        "input_border_color": "#3A1319",
        "input_border_color_hover": "#57202A",
        "input_border_color_focus": "#E51923",
        "input_border_width": "1px",
        "input_placeholder_color": "#7A5359",
        "input_radius": "8px",
        "input_shadow": "none",
        "input_shadow_focus": "0 0 0 3px rgba(229,25,35,0.18)",
        "input_text_size": "14px",
        "input_padding": "9px 11px",
        "button_primary_background_fill": "#E51923",
        "button_primary_background_fill_hover": "#FF2B35",
        "button_primary_border_color": "#E51923",
        "button_primary_border_color_hover": "#FF2B35",
        "button_primary_text_color": "#FFFFFF",
        "button_primary_text_color_hover": "#FFFFFF",
        "button_secondary_background_fill": "#241014",
        "button_secondary_background_fill_hover": "#2E141A",
        "button_secondary_border_color": "#57202A",
        "button_secondary_border_color_hover": "#E51923",
        "button_secondary_text_color": "#FBF4F4",
        "button_secondary_text_color_hover": "#FFFFFF",
        "button_cancel_background_fill": "#2A0B10",
        "button_cancel_background_fill_hover": "#3A0F16",
        "button_cancel_border_color": "#7A0C13",
        "button_cancel_border_color_hover": "#F04452",
        "button_cancel_text_color": "#FECDD3",
        "button_cancel_text_color_hover": "#FFFFFF",
        "button_border_width": "1px",
        "button_large_radius": "10px",
        "button_small_radius": "8px",
        "button_large_padding": "11px 18px",
        "button_small_padding": "6px 12px",
        "button_large_text_size": "14.5px",
        "button_small_text_size": "13px",
        "button_large_text_weight": "600",
        "button_small_text_weight": "600",
        "button_shadow": "none",
        "button_shadow_hover": "none",
        "button_shadow_active": "none",
        "slider_color": "#E51923",
        "checkbox_background_color": "#0F0506",
        "checkbox_background_color_selected": "#E51923",
        "checkbox_background_color_hover": "#160809",
        "checkbox_border_color": "#57202A",
        "checkbox_border_color_hover": "#E51923",
        "checkbox_border_color_focus": "#E51923",
        "checkbox_border_color_selected": "#E51923",
        "checkbox_border_radius": "5px",
        "checkbox_label_background_fill": "#1C0A0D",
        "checkbox_label_background_fill_hover": "#241014",
        "checkbox_label_background_fill_selected": "rgba(229,25,35,0.14)",
        "checkbox_label_border_color": "#3A1319",
        "checkbox_label_border_color_hover": "#57202A",
        "checkbox_label_border_color_selected": "#E51923",
        "checkbox_label_border_width": "1px",
        "checkbox_label_text_color": "#D9BBBF",
        "checkbox_label_text_color_selected": "#FFFFFF",
        "checkbox_label_padding": "7px 11px",
        "checkbox_label_gap": "8px",
        "checkbox_label_shadow": "none",
        "table_border_color": "#3A1319",
        "table_even_background_fill": "#160809",
        "table_odd_background_fill": "#1C0A0D",
        "table_row_focus": "#241014",
        "table_radius": "8px",
        "loader_color": "#E51923",
        "stat_background_fill": "rgba(229,25,35,0.35)",
        "error_background_fill": "#2A0B10",
        "error_border_color": "#F04452",
        "error_text_color": "#FECDD3",
        "error_icon_color": "#F04452",
        "accordion_text_color": "#D9BBBF",
        "code_background_fill": "#0B0304",
        "chatbot_text_size": "14px",
    }
    try:
        allowed = set(inspect.signature(theme.set).parameters)
    except (TypeError, ValueError):
        allowed = set()
    kwargs = {}
    for key, val in pool.items():
        for name in (key, key + "_dark"):
            if name in allowed:
                kwargs[name] = val
    try:
        theme = theme.set(**kwargs)
    except Exception:
        pass
    return theme
