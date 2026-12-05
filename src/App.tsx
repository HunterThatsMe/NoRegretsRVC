import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { CheckCircle2, XCircle } from 'lucide-react';
import { DEFAULT_STUDIO_STATE } from './data/defaults';
import {
  ApplioGeneralSettings,
  ApplioTrainingSettings,
  BlenderRecipe,
  ConvertAudioState,
  DownloadModelItem,
  ForkConfig,
  ImportedLocalModel,
  SampleClipItem,
  StudioSection,
  StudioState,
  TrainingAnalysis,
  TrainingPrecision,
  TtsDefaults,
  VoiceModelProject,
} from './types/studio';
import { FreeSampleItem } from './data/freeSamples';
import { I18nProvider, resolveLocale } from './utils/i18n';
import { TopBar } from './components/TopBar';
import { TrainWorkspaceView } from './components/TrainWorkspaceView';
import { ConvertAudioView } from './components/ConvertAudioView';
import { FreeSamplesView } from './components/FreeSamplesView';
import { WorkbenchView } from './components/WorkbenchView';
import { TensorBoardView } from './components/TensorBoardView';
import { SettingsView } from './components/SettingsView';

interface ToastNotice {
  id: string;
  title: string;
  message: string;
  tone: 'success' | 'error';
}

const STORAGE_KEY = 'noregrets_rvc_studio_v5';

const VALID_SECTIONS: StudioSection[] = [
  'training',
  'models',
  'samples',
  'free_samples',
  'blender',
  'tts',
  'tensorboard',
  'settings',
];

function serializeState(state: StudioState): string {
  const serializable: StudioState = {
    ...state,
    convertAudio: {
      ...state.convertAudio,
      audioObjectUrl: '',
      savedSamples: [],
    },
  };
  return JSON.stringify(serializable);
}

