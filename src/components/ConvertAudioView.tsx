import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  ChevronDown,
  ChevronRight,
  Download,
  Play,
  RefreshCw,
  RotateCcw,
  SlidersHorizontal,
  Trash2,
  Upload,
  X,
} from 'lucide-react';
import { ACCENT_HEX } from '../data/defaults';
import { FREE_SAMPLES, FreeSampleItem } from '../data/freeSamples';
import {
  ConvertAudioState,
  EmbedderModel,
  GeneratedSampleItem,
  ImportedLocalModel,
  PitchExtractor,
  SampleClipItem,
  VoiceModelProject,
} from '../types/studio';
import {
  analyzeAudioUrlProposedPitch,
  collectUnusedBlobUrls,
  computeCleanupParameters,
  processAudioUrlWithCleanup,
  ProposedPitchAnalysis,
  trimAudioUrlLeadingSilence,
} from '../utils/audioCleanup';
import {
  autoMatchIndexPath,
  buildCleanSampleFilename,
  buildInferCliCommand,
  sanitizeModelName,
  sortAssetsNatural,
  sortPthOptionsLowestToHighest,
} from '../utils/rvcTuning';
import { useI18n } from '../utils/i18n';
import { CrimsonAudioPlayer } from './CrimsonAudioPlayer';

interface ConvertAudioViewProps {
  convertAudio: ConvertAudioState;
  projects: VoiceModelProject[];
  importedModels: ImportedLocalModel[];
  sampleQueue: SampleClipItem[];
  onSetSampleQueue: React.Dispatch<React.SetStateAction<SampleClipItem[]>>;
  onRegisterBlobUrl: (url: string) => string;
  onRevokeUrl: (url: string) => void;
  onUpdateConvertAudio: (updated: ConvertAudioState) => void;
}

const StepBadge: React.FC<{ num: number }> = ({ num }) => (
  <span
    className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg text-xs font-bold text-white tabular-nums"
    style={{ backgroundColor: ACCENT_HEX }}
  >
    {num}
  </span>
);

