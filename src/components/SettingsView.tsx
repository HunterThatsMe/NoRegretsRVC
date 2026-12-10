import React, { useState } from 'react';
import {
  ChevronDown,
  ChevronRight,
  Cpu,
  Download,
  Filter,
  Globe,
  MessageSquare,
  RefreshCw,
  RotateCcw,
  Shield,
  SlidersHorizontal,
  UserCheck,
  Zap,
} from 'lucide-react';
import {
  ACCENT_HEX,
  APP_VERSION,
  BRAND_NAME,
  REPO_URL,
  SUPPORTED_LANGUAGES,
} from '../data/defaults';
import {
  ApplioGeneralSettings,
  ApplioTrainingSettings,
  RmvpeCorrectionMode,
  TrainingPrecision,
  VoiceModelProject,
} from '../types/studio';
import { useI18n } from '../utils/i18n';

interface SettingsViewProps {
  generalSettings: ApplioGeneralSettings;
  trainingSettings: ApplioTrainingSettings;
  activeProject?: VoiceModelProject;
  onUpdateGeneral: (updated: ApplioGeneralSettings) => void;
  onUpdateTrainingSettings: (updated: ApplioTrainingSettings) => void;
  onUpdatePrecisionAcrossProjects: (precision: TrainingPrecision) => void;
}

const SectionIcon: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-[#47161D] bg-[#200B0E] text-[#E51923]">
    {children}
  </span>
);