function loadInitialState(): StudioState {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return DEFAULT_STUDIO_STATE;
    const parsed = JSON.parse(raw) as Partial<StudioState>;
    if (!parsed.projects || !Array.isArray(parsed.projects) || parsed.projects.length === 0) {
      return DEFAULT_STUDIO_STATE;
    }
    const safeSection: StudioSection = VALID_SECTIONS.includes(
      parsed.activeSection as StudioSection
    )
      ? (parsed.activeSection as StudioSection)
      : 'training';
    const rawConvert: Partial<ConvertAudioState> = parsed.convertAudio ?? {};
    const usesLegacyProtectVol =
      rawConvert.protect === 0.33 && rawConvert.volumeEnvelope === 0.25;
    const migratedConvert: ConvertAudioState = {
      ...DEFAULT_STUDIO_STATE.convertAudio,
      ...rawConvert,
      protect: usesLegacyProtectVol
        ? DEFAULT_STUDIO_STATE.convertAudio.protect
        : (rawConvert.protect ?? DEFAULT_STUDIO_STATE.convertAudio.protect),
      volumeEnvelope: usesLegacyProtectVol
        ? DEFAULT_STUDIO_STATE.convertAudio.volumeEnvelope
        : (rawConvert.volumeEnvelope ?? DEFAULT_STUDIO_STATE.convertAudio.volumeEnvelope),
      audioObjectUrl: '',
      savedSamples: [],
    };
    const rawGeneral: Partial<ApplioGeneralSettings> = parsed.generalSettings ?? {};
    const migratedVersionStatus =
      typeof rawGeneral.versionStatus === 'string' &&
      /Beta version 0\.(0(?!\.\d)|1\.0|2\.\d|3\.\d|5\.\d)/.test(rawGeneral.versionStatus)
        ? DEFAULT_STUDIO_STATE.generalSettings.versionStatus
        : (rawGeneral.versionStatus ?? DEFAULT_STUDIO_STATE.generalSettings.versionStatus);
    const rawTts: Partial<TtsDefaults> = parsed.ttsDefaults ?? {};
    const migratedTtsProtect =
      rawTts.protect === 0.33 ? DEFAULT_STUDIO_STATE.ttsDefaults.protect : (rawTts.protect ?? DEFAULT_STUDIO_STATE.ttsDefaults.protect);

    const needsFp16DefaultMigration =
      typeof window !== 'undefined' &&
      localStorage.getItem('nr_fp16_default_v1') !== '1';
    if (needsFp16DefaultMigration) {
      try {
        localStorage.setItem('nr_fp16_default_v1', '1');
      } catch {
        // Ignore storage errors
      }
    }

    const rawActiveSaved =
      parsed.projects.find((p) => p.id === parsed.activeProjectId) ?? parsed.projects[0];
    const migratedTrainingSettings: ApplioTrainingSettings = {
      ...DEFAULT_STUDIO_STATE.trainingSettings,
      ...(parsed.trainingSettings ?? {}),
      precision:
        needsFp16DefaultMigration &&
        (!parsed.trainingSettings?.precision ||
          parsed.trainingSettings.precision === 'fp32')
          ? 'fp16'
          : (parsed.trainingSettings?.precision ?? DEFAULT_STUDIO_STATE.trainingSettings.precision),
    };
    const activeSaved: VoiceModelProject = {
      ...rawActiveSaved,
      vocoder:
        (rawActiveSaved.vocoder as string) === 'MRF HiFi-GAN'
          ? 'HiFi-GAN'
          : rawActiveSaved.vocoder,
      loudnessTargetLufs:
        rawActiveSaved.loudnessTargetLufs === -20
          ? -23.0
          : rawActiveSaved.loudnessTargetLufs,
      fp16:
        needsFp16DefaultMigration &&
        rawActiveSaved.fp16 === false &&
        (!parsed.trainingSettings?.precision || parsed.trainingSettings.precision === 'fp32')
          ? true
          : (rawActiveSaved.fp16 ?? migratedTrainingSettings.precision === 'fp16'),
    };

    return {
      ...DEFAULT_STUDIO_STATE,
      ...parsed,
      projects: [activeSaved],
      activeProjectId: activeSaved.id,
      activeSection: safeSection,
      convertAudio: migratedConvert,
      generalSettings: {
        ...DEFAULT_STUDIO_STATE.generalSettings,
        ...rawGeneral,
        versionStatus: migratedVersionStatus,
        listFilterEnabled: false,
      },
      trainingSettings: migratedTrainingSettings,
      forkConfig: {
        ...DEFAULT_STUDIO_STATE.forkConfig,
        ...(parsed.forkConfig ?? {}),
        tunnelMode:
          parsed.forkConfig?.tunnelMode === 'Gradio Share (gradio.live)' ||
          parsed.forkConfig?.tunnelMode === 'Localtunnel' ||
          parsed.forkConfig?.tunnelMode === 'Horizon' ||
          parsed.forkConfig?.tunnelMode === 'Ngrok' ||
          parsed.forkConfig?.tunnelMode === 'Kaggle Inline (No Tunnel)'
            ? parsed.forkConfig.tunnelMode
            : 'Gradio Share (gradio.live)',
        ngrokAuthToken: parsed.forkConfig?.ngrokAuthToken ?? '',
        activeTabs: {
          ...DEFAULT_STUDIO_STATE.forkConfig.activeTabs,
          ...(parsed.forkConfig?.activeTabs ?? {}),
        },
      },
      blender: {
        ...DEFAULT_STUDIO_STATE.blender,
        ...(parsed.blender ?? {}),
      },
      ttsDefaults: {
        ...DEFAULT_STUDIO_STATE.ttsDefaults,
        ...rawTts,
        protect: migratedTtsProtect,
      },
    };
  } catch {
    return DEFAULT_STUDIO_STATE;
  }
}