export const ConvertAudioView: React.FC<ConvertAudioViewProps> = React.memo(({
  convertAudio,
  projects,
  importedModels,
  sampleQueue,
  onSetSampleQueue: setSampleQueue,
  onRegisterBlobUrl: registerUrl,
  onRevokeUrl: revokeUrl,
  onUpdateConvertAudio,
}) => {
  const { t } = useI18n();
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const [advOpen, setAdvOpen] = useState(false);
  const [quickVoiceOpen, setQuickVoiceOpen] = useState(false);
  const [isConverting, setIsConverting] = useState(false);
  const [dragActive, setDragActive] = useState(false);
  const [refreshMsg, setRefreshMsg] = useState('');
  const [expandedClipAdv, setExpandedClipAdv] = useState<Record<string, boolean>>({});
  const [proposedPitchMap, setProposedPitchMap] = useState<Record<string, ProposedPitchAnalysis | null>>({});
  const [pitchInputDraft, setPitchInputDraft] = useState<string>(
    String(convertAudio.pitch)
  );
  const [clipPitchDrafts, setClipPitchDrafts] = useState<Record<string, string>>({});
  const [cliOpen, setCliOpen] = useState(false);
  const clipSeqRef = useRef(1);
  const refreshTimerRef = useRef<number | null>(null);
  const inFlightPitchUrlsRef = useRef<Set<string>>(new Set());

  useEffect(() => {
    setPitchInputDraft(String(convertAudio.pitch));
  }, [convertAudio.pitch]);

  const activeTargetHz = useMemo(() => {
    const selectedStem = (convertAudio.voiceModel.split('/').pop() || '')
      .replace(/\.pth$/i, '')
      .replace(/(?:[_\-.]+\d+e(?:[_\-.]*\d+s)?|[_\-.]+\d+s)+$/gi, '')
      .toLowerCase();
    const matchedProj = projects.find((p) => {
      const safe = sanitizeModelName(p.name).toLowerCase();
      return (
        (p.exportPthFile && p.exportPthFile === convertAudio.voiceModel) ||
        (selectedStem && (safe === selectedStem || selectedStem.includes(safe)))
      );
    });
    const rawHz = matchedProj?.datasetTargetHz;
    return typeof rawHz === 'number' && rawHz >= 65 && rawHz <= 500 ? Math.round(rawHz) : 155;
  }, [convertAudio.voiceModel, projects]);

  useEffect(() => {
    return () => {
      if (refreshTimerRef.current !== null) {
        window.clearTimeout(refreshTimerRef.current);
      }
    };
  }, []);

  useEffect(() => {
    let cancelled = false;
    const urlsToAnalyze = sampleQueue
      .map((c) => c.sourceUrl)
      .filter((u) => {
        if (!u || inFlightPitchUrlsRef.current.has(u)) return false;
        const cached = proposedPitchMap[u];
        if (cached === undefined) return true;
        if (cached && cached.targetHz !== activeTargetHz) return true;
        return false;
      });
    if (urlsToAnalyze.length === 0) return;

    urlsToAnalyze.forEach((url) => {
      inFlightPitchUrlsRef.current.add(url);
      void analyzeAudioUrlProposedPitch(url, activeTargetHz)
        .then((res) => {
          if (!cancelled) {
            setProposedPitchMap((prev) => ({ ...prev, [url]: res }));
          }
        })
        .catch(() => {
          if (!cancelled) {
            setProposedPitchMap((prev) => ({ ...prev, [url]: null }));
          }
        })
        .finally(() => {
          inFlightPitchUrlsRef.current.delete(url);
        });
    });

    return () => {
      cancelled = true;
    };
  }, [sampleQueue, proposedPitchMap, activeTargetHz]);

  const primaryQueuedClip = sampleQueue[0];
  const primaryProposedPitch = primaryQueuedClip
    ? proposedPitchMap[primaryQueuedClip.sourceUrl] ?? null
    : null;
  const formatSemitones = (val: number) => (val > 0 ? `+${val}` : `${val}`);

  const clampPitchSemitones = (val: number) => {
    if (!Number.isFinite(val)) return 0;
    return Math.max(-32, Math.min(32, Math.round(val * 10) / 10));
  };

  const cleanupCalibration = useMemo(
    () => computeCleanupParameters(convertAudio.noiseReductionStrength),
    [convertAudio.noiseReductionStrength]
  );

  const revokeUnused = (
    candidateUrls: Array<string | undefined | null>,
    nextQueue: SampleClipItem[] = sampleQueue,
    nextSaved: GeneratedSampleItem[] = convertAudio.savedSamples
  ) => {
    const dead = collectUnusedBlobUrls(candidateUrls, nextQueue, nextSaved);
    dead.forEach((url) => revokeUrl(url));
  };

  const modelOptions = useMemo(() => {
    const projectModels = projects.map((p) => {
      const safe = sanitizeModelName(p.name);
      return p.exportPthFile || `logs/${safe}/${safe}_${p.totalEpoch}e.pth`;
    });
    return sortPthOptionsLowestToHighest([
      ...projectModels,
      ...importedModels.map((m) => m.pthPath),
    ]);
  }, [projects, importedModels]);

  const indexOptions = useMemo(() => {
    const projectIndexes = projects.map((p) => {
      const safe = sanitizeModelName(p.name);
      return p.exportIndexFile || `logs/${safe}/${safe}.index`;
    });
    return sortAssetsNatural([
      ...projectIndexes,
      ...importedModels.map((m) => m.indexPath),
    ]);
  }, [projects, importedModels]);

  const inferCliCommand = useMemo(() => {
    if (convertAudio.sourceMode !== 'single' || sampleQueue.length === 0) {
      return buildInferCliCommand(convertAudio);
    }
    const first = sampleQueue[0];
    return buildInferCliCommand({
      ...convertAudio,
      audioFileName: first.fileName,
      voiceModel: first.voiceModel || convertAudio.voiceModel,
      indexFile: first.indexFile || convertAudio.indexFile,
      pitch: first.pitch,
      indexRate: first.indexRate,
      protect: first.protect,
      volumeEnvelope: first.volumeEnvelope,
      autotune: first.autotune,
      proposedPitch: first.proposedPitch,
      splitAudio: first.splitAudio,
      outputFormat: first.outputFormat,
    });
  }, [convertAudio, sampleQueue]);

  const buildQueueItem = (
    fileName: string,
    sourceUrl: string
  ): SampleClipItem => {
    return {
      id: `clip-${Date.now()}-${clipSeqRef.current++}`,
      fileName,
      sourceUrl,
      pitch: convertAudio.pitch,
      indexRate: convertAudio.indexRate,
      voiceModel: '',
      indexFile: '',
      protect: convertAudio.protect,
      volumeEnvelope: convertAudio.volumeEnvelope,
      speakerId: convertAudio.speakerId,
      pitchExtractor: convertAudio.pitchExtractor,
      embedder: convertAudio.embedder,
      splitAudio: convertAudio.splitAudio,
      autotune: convertAudio.autotune,
      proposedPitch: convertAudio.proposedPitch,
      outputFormat: convertAudio.outputFormat,
      convertedUrl: '',
      convertedName: '',
      status: 'queued',
    };
  };

  const handleFilesChosen = (files: FileList | null | undefined) => {
    if (!files || files.length === 0) return;
    const fileArray = Array.from(files);
    const addedClips: SampleClipItem[] = fileArray.map((file) => {
      const objUrl = registerUrl(URL.createObjectURL(file));
      return buildQueueItem(file.name, objUrl);
    });

    setSampleQueue((prev) => [...prev, ...addedClips]);

    const first = addedClips[0];
    onUpdateConvertAudio({
      ...convertAudio,
      audioFileName:
        addedClips.length === 1
          ? first.fileName
          : `${sampleQueue.length + addedClips.length} audio clips loaded`,
      audioObjectUrl: first.sourceUrl,
      conversionOutput:
        addedClips.length === 1
          ? `Added "${first.fileName}" to sample queue. Adjust Pitch & Similarity in Step 3 or click Convert.`
          : `Added ${addedClips.length} audio clips to sample queue. Step 3 controls all clips unless overridden individually.`,
    });
  };

  const handleAddFreeSample = (sample: FreeSampleItem) => {
    const newClip = buildQueueItem(sample.fileName, sample.url);
    const nextCount = sampleQueue.length + 1;
    setSampleQueue((prev) => [...prev, newClip]);
    onUpdateConvertAudio({
      ...convertAudio,
      sourceMode: 'single',
      audioFileName: nextCount === 1 ? sample.fileName : `${nextCount} audio clips loaded`,
      audioObjectUrl: sample.url,
      conversionOutput: `Added "${sample.title}" (${sample.fileName}) to queue following Step 3 Pitch (${convertAudio.pitch >= 0 ? `+${convertAudio.pitch}` : convertAudio.pitch}) & Voice Similarity (${convertAudio.indexRate.toFixed(2)}).`,
    });
  };

  const handleDiscardClip = (clipId: string) => {
    const target = sampleQueue.find((c) => c.id === clipId);
    const remaining = sampleQueue.filter((c) => c.id !== clipId);
    if (target) {
      revokeUnused([target.sourceUrl, target.convertedUrl], remaining, convertAudio.savedSamples);
    }
    setSampleQueue(remaining);
    const nextActive = remaining[0];
    onUpdateConvertAudio({
      ...convertAudio,
      audioFileName:
        remaining.length === 0
          ? ''
          : remaining.length === 1
            ? nextActive.fileName
            : `${remaining.length} audio clips loaded`,
      audioObjectUrl: nextActive ? nextActive.sourceUrl : '',
      conversionOutput:
        remaining.length === 0
          ? 'Discarded sample recording. Upload or drop new audio files when ready.'
          : `Discarded "${target?.fileName ?? 'clip'}". ${remaining.length} clip${remaining.length === 1 ? '' : 's'} remaining.`,
    });
  };

  const handleClearAllClips = () => {
    const removedUrls = sampleQueue.flatMap((c) => [c.sourceUrl, c.convertedUrl]);
    setSampleQueue([]);
    revokeUnused(removedUrls, [], convertAudio.savedSamples);
    onUpdateConvertAudio({
      ...convertAudio,
      audioFileName: '',
      audioObjectUrl: '',
      conversionOutput: 'Cleared all queued audio recordings.',
    });
  };

  const handleDiscardSavedSample = (sampleId: string) => {
    const target = convertAudio.savedSamples.find((s) => s.id === sampleId);
    const nextSaved = convertAudio.savedSamples.filter((s) => s.id !== sampleId);
    if (target) {
      revokeUnused([target.url], sampleQueue, nextSaved);
    }
    onUpdateConvertAudio({
      ...convertAudio,
      savedSamples: nextSaved,
      conversionOutput: target
        ? `Discarded generated sample "${target.name}".`
        : convertAudio.conversionOutput,
    });
  };

  const handleClearAllOutputs = () => {
    const removedSavedUrls = convertAudio.savedSamples.map((s) => s.url);
    const removedConvertedUrls = sampleQueue.map((c) => c.convertedUrl);
    const nextQueue = sampleQueue.map((c) => ({
      ...c,
      convertedUrl: '',
      convertedName: '',
      status: 'queued' as const,
    }));
    setSampleQueue(nextQueue);
    revokeUnused([...removedSavedUrls, ...removedConvertedUrls], nextQueue, []);
    onUpdateConvertAudio({
      ...convertAudio,
      savedSamples: [],
      hasConvertedSample: false,
      conversionOutput: 'Cleared all generated outputs in assets/audios.',
    });
  };

  const handleUpdateClip = (
    clipId: string,
    patch: Partial<SampleClipItem>
  ) => {
    setSampleQueue((prev) =>
      prev.map((c) => (c.id === clipId ? { ...c, ...patch } : c))
    );
  };

  const updateDefaultsAndSync = (patch: Partial<ConvertAudioState>) => {
    const nextState: ConvertAudioState = { ...convertAudio, ...patch };
    onUpdateConvertAudio(nextState);

    const hasSyncableChange =
      patch.pitch !== undefined ||
      patch.indexRate !== undefined ||
      patch.protect !== undefined ||
      patch.volumeEnvelope !== undefined ||
      patch.autotune !== undefined ||
      patch.proposedPitch !== undefined ||
      patch.splitAudio !== undefined ||
      patch.outputFormat !== undefined;

    if (!hasSyncableChange) return;

    setSampleQueue((prev) => {
      if (prev.length === 0) return prev;
      const single = prev.length === 1;
      return prev.map((c) => {
        const nextClip: SampleClipItem = { ...c };
        if (patch.pitch !== undefined && (single || !c.customPitch)) {
          nextClip.pitch = patch.pitch;
          nextClip.customPitch = false;
        }
        if (patch.indexRate !== undefined && (single || !c.customIndex)) {
          nextClip.indexRate = patch.indexRate;
          nextClip.customIndex = false;
        }
        if (patch.protect !== undefined && (single || !c.customProtect)) {
          nextClip.protect = patch.protect;
          nextClip.customProtect = false;
        }
        if (patch.volumeEnvelope !== undefined && (single || !c.customVol)) {
          nextClip.volumeEnvelope = patch.volumeEnvelope;
          nextClip.customVol = false;
        }
        if (patch.autotune !== undefined && (single || !c.customAt)) {
          nextClip.autotune = patch.autotune;
          nextClip.customAt = false;
        }
        if (patch.proposedPitch !== undefined && (single || !c.customPp)) {
          nextClip.proposedPitch = patch.proposedPitch;
          nextClip.customPp = false;
        }
        if (patch.splitAudio !== undefined && (single || !c.customSp)) {
          nextClip.splitAudio = patch.splitAudio;
          nextClip.customSp = false;
        }
        if (patch.outputFormat !== undefined && (single || !c.customFmt)) {
          nextClip.outputFormat = patch.outputFormat;
          nextClip.customFmt = false;
        }
        return nextClip;
      });
    });
  };

  const handleResetClipOverrides = (clipId: string) => {
    setSampleQueue((prev) =>
      prev.map((c) =>
        c.id === clipId
          ? {
              ...c,
              pitch: convertAudio.pitch,
              indexRate: convertAudio.indexRate,
              protect: convertAudio.protect,
              volumeEnvelope: convertAudio.volumeEnvelope,
              autotune: convertAudio.autotune,
              proposedPitch: convertAudio.proposedPitch,
              splitAudio: convertAudio.splitAudio,
              outputFormat: convertAudio.outputFormat,
              voiceModel: '',
              indexFile: '',
              customPitch: false,
              customIndex: false,
              customProtect: false,
              customVol: false,
              customAt: false,
              customPp: false,
              customSp: false,
              customFmt: false,
            }
          : c
      )
    );
  };

  const handleApplyDefaultsToQueue = () => {
    setSampleQueue((prev) =>
      prev.map((c) => ({
        ...c,
        pitch: convertAudio.pitch,
        indexRate: convertAudio.indexRate,
        voiceModel: '',
        indexFile: '',
        protect: convertAudio.protect,
        volumeEnvelope: convertAudio.volumeEnvelope,
        speakerId: convertAudio.speakerId,
        pitchExtractor: convertAudio.pitchExtractor,
        embedder: convertAudio.embedder,
        splitAudio: convertAudio.splitAudio,
        autotune: convertAudio.autotune,
        proposedPitch: convertAudio.proposedPitch,
        outputFormat: convertAudio.outputFormat,
        customPitch: false,
        customIndex: false,
        customProtect: false,
        customVol: false,
        customAt: false,
        customPp: false,
        customSp: false,
        customFmt: false,
      }))
    );
    onUpdateConvertAudio({
      ...convertAudio,
      conversionOutput: `Applied Step 3 settings (Pitch ${convertAudio.pitch >= 0 ? `+${convertAudio.pitch}` : convertAudio.pitch}, Index ${convertAudio.indexRate.toFixed(2)}) to all ${sampleQueue.length} queued clips.`,
    });
  };

  const handleUnloadVoice = () => {
    onUpdateConvertAudio({
      ...convertAudio,
      voiceModel: '',
      indexFile: '',
      conversionOutput: 'Voice model unloaded from VRAM.',
    });
  };

  const handleRefreshModels = () => {
    setRefreshMsg('Refreshed trained and imported .pth models and .index files.');
    if (refreshTimerRef.current !== null) {
      window.clearTimeout(refreshTimerRef.current);
    }
    refreshTimerRef.current = window.setTimeout(() => {
      setRefreshMsg('');
      refreshTimerRef.current = null;
    }, 2200);
  };

  const renderClipSample = async (
    clip: SampleClipItem,
    existingNames: string[]
  ): Promise<{
    updatedClip: SampleClipItem;
    sampleRecord: GeneratedSampleItem;
    cleanedApplied: boolean;
  }> => {
    let outUrl = clip.sourceUrl;
    let cleanedApplied = false;

    if (convertAudio.noiseReduction) {
      try {
        const cleanedBlob = await processAudioUrlWithCleanup(
          clip.sourceUrl,
          convertAudio.noiseReductionStrength
        );
        outUrl = registerUrl(URL.createObjectURL(cleanedBlob));
        cleanedApplied = true;
      } catch {
        outUrl = clip.sourceUrl;
      }
    } else {
      try {
        const { blob, trimmedMs } = await trimAudioUrlLeadingSilence(clip.sourceUrl);
        if (trimmedMs > 0) {
          outUrl = registerUrl(URL.createObjectURL(blob));
        }
      } catch {
        outUrl = clip.sourceUrl;
      }
    }

    const chosenModel = clip.voiceModel || convertAudio.voiceModel;
    const modelLabel = chosenModel.split('/').pop() || chosenModel || 'VoiceModel';
    const sampleName = buildCleanSampleFilename(
      modelLabel,
      clip.fileName || 'Sample',
      clip.outputFormat,
      existingNames
    );
    existingNames.push(sampleName);

    const updatedClip: SampleClipItem = {
      ...clip,
      convertedUrl: outUrl,
      convertedName: sampleName,
      status: 'ready',
    };

    const sampleRecord: GeneratedSampleItem = {
      id: `sample-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
      name: sampleName,
      pitch: clip.pitch,
      format: clip.outputFormat,
      url: outUrl,
      createdAt: new Date().toLocaleTimeString(),
      voiceModel: modelLabel,
      indexRate: clip.indexRate,
    };

    return { updatedClip, sampleRecord, cleanedApplied };
  };

  const handleConvertSingleClip = async (clipId: string) => {
    if (isConverting) return;
    if (!convertAudio.agreedTerms) {
      onUpdateConvertAudio({
        ...convertAudio,
        conversionOutput: 'Please agree to the terms of use before generating samples.',
      });
      return;
    }

    const clip = sampleQueue.find((c) => c.id === clipId);
    if (!clip) return;

    const chosenModel = clip.voiceModel || convertAudio.voiceModel;
    if (!chosenModel.trim()) {
      onUpdateConvertAudio({
        ...convertAudio,
        conversionOutput: 'Select a Voice Model (.pth) in Step 1 or on the clip first.',
      });
      return;
    }

    setIsConverting(true);
    try {
      const existingNames = convertAudio.savedSamples.map((s) => s.name);
      const { updatedClip, sampleRecord, cleanedApplied } = await renderClipSample(
        clip,
        existingNames
      );
      const nextQueue = sampleQueue.map((c) => (c.id === clipId ? updatedClip : c));
      setSampleQueue(nextQueue);

      const nextSamples = [sampleRecord, ...convertAudio.savedSamples].slice(0, 12);
      const evicted = [sampleRecord, ...convertAudio.savedSamples].slice(12);
      revokeUnused(
        [clip.convertedUrl, ...evicted.map((s) => s.url)],
        nextQueue,
        nextSamples
      );

      const cleanupNote = cleanedApplied
        ? ` · Audio cleanup ${cleanupCalibration.tierLabel} (${convertAudio.noiseReductionStrength} dB)`
        : '';

      onUpdateConvertAudio({
        ...convertAudio,
        hasConvertedSample: true,
        savedSamples: nextSamples,
        conversionOutput: `Converted "${sampleRecord.name}" (Pitch ${clip.pitch >= 0 ? `+${clip.pitch}` : clip.pitch}, Index ${clip.indexRate.toFixed(2)}${cleanupNote}).`,
      });
    } finally {
      setIsConverting(false);
    }
  };

  const handleConvert = async () => {
    if (isConverting) return;
    if (!convertAudio.agreedTerms) {
      onUpdateConvertAudio({
        ...convertAudio,
        conversionOutput: 'Please agree to the terms of use before generating samples.',
      });
      return;
    }
    if (convertAudio.sourceMode === 'batch') {
      if (!convertAudio.voiceModel.trim()) {
        onUpdateConvertAudio({
          ...convertAudio,
          conversionOutput: 'Select a Voice Model (.pth) in Step 1 first.',
        });
        return;
      }
      onUpdateConvertAudio({
        ...convertAudio,
        hasConvertedSample: true,
        conversionOutput: `Batch conversion queued for "${convertAudio.batchFolderPath}" using ${convertAudio.voiceModel}.`,
      });
      return;
    }

    if (sampleQueue.length === 0) {
      onUpdateConvertAudio({
        ...convertAudio,
        conversionOutput: 'Upload audio files in Step 2 first.',
      });
      return;
    }

    const missingModel = sampleQueue.some(
      (c) => !(c.voiceModel || convertAudio.voiceModel).trim()
    );
    if (missingModel) {
      onUpdateConvertAudio({
        ...convertAudio,
        conversionOutput: 'Select a Voice Model (.pth) in Step 1 before converting.',
      });
      return;
    }

    setIsConverting(true);
    try {
      const existingNames = convertAudio.savedSamples.map((s) => s.name);
      const rendered: Awaited<ReturnType<typeof renderClipSample>>[] = [];
      for (const clip of sampleQueue) {
        rendered.push(await renderClipSample(clip, existingNames));
      }
      const nextQueue = rendered.map((r) => r.updatedClip);
      setSampleQueue(nextQueue);

      const newRecords = rendered.map((r) => r.sampleRecord).reverse();
      const nextSamples = [...newRecords, ...convertAudio.savedSamples].slice(0, 12);
      const evicted = [...newRecords, ...convertAudio.savedSamples].slice(12);
      revokeUnused(
        [...sampleQueue.map((c) => c.convertedUrl), ...evicted.map((s) => s.url)],
        nextQueue,
        nextSamples
      );

      const anyCleaned = rendered.some((r) => r.cleanedApplied);
      const cleanSummary = anyCleaned
        ? ` with ${cleanupCalibration.tierLabel} audio cleanup (${convertAudio.noiseReductionStrength} dB)`
        : '';

      onUpdateConvertAudio({
        ...convertAudio,
        hasConvertedSample: true,
        savedSamples: nextSamples,
        conversionOutput:
          rendered.length === 1
            ? `Sample "${rendered[0].sampleRecord.name}" ready${cleanSummary}. Play or click Save to download.`
            : `Converted all ${rendered.length} samples${cleanSummary}.`,
      });
    } finally {
      setIsConverting(false);
    }
  };

  const handleSaveSample = (sampleUrl?: string, sampleFilename?: string) => {
    if (!sampleUrl) return;
    const filename =
      sampleFilename ||
      buildCleanSampleFilename(
        convertAudio.voiceModel || 'VoiceModel',
        convertAudio.audioFileName || 'Sample',
        convertAudio.outputFormat
      );
    const a = document.createElement('a');
    a.href = sampleUrl;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
  };

  const pitchDisplay = convertAudio.pitch > 0 ? `+${convertAudio.pitch}` : `${convertAudio.pitch}`;
  const step1Ready = Boolean(convertAudio.voiceModel.trim());
  const step2Ready =
    convertAudio.sourceMode === 'batch'
      ? Boolean(convertAudio.batchFolderPath.trim())
      : sampleQueue.length > 0;

  return (
    <div className="space-y-6">
      <div className="px-1">
        <h2 className="font-display text-2xl font-bold text-[#FDF7F7] tracking-tight">
          {t('samples.title')}
        </h2>
        <p className="text-sm text-[#DFBFC3] mt-1">
          {t('samples.subtitle')}
        </p>
      </div>

      {/* Compact 2x2 Workflow Summary Strip (prevents 800px truncation) */}
      <div
        data-testid="samples-readiness-strip"
        className="rounded-xl border border-[#47161D]/80 bg-[#160709] px-4 py-3 grid grid-cols-1 sm:grid-cols-2 gap-3"
      >
        <div className="rounded-lg border border-[#47161D]/55 bg-[#100506] px-3 py-2 min-w-0">
          <p className="text-[11px] font-mono uppercase tracking-wider text-[#AD8288]">
            1 · Voice Model
          </p>
          <p className={`text-xs font-semibold break-words mt-0.5 ${step1Ready ? 'text-[#10B981]' : 'text-[#DFBFC3]'}`}>
            {step1Ready ? convertAudio.voiceModel.split('/').pop() : 'Select .pth below'}
          </p>
        </div>

        <div className="rounded-lg border border-[#47161D]/55 bg-[#100506] px-3 py-2 min-w-0">
          <p className="text-[11px] font-mono uppercase tracking-wider text-[#AD8288]">
            2 · Audio Source
          </p>
          <p className={`text-xs font-semibold break-words mt-0.5 ${step2Ready ? 'text-[#10B981]' : 'text-[#DFBFC3]'}`}>
            {convertAudio.sourceMode === 'batch'
              ? 'Batch folder ready'
              : sampleQueue.length > 0
                ? `${sampleQueue.length} clip${sampleQueue.length === 1 ? '' : 's'} queued`
                : 'No clip loaded'}
          </p>
        </div>

        <div className="rounded-lg border border-[#47161D]/55 bg-[#100506] px-3 py-2 min-w-0">
          <p className="text-[11px] font-mono uppercase tracking-wider text-[#AD8288]">
            3 · Pitch &amp; Index
          </p>
          <p className="text-xs font-mono font-semibold text-[#FDF7F7] tabular-nums break-words mt-0.5">
            {pitchDisplay} st · index {convertAudio.indexRate.toFixed(2)}
          </p>
        </div>

        <div className="rounded-lg border border-[#47161D]/55 bg-[#100506] px-3 py-2 min-w-0">
          <p className="text-[11px] font-mono uppercase tracking-wider text-[#AD8288]">
            4 · Output
          </p>
          <p className={`text-xs font-semibold break-words mt-0.5 ${convertAudio.hasConvertedSample ? 'text-[#10B981]' : 'text-[#DFBFC3]'}`}>
            {convertAudio.hasConvertedSample
              ? `${convertAudio.savedSamples.length} rendered`
              : step1Ready && step2Ready
                ? 'Ready to convert'
                : 'Waiting on Steps 1–2'}
          </p>
        </div>
      </div>

      {/* STEP 1: Voice Model */}
      <section className="rounded-xl border border-[#47161D] bg-[#160709] p-6 space-y-4">
        <div className="flex items-start gap-3">
          <StepBadge num={1} />
          <div>
            <h3 className="font-display text-[17px] font-semibold text-[#FDF7F7]">
              Voice Model
            </h3>
            <p className="text-[13.5px] text-[#C89EA4] mt-0.5">
              Pick the default .pth voice checkpoint and optional FAISS .index file for new clips.
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label
              htmlFor="convert-voice-model"
              className="block text-xs font-semibold text-[#FDF7F7] mb-1.5"
            >
              Voice Model
            </label>
            <select
              id="convert-voice-model"
              value={convertAudio.voiceModel}
              onChange={(e) => {
                const nextPth = e.target.value;
                const matchedIdx = autoMatchIndexPath(nextPth, indexOptions);
                onUpdateConvertAudio({
                  ...convertAudio,
                  voiceModel: nextPth,
                  indexFile: nextPth ? matchedIdx || convertAudio.indexFile : '',
                });
              }}
              className="w-full rounded-lg bg-[#100506] border border-[#47161D] px-3 py-2 text-xs font-mono text-[#FDF7F7] focus:outline-none focus:border-[#E51923]"
            >
              <option value="">-- Select Voice Model (.pth) --</option>
              {modelOptions.map((m) => (
                <option key={m} value={m}>
                  {m}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label
              htmlFor="convert-index-file"
              className="block text-xs font-semibold text-[#FDF7F7] mb-1.5"
            >
              Index File
            </label>
            <select
              id="convert-index-file"
              value={convertAudio.indexFile}
              onChange={(e) =>
                onUpdateConvertAudio({ ...convertAudio, indexFile: e.target.value })
              }
              className="w-full rounded-lg bg-[#100506] border border-[#47161D] px-3 py-2 text-xs font-mono text-[#FDF7F7] focus:outline-none focus:border-[#E51923]"
            >
              <option value="">-- Select Index File (.index) --</option>
              {indexOptions.map((idx) => (
                <option key={idx} value={idx}>
                  {idx}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <button
            type="button"
            onClick={handleUnloadVoice}
            className="rounded-lg border border-[#47161D] bg-[#200B0E] px-4 py-2 text-xs font-semibold text-[#FDF7F7] hover:border-[#E51923] whitespace-nowrap shrink-0"
          >
            Unload Voice
          </button>
          <button
            type="button"
            onClick={handleRefreshModels}
            className="inline-flex items-center gap-2 rounded-lg border border-[#47161D] bg-[#200B0E] px-4 py-2 text-xs font-semibold text-[#FDF7F7] hover:border-[#E51923] whitespace-nowrap shrink-0"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            <span>Refresh models and indexes</span>
          </button>
          {refreshMsg && (
            <span className="text-xs text-[#DFBFC3]" role="status">
              {refreshMsg}
            </span>
          )}
        </div>
      </section>

      {/* STEP 2: Audio Source & Multi-Sample Queue */}
      <section className="rounded-xl border border-[#47161D] bg-[#160709] p-6 space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-3">
          <div className="flex items-start gap-3 min-w-0 flex-1">
            <StepBadge num={2} />
            <div className="min-w-0">
              <h3 className="font-display text-[17px] font-semibold text-[#FDF7F7]">
                Audio Source
              </h3>
              <p className="text-[13.5px] text-[#C89EA4] mt-0.5">
                Upload or add recordings below, or switch to Batch to convert a whole folder. Pitch &amp; settings live in Step 3.
              </p>
            </div>
          </div>

          <div className="inline-flex self-start rounded-lg border border-[#47161D]/80 bg-[#100506] p-1 shrink-0">
            {(['single', 'batch'] as const).map((mode) => (
              <button
                key={mode}
                type="button"
                onClick={() =>
                  onUpdateConvertAudio({ ...convertAudio, sourceMode: mode })
                }
                className={`rounded-md px-3.5 py-1.5 text-xs font-semibold transition-colors whitespace-nowrap shrink-0 ${
                  convertAudio.sourceMode === mode
                    ? 'bg-[#E51923] text-white'
                    : 'text-[#DFBFC3] hover:text-white'
                }`}
              >
                {mode === 'single' ? 'Audio Files' : 'Batch'}
              </button>
            ))}
          </div>
        </div>

        {convertAudio.sourceMode === 'single' ? (
          <div className="space-y-4">
            <div
              onDragOver={(e) => {
                e.preventDefault();
                setDragActive(true);
              }}
              onDragLeave={() => setDragActive(false)}
              onDrop={(e) => {
                e.preventDefault();
                setDragActive(false);
                handleFilesChosen(e.dataTransfer.files);
              }}
              className={`rounded-xl border-2 border-dashed p-6 text-center transition-colors ${
                dragActive
                  ? 'border-[#E51923] bg-[#200B0E]'
                  : 'border-[#47161D] bg-[#100506] hover:border-[#6D202B]'
              }`}
            >
              <input
                ref={fileInputRef}
                type="file"
                accept="audio/*"
                multiple
                className="hidden"
                onChange={(e) => {
                  handleFilesChosen(e.target.files);
                  e.target.value = '';
                }}
              />
              <Upload className="h-6 w-6 mx-auto text-[#E51923] mb-2" />
              <p className="text-sm font-medium text-[#FDF7F7]">
                {sampleQueue.length > 0
                  ? `${sampleQueue.length} recording${sampleQueue.length === 1 ? '' : 's'} ready in queue`
                  : 'Drop Audio Here - or - Click to Upload'}
              </p>
              <p className="text-xs text-[#AD8288] mt-1">
                Select one or multiple WAV, MP3, FLAC, or OGG recordings at once.
              </p>
              <div className="mt-4 flex flex-wrap items-center justify-center gap-2.5">
                <button
                  type="button"
                  onClick={() => fileInputRef.current?.click()}
                  className="rounded-lg px-4 py-2 text-xs font-semibold text-white hover:bg-[#FF2B35] whitespace-nowrap shrink-0"
                  style={{ backgroundColor: ACCENT_HEX }}
                >
                  Upload Audio (Single / Multi)
                </button>
              </div>
            </div>

            {/* Collapsible Quick Test Voices Drawer */}
            <div className="rounded-lg border border-[#47161D]/70 bg-[#100506]">
              <button
                type="button"
                onClick={() => setQuickVoiceOpen((v) => !v)}
                aria-expanded={quickVoiceOpen}
                className="w-full flex items-center justify-between px-3.5 py-2.5 text-xs font-semibold text-[#DFBFC3] hover:text-white"
              >
                <div className="flex items-center gap-2 text-left">
                  <span>Quick-Add Free Test Voice</span>
                  <span className="font-mono text-[11px] font-normal text-[#AD8288]">
                    12 dry US &amp; UK samples
                  </span>
                </div>
                {quickVoiceOpen ? (
                  <ChevronDown className="h-4 w-4 text-[#AD8288] shrink-0" />
                ) : (
                  <ChevronRight className="h-4 w-4 text-[#AD8288] shrink-0" />
                )}
              </button>

              {quickVoiceOpen && (
                <div className="nr-reveal border-t border-[#47161D]/60 p-3 grid grid-cols-2 sm:grid-cols-3 gap-1.5">
                  {FREE_SAMPLES.map((fs) => (
                    <button
                      key={fs.id}
                      type="button"
                      onClick={() => handleAddFreeSample(fs)}
                      className="text-left rounded-md border border-[#47161D]/70 bg-[#160709] px-2.5 py-1.5 text-[11.5px] font-medium text-[#DFBFC3] hover:text-white hover:border-[#E51923] truncate"
                    >
                      + {fs.title.replace('British ', 'UK ').replace(' Speaking ', ' ')}
                    </button>
                  ))}
                </div>
              )}
            </div>

            {sampleQueue.length > 0 && (
              <div className="space-y-3 pt-1">
                <div className="flex flex-wrap items-center justify-between gap-2 pb-1 border-b border-[#47161D]/50">
                  <p className="text-xs font-semibold text-[#DFBFC3]">
                    Queued Audio Samples ({sampleQueue.length})
                  </p>
                  <div className="flex flex-wrap items-center gap-2">
                    {sampleQueue.length > 1 && (
                      <button
                        type="button"
                        onClick={handleApplyDefaultsToQueue}
                        className="rounded-md border border-[#47161D] bg-[#200B0E] px-2.5 py-1 text-[11px] font-medium text-[#DFBFC3] hover:text-white hover:border-[#E51923] whitespace-nowrap"
                      >
                        Apply Step 3 Settings to All
                      </button>
                    )}
                    <button
                      type="button"
                      onClick={handleClearAllClips}
                      className="inline-flex items-center gap-1 rounded-md border border-[#47161D]/70 bg-[#100506] px-2.5 py-1 text-[11px] font-medium text-[#AD8288] hover:text-white hover:border-[#E51923] whitespace-nowrap"
                    >
                      <X className="h-3 w-3" />
                      <span>Clear All</span>
                    </button>
                  </div>
                </div>

                {sampleQueue.map((clip, idx) => {
                  const isAdvExpanded = Boolean(expandedClipAdv[clip.id]);
                  const pitchText = clip.pitch > 0 ? `+${clip.pitch}` : `${clip.pitch}`;
                  const hasCustom = Boolean(
                    clip.customPitch ||
                      clip.customIndex ||
                      clip.customProtect ||
                      clip.customVol ||
                      clip.customAt ||
                      clip.customPp ||
                      clip.customSp ||
                      clip.customFmt ||
                      clip.voiceModel ||
                      clip.indexFile
                  );
                  return (
                    <div
                      key={clip.id}
                      className="rounded-xl border border-[#47161D]/80 bg-[#100506] p-4 space-y-3"
                    >
                      <div className="space-y-2.5">
                        <div className="flex flex-wrap items-start justify-between gap-2.5">
                          <div className="flex items-start gap-2.5 min-w-0 flex-1">
                            <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded bg-[#200B0E] font-mono text-[11px] font-semibold text-[#DFBFC3] tabular-nums">
                              {idx + 1}
                            </span>
                            <div className="min-w-0 flex-1 space-y-1">
                              <p className="font-mono text-[13px] font-semibold text-[#FDF7F7] break-words">
                                {clip.fileName}
                              </p>
                              <p className="text-xs text-[#C89EA4] tabular-nums leading-relaxed">
                                <span>Pitch {pitchText} st</span>
                                {' · '}
                                <span className={clip.customPitch ? 'text-[#F59E0B] font-medium' : 'text-[#10B981] font-medium'}>
                                  {clip.customPitch ? 'Custom Override' : 'Following Step 3'}
                                </span>
                                {' · '}
                                <span>Index {clip.indexRate.toFixed(2)}</span>
                                {' · '}
                                <span>{clip.outputFormat.toUpperCase()}</span>
                                {clip.status === 'ready' ? ' · Converted' : ''}
                              </p>
                            </div>
                          </div>

                          <div className="flex items-center gap-2 shrink-0">
                            <button
                              type="button"
                              onClick={() => handleConvertSingleClip(clip.id)}
                              className="inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-semibold text-white hover:bg-[#FF2B35] whitespace-nowrap"
                              style={{ backgroundColor: ACCENT_HEX }}
                            >
                              <Play className="h-3 w-3" />
                              <span>{clip.status === 'ready' ? 'Re-Convert' : 'Convert'}</span>
                            </button>
                            <button
                              type="button"
                              onClick={() => handleDiscardClip(clip.id)}
                              aria-label={`Discard ${clip.fileName}`}
                              className="rounded-md border border-[#47161D]/70 bg-[#160709] p-1.5 text-[#DFBFC3] hover:text-white hover:border-[#E51923]"
                            >
                              <X className="h-3.5 w-3.5" />
                            </button>
                          </div>
                        </div>
                      </div>

                      <CrimsonAudioPlayer
                        src={clip.sourceUrl}
                        label={`Source · ${clip.fileName}`}
                        compact
                      />

                      {/* Optional per-sample pitch & parameter overrides */}
                      <div className="border-t border-[#47161D]/50 pt-2.5">
                        <button
                          type="button"
                          onClick={() =>
                            setExpandedClipAdv((prev) => ({
                              ...prev,
                              [clip.id]: !prev[clip.id],
                            }))
                          }
                          aria-expanded={isAdvExpanded}
                          className="inline-flex items-center gap-1.5 text-xs font-medium text-[#C89EA4] hover:text-[#FDF7F7]"
                        >
                          <SlidersHorizontal className="h-3 w-3 text-[#E51923]" />
                          <span>
                            {isAdvExpanded
                              ? 'Hide per-clip overrides'
                              : 'Override pitch, index & model for this clip (optional)'}
                          </span>
                        </button>

                        {isAdvExpanded && (
                          <div className="nr-reveal mt-3 border-t border-[#47161D]/40 pt-3 space-y-3">
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <p className="text-[12px] text-[#C89EA4]">
                                Changes here only apply to this clip. Leave untouched to follow Step 3 automatically.
                              </p>
                              {hasCustom && (
                                <button
                                  type="button"
                                  onClick={() => handleResetClipOverrides(clip.id)}
                                  className="inline-flex items-center gap-1 rounded-md border border-[#47161D] bg-[#200B0E] px-2.5 py-1 text-[11px] font-medium text-[#FDF7F7] hover:border-[#E51923]"
                                >
                                  <RotateCcw className="h-3 w-3" />
                                  <span>Use Step 3 Settings</span>
                                </button>
                              )}
                            </div>

                            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                              <div>
                                <div className="flex items-center justify-between gap-2 text-xs mb-1.5">
                                  <label htmlFor={`clip-pitch-${clip.id}`} className="text-[#FDF7F7] font-medium">
                                    Clip Pitch Override
                                  </label>
                                  <input
                                    id={`clip-pitch-num-${clip.id}`}
                                    aria-label={`Manual pitch semitones for ${clip.fileName}`}
                                    type="number"
                                    min={-32}
                                    max={32}
                                    step={0.1}
                                    value={clipPitchDrafts[clip.id] ?? String(clip.pitch)}
                                    onChange={(e) => {
                                      const raw = e.target.value;
                                      setClipPitchDrafts((prev) => ({ ...prev, [clip.id]: raw }));
                                      if (raw !== '' && raw !== '-' && raw !== '.' && raw !== '-.') {
                                        const parsed = Number(raw);
                                        if (Number.isFinite(parsed)) {
                                          handleUpdateClip(clip.id, {
                                            pitch: clampPitchSemitones(parsed),
                                            customPitch: true,
                                          });
                                        }
                                      }
                                    }}
                                    onBlur={() => {
                                      const nextVal = clampPitchSemitones(clip.pitch);
                                      setClipPitchDrafts((prev) => ({ ...prev, [clip.id]: String(nextVal) }));
                                    }}
                                    className="w-20 rounded-md border border-[#47161D] bg-[#160709] px-2 py-0.5 text-right font-mono text-xs text-[#FDF7F7] tabular-nums focus:outline-none focus:border-[#E51923]"
                                  />
                                </div>
                                <input
                                  id={`clip-pitch-${clip.id}`}
                                  type="range"
                                  min={-32}
                                  max={32}
                                  step={0.1}
                                  value={clip.pitch}
                                  onChange={(e) => {
                                    const nextP = clampPitchSemitones(Number(e.target.value));
                                    setClipPitchDrafts((prev) => ({ ...prev, [clip.id]: String(nextP) }));
                                    handleUpdateClip(clip.id, {
                                      pitch: nextP,
                                      customPitch: true,
                                    });
                                  }}
                                  className="w-full scarlet-slider"
                                />
                              </div>

                              <div>
                                <div className="flex items-center justify-between text-xs mb-1">
                                  <label htmlFor={`clip-index-${clip.id}`} className="text-[#FDF7F7] font-medium">
                                    Clip Index Rate Override
                                  </label>
                                  <span className="font-mono text-[#FDF7F7] tabular-nums">{clip.indexRate.toFixed(2)}</span>
                                </div>
                                <input
                                  id={`clip-index-${clip.id}`}
                                  type="range"
                                  min={0}
                                  max={1}
                                  step={0.05}
                                  value={clip.indexRate}
                                  onChange={(e) =>
                                    handleUpdateClip(clip.id, {
                                      indexRate: Number(e.target.value),
                                      customIndex: true,
                                    })
                                  }
                                  className="w-full scarlet-slider"
                                />
                              </div>
                            </div>

                            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
                              <div>
                                <label
                                  htmlFor={`clip-model-${clip.id}`}
                                  className="block text-xs font-medium text-[#C89EA4] mb-1"
                                >
                                  Clip Voice Model
                                </label>
                                <select
                                  id={`clip-model-${clip.id}`}
                                  value={clip.voiceModel}
                                  onChange={(e) => {
                                    const nextPth = e.target.value;
                                    const matchedIdx = autoMatchIndexPath(nextPth, indexOptions);
                                    handleUpdateClip(clip.id, {
                                      voiceModel: nextPth,
                                      indexFile: nextPth ? matchedIdx || clip.indexFile : '',
                                    });
                                  }}
                                  className="w-full rounded-md bg-[#100506] border border-[#47161D] px-2.5 py-1.5 text-xs font-mono text-[#FDF7F7]"
                                >
                                  <option value="">Use Default (Step 1)</option>
                                  {modelOptions.map((m) => (
                                    <option key={m} value={m}>
                                      {m}
                                    </option>
                                  ))}
                                </select>
                              </div>

                              <div>
                                <label
                                  htmlFor={`clip-idxfile-${clip.id}`}
                                  className="block text-xs font-medium text-[#C89EA4] mb-1"
                                >
                                  Clip Index File
                                </label>
                                <select
                                  id={`clip-idxfile-${clip.id}`}
                                  value={clip.indexFile}
                                  onChange={(e) =>
                                    handleUpdateClip(clip.id, { indexFile: e.target.value })
                                  }
                                  className="w-full rounded-md bg-[#100506] border border-[#47161D] px-2.5 py-1.5 text-xs font-mono text-[#FDF7F7]"
                                >
                                  <option value="">Use Default / None</option>
                                  {indexOptions.map((idxOpt) => (
                                    <option key={idxOpt} value={idxOpt}>
                                      {idxOpt}
                                    </option>
                                  ))}
                                </select>
                              </div>

                              <div>
                                <label
                                  htmlFor={`clip-format-${clip.id}`}
                                  className="block text-xs font-medium text-[#C89EA4] mb-1"
                                >
                                  Export Format
                                </label>
                                <select
                                  id={`clip-format-${clip.id}`}
                                  value={clip.outputFormat}
                                  onChange={(e) =>
                                    handleUpdateClip(clip.id, {
                                      outputFormat: e.target.value as 'wav' | 'mp3' | 'flac',
                                      customFmt: true,
                                    })
                                  }
                                  className="w-full rounded-md bg-[#100506] border border-[#47161D] px-2.5 py-1.5 text-xs text-[#FDF7F7]"
                                >
                                  <option value="wav">WAV</option>
                                  <option value="mp3">MP3</option>
                                  <option value="flac">FLAC</option>
                                </select>
                              </div>

                              <div>
                                <div className="flex justify-between text-xs mb-1">
                                  <span className="text-[#C89EA4]">Protect</span>
                                  <span className="font-mono text-[#FDF7F7] tabular-nums">
                                    {clip.protect.toFixed(2)}
                                  </span>
                                </div>
                                <input
                                  type="range"
                                  min={0}
                                  max={0.5}
                                  step={0.01}
                                  value={clip.protect}
                                  aria-label={`Protect consonants for ${clip.fileName}`}
                                  onChange={(e) =>
                                    handleUpdateClip(clip.id, {
                                      protect: Number(e.target.value),
                                      customProtect: true,
                                    })
                                  }
                                  className="w-full scarlet-slider"
                                />
                              </div>

                              <div>
                                <div className="flex justify-between text-xs mb-1">
                                  <span className="text-[#C89EA4]">Volume Envelope</span>
                                  <span className="font-mono text-[#FDF7F7] tabular-nums">
                                    {clip.volumeEnvelope.toFixed(2)}
                                  </span>
                                </div>
                                <input
                                  type="range"
                                  min={0}
                                  max={1}
                                  step={0.05}
                                  value={clip.volumeEnvelope}
                                  aria-label={`Volume envelope for ${clip.fileName}`}
                                  onChange={(e) =>
                                    handleUpdateClip(clip.id, {
                                      volumeEnvelope: Number(e.target.value),
                                      customVol: true,
                                    })
                                  }
                                  className="w-full scarlet-slider"
                                />
                              </div>

                              <div className="flex flex-wrap items-center gap-3.5 pt-2">
                                <label className="inline-flex items-center gap-1.5 text-xs text-[#DFBFC3] cursor-pointer">
                                  <input
                                    type="checkbox"
                                    checked={clip.autotune}
                                    onChange={(e) =>
                                      handleUpdateClip(clip.id, {
                                        autotune: e.target.checked,
                                        customAt: true,
                                      })
                                    }
                                    className="h-3.5 w-3.5 rounded accent-[#E51923]"
                                  />
                                  <span>Autotune</span>
                                </label>
                                <label className="inline-flex items-center gap-1.5 text-xs text-[#DFBFC3] cursor-pointer">
                                  <input
                                    type="checkbox"
                                    checked={clip.proposedPitch}
                                    onChange={(e) => {
                                      const checked = e.target.checked;
                                      const clipPp = proposedPitchMap[clip.sourceUrl];
                                      if (checked && clipPp) {
                                        const nextP = clampPitchSemitones(clipPp.recommendedSemitones);
                                        setClipPitchDrafts((prev) => ({ ...prev, [clip.id]: String(nextP) }));
                                        handleUpdateClip(clip.id, {
                                          proposedPitch: true,
                                          customPp: true,
                                          pitch: nextP,
                                          customPitch: true,
                                        });
                                      } else {
                                        handleUpdateClip(clip.id, {
                                          proposedPitch: checked,
                                          customPp: true,
                                        });
                                      }
                                    }}
                                    className="h-3.5 w-3.5 rounded accent-[#E51923]"
                                  />
                                  <span>
                                    Proposed Pitch
                                    {proposedPitchMap[clip.sourceUrl]
                                      ? ` (${formatSemitones(proposedPitchMap[clip.sourceUrl]!.recommendedSemitones)} st)`
                                      : ''}
                                  </span>
                                </label>
                                <label className="inline-flex items-center gap-1.5 text-xs text-[#DFBFC3] cursor-pointer">
                                  <input
                                    type="checkbox"
                                    checked={clip.splitAudio}
                                    onChange={(e) =>
                                      handleUpdateClip(clip.id, {
                                        splitAudio: e.target.checked,
                                        customSp: true,
                                      })
                                    }
                                    className="h-3.5 w-3.5 rounded accent-[#E51923]"
                                  />
                                  <span>Split</span>
                                </label>
                              </div>
                            </div>
                          </div>
                        )}
                      </div>

                      {clip.convertedUrl && (
                        <div className="border-t border-[#E51923]/35 pt-3 space-y-2">
                          <div className="flex items-center justify-between gap-2">
                            <span className="text-xs font-semibold text-[#FDF7F7] truncate">
                              Converted · {clip.convertedName}
                            </span>
                            <button
                              type="button"
                              onClick={() =>
                                handleSaveSample(clip.convertedUrl, clip.convertedName)
                              }
                              className="inline-flex items-center gap-1.5 rounded-md px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-[#FF2B35] whitespace-nowrap shrink-0"
                              style={{ backgroundColor: ACCENT_HEX }}
                            >
                              <Download className="h-3 w-3" />
                              <span>Save (.{clip.outputFormat})</span>
                            </button>
                          </div>
                          <CrimsonAudioPlayer
                            src={clip.convertedUrl}
                            compact
                            onDiscard={() => {
                              const oldConvertedUrl = clip.convertedUrl;
                              const nextQueue = sampleQueue.map((c) =>
                                c.id === clip.id
                                  ? {
                                      ...c,
                                      convertedUrl: '',
                                      convertedName: '',
                                      status: 'queued' as const,
                                    }
                                  : c
                              );
                              setSampleQueue(nextQueue);
                              revokeUnused([oldConvertedUrl], nextQueue, convertAudio.savedSamples);
                            }}
                            discardLabel={`Discard converted output for ${clip.fileName}`}
                          />
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        ) : (
          <div>
            <label
              htmlFor="convert-batch-folder"
              className="block text-xs font-semibold text-[#FDF7F7] mb-1.5"
            >
              Input Folder Path (Batch)
            </label>
            <input
              id="convert-batch-folder"
              type="text"
              value={convertAudio.batchFolderPath}
              onChange={(e) =>
                onUpdateConvertAudio({
                  ...convertAudio,
                  batchFolderPath: e.target.value,
                })
              }
              className="w-full rounded-lg bg-[#100506] border border-[#47161D] px-3 py-2 text-xs font-mono text-[#FDF7F7] focus:outline-none focus:border-[#E51923]"
            />
          </div>
        )}
      </section>

      {/* STEP 3: Pitch & Settings */}
      <section className="rounded-xl border border-[#47161D] bg-[#160709] p-6 space-y-5">
        <div className="flex items-start gap-3">
          <StepBadge num={3} />
          <div>
            <h3 className="font-display text-[17px] font-semibold text-[#FDF7F7]">
              Pitch &amp; Settings
            </h3>
            <p className="text-[13.5px] text-[#C89EA4] mt-0.5">
              Master Voice Settings - controls Pitch and Voice Similarity for all clips automatically unless overridden per clip in Step 2.
            </p>
          </div>
        </div>

        {/* Stacked Primary Master Controls: Pitch + Voice Similarity */}
        <div className="rounded-xl border border-[#47161D]/70 bg-[#100506] divide-y divide-[#47161D]/55">
          <div className="p-4 space-y-2.5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <label
                  htmlFor="convert-pitch-slider"
                  className="block text-[13.5px] font-semibold text-[#FDF7F7]"
                >
                  Master Pitch
                </label>
                <p className="text-[12.5px] text-[#C89EA4] mt-0.5">
                  Shift semitones (-32 to +32). Updates Step 2 clips automatically.
                </p>
              </div>
              <div className="flex items-center gap-2 shrink-0">
                <input
                  id="convert-pitch-manual"
                  aria-label="Master Pitch semitones"
                  type="number"
                  min={-32}
                  max={32}
                  step={0.1}
                  value={pitchInputDraft}
                  onChange={(e) => {
                    const raw = e.target.value;
                    setPitchInputDraft(raw);
                    if (raw !== '' && raw !== '-' && raw !== '.' && raw !== '-.') {
                      const parsed = Number(raw);
                      if (Number.isFinite(parsed)) {
                        updateDefaultsAndSync({ pitch: clampPitchSemitones(parsed) });
                      }
                    }
                  }}
                  onBlur={() => {
                    const clamped = clampPitchSemitones(convertAudio.pitch);
                    setPitchInputDraft(String(clamped));
                  }}
                  className="w-20 rounded-md border border-[#47161D] bg-[#160709] px-2.5 py-1 text-right font-mono text-xs text-[#FDF7F7] tabular-nums focus:outline-none focus:border-[#E51923]"
                />
                <button
                  type="button"
                  onClick={() => updateDefaultsAndSync({ pitch: 0 })}
                  aria-label="Reset pitch to 0"
                  className="rounded-md border border-[#47161D] bg-[#200B0E] p-1.5 text-[#DFBFC3] hover:text-white"
                >
                  <RotateCcw className="h-3.5 w-3.5" />
                </button>
              </div>
            </div>
            <input
              id="convert-pitch-slider"
              type="range"
              min={-32}
              max={32}
              step={0.1}
              value={convertAudio.pitch}
              onChange={(e) =>
                updateDefaultsAndSync({ pitch: clampPitchSemitones(Number(e.target.value)) })
              }
              className="w-full scarlet-slider"
            />
            <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
              <div className="flex flex-wrap gap-1.5">
                {[
                  { label: '-12 F → M', val: -12 },
                  { label: '-5 Lower', val: -5 },
                  { label: '0 Same', val: 0 },
                  { label: '+5 Higher', val: 5 },
                  { label: '+12 M → F', val: 12 },
                ].map((preset) => (
                  <button
                    key={preset.val}
                    type="button"
                    onClick={() => updateDefaultsAndSync({ pitch: preset.val })}
                    className={`rounded-md border px-2.5 py-1 text-[11px] font-mono transition-colors whitespace-nowrap ${
                      convertAudio.pitch === preset.val
                        ? 'border-[#E51923] bg-[#E51923] text-white font-semibold'
                        : 'border-[#47161D]/80 bg-[#160709] text-[#DFBFC3] hover:text-white hover:border-[#E51923]/60'
                    }`}
                  >
                    {preset.label}
                  </button>
                ))}
              </div>
              <span className="text-[11px] font-mono text-[#AD8288] tabular-nums">
                Range -32 to +32 (type or slide)
              </span>
            </div>
          </div>

          <div className="p-4 space-y-2.5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <label
                  htmlFor="conv-index-rate"
                  className="block text-[13.5px] font-semibold text-[#FDF7F7]"
                >
                  Voice Similarity (Index Rate)
                </label>
                <p className="text-[12.5px] text-[#C89EA4] mt-0.5">
                  Controls how strongly accent &amp; timbre match your .index (0.75 recommended).
                </p>
              </div>
              <div className="flex items-center gap-2 shrink-0">
                <span className="rounded-md border border-[#47161D] bg-[#160709] px-2.5 py-1 font-mono text-xs text-[#FDF7F7] tabular-nums">
                  {convertAudio.indexRate.toFixed(2)}
                </span>
                <button
                  type="button"
                  onClick={() => updateDefaultsAndSync({ indexRate: 0.75 })}
                  aria-label="Reset search feature ratio to 0.75"
                  className="rounded-md border border-[#47161D] bg-[#200B0E] p-1.5 text-[#DFBFC3] hover:text-white"
                >
                  <RotateCcw className="h-3.5 w-3.5" />
                </button>
              </div>
            </div>
            <input
              id="conv-index-rate"
              type="range"
              min={0}
              max={1}
              step={0.05}
              value={convertAudio.indexRate}
              onChange={(e) =>
                updateDefaultsAndSync({ indexRate: Number(e.target.value) })
              }
              className="w-full scarlet-slider"
            />
            <div className="flex justify-between text-xs font-mono text-[#AD8288] tabular-nums">
              <span>0 (Smoother)</span>
              <span>0.75 (Default)</span>
              <span>1 (Strong Accent)</span>
            </div>
          </div>
        </div>

        {/* Flat Organized Advanced Settings (Zero Nested Accordions) */}
        <div className="rounded-lg border border-[#47161D]/80 bg-[#100506]">
          <button
            type="button"
            onClick={() => setAdvOpen((v) => !v)}
            aria-expanded={advOpen}
            className="w-full flex items-center justify-between px-4 py-3 text-xs font-semibold text-[#FDF7F7] hover:text-white"
          >
            <div className="flex items-center gap-2">
              <SlidersHorizontal className="h-3.5 w-3.5 text-[#E51923]" />
              <span>Advanced Settings</span>
              <span className="font-mono text-[11px] font-normal text-[#AD8288] hidden sm:inline">
                ({convertAudio.pitchExtractor} · index {convertAudio.indexRate.toFixed(2)} · env {convertAudio.volumeEnvelope} · protect {convertAudio.protect})
              </span>
            </div>
            {advOpen ? (
              <ChevronDown className="h-4 w-4 text-[#DFBFC3]" />
            ) : (
              <ChevronRight className="h-4 w-4 text-[#DFBFC3]" />
            )}
          </button>

          {advOpen && (
            <div className="nr-reveal border-t border-[#47161D]/70 p-4 space-y-5">
              {/* Group 1: Voice Matching */}
              <div className="space-y-3.5">
                <p className="text-[11px] font-mono uppercase tracking-wider text-[#AD8288]">
                  Voice Matching &amp; Envelope
                </p>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <div className="flex items-center justify-between gap-2 mb-1">
                      <label htmlFor="conv-vol-env" className="text-[13px] font-semibold text-[#FDF7F7]">
                        Volume Envelope
                      </label>
                      <div className="flex items-center gap-1.5">
                        <span className="font-mono text-xs text-[#FDF7F7] tabular-nums">
                          {convertAudio.volumeEnvelope}
                        </span>
                        <button
                          type="button"
                          onClick={() => updateDefaultsAndSync({ volumeEnvelope: 1 })}
                          aria-label="Reset volume envelope to 1"
                          className="rounded border border-[#47161D] bg-[#200B0E] p-1 text-[#DFBFC3] hover:text-white"
                        >
                          <RotateCcw className="h-3 w-3" />
                        </button>
                      </div>
                    </div>
                    <p className="text-[12px] text-[#AD8288] mb-2">
                      1 matches output volume closely; lower blends original dynamics.
                    </p>
                    <input
                      id="conv-vol-env"
                      type="range"
                      min={0}
                      max={1}
                      step={0.05}
                      value={convertAudio.volumeEnvelope}
                      onChange={(e) =>
                        updateDefaultsAndSync({ volumeEnvelope: Number(e.target.value) })
                      }
                      className="w-full scarlet-slider"
                    />
                  </div>

                  <div>
                    <div className="flex items-center justify-between gap-2 mb-1">
                      <label htmlFor="conv-protect" className="text-[13px] font-semibold text-[#FDF7F7]">
                        Protect Voiceless Consonants
                      </label>
                      <div className="flex items-center gap-1.5">
                        <span className="font-mono text-xs text-[#FDF7F7] tabular-nums">
                          {convertAudio.protect}
                        </span>
                        <button
                          type="button"
                          onClick={() => updateDefaultsAndSync({ protect: 0.5 })}
                          aria-label="Reset protect voiceless consonants to 0.5"
                          className="rounded border border-[#47161D] bg-[#200B0E] p-1 text-[#DFBFC3] hover:text-white"
                        >
                          <RotateCcw className="h-3 w-3" />
                        </button>
                      </div>
                    </div>
                    <p className="text-[12px] text-[#AD8288] mb-2">
                      Protects breaths and s/t/p consonants (0.5 max protection).
                    </p>
                    <input
                      id="conv-protect"
                      type="range"
                      min={0}
                      max={0.5}
                      step={0.01}
                      value={convertAudio.protect}
                      onChange={(e) =>
                        updateDefaultsAndSync({ protect: Number(e.target.value) })
                      }
                      className="w-full scarlet-slider"
                    />
                  </div>
                </div>
              </div>

              {/* Group 2: Models & Algorithms + Tuning Toggles */}
              <div className="border-t border-[#47161D]/55 pt-4 space-y-3.5">
                <p className="text-[11px] font-mono uppercase tracking-wider text-[#AD8288]">
                  Extraction &amp; Tuning
                </p>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-3.5">
                  <div>
                    <label htmlFor="conv-speaker-id" className="block text-[13px] font-semibold text-[#FDF7F7] mb-1">
                      Speaker ID
                    </label>
                    <input
                      id="conv-speaker-id"
                      type="number"
                      min={0}
                      max={100}
                      value={convertAudio.speakerId}
                      onChange={(e) =>
                        onUpdateConvertAudio({
                          ...convertAudio,
                          speakerId: Math.max(0, Number(e.target.value) || 0),
                        })
                      }
                      className="w-full rounded-lg bg-[#160709] border border-[#47161D] px-3 py-2 text-xs font-mono text-[#FDF7F7] focus:outline-none focus:border-[#E51923]"
                    />
                  </div>

                  <div>
                    <label htmlFor="conv-f0-method" className="block text-[13px] font-semibold text-[#FDF7F7] mb-1">
                      Pitch Extraction
                    </label>
                    <select
                      id="conv-f0-method"
                      value={convertAudio.pitchExtractor}
                      onChange={(e) =>
                        onUpdateConvertAudio({
                          ...convertAudio,
                          pitchExtractor: e.target.value as PitchExtractor,
                        })
                      }
                      className="w-full rounded-lg bg-[#160709] border border-[#47161D] px-3 py-2 text-xs font-mono text-[#FDF7F7] focus:outline-none focus:border-[#E51923]"
                    >
                      <option value="rmvpe">rmvpe</option>
                      <option value="fcpe">fcpe</option>
                      <option value="swift-f0">swift-f0</option>
                      <option value="crepe">crepe</option>
                    </select>
                  </div>

                  <div>
                    <label htmlFor="conv-embedder" className="block text-[13px] font-semibold text-[#FDF7F7] mb-1">
                      Embedder Model
                    </label>
                    <select
                      id="conv-embedder"
                      value={convertAudio.embedder}
                      onChange={(e) =>
                        onUpdateConvertAudio({
                          ...convertAudio,
                          embedder: e.target.value as EmbedderModel,
                        })
                      }
                      className="w-full rounded-lg bg-[#160709] border border-[#47161D] px-3 py-2 text-xs font-mono text-[#FDF7F7] focus:outline-none focus:border-[#E51923]"
                    >
                      <option value="contentvec">contentvec</option>
                      <option value="spin">spin</option>
                      <option value="chinese-hubert-base">chinese-hubert-base</option>
                    </select>
                  </div>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5 pt-1">
                  <label className="flex items-start gap-2.5 rounded-lg border border-[#47161D]/60 bg-[#160709] p-3 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={convertAudio.autotune}
                      onChange={(e) =>
                        updateDefaultsAndSync({ autotune: e.target.checked })
                      }
                      className="mt-0.5 h-4 w-4 rounded accent-[#E51923]"
                    />
                    <div>
                      <span className="block text-[13px] font-semibold text-[#FDF7F7]">Autotune</span>
                      <span className="block text-[12px] text-[#AD8288] mt-0.5">
                        Soft pitch snap for singing.
                      </span>
                    </div>
                  </label>

                  <label className="flex items-start gap-2.5 rounded-lg border border-[#47161D]/60 bg-[#160709] p-3 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={convertAudio.proposedPitch}
                      onChange={(e) => {
                        const checked = e.target.checked;
                        if (checked && primaryProposedPitch) {
                          updateDefaultsAndSync({
                            proposedPitch: true,
                            pitch: clampPitchSemitones(primaryProposedPitch.recommendedSemitones),
                          });
                        } else {
                          updateDefaultsAndSync({ proposedPitch: checked });
                        }
                      }}
                      className="mt-0.5 h-4 w-4 rounded accent-[#E51923]"
                    />
                    <div className="min-w-0 flex-1 space-y-1">
                      <span className="block text-[13px] font-semibold text-[#FDF7F7]">
                        Proposed Pitch
                      </span>
                      <span className="block text-[12px] text-[#AD8288] leading-snug">
                        {primaryProposedPitch
                          ? `${formatSemitones(primaryProposedPitch.recommendedSemitones)} st (~${Math.round(primaryProposedPitch.detectedHz)} Hz → ${primaryProposedPitch.targetHz} Hz dataset)`
                          : `Dataset target ${activeTargetHz} Hz (updates Pitch slider)`}
                      </span>
                      {primaryProposedPitch && (
                        <button
                          type="button"
                          data-testid="adv-apply-proposed-pitch"
                          onClick={(e) => {
                            e.preventDefault();
                            updateDefaultsAndSync({
                              proposedPitch: true,
                              pitch: clampPitchSemitones(primaryProposedPitch.recommendedSemitones),
                            });
                          }}
                          className="mt-1 inline-flex items-center rounded border border-[#E51923]/60 bg-[#200B0E] px-2 py-0.5 font-mono text-[11px] font-semibold text-[#FDF7F7] hover:bg-[#E51923]"
                        >
                          Sync Pitch ({formatSemitones(primaryProposedPitch.recommendedSemitones)} st)
                        </button>
                      )}
                    </div>
                  </label>

                  <label className="flex items-start gap-2.5 rounded-lg border border-[#47161D]/60 bg-[#160709] p-3 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={convertAudio.splitAudio}
                      onChange={(e) =>
                        updateDefaultsAndSync({ splitAudio: e.target.checked })
                      }
                      className="mt-0.5 h-4 w-4 rounded accent-[#E51923]"
                    />
                    <div>
                      <span className="block text-[13px] font-semibold text-[#FDF7F7]">
                        Split Audio
                      </span>
                      <span className="block text-[12px] text-[#AD8288] mt-0.5">
                        Chunk long audio on silence.
                      </span>
                    </div>
                  </label>
                </div>
              </div>

              {/* Group 3: Audio Cleanup & Formant Shifting */}
              <div className="border-t border-[#47161D]/55 pt-4 space-y-4">
                <p className="text-[11px] font-mono uppercase tracking-wider text-[#AD8288]">
                  Audio Cleanup &amp; Formant Shifting
                </p>
                <div className="space-y-3">
                  <label className="flex items-start gap-2.5 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={convertAudio.noiseReduction}
                      onChange={(e) =>
                        onUpdateConvertAudio({
                          ...convertAudio,
                          noiseReduction: e.target.checked,
                        })
                      }
                      className="mt-0.5 h-4 w-4 rounded accent-[#E51923]"
                    />
                    <div>
                      <span className="block text-[13px] font-semibold text-[#FDF7F7]">
                        Audio cleanup ({convertAudio.noiseReduction ? `On · ${cleanupCalibration.tierLabel}` : 'Off'})
                      </span>
                      <span className="block text-[12px] text-[#AD8288] mt-0.5">
                        Balanced rumble high-pass ({cleanupCalibration.highpassHz} Hz) &amp; smooth quiet-floor expansion (up to -{cleanupCalibration.maxAttenuationDb} dB).
                      </span>
                    </div>
                  </label>

                  {convertAudio.noiseReduction && (
                    <div className="pl-6 space-y-1.5">
                      <div className="flex items-center justify-between gap-2">
                        <label htmlFor="conv-clean-strength" className="text-xs font-medium text-[#DFBFC3]">
                          Noise reduction limit (dB)
                        </label>
                        <div className="flex items-center gap-1.5">
                          <span className="font-mono text-xs text-[#FDF7F7] tabular-nums">
                            {convertAudio.noiseReductionStrength} dB
                          </span>
                          <button
                            type="button"
                            onClick={() =>
                              onUpdateConvertAudio({ ...convertAudio, noiseReductionStrength: 12 })
                            }
                            aria-label="Reset noise reduction limit to 12 dB"
                            className="rounded border border-[#47161D] bg-[#200B0E] p-1 text-[#DFBFC3] hover:text-white"
                          >
                            <RotateCcw className="h-3 w-3" />
                          </button>
                        </div>
                      </div>
                      <input
                        id="conv-clean-strength"
                        type="range"
                        min={1}
                        max={30}
                        step={1}
                        value={convertAudio.noiseReductionStrength}
                        onChange={(e) =>
                          onUpdateConvertAudio({
                            ...convertAudio,
                            noiseReductionStrength: Number(e.target.value),
                          })
                        }
                        className="w-full scarlet-slider"
                      />
                    </div>
                  )}

                  <label className="flex items-start gap-2.5 cursor-pointer pt-1">
                    <input
                      type="checkbox"
                      checked={convertAudio.formantShiftEnabled}
                      onChange={(e) =>
                        onUpdateConvertAudio({
                          ...convertAudio,
                          formantShiftEnabled: e.target.checked,
                        })
                      }
                      className="mt-0.5 h-4 w-4 rounded accent-[#E51923]"
                    />
                    <div>
                      <span className="block text-[13px] font-semibold text-[#FDF7F7]">
                        Formant Shifting
                      </span>
                      <span className="block text-[12px] text-[#AD8288] mt-0.5">
                        Adjust vocal tract resonance for cross-gender conversions.
                      </span>
                    </div>
                  </label>

                  {convertAudio.formantShiftEnabled && (
                    <div className="pl-6 grid grid-cols-1 md:grid-cols-2 gap-4">
                      <div>
                        <div className="flex items-center justify-between text-xs mb-1">
                          <label htmlFor="conv-formant-q" className="text-[#DFBFC3] font-medium">
                            Formant Quefrency
                          </label>
                          <span className="font-mono text-[#FDF7F7] tabular-nums">
                            {convertAudio.formantQuefrency.toFixed(1)}
                          </span>
                        </div>
                        <input
                          id="conv-formant-q"
                          type="range"
                          min={0}
                          max={16}
                          step={0.1}
                          value={convertAudio.formantQuefrency}
                          onChange={(e) =>
                            onUpdateConvertAudio({
                              ...convertAudio,
                              formantQuefrency: Number(e.target.value),
                            })
                          }
                          className="w-full scarlet-slider"
                        />
                      </div>

                      <div>
                        <div className="flex items-center justify-between text-xs mb-1">
                          <label htmlFor="conv-formant-t" className="text-[#DFBFC3] font-medium">
                            Formant Timbre
                          </label>
                          <span className="font-mono text-[#FDF7F7] tabular-nums">
                            {convertAudio.formantTimbre.toFixed(1)}
                          </span>
                        </div>
                        <input
                          id="conv-formant-t"
                          type="range"
                          min={0}
                          max={16}
                          step={0.1}
                          value={convertAudio.formantTimbre}
                          onChange={(e) =>
                            onUpdateConvertAudio({
                              ...convertAudio,
                              formantTimbre: Number(e.target.value),
                            })
                          }
                          className="w-full scarlet-slider"
                        />
                      </div>
                    </div>
                  )}
                </div>
              </div>

              {/* Group 4: Output Settings */}
              <div className="border-t border-[#47161D]/55 pt-4 space-y-3">
                <p className="text-[11px] font-mono uppercase tracking-wider text-[#AD8288]">
                  Output Settings
                </p>
                <div className="grid grid-cols-1 md:grid-cols-[1fr_170px] gap-3.5">
                  <div>
                    <label htmlFor="conv-output-path" className="block text-[13px] font-semibold text-[#FDF7F7] mb-1">
                      Output Path
                    </label>
                    <input
                      id="conv-output-path"
                      type="text"
                      value={convertAudio.outputPath}
                      onChange={(e) =>
                        onUpdateConvertAudio({
                          ...convertAudio,
                          outputPath: e.target.value,
                        })
                      }
                      className="w-full rounded-lg bg-[#160709] border border-[#47161D] px-3 py-2 text-xs font-mono text-[#FDF7F7] focus:outline-none focus:border-[#E51923]"
                    />
                  </div>

                  <div>
                    <label htmlFor="conv-output-format" className="block text-[13px] font-semibold text-[#FDF7F7] mb-1">
                      Export Format
                    </label>
                    <select
                      id="conv-output-format"
                      value={convertAudio.outputFormat}
                      onChange={(e) =>
                        updateDefaultsAndSync({
                          outputFormat: e.target.value as 'wav' | 'mp3' | 'flac',
                        })
                      }
                      className="w-full rounded-lg bg-[#160709] border border-[#47161D] px-3 py-2 text-xs font-mono text-[#FDF7F7] focus:outline-none focus:border-[#E51923]"
                    >
                      <option value="wav">WAV</option>
                      <option value="mp3">MP3</option>
                      <option value="flac">FLAC</option>
                    </select>
                  </div>
                </div>

                <button
                  type="button"
                  onClick={handleClearAllOutputs}
                  className="inline-flex items-center justify-center gap-2 rounded-lg border border-[#47161D]/80 bg-[#160709] px-3.5 py-2 text-xs font-semibold text-[#DFBFC3] hover:text-white hover:border-[#E51923]"
                >
                  <Trash2 className="h-3.5 w-3.5 text-[#E51923]" />
                  <span>Clear Outputs (assets/audios)</span>
                </button>
              </div>
            </div>
          )}
        </div>
      </section>

      {/* STEP 4: Convert & Output */}
      <section className="rounded-xl border border-[#47161D] bg-[#160709] p-6 space-y-5">
        <div className="flex items-start gap-3">
          <StepBadge num={4} />
          <div>
            <h3 className="font-display text-[17px] font-semibold text-[#FDF7F7]">
              Convert &amp; Output
            </h3>
            <p className="text-[13.5px] text-[#C89EA4] mt-0.5">
              Render your queued recordings or batch folder, then listen and download results below.
            </p>
          </div>
        </div>

        {/* Terms of Use */}
        <label className="flex items-start gap-3 rounded-lg border border-[#47161D]/60 bg-[#100506] p-3.5 cursor-pointer">
          <input
            type="checkbox"
            checked={convertAudio.agreedTerms}
            onChange={(e) =>
              onUpdateConvertAudio({
                ...convertAudio,
                agreedTerms: e.target.checked,
              })
            }
            className="mt-0.5 h-4 w-4 rounded accent-[#E51923]"
          />
          <div>
            <span className="block text-[13.5px] font-semibold text-[#FDF7F7]">
              I agree to the terms of use
            </span>
            <span className="block text-[12.5px] text-[#AD8288] mt-0.5">
              Confirm responsible usage guidelines prior to rendering voice conversion samples.
            </span>
          </div>
        </label>

        <button
          type="button"
          disabled={isConverting}
          onClick={() => void handleConvert()}
          className="w-full inline-flex items-center justify-center gap-2 rounded-lg py-2.5 text-sm font-semibold text-white transition-colors hover:bg-[#FF2B35] disabled:opacity-60"
          style={{ backgroundColor: ACCENT_HEX }}
        >
          <Play className="h-4 w-4" />
          <span>
            {isConverting
              ? convertAudio.noiseReduction
                ? 'Cleaning & Converting...'
                : 'Converting...'
              : convertAudio.sourceMode === 'single' && sampleQueue.length > 1
                ? `Convert All (${sampleQueue.length} Samples)`
                : 'Convert'}
          </span>
        </button>

        <div>
          <p className="text-xs font-medium text-[#DFBFC3] mb-1.5">
            Sample output
          </p>
          <div className="rounded-lg border border-[#47161D]/70 bg-[#100506] px-3.5 py-2.5 text-xs font-mono text-[#DFBFC3]">
            {convertAudio.conversionOutput}
          </div>
        </div>

        {convertAudio.savedSamples.length > 0 && (
          <div className="rounded-xl border border-[#47161D]/70 bg-[#100506] divide-y divide-[#47161D]/55">
            <div className="px-4 py-2.5 flex items-center justify-between gap-2">
              <p className="text-xs font-semibold text-[#DFBFC3]">
                Recent Generated Samples ({convertAudio.savedSamples.length})
              </p>
            </div>

            {convertAudio.savedSamples.map((s) => (
              <div key={s.id} className="p-4 space-y-2.5">
                <div className="flex flex-wrap items-start justify-between gap-2.5">
                  <div className="min-w-0 flex-1">
                    <p className="font-mono text-xs text-[#FDF7F7] break-words">{s.name}</p>
                    <p className="text-[12px] text-[#AD8288] tabular-nums mt-0.5 leading-relaxed">
                      {s.voiceModel ? `${s.voiceModel} · ` : ''}Pitch {s.pitch >= 0 ? `+${s.pitch}` : s.pitch}
                      {typeof s.indexRate === 'number' ? ` · idx ${s.indexRate.toFixed(2)}` : ''} · {s.createdAt}
                    </p>
                  </div>
                  <div className="flex items-center gap-1.5 shrink-0">
                    <button
                      type="button"
                      onClick={() => handleSaveSample(s.url, s.name)}
                      className="inline-flex items-center gap-1.5 rounded-md border border-[#47161D] bg-[#200B0E] px-2.5 py-1 text-xs font-medium text-[#FDF7F7] hover:border-[#E51923] whitespace-nowrap shrink-0"
                    >
                      <Download className="h-3 w-3" />
                      <span>Save</span>
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDiscardSavedSample(s.id)}
                      aria-label={`Discard sample ${s.name}`}
                      className="rounded-md border border-[#47161D]/70 bg-[#160709] p-1.5 text-[#DFBFC3] hover:text-white hover:border-[#E51923]"
                    >
                      <X className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
                <CrimsonAudioPlayer src={s.url} compact />
              </div>
            ))}
          </div>
        )}

        <div className="rounded-lg border border-[#47161D] bg-[#100506]">
          <button
            type="button"
            onClick={() => setCliOpen((v) => !v)}
            aria-expanded={cliOpen}
            className="w-full flex items-center justify-between px-4 py-2.5 text-xs font-semibold text-[#C89EA4] hover:text-[#FDF7F7]"
          >
            <span>View Generated core.py CLI Command</span>
            {cliOpen ? (
              <ChevronDown className="h-3.5 w-3.5" />
            ) : (
              <ChevronRight className="h-3.5 w-3.5" />
            )}
          </button>
          {cliOpen && (
            <pre className="border-t border-[#47161D] p-3 text-[11px] font-mono text-[#AD8288] overflow-x-auto">
              {inferCliCommand}
            </pre>
          )}
        </div>
      </section>
    </div>
  );
});