export const SettingsView: React.FC<SettingsViewProps> = React.memo(({
  generalSettings,
  trainingSettings,
  onUpdateGeneral,
  onUpdateTrainingSettings,
  onUpdatePrecisionAcrossProjects,
}) => {
  const { t } = useI18n();
  const [subTab, setSubTab] = useState<'general' | 'training'>('general');
  const [pitchCorrOpen, setPitchCorrOpen] = useState(false);
  const [checkingUpdates, setCheckingUpdates] = useState(false);
  const [releaseLink, setReleaseLink] = useState('');
  const [restartMsg, setRestartMsg] = useState('');
  const [authorOutput, setAuthorOutput] = useState(
    'The output information will be displayed here.'
  );
  const [precisionOutput, setPrecisionOutput] = useState(
    'The output information will be displayed here.'
  );

  const handleCheckUpdates = async () => {
    setCheckingUpdates(true);
    onUpdateGeneral({
      ...generalSettings,
      versionStatus: `Checking latest ${BRAND_NAME} version on GitHub...`,
    });
    try {
      const resp = await fetch('/api/check-updates');
      const data = (await resp.json()) as {
        ok: boolean;
        currentVersion?: string;
        newestVersion?: string;
        latestTag?: string;
        latestCommit?: string;
        releaseUrl?: string;
        upToDate?: boolean;
        error?: string;
      };
      const currentVer = data.currentVersion || APP_VERSION;
      const newestVer = data.newestVersion || data.latestTag || APP_VERSION;
      if (data.releaseUrl) setReleaseLink(data.releaseUrl);
      if (data.ok) {
        const commitSuffix = data.latestCommit ? ` (commit ${data.latestCommit})` : '';
        const statusMsg =
          data.upToDate === false
            ? `Update available! Installed: Beta version ${currentVer} -> Newest GitHub release: ${newestVer}${commitSuffix}.`
            : `${BRAND_NAME} Beta version ${currentVer} is up to date (newest version: ${newestVer})${commitSuffix}.`;
        onUpdateGeneral({ ...generalSettings, versionStatus: statusMsg });
      } else {
        onUpdateGeneral({
          ...generalSettings,
          versionStatus: `${BRAND_NAME} Beta version ${currentVer} (newest version: ${newestVer}). ${data.error || 'Offline check complete.'}`,
        });
      }
    } catch {
      onUpdateGeneral({
        ...generalSettings,
        versionStatus: `${BRAND_NAME} Beta version ${APP_VERSION} (newest version: ${APP_VERSION}). Network check failed.`,
      });
    } finally {
      setCheckingUpdates(false);
    }
  };

  const handleRestartNoRegretsRvc = () => {
    setRestartMsg('Restart signal queued for NoRegretsRVC WebUI runtime (port 6969).');
    setTimeout(() => setRestartMsg(''), 2500);
  };

  const handleSetAuthor = () => {
    const cleaned = trainingSettings.modelAuthor.trim() || 'None';
    onUpdateTrainingSettings({ ...trainingSettings, modelAuthor: cleaned });
    setAuthorOutput(`Model author set to "${cleaned}".`);
  };

  const handleUpdatePrecision = () => {
    onUpdatePrecisionAcrossProjects(trainingSettings.precision);
    setPrecisionOutput(
      `Training & inference precision updated to ${trainingSettings.precision.toUpperCase()}.`
    );
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 px-1">
        <div className="min-w-0">
          <h2 className="font-display text-2xl font-bold text-[#FDF7F7] tracking-tight">
            {t('settings.title')}
          </h2>
          <p className="text-sm text-[#DFBFC3] mt-1">
            {t('settings.subtitle')}
          </p>
        </div>

        <div className="inline-flex self-start sm:self-auto rounded-lg border border-[#47161D] bg-[#160709] p-1 shrink-0">
          <button
            type="button"
            onClick={() => setSubTab('general')}
            className={`rounded-md px-4 py-1.5 text-xs font-semibold transition-colors whitespace-nowrap shrink-0 ${
              subTab === 'general'
                ? 'bg-[#E51923] text-white'
                : 'text-[#DFBFC3] hover:text-white'
            }`}
          >
            {t('settings.tab.general')}
          </button>
          <button
            type="button"
            onClick={() => setSubTab('training')}
            className={`rounded-md px-4 py-1.5 text-xs font-semibold transition-colors whitespace-nowrap shrink-0 ${
              subTab === 'training'
                ? 'bg-[#E51923] text-white'
                : 'text-[#DFBFC3] hover:text-white'
            }`}
          >
            {t('settings.tab.training')}
          </button>
        </div>
      </div>

      {subTab === 'general' ? (
        <div className="nr-reveal space-y-5">
          {/* List Filtering */}
          <section className="rounded-xl border border-[#47161D] bg-[#160709] p-6 space-y-4">
            <div className="flex items-start gap-3">
              <SectionIcon><Filter className="h-4 w-4" /></SectionIcon>
              <div>
                <h3 className="font-display text-[17px] font-semibold text-[#FDF7F7]">
                  {t('settings.sec1.title')}
                </h3>
                <p className="text-[13.5px] text-[#C89EA4] mt-0.5">
                  {t('settings.sec1.desc')}
                </p>
              </div>
            </div>
            <label className="flex items-start justify-between gap-4 rounded-lg border border-[#47161D]/65 bg-[#100506] px-4 py-3 cursor-pointer">
              <div className="min-w-0">
                <span className="block text-[13.5px] font-semibold text-[#FDF7F7]">
                  {t('settings.sec1.label')}
                </span>
                <span className="block text-[13px] text-[#C89EA4] mt-0.5 leading-snug">
                  {t('settings.sec1.sub')}
                </span>
              </div>
              <input
                type="checkbox"
                checked={false}
                readOnly
                disabled
                aria-label="Enable model/index list filter (always off)"
                className="mt-1 h-4 w-4 shrink-0 rounded accent-[#E51923] opacity-60 cursor-not-allowed"
              />
            </label>
          </section>

          {/* Pitch Correction */}
          <section className="rounded-xl border border-[#47161D] bg-[#160709] p-6 space-y-4">
            <div className="flex items-start gap-3">
              <SectionIcon><SlidersHorizontal className="h-4 w-4" /></SectionIcon>
              <div>
                <h3 className="font-display text-[17px] font-semibold text-[#FDF7F7]">
                  {t('settings.sec2.title')}
                </h3>
                <p className="text-[13.5px] text-[#C89EA4] mt-0.5">
                  {t('settings.sec2.desc')}
                </p>
              </div>
            </div>

            <div className="rounded-lg border border-[#47161D]/65 bg-[#100506]">
              <button
                type="button"
                onClick={() => setPitchCorrOpen((v) => !v)}
                aria-expanded={pitchCorrOpen}
                className="w-full flex items-center justify-between px-4 py-2.5 text-xs font-semibold text-[#DFBFC3] hover:text-white"
              >
                <span>{t('settings.sec2.toggle')}</span>
                {pitchCorrOpen ? (
                  <ChevronDown className="h-4 w-4" />
                ) : (
                  <ChevronRight className="h-4 w-4" />
                )}
              </button>
              {pitchCorrOpen && (
                <div className="nr-reveal border-t border-[#47161D] p-4 space-y-4">
                  <label className="flex items-start justify-between gap-4 cursor-pointer">
                    <div>
                      <span className="block text-[13.5px] font-semibold text-[#FDF7F7]">
                        Enable RMVPE high-register correction
                      </span>
                      <span className="block text-[13px] text-[#C89EA4] mt-0.5 leading-relaxed">
                        Runs a secondary octave-down pass above ~1040 Hz to catch upper-register pitch jumps. Disabled by default so standard RMVPE behavior remains untouched unless checked.
                      </span>
                    </div>
                    <input
                      type="checkbox"
                      checked={generalSettings.rmvpeHighRegisterCorrection}
                      onChange={(e) =>
                        onUpdateGeneral({
                          ...generalSettings,
                          rmvpeHighRegisterCorrection: e.target.checked,
                        })
                      }
                      className="mt-1 h-4 w-4 shrink-0 rounded accent-[#E51923]"
                    />
                  </label>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div>
                      <label
                        htmlFor="settings-rmvpe-mode"
                        className="block text-xs font-semibold text-[#FDF7F7]"
                      >
                        Correction mode
                      </label>
                      <p className="text-[13px] text-[#C89EA4] mt-0.5 mb-1.5 leading-relaxed">
                        true_pitch tracks the actual note up to the F0 cap; fold corrects only misdetected octave frames.
                      </p>
                      <select
                        id="settings-rmvpe-mode"
                        value={generalSettings.rmvpeCorrectionMode}
                        onChange={(e) =>
                          onUpdateGeneral({
                            ...generalSettings,
                            rmvpeCorrectionMode: e.target.value as RmvpeCorrectionMode,
                          })
                        }
                        className="w-full rounded-lg bg-[#160709] border border-[#47161D] px-3 py-2 text-xs text-[#FDF7F7] focus:outline-none focus:border-[#E51923]"
                      >
                        <option value="true_pitch">true_pitch</option>
                        <option value="fold">fold</option>
                      </select>
                    </div>

                    <div className="rounded-lg border border-[#47161D] bg-[#160709] p-3.5">
                      <div className="flex items-center justify-between gap-2 mb-1.5">
                        <div>
                          <label
                            htmlFor="settings-f0-ceiling"
                            className="block text-xs font-semibold text-[#FDF7F7]"
                          >
                            F0 ceiling (Hz)
                          </label>
                          <p className="text-[13px] text-[#C89EA4]">
                            Upper frequency cap applied in true_pitch mode.
                          </p>
                        </div>
                        <div className="flex items-center gap-1.5 shrink-0">
                          <span className="font-mono text-xs text-[#FDF7F7] tabular-nums">
                            {generalSettings.rmvpeF0CeilingHz}
                          </span>
                          <button
                            type="button"
                            onClick={() =>
                              onUpdateGeneral({
                                ...generalSettings,
                                rmvpeF0CeilingHz: 1250,
                              })
                            }
                            aria-label="Reset F0 ceiling to 1250"
                            className="rounded-md border border-[#47161D] bg-[#200B0E] p-1 text-[#DFBFC3] hover:text-white"
                          >
                            <RotateCcw className="h-3 w-3" />
                          </button>
                        </div>
                      </div>
                      <input
                        id="settings-f0-ceiling"
                        type="range"
                        min={1000}
                        max={2000}
                        step={25}
                        value={generalSettings.rmvpeF0CeilingHz}
                        onChange={(e) =>
                          onUpdateGeneral({
                            ...generalSettings,
                            rmvpeF0CeilingHz: Number(e.target.value),
                          })
                        }
                        className="w-full scarlet-slider"
                      />
                      <div className="flex justify-between text-[10px] font-mono text-[#AD8288] mt-1 tabular-nums">
                        <span>1000</span>
                        <span>2000</span>
                      </div>
                    </div>
                  </div>
                </div>
              )}
            </div>
          </section>

          {/* Discord Integration */}
          <section className="rounded-xl border border-[#47161D] bg-[#160709] p-6 space-y-4">
            <div className="flex items-start gap-3">
              <SectionIcon><MessageSquare className="h-4 w-4" /></SectionIcon>
              <div>
                <h3 className="font-display text-[17px] font-semibold text-[#FDF7F7]">
                  {t('settings.sec3.title')}
                </h3>
                <p className="text-[13.5px] text-[#C89EA4] mt-0.5">
                  {t('settings.sec3.desc')}
                </p>
              </div>
            </div>
            <label className="flex items-start justify-between gap-4 rounded-lg border border-[#47161D]/65 bg-[#100506] px-4 py-3 cursor-pointer">
              <div className="min-w-0">
                <span className="block text-[13.5px] font-semibold text-[#FDF7F7]">
                  {t('settings.sec3.label')}
                </span>
                <span className="block text-[13px] text-[#C89EA4] mt-0.5 leading-snug">
                  {t('settings.sec3.sub')}
                </span>
              </div>
              <input
                type="checkbox"
                checked={generalSettings.discordPresence}
                onChange={(e) =>
                  onUpdateGeneral({
                    ...generalSettings,
                    discordPresence: e.target.checked,
                  })
                }
                className="mt-1 h-4 w-4 shrink-0 rounded accent-[#E51923]"
              />
            </label>
          </section>

          {/* Language */}
          <section className="rounded-xl border border-[#47161D] bg-[#160709] p-6 space-y-4">
            <div className="flex items-start gap-3">
              <SectionIcon><Globe className="h-4 w-4" /></SectionIcon>
              <div>
                <h3 className="font-display text-[17px] font-semibold text-[#FDF7F7]">
                  {t('settings.sec4.title')}
                </h3>
                <p className="text-[13.5px] text-[#C89EA4] mt-0.5">
                  {t('settings.sec4.desc')}
                </p>
              </div>
            </div>
            <div>
              <label
                htmlFor="settings-language"
                className="block text-xs font-semibold text-[#FDF7F7] mb-1.5"
              >
                {t('settings.sec4.label')}
              </label>
              <select
                id="settings-language"
                value={generalSettings.language}
                onChange={(e) =>
                  onUpdateGeneral({
                    ...generalSettings,
                    language: e.target.value,
                  })
                }
                className="w-full rounded-lg bg-[#100506] border border-[#47161D] px-3 py-2 text-sm text-[#FDF7F7] focus:outline-none focus:border-[#E51923]"
              >
                {SUPPORTED_LANGUAGES.map((lang) => (
                  <option key={lang.code} value={lang.code}>
                    {lang.label}
                  </option>
                ))}
              </select>
            </div>
          </section>

          {/* Updates & System */}
          <section className="rounded-xl border border-[#47161D] bg-[#160709] p-6 space-y-4">
            <div className="flex items-start gap-3">
              <SectionIcon><RefreshCw className="h-4 w-4" /></SectionIcon>
              <div>
                <h3 className="font-display text-[17px] font-semibold text-[#FDF7F7]">
                  {t('settings.sec5.title')}
                </h3>
                <p className="text-[13.5px] text-[#C89EA4] mt-0.5">
                  {t('settings.sec5.desc')}
                </p>
              </div>
            </div>
            <div>
              <p className="text-[13.5px] font-semibold text-[#FDF7F7]">{t('settings.sec5.checker')}</p>
              <p className="text-[13px] text-[#C89EA4] mb-2">
                Verifies your installed {BRAND_NAME} build against the newest available release (currently {APP_VERSION}).
              </p>
              <div className="rounded-lg border border-[#47161D] bg-[#100506] px-4 py-3 text-xs font-mono text-[#DFBFC3] flex flex-wrap items-center justify-between gap-2">
                <span>{generalSettings.versionStatus}</span>
                {releaseLink && (
                  <a
                    href={releaseLink}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-[#E51923] hover:text-[#FF2B35] underline font-sans font-semibold whitespace-nowrap"
                  >
                    Open GitHub Releases
                  </a>
                )}
              </div>
            </div>
            {restartMsg && (
              <p className="text-xs text-[#DFBFC3]" role="status">
                {restartMsg}
              </p>
            )}
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
              <button
                type="button"
                disabled={checkingUpdates}
                onClick={handleCheckUpdates}
                className="inline-flex items-center justify-center gap-2 rounded-lg border border-[#47161D] bg-[#200B0E] px-4 py-2 text-xs font-semibold text-[#FDF7F7] hover:border-[#E51923] disabled:opacity-60 whitespace-nowrap"
              >
                <RefreshCw className={`h-3.5 w-3.5 ${checkingUpdates ? 'animate-spin' : ''}`} />
                <span>{checkingUpdates ? t('settings.sec5.checking') : t('settings.sec5.checkBtn')}</span>
              </button>
              <button
                type="button"
                onClick={handleRestartNoRegretsRvc}
                className="inline-flex items-center justify-center rounded-lg px-4 py-2 text-xs font-semibold text-white hover:bg-[#FF2B35] whitespace-nowrap"
                style={{ backgroundColor: ACCENT_HEX }}
              >
                {t('settings.sec5.restartBtn')}
              </button>
              <a
                href={`${REPO_URL}/archive/refs/heads/main.zip`}
                rel="noopener noreferrer"
                className="inline-flex items-center justify-center gap-2 rounded-lg border border-[#47161D] bg-[#200B0E] px-4 py-2 text-xs font-semibold text-[#FDF7F7] hover:border-[#E51923] whitespace-nowrap"
              >
                <Download className="h-3.5 w-3.5 text-[#E51923]" />
                <span>Download Repo ZIP</span>
              </a>
            </div>
          </section>
        </div>
      ) : (
        <div className="nr-reveal space-y-6">
          {/* Model Author */}
          <section className="rounded-xl border border-[#47161D] bg-[#160709] p-6 space-y-4">
            <div className="flex items-start gap-3">
              <SectionIcon><UserCheck className="h-4 w-4" /></SectionIcon>
              <div>
                <h3 className="font-display text-[17px] font-semibold text-[#FDF7F7]">
                  {t('settings.tr1.title')}
                </h3>
                <p className="text-[13.5px] text-[#C89EA4] mt-0.5">
                  {t('settings.tr1.desc')}
                </p>
              </div>
            </div>

            <div>
              <label
                htmlFor="settings-model-author"
                className="block text-xs font-semibold text-[#FDF7F7]"
              >
                {t('settings.tr1.label')}
              </label>
              <p className="text-[13px] text-[#C89EA4] mb-1.5">
                Creator handle embedded in published checkpoints.
              </p>
              <input
                id="settings-model-author"
                type="text"
                value={trainingSettings.modelAuthor}
                onChange={(e) =>
                  onUpdateTrainingSettings({
                    ...trainingSettings,
                    modelAuthor: e.target.value,
                  })
                }
                className="w-full rounded-lg bg-[#100506] border border-[#47161D] px-3 py-2 text-sm text-[#FDF7F7] focus:outline-none focus:border-[#E51923]"
              />
            </div>

            <div>
              <p className="text-xs font-medium text-[#DFBFC3] mb-1.5">
                Model author output
              </p>
              <div className="rounded-lg border border-[#47161D]/70 bg-[#100506] px-3.5 py-2.5 text-xs font-mono text-[#DFBFC3]">
                {authorOutput}
              </div>
            </div>

            <button
              type="button"
              onClick={handleSetAuthor}
              className="rounded-lg px-4 py-2 text-xs font-semibold text-white hover:bg-[#FF2B35] whitespace-nowrap shrink-0"
              style={{ backgroundColor: ACCENT_HEX }}
            >
              {t('settings.tr1.btn')}
            </button>
          </section>

          {/* Training Precision (fp16 default) */}
          <section className="rounded-xl border border-[#47161D] bg-[#160709] p-6 space-y-4">
            <div className="flex items-start gap-3">
              <SectionIcon><Cpu className="h-4 w-4" /></SectionIcon>
              <div>
                <h3 className="font-display text-[17px] font-semibold text-[#FDF7F7]">
                  {t('settings.tr2.title')}
                </h3>
                <p className="text-[13.5px] text-[#C89EA4] mt-0.5">
                  {t('settings.tr2.desc')}
                </p>
              </div>
            </div>

            <div>
              <label
                htmlFor="settings-precision"
                className="block text-xs font-semibold text-[#FDF7F7]"
              >
                {t('settings.tr2.label')}
              </label>
              <p className="text-[13px] text-[#C89EA4] mb-1.5">
                FP16 is enabled by default for faster Kaggle T4 training and lower VRAM usage; switch to FP32 if you need full 32-bit stability.
              </p>
              <select
                id="settings-precision"
                value={trainingSettings.precision}
                onChange={(e) =>
                  onUpdateTrainingSettings({
                    ...trainingSettings,
                    precision: e.target.value as TrainingPrecision,
                  })
                }
                className="w-full rounded-lg bg-[#100506] border border-[#47161D] px-3 py-2 text-sm text-[#FDF7F7] focus:outline-none focus:border-[#E51923]"
              >
                <option value="fp16">fp16</option>
                <option value="fp32">fp32</option>
              </select>
            </div>

            <div>
              <p className="text-xs font-medium text-[#DFBFC3] mb-1.5">
                Precision output
              </p>
              <div className="rounded-lg border border-[#47161D]/70 bg-[#100506] px-3.5 py-2.5 text-xs font-mono text-[#DFBFC3]">
                {precisionOutput}
              </div>
            </div>

            <button
              type="button"
              onClick={handleUpdatePrecision}
              className="rounded-lg px-4 py-2 text-xs font-semibold text-white hover:bg-[#FF2B35] whitespace-nowrap shrink-0"
              style={{ backgroundColor: ACCENT_HEX }}
            >
              {t('settings.tr2.btn')}
            </button>
          </section>

          {/* Kaggle notebook */}
          <section className="rounded-xl border border-[#47161D] bg-[#160709] p-6 space-y-4">
            <div className="flex items-start gap-3">
              <SectionIcon><Shield className="h-4 w-4" /></SectionIcon>
              <div>
                <h3 className="font-display text-[17px] font-semibold text-[#FDF7F7]">
                  {t('settings.tr3.title')}
                </h3>
                <p className="text-[13.5px] text-[#C89EA4] mt-0.5">
                  {t('settings.tr3.desc')}
                </p>
              </div>
            </div>
            <a
              href={`/${BRAND_NAME}_Kaggle.ipynb`}
              download
              className="inline-flex items-center gap-2 rounded-lg px-4 py-2 text-xs font-semibold text-white hover:bg-[#FF2B35] transition-colors"
              style={{ backgroundColor: ACCENT_HEX }}
            >
              <Download className="h-4 w-4" />
              {t('settings.tr3.download')}
            </a>
          </section>

          {/* Lightning AI notebook */}
          <section className="rounded-xl border border-[#47161D] bg-[#160709] p-6 space-y-4">
            <div className="flex items-start gap-3">
              <SectionIcon><Zap className="h-4 w-4" /></SectionIcon>
              <div>
                <h3 className="font-display text-[17px] font-semibold text-[#FDF7F7]">
                  {t('settings.tr4.title')}
                </h3>
                <p className="text-[13.5px] text-[#C89EA4] mt-0.5">
                  {t('settings.tr4.desc')}
                </p>
              </div>
            </div>
            <a
              href={`/${BRAND_NAME}_LightningAI.ipynb`}
              download
              className="inline-flex items-center gap-2 rounded-lg px-4 py-2 text-xs font-semibold text-white hover:bg-[#FF2B35] transition-colors"
              style={{ backgroundColor: ACCENT_HEX }}
            >
              <Download className="h-4 w-4" />
              {t('settings.tr4.download')}
            </a>
          </section>
        </div>
      )}
    </div>
  );
});