export default function App() {
  const [state, setState] = useState<StudioState>(loadInitialState);
  const [sampleQueue, setSampleQueue] = useState<SampleClipItem[]>([]);
  const [toasts, setToasts] = useState<ToastNotice[]>([]);
  const sampleQueueRef = useRef<SampleClipItem[]>(sampleQueue);
  sampleQueueRef.current = sampleQueue;
  const createdBlobUrlsRef = useRef<Set<string>>(new Set());
  const nextClipSeqRef = useRef<number>(1);
  const latestStateRef = useRef<StudioState>(state);
  latestStateRef.current = state;

  const handleNotify = useCallback(
    (title: string, message: string, tone: 'success' | 'error' = 'success') => {
      const id = `toast-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`;
      setToasts((prev) => [...prev.slice(-2), { id, title, message, tone }]);
      window.setTimeout(() => {
        setToasts((prev) => prev.filter((item) => item.id !== id));
      }, 5100);
    },
    []
  );

  useEffect(() => {
    const urls = createdBlobUrlsRef.current;
    return () => {
      urls.forEach((u) => URL.revokeObjectURL(u));
      urls.clear();
    };
  }, []);

  const registerBlobUrl = useCallback((url: string) => {
    if (url.startsWith('blob:')) {
      createdBlobUrlsRef.current.add(url);
    }
    return url;
  }, []);

  const revokeBlobUrl = useCallback((url: string) => {
    if (!url) return;
    if (createdBlobUrlsRef.current.has(url)) {
      URL.revokeObjectURL(url);
      createdBlobUrlsRef.current.delete(url);
    }
  }, []);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      try {
        localStorage.setItem(STORAGE_KEY, serializeState(latestStateRef.current));
      } catch {
        // Ignore storage quota errors
      }
    }, 450);
    return () => window.clearTimeout(timer);
  }, [state]);

  useEffect(() => {
    const flush = () => {
      try {
        localStorage.setItem(STORAGE_KEY, serializeState(latestStateRef.current));
      } catch {
        // Ignore storage quota errors
      }
    };
    window.addEventListener('pagehide', flush);
    window.addEventListener('beforeunload', flush);
    return () => {
      window.removeEventListener('pagehide', flush);
      window.removeEventListener('beforeunload', flush);
      flush();
    };
  }, []);

  const activeProject = useMemo(
    () => state.projects.find((p) => p.id === state.activeProjectId) ?? state.projects[0],
    [state.projects, state.activeProjectId]
  );

  useEffect(() => {
    const resolved = resolveLocale(state.generalSettings.language);
    document.documentElement.lang = resolved.replace('_', '-');
    document.documentElement.dir = resolved === 'ar_SA' ? 'rtl' : 'ltr';
  }, [state.generalSettings.language]);

  const handlePrefetchSection = useCallback((_section: StudioSection) => {}, []);

  const handleSelectSection = useCallback((activeSection: StudioSection) => {
    setState((prev) =>
      prev.activeSection === activeSection ? prev : { ...prev, activeSection }
    );
  }, []);

  const handleUpdateProject = useCallback((updated: VoiceModelProject) => {
    const stamp = new Date().toISOString();
    setState((prev) => ({
      ...prev,
      projects: [{ ...updated, updatedAt: stamp }],
      activeProjectId: updated.id,
    }));
  }, []);

  const handleUpdateConvertAudio = useCallback((convertAudio: ConvertAudioState) => {
    setState((prev) => ({ ...prev, convertAudio }));
  }, []);

  const handleUpdateGeneral = useCallback((generalSettings: ApplioGeneralSettings) => {
    setState((prev) => ({ ...prev, generalSettings }));
  }, []);

  const handleUpdateTrainingSettings = useCallback(
    (trainingSettings: ApplioTrainingSettings) => {
      setState((prev) => ({ ...prev, trainingSettings }));
    },
    []
  );

  const handleUpdatePrecisionAcrossProjects = useCallback(
    (precision: TrainingPrecision) => {
      setState((prev) => ({
        ...prev,
        trainingSettings: { ...prev.trainingSettings, precision },
        projects: prev.projects.map((p) => ({
          ...p,
          fp16: precision === 'fp16',
        })),
      }));
    },
    []
  );

  const handleUpdateForkConfig = useCallback((forkConfig: ForkConfig) => {
    setState((prev) => ({ ...prev, forkConfig }));
  }, []);

  const handleUpdateBlender = useCallback((blender: BlenderRecipe) => {
    setState((prev) => ({ ...prev, blender }));
  }, []);

  const handleUpdateTts = useCallback((ttsDefaults: TtsDefaults) => {
    setState((prev) => ({ ...prev, ttsDefaults }));
  }, []);

  const handleUpdateManifest = useCallback((downloadManifest: DownloadModelItem[]) => {
    setState((prev) => ({ ...prev, downloadManifest }));
  }, []);

  const handleUpdateImportedModels = useCallback(
    (importedModels: ImportedLocalModel[]) => {
      setState((prev) => ({ ...prev, importedModels }));
    },
    []
  );

  const handleAnalysisChange = useCallback((lastAnalysis: TrainingAnalysis | null) => {
    setState((prev) => ({ ...prev, lastAnalysis }));
  }, []);

  const handleApplyCustomPretrained = useCallback((gPath: string, dPath: string) => {
    const stamp = new Date().toISOString();
    setState((prev) => ({
      ...prev,
      projects: prev.projects.map((p) =>
        p.id === prev.activeProjectId
          ? {
              ...p,
              customPretrained: true,
              customPretrainedG: gPath || p.customPretrainedG,
              customPretrainedD: dPath || p.customPretrainedD,
              updatedAt: stamp,
            }
          : p
      ),
    }));
  }, []);

  const handleQueueFreeSamples = useCallback((items: FreeSampleItem[]) => {
    if (items.length === 0) return;
    const conv = latestStateRef.current.convertAudio;
    const added: SampleClipItem[] = items.map((s) => {
      const seq = nextClipSeqRef.current++;
      return {
        id: `clip-${Date.now()}-${seq}`,
        fileName: s.fileName,
        sourceUrl: s.url,
      pitch: conv.pitch,
      indexRate: conv.indexRate,
      voiceModel: '',
      indexFile: '',
      protect: conv.protect,
      volumeEnvelope: conv.volumeEnvelope,
      speakerId: conv.speakerId,
      pitchExtractor: conv.pitchExtractor,
      embedder: conv.embedder,
      splitAudio: conv.splitAudio,
      autotune: conv.autotune,
      proposedPitch: conv.proposedPitch,
      outputFormat: conv.outputFormat,
          convertedUrl: '',
          convertedName: '',
          status: 'queued',
        };
      });
    const nextQueueLen = sampleQueueRef.current.length + added.length;
    setSampleQueue((prev) => [...prev, ...added]);
    setState((prev) => ({
      ...prev,
      activeSection: 'samples',
      convertAudio: {
        ...prev.convertAudio,
        audioFileName:
          added.length === 1
            ? added[0].fileName
            : `${nextQueueLen} audio clips loaded`,
        audioObjectUrl: added[0].sourceUrl,
      },
    }));
  }, []);

  const queuedFileNames = useMemo(
    () => sampleQueue.map((c) => c.fileName),
    [sampleQueue]
  );

  const handleUseSingleFreeSample = useCallback(
    (sample: FreeSampleItem) => handleQueueFreeSamples([sample]),
    [handleQueueFreeSamples]
  );

  const handleUseAllFreeSamples = useCallback(
    (samples: FreeSampleItem[]) => handleQueueFreeSamples(samples),
    [handleQueueFreeSamples]
  );

  return (
    <I18nProvider language={state.generalSettings.language}>
      <div className="min-h-screen flex flex-col bg-[#0D0405] text-[#FDF7F7]">
        {toasts.length > 0 && (
          <div
            aria-live="polite"
            className="fixed top-4 right-4 z-50 flex flex-col gap-2.5 w-[min(340px,calc(100vw-2rem))] pointer-events-none"
          >
            {toasts.map((toast) => (
              <div
                key={toast.id}
                role="status"
                className="nr-toast-fade flex items-start gap-2.5 rounded-xl border border-[#E51923]/75 bg-[#1C090C] px-4 py-3 shadow-[0_10px_28px_rgba(0,0,0,0.72)]"
              >
                {toast.tone === 'error' ? (
                  <XCircle className="h-4 w-4 text-[#FF2B35] shrink-0 mt-0.5" />
                ) : (
                  <CheckCircle2 className="h-4 w-4 text-[#E51923] shrink-0 mt-0.5" />
                )}
                <div className="min-w-0">
                  <p className="text-[13px] font-semibold text-[#FDF7F7] leading-tight">
                    {toast.title}
                  </p>
                  <p className="text-xs text-[#DFBFC3] mt-0.5 leading-snug">
                    {toast.message}
                  </p>
                </div>
              </div>
            ))}
          </div>
        )}

        <TopBar
          activeSection={state.activeSection}
          onSelectSection={handleSelectSection}
          onPrefetchSection={handlePrefetchSection}
          activeProject={activeProject}
        />

      <main className="flex-1 px-4 md:px-6 py-4 pb-10 max-w-[800px] w-full mx-auto">
          <div key={state.activeSection} className="nr-tab-panel">
            {state.activeSection === 'training' && (
              <TrainWorkspaceView
                activeProject={activeProject}
                turboTraining={state.forkConfig.turboTraining ?? true}
                onToggleTurboTraining={(turboTraining) =>
                  setState((prev) => ({
                    ...prev,
                    forkConfig: { ...prev.forkConfig, turboTraining },
                  }))
                }
                onUpdateProject={handleUpdateProject}
                onNotify={handleNotify}
              />
            )}

            {state.activeSection === 'samples' && (
              <ConvertAudioView
                convertAudio={state.convertAudio}
                projects={state.projects}
                importedModels={state.importedModels}
                sampleQueue={sampleQueue}
                onSetSampleQueue={setSampleQueue}
                onRegisterBlobUrl={registerBlobUrl}
                onRevokeUrl={revokeBlobUrl}
                onUpdateConvertAudio={handleUpdateConvertAudio}
              />
            )}

            {state.activeSection === 'free_samples' && (
              <FreeSamplesView
                queuedFileNames={queuedFileNames}
                onUseSample={handleUseSingleFreeSample}
                onUseAllSamples={handleUseAllFreeSamples}
              />
            )}

            {(state.activeSection === 'blender' ||
              state.activeSection === 'tts' ||
              state.activeSection === 'models') && (
              <WorkbenchView
                mode={state.activeSection}
                projects={state.projects}
                activeProject={activeProject}
                blender={state.blender}
                ttsDefaults={state.ttsDefaults}
                downloadManifest={state.downloadManifest}
                importedModels={state.importedModels}
                onUpdateBlender={handleUpdateBlender}
                onUpdateTts={handleUpdateTts}
                onUpdateManifest={handleUpdateManifest}
                onUpdateImportedModels={handleUpdateImportedModels}
                onApplyCustomPretrained={handleApplyCustomPretrained}
              />
            )}

            {state.activeSection === 'tensorboard' && (
              <TensorBoardView
                activeProject={activeProject}
                lastAnalysis={state.lastAnalysis}
                onAnalysisChange={handleAnalysisChange}
              />
            )}

            {state.activeSection === 'settings' && (
              <SettingsView
                generalSettings={state.generalSettings}
                trainingSettings={state.trainingSettings}
                forkConfig={state.forkConfig}
                activeProject={activeProject}
                downloadManifest={state.downloadManifest}
                onUpdateGeneral={handleUpdateGeneral}
                onUpdateTrainingSettings={handleUpdateTrainingSettings}
                onUpdatePrecisionAcrossProjects={handleUpdatePrecisionAcrossProjects}
                onUpdateForkConfig={handleUpdateForkConfig}
              />
            )}
          </div>
        </main>
      </div>
    </I18nProvider>
  );
}
