import React, { useMemo, useRef, useState } from 'react';
import {
  Check,
  Copy,
  Download,
  ExternalLink,
  RotateCcw,
  Trash2,
  Upload,
} from 'lucide-react';
import {
  ACCENT_HEX,
  LEGACY_CORE_PRETRAIN_D,
  LEGACY_CORE_PRETRAIN_G,
  LEGACY_CORE_PRETRAIN_NAME,
  REPO_README_URL,
} from '../data/defaults';
import {
  BlenderRecipe,
  DownloadModelItem,
  ImportedLocalModel,
  SamplingRate,
  TtsDefaults,
  UploadedModelInspection,
  VoiceModelProject,
} from '../types/studio';
import {
  autoMatchIndexPath,
  buildBlendCliCommand,
  extractPthFilenameFromUrl,
  inferMatchingDUrl,
  inspectPthFileBytes,
  isHuggingFaceRepoUrl,
  isPretrainedZipUrl,
  sanitizeModelName,
  sortAssetsNatural,
  sortPthOptionsLowestToHighest,
} from '../utils/rvcTuning';
import { useI18n } from '../utils/i18n';
import { triggerBlobDownload } from '../utils/download';
import { CustomPretrainedPair } from './CustomPretrainedPair';

interface WorkbenchViewProps {
  mode: 'blender' | 'tts' | 'models';
  projects: VoiceModelProject[];
  activeProject?: VoiceModelProject;
  blender: BlenderRecipe;
  ttsDefaults: TtsDefaults;
  downloadManifest: DownloadModelItem[];
  importedModels: ImportedLocalModel[];
  onUpdateBlender: (updated: BlenderRecipe) => void;
  onUpdateTts: (updated: TtsDefaults) => void;
  onUpdateManifest: (updated: DownloadModelItem[]) => void;
  onUpdateImportedModels: (updated: ImportedLocalModel[]) => void;
  onApplyCustomPretrained?: (gPath: string, dPath: string) => void;
}

const StepBadge: React.FC<{ num: number }> = ({ num }) => (
  <span
    className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg text-xs font-bold text-white tabular-nums"
    style={{ backgroundColor: ACCENT_HEX }}
  >
    {num}
  </span>
);

export const WorkbenchView: React.FC<WorkbenchViewProps> = React.memo(({
  mode,
  projects,
  activeProject,
  blender,
  ttsDefaults,
  downloadManifest,
  importedModels,
  onUpdateBlender,
  onUpdateTts,
  onUpdateManifest,
  onUpdateImportedModels,
  onApplyCustomPretrained,
}) => {
  const { t } = useI18n();
  const blendFileARef = useRef<HTMLInputElement | null>(null);
  const blendFileBRef = useRef<HTMLInputElement | null>(null);
  const dropModelsRef = useRef<HTMLInputElement | null>(null);
  const inspectModelRef = useRef<HTMLInputElement | null>(null);

  const [copiedBlend, setCopiedBlend] = useState(false);
  const [blendOutput, setBlendOutput] = useState(
    'The output information will be displayed here.'
  );
  const [blendedReady, setBlendedReady] = useState(false);

  const [ttsSampleText, setTtsSampleText] = useState(
    'Welcome to NoRegretsRVC. Testing synthesized speech with your voice model.'
  );
  const [ttsStatus, setTtsStatus] = useState('');

  const [modelLinkUrl, setModelLinkUrl] = useState('');
  const [modelDownloadOutput, setModelDownloadOutput] = useState(
    'The output information will be displayed here.'
  );
  const [modelInspection, setModelInspection] = useState<UploadedModelInspection | null>(null);
  const [pretrainedModel, setPretrainedModel] = useState(LEGACY_CORE_PRETRAIN_NAME);
  const [pretrainedSr, setPretrainedSr] = useState<'32k' | '40k' | '48k'>('32k');
  const [customPretrained, setCustomPretrained] = useState(
    Boolean(activeProject?.customPretrained)
  );
  const [customPretrainedG, setCustomPretrainedG] = useState(
    activeProject?.customPretrainedG ?? ''
  );
  const [customPretrainedD, setCustomPretrainedD] = useState(
    activeProject?.customPretrainedD ?? ''
  );
  const [pretrainedLog, setPretrainedLog] = useState<string[]>([]);
  const [pretrainedProgress, setPretrainedProgress] = useState<{ pct: number; label: string; tone: 'running' | 'done' | 'error' } | null>(null);

  const blendCommand = useMemo(() => buildBlendCliCommand(blender), [blender]);

  const allVoicePthPaths = useMemo(
    () =>
      sortPthOptionsLowestToHighest([
        ...projects.map((p) => {
          const safe = sanitizeModelName(p.name);
          return p.exportPthFile || `logs/${safe}/${safe}_${p.totalEpoch}e.pth`;
        }),
        ...importedModels.map((m) => m.pthPath),
        ...downloadManifest
          .filter((d) => d.category === 'voice')
          .map((d) => `logs/downloaded/${sanitizeModelName(d.name)}.pth`),
      ]),
    [projects, importedModels, downloadManifest]
  );

  const allIndexPaths = useMemo(
    () =>
      sortAssetsNatural([
        ...projects.map((p) => {
          const safe = sanitizeModelName(p.name);
          return p.exportIndexFile || `logs/${safe}/${safe}.index`;
        }),
        ...importedModels.map((m) => m.indexPath),
      ]),
    [projects, importedModels]
  );

  const handleCopyBlend = async () => {
    try {
      await navigator.clipboard.writeText(blendCommand);
      setCopiedBlend(true);
      setTimeout(() => setCopiedBlend(false), 1800);
    } catch {
      setCopiedBlend(false);
    }
  };

  const handleFusion = () => {
    const outName = sanitizeModelName(blender.outputName);
    setBlendOutput(
      `Blended "${blender.modelAPath || 'ModelA.pth'}" (${Math.round(
        blender.ratio * 100
      )}%) + "${blender.modelBPath || 'ModelB.pth'}" (${Math.round(
        (1 - blender.ratio) * 100
      )}%) -> logs/${outName}.pth`
    );
    setBlendedReady(true);
  };

  const handleDownloadBlendedModel = async () => {
    const outName = sanitizeModelName(blender.outputName);
    const { buildZipArchive } = await import('../utils/zipBuilder');
    const bytes = buildZipArchive([
      {
        path: `${outName}/blend_recipe.json`,
        content: JSON.stringify(blender, null, 2),
      },
      { path: `${outName}/blend.sh`, content: blendCommand },
    ]);
    triggerBlobDownload(
      `${outName}_Blended.zip`,
      new Uint8Array(bytes).buffer,
      'application/zip'
    );
  };

  const handleGenerateTtsPreview = () => {
    const target = ttsDefaults.modelPthPath || allVoicePthPaths[0] || 'Default RVC Voice';
    const cleanText = ttsSampleText.trim() || 'Sample Edge-TTS line';
    setTtsStatus(
      `Queued Edge-TTS (${ttsDefaults.voice}, rate ${ttsDefaults.rate}%, pitch ${ttsDefaults.pitch}, protect ${ttsDefaults.protect.toFixed(2)}) -> ${target} ("${cleanText.slice(0, 64)}${cleanText.length > 64 ? '...' : ''}").`
    );
  };

  const handleDownloadModelUrl = () => {
    const trimmed = modelLinkUrl.trim();
    if (!/^https?:\/\//.test(trimmed)) {
      setModelDownloadOutput('Enter a valid https:// model link (Hugging Face, Pixeldrain, or Drive).');
      return;
    }
    const label = trimmed.split('/').pop()?.replace(/\.(zip|pth|index)$/i, '') || 'DownloadedModel';
    const cleanLabel = sanitizeModelName(label);
    onUpdateManifest([
      ...downloadManifest,
      {
        id: `dl-${Date.now()}`,
        name: cleanLabel,
        url: trimmed,
        category: 'voice',
      },
    ]);
    onUpdateImportedModels([
      ...importedModels,
      {
        id: `imp-${Date.now()}`,
        name: cleanLabel,
        pthPath: `logs/downloaded/${cleanLabel}.pth`,
        indexPath: `logs/downloaded/${cleanLabel}.index`,
      },
    ]);
    setModelLinkUrl('');
    setModelDownloadOutput(`Added "${cleanLabel}" to model library and Kaggle pre-fetch manifest.`);
  };

  const readPthSliceBytes = async (file: File): Promise<Uint8Array> => {
    if (file.size > 1_048_576) {
      const head = new Uint8Array(await file.slice(0, 524_288).arrayBuffer());
      const tail = new Uint8Array(await file.slice(file.size - 524_288).arrayBuffer());
      const combined = new Uint8Array(head.length + tail.length);
      combined.set(head, 0);
      combined.set(tail, head.length);
      return combined;
    }
    return new Uint8Array(await file.arrayBuffer());
  };

  const handleInspectPthUpload = async (file: File | undefined) => {
    if (!file) return;
    const bytes = await readPthSliceBytes(file);
    setModelInspection(inspectPthFileBytes(bytes));
  };

  const handleDropModelFiles = async (files: FileList | null) => {
    if (!files || files.length === 0) return;
    const list = Array.from(files);
    const pth = list.find((f) => f.name.endsWith('.pth'));
    const idx = list.find((f) => f.name.endsWith('.index'));
    if (!pth && !idx) {
      setModelDownloadOutput('Drop .pth and/or .index files to import them into your library.');
      return;
    }
    if (pth) {
      const bytes = await readPthSliceBytes(pth);
      const probe = inspectPthFileBytes(bytes);
      if (!probe.isValidTorchFile) {
        setModelInspection(probe);
        setModelDownloadOutput(
          `Error: "${pth.name}" is truncated or not a valid PyTorch checkpoint archive.`
        );
        return;
      }
      setModelInspection(probe);
    }
    const baseName = sanitizeModelName((pth?.name || idx?.name || 'ImportedModel').replace(/\.(pth|index)$/i, ''));
    onUpdateImportedModels([
      ...importedModels,
      {
        id: `local-${Date.now()}`,
        name: baseName,
        pthPath: pth ? `logs/${baseName}/${pth.name}` : `logs/${baseName}/${baseName}.pth`,
        indexPath: idx ? `logs/${baseName}/${idx.name}` : '',
      },
    ]);
    setModelDownloadOutput(
      `Imported ${[pth?.name, idx?.name].filter(Boolean).join(' + ')} into Samples and TTS dropdowns.`
    );
  };

  const handleDownloadPretrained = () => {
    const timeTag = new Date().toLocaleTimeString([], {
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
    });

    if (customPretrained) {
      const gVal = customPretrainedG.trim();
      const dVal = customPretrainedD.trim();
      if (!gVal && !dVal) {
        const emptyMsg =
          'Enter a Hugging Face repository, pretrained ZIP, direct G .pth link, or upload local .pth files first.';
        setModelDownloadOutput(emptyMsg);
        setPretrainedProgress({ pct: 8, label: 'Enter a pretrained URL or repo link first', tone: 'error' });
        setPretrainedLog((prev) => [...prev, `[${timeTag}] ${emptyMsg}`]);
        return;
      }

      const now = Date.now();
      const newItems: DownloadModelItem[] = [];
      const logLines: string[] = [];
      const isRepo = isHuggingFaceRepoUrl(gVal);
      const isZip = isPretrainedZipUrl(gVal);
      const inferredD = !dVal && !isRepo && !isZip ? inferMatchingDUrl(gVal) : '';
      const resolvedDInput = (dVal || inferredD).trim();

      if (isRepo && /^https?:\/\//i.test(gVal)) {
        const slug = gVal
          .replace(/^https?:\/\/huggingface\.co\//i, '')
          .replace(/\/+$/, '');
        newItems.push({
          id: `pre-repo-${now}`,
          name: `HF Repo: ${slug}`,
          url: gVal,
          category: 'pretrained',
        });
        logLines.push(
          `[${timeTag}] Queued Hugging Face repository "${slug}" -> rvc/models/pretraineds/custom/ (auto-discovers G & D weights).`
        );
      } else if (isZip && /^https?:\/\//i.test(gVal)) {
        const zipName =
          gVal.split('?')[0].split('/').pop() || 'custom_pretrains.zip';
        newItems.push({
          id: `pre-zip-${now}`,
          name: zipName,
          url: gVal,
          category: 'pretrained',
        });
        logLines.push(
          `[${timeTag}] Queued pretrained ZIP archive "${zipName}" -> extracts G & D into rvc/models/pretraineds/custom/.`
        );
      } else if (/^https?:\/\//i.test(gVal)) {
        const gName = extractPthFilenameFromUrl(gVal, 'Custom_G.pth');
        newItems.push({
          id: `pre-g-${now}`,
          name: gName,
          url: gVal,
          category: 'pretrained',
        });
        logLines.push(`[${timeTag}] Queued G weight: ${gName}`);
      } else if (gVal) {
        logLines.push(
          `[${timeTag}] Assigned local G file: ${gVal.split('/').pop()}`
        );
      }

      if (resolvedDInput && /^https?:\/\//i.test(resolvedDInput)) {
        const dName = extractPthFilenameFromUrl(resolvedDInput, 'Custom_D.pth');
        newItems.push({
          id: `pre-d-${now}`,
          name: dName,
          url: resolvedDInput,
          category: 'pretrained',
        });
        logLines.push(
          `[${timeTag}] ${inferredD ? 'Auto-discovered' : 'Queued'} D weight: ${dName}`
        );
      } else if (resolvedDInput) {
        logLines.push(
          `[${timeTag}] ${inferredD ? 'Auto-discovered' : 'Assigned'} local D file: ${resolvedDInput.split('/').pop()}`
        );
      } else if (!isRepo && !isZip) {
        logLines.push(
          `[${timeTag}] Matching D left empty - Kaggle runner will auto-discover paired D weight in rvc/models/pretraineds/custom/.`
        );
      }

      if (newItems.length > 0) {
        onUpdateManifest([...downloadManifest, ...newItems]);
      }
      onApplyCustomPretrained?.(gVal, resolvedDInput);

      logLines.push(
        `[${timeTag}] Synced Custom Pretrains to Training Step 4. Click "Refresh pretrained list" in Training to verify.`
      );
      setPretrainedLog((prev) => [...prev, ...logLines]);
      setModelDownloadOutput(
        `Custom Pretrains active (${newItems.length > 0 ? newItems.map((i) => i.name).join(' + ') : 'local pair'}) -> Training Step 4.`
      );
      setPretrainedProgress({ pct: 100, label: 'Custom pretrain pair queued & linked', tone: 'done' });
      return;
    }

    if (pretrainedModel === LEGACY_CORE_PRETRAIN_NAME) {
      const now = Date.now();
      onUpdateManifest([
        ...downloadManifest,
        {
          id: `pre-legacy-g-${now}`,
          name: 'G_LegacyCore1.5v2.pth (32k)',
          url: LEGACY_CORE_PRETRAIN_G,
          category: 'pretrained',
        },
        {
          id: `pre-legacy-d-${now}`,
          name: 'D_LegacyCore1.5v2.pth (32k)',
          url: LEGACY_CORE_PRETRAIN_D,
          category: 'pretrained',
        },
      ]);
      onApplyCustomPretrained?.(LEGACY_CORE_PRETRAIN_G, LEGACY_CORE_PRETRAIN_D);
      setPretrainedLog((prev) => [
        ...prev,
        `[${timeTag}] Downloaded/queued Legacy Core 1.5 V2 (32k G + D) -> rvc/models/pretraineds/custom/ and activated in Training Step 4.`,
      ]);
      setModelDownloadOutput(
        'Legacy Core 1.5 V2 (32k G & D) queued and linked to Training Step 4 Custom Pretrains.'
      );
      setPretrainedProgress({ pct: 100, label: 'Legacy Core 1.5 V2 (32k G + D) queued', tone: 'done' });
      return;
    }

    const url = `https://huggingface.co/IAHispano/Applio/resolve/main/Resources/pretraineds/${pretrainedModel}_${pretrainedSr}.pth`;
    const label = `${pretrainedModel} (${pretrainedSr})`;
    onUpdateManifest([
      ...downloadManifest,
      {
        id: `pre-${Date.now()}`,
        name: label,
        url,
        category: 'pretrained',
      },
    ]);
    setPretrainedLog((prev) => [
      ...prev,
      `[${timeTag}] Queued base architecture ${label} in Kaggle boot manifest.`,
    ]);
    setModelDownloadOutput(`Queued pretrained ${label} in Kaggle boot manifest.`);
    setPretrainedProgress({ pct: 100, label: `Queued ${label} in boot manifest`, tone: 'done' });
  };

  if (mode === 'blender') {
    return (
      <div className="space-y-6">
        <div className="flex flex-wrap items-start justify-between gap-4 px-1">
          <div>
            <h2 className="font-display text-2xl font-bold text-[#FDF7F7] tracking-tight">
              {t('blender.title')}
            </h2>
            <p className="text-sm text-[#DFBFC3] mt-1">
              Merge two compatible RVC checkpoints into a single hybrid voice weights file.
            </p>
          </div>
          <a
            href={REPO_README_URL}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 rounded-lg border border-[#47161D] bg-[#160709] px-3 py-1.5 text-xs font-medium text-[#DFBFC3] hover:text-white hover:border-[#E51923] whitespace-nowrap shrink-0"
          >
            <span>{t('train.readme')}</span>
            <ExternalLink className="h-3.5 w-3.5" />
          </a>
        </div>

        {/* 1. Source Models */}
        <section className="rounded-xl border border-[#47161D] bg-[#160709] p-6 space-y-5">
          <div className="flex items-start gap-3">
            <StepBadge num={1} />
            <div>
              <h3 className="font-display text-[17px] font-semibold text-[#FDF7F7]">
                Source Models
              </h3>
              <p className="text-[13.5px] text-[#C89EA4] mt-0.5">
                Load two .pth checkpoints via file drop or direct filesystem paths.
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="rounded-xl border border-[#47161D]/70 bg-[#100506] p-4 flex flex-col justify-between gap-3">
              <input
                ref={blendFileARef}
                type="file"
                accept=".pth"
                className="hidden"
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  if (f) onUpdateBlender({ ...blender, modelAPath: `logs/${f.name}` });
                }}
              />
              <button
                type="button"
                onClick={() => blendFileARef.current?.click()}
                className="w-full rounded-lg border-2 border-dashed border-[#47161D] bg-[#160709] px-3 py-4 text-center hover:border-[#E51923] transition-colors"
              >
                <Upload className="h-5 w-5 mx-auto text-[#E51923] mb-1.5" />
                <p className="text-xs font-semibold text-[#FDF7F7]">
                  Select primary .pth checkpoint
                </p>
                <p className="text-[12px] text-[#C89EA4] mt-0.5">
                  Browse or drop Model A
                </p>
              </button>
              <div>
                <label
                  htmlFor="blend-model-a"
                  className="block text-[13px] font-semibold text-[#FDF7F7] mb-1"
                >
                  Path to first model
                </label>
                <input
                  id="blend-model-a"
                  type="text"
                  value={blender.modelAPath}
                  placeholder="logs/ModelA/ModelA.pth"
                  onChange={(e) =>
                    onUpdateBlender({ ...blender, modelAPath: e.target.value })
                  }
                  className="w-full rounded-lg bg-[#160709] border border-[#47161D] px-3 py-2 text-xs font-mono text-[#FDF7F7] placeholder-[#AD8288]/45 focus:outline-none focus:border-[#E51923]"
                />
              </div>
            </div>

            <div className="rounded-xl border border-[#47161D]/70 bg-[#100506] p-4 flex flex-col justify-between gap-3">
              <input
                ref={blendFileBRef}
                type="file"
                accept=".pth"
                className="hidden"
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  if (f) onUpdateBlender({ ...blender, modelBPath: `logs/${f.name}` });
                }}
              />
              <button
                type="button"
                onClick={() => blendFileBRef.current?.click()}
                className="w-full rounded-lg border-2 border-dashed border-[#47161D] bg-[#160709] px-3 py-4 text-center hover:border-[#E51923] transition-colors"
              >
                <Upload className="h-5 w-5 mx-auto text-[#E51923] mb-1.5" />
                <p className="text-xs font-semibold text-[#FDF7F7]">
                  Select secondary .pth checkpoint
                </p>
                <p className="text-[12px] text-[#C89EA4] mt-0.5">
                  Browse or drop Model B
                </p>
              </button>
              <div>
                <label
                  htmlFor="blend-model-b"
                  className="block text-[13px] font-semibold text-[#FDF7F7] mb-1"
                >
                  Path to second model
                </label>
                <input
                  id="blend-model-b"
                  type="text"
                  value={blender.modelBPath}
                  placeholder="logs/ModelB/ModelB.pth"
                  onChange={(e) =>
                    onUpdateBlender({ ...blender, modelBPath: e.target.value })
                  }
                  className="w-full rounded-lg bg-[#160709] border border-[#47161D] px-3 py-2 text-xs font-mono text-[#FDF7F7] placeholder-[#AD8288]/45 focus:outline-none focus:border-[#E51923]"
                />
              </div>
            </div>
          </div>
        </section>

        {/* 2. Blend Settings */}
        <section className="rounded-xl border border-[#47161D] bg-[#160709] p-6 space-y-4">
          <div className="flex items-start gap-3">
            <StepBadge num={2} />
            <div>
              <h3 className="font-display text-[17px] font-semibold text-[#FDF7F7]">
                Blend Settings
              </h3>
              <p className="text-[13.5px] text-[#C89EA4] mt-0.5">
                Define the merged checkpoint filename and weight mixing balance.
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 items-end">
            <div>
              <label
                htmlFor="blend-output-name"
                className="block text-[13.5px] font-semibold text-[#FDF7F7]"
              >
                Model Name
              </label>
              <p className="text-[12.5px] text-[#C89EA4] mb-1.5">
                Identifier assigned to the merged .pth export.
              </p>
              <input
                id="blend-output-name"
                type="text"
                value={blender.outputName}
                placeholder="Enter model name"
                onChange={(e) =>
                  onUpdateBlender({ ...blender, outputName: e.target.value })
                }
                className="w-full rounded-lg bg-[#100506] border border-[#47161D] px-3 py-2 text-sm text-[#FDF7F7] placeholder-[#AD8288]/45 focus:outline-none focus:border-[#E51923]"
              />
            </div>

            <div>
              <label
                htmlFor="blend-sample-rate"
                className="block text-[13.5px] font-semibold text-[#FDF7F7]"
              >
                Sampling Rate
              </label>
              <p className="text-[12.5px] text-[#C89EA4] mb-1.5">
                Must match both source checkpoints.
              </p>
              <select
                id="blend-sample-rate"
                value={blender.samplingRate}
                onChange={(e) =>
                  onUpdateBlender({
                    ...blender,
                    samplingRate: e.target.value as SamplingRate,
                  })
                }
                className="w-full rounded-lg bg-[#100506] border border-[#47161D] px-3 py-2 text-sm text-[#FDF7F7] focus:outline-none focus:border-[#E51923]"
              >
                <option value="32000">32000</option>
                <option value="40000">40000</option>
                <option value="48000">48000</option>
              </select>
            </div>
          </div>

          <div className="rounded-lg border border-[#47161D] bg-[#100506] p-4 space-y-2.5">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div className="min-w-0 flex-1">
                <label htmlFor="blend-ratio-slider" className="block text-[13.5px] font-semibold text-[#FDF7F7]">
                  Blend Ratio
                </label>
                <p className="text-[12.5px] text-[#C89EA4] mt-0.5 leading-snug">
                  0 = 100% Model B · 0.50 = 50/50 · 1 = 100% Model A.
                </p>
              </div>
              <div className="flex items-center gap-2 shrink-0">
                <input
                  id="blend-ratio-num"
                  aria-label="Manual blend ratio"
                  type="number"
                  min={0}
                  max={1}
                  step={0.05}
                  value={blender.ratio}
                  onChange={(e) => {
                    const v = Number(e.target.value);
                    if (Number.isFinite(v)) {
                      onUpdateBlender({
                        ...blender,
                        ratio: Math.max(0, Math.min(1, Math.round(v * 100) / 100)),
                      });
                    }
                  }}
                  className="w-20 rounded-md border border-[#47161D] bg-[#160709] px-2.5 py-1 text-right font-mono text-xs text-[#FDF7F7] tabular-nums focus:outline-none focus:border-[#E51923]"
                />
                <button
                  type="button"
                  onClick={() => onUpdateBlender({ ...blender, ratio: 0.5 })}
                  aria-label="Reset blend ratio to 0.5"
                  className="rounded-md border border-[#47161D] bg-[#200B0E] p-1.5 text-[#DFBFC3] hover:text-white"
                >
                  <RotateCcw className="h-3.5 w-3.5" />
                </button>
              </div>
            </div>
            <input
              id="blend-ratio-slider"
              type="range"
              min={0}
              max={1}
              step={0.05}
              value={blender.ratio}
              onChange={(e) =>
                onUpdateBlender({ ...blender, ratio: Number(e.target.value) })
              }
              className="w-full scarlet-slider"
            />
            <div className="flex justify-between text-xs font-mono text-[#C89EA4] tabular-nums">
              <span>0 (Model B)</span>
              <span>0.5</span>
              <span>1 (Model A)</span>
            </div>
          </div>
        </section>

        {/* 3. Blend & Export */}
        <section className="rounded-xl border border-[#47161D] bg-[#160709] p-6 space-y-4">
          <div className="flex items-start gap-3">
            <StepBadge num={3} />
            <div>
              <h3 className="font-display text-[17px] font-semibold text-[#FDF7F7]">
                Blend &amp; Export
              </h3>
              <p className="text-[13.5px] text-[#C89EA4] mt-0.5">
                Execute the blend and download the packaged recipe or shell command.
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={handleFusion}
            className="w-full rounded-lg py-2.5 text-sm font-semibold text-white hover:bg-[#FF2B35]"
            style={{ backgroundColor: ACCENT_HEX }}
          >
            Fusion
          </button>

          <div>
            <p className="text-xs font-medium text-[#DFBFC3] mb-1.5">Blend output</p>
            <div className="rounded-lg border border-[#47161D] bg-[#100506] px-3.5 py-2.5 text-xs font-mono text-[#DFBFC3] break-words">
              {blendOutput}
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <button
              type="button"
              onClick={handleDownloadBlendedModel}
              className={`inline-flex items-center justify-center gap-2 rounded-lg border px-4 py-2 text-xs font-semibold whitespace-nowrap ${
                blendedReady
                  ? 'border-[#E51923] bg-[#200B0E] text-white'
                  : 'border-[#47161D] bg-[#100506] text-[#DFBFC3] hover:text-white'
              }`}
            >
              <Download className="h-3.5 w-3.5" />
              <span>Download Model</span>
            </button>

            <button
              type="button"
              onClick={handleCopyBlend}
              className="inline-flex items-center justify-center gap-1.5 rounded-lg border border-[#47161D] bg-[#200B0E] px-4 py-2 text-xs font-semibold text-[#FDF7F7] hover:border-[#E51923] whitespace-nowrap"
            >
              {copiedBlend ? (
                <>
                  <Check className="h-3.5 w-3.5 text-[#16A34A]" />
                  <span>Copied CLI</span>
                </>
              ) : (
                <>
                  <Copy className="h-3.5 w-3.5" />
                  <span>Copy Blend CLI</span>
                </>
              )}
            </button>
          </div>
        </section>
      </div>
    );
  }

  if (mode === 'tts') {
    return (
      <div className="space-y-6">
        <div className="px-1">
          <h2 className="font-display text-2xl font-bold text-[#FDF7F7] tracking-tight">
            {t('tts.title')}
          </h2>
          <p className="text-sm text-[#DFBFC3] mt-1">
            Synthesize spoken dialogue with Edge-TTS and route it through your selected RVC voice checkpoint.
          </p>
        </div>

        <section className="rounded-xl border border-[#47161D] bg-[#160709] p-6 space-y-5">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label
                htmlFor="tts-voice-select"
                className="block text-[13.5px] font-semibold text-[#FDF7F7] mb-1.5"
              >
                Base Edge-TTS Speaker
              </label>
              <select
                id="tts-voice-select"
                value={ttsDefaults.voice}
                onChange={(e) =>
                  onUpdateTts({ ...ttsDefaults, voice: e.target.value })
                }
                className="w-full rounded-lg bg-[#100506] border border-[#47161D] px-3 py-2 text-sm text-[#FDF7F7] focus:outline-none focus:border-[#E51923]"
              >
                <option value="en-US-AndrewNeural">en-US-AndrewNeural (US Warm Male)</option>
                <option value="en-US-GuyNeural">en-US-GuyNeural (US Clear Narrator)</option>
                <option value="en-US-AriaNeural">en-US-AriaNeural (US Expressive Female)</option>
                <option value="en-US-JennyNeural">en-US-JennyNeural (US Conversational)</option>
                <option value="en-GB-RyanNeural">en-GB-RyanNeural (UK British Male)</option>
                <option value="en-GB-ThomasNeural">en-GB-ThomasNeural (UK Warm Male)</option>
                <option value="en-GB-SoniaNeural">en-GB-SoniaNeural (UK Clear Female)</option>
                <option value="en-GB-LibbyNeural">en-GB-LibbyNeural (UK Expressive Female)</option>
                <option value="en-GB-MaisieNeural">en-GB-MaisieNeural (UK Crisp Female)</option>
              </select>
            </div>

            <div>
              <label
                htmlFor="tts-target-rvc"
                className="block text-[13.5px] font-semibold text-[#FDF7F7] mb-1.5"
              >
                Target RVC Voice Model (Synced with Models)
              </label>
              <select
                id="tts-target-rvc"
                value={ttsDefaults.modelPthPath}
                onChange={(e) => {
                  const nextPth = e.target.value;
                  const matchedIdx = autoMatchIndexPath(nextPth, allIndexPaths);
                  onUpdateTts({
                    ...ttsDefaults,
                    modelPthPath: nextPth,
                    indexFilePath: nextPth ? matchedIdx || ttsDefaults.indexFilePath : '',
                  });
                }}
                className="w-full rounded-lg bg-[#100506] border border-[#47161D] px-3 py-2 text-xs font-mono text-[#FDF7F7] focus:outline-none focus:border-[#E51923]"
              >
                <option value="">-- Select Target .pth Model --</option>
                {allVoicePthPaths.map((p) => (
                  <option key={p} value={p}>
                    {p}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label
              htmlFor="tts-target-index"
              className="block text-[13.5px] font-semibold text-[#FDF7F7] mb-1.5"
            >
              Index File (Optional)
            </label>
            <select
              id="tts-target-index"
              value={ttsDefaults.indexFilePath}
              onChange={(e) =>
                onUpdateTts({ ...ttsDefaults, indexFilePath: e.target.value })
              }
              className="w-full rounded-lg bg-[#100506] border border-[#47161D] px-3 py-2 text-xs font-mono text-[#FDF7F7] focus:outline-none focus:border-[#E51923]"
            >
              <option value="">-- Optional .index File --</option>
              {allIndexPaths.map((idx) => (
                <option key={idx} value={idx}>
                  {idx}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label
              htmlFor="tts-text-input"
              className="block text-[13.5px] font-semibold text-[#FDF7F7] mb-1.5"
            >
              Text to Speak
            </label>
            <textarea
              id="tts-text-input"
              rows={3}
              value={ttsSampleText}
              onChange={(e) => setTtsSampleText(e.target.value)}
              className="w-full rounded-lg bg-[#100506] border border-[#47161D] p-3 text-sm text-[#FDF7F7] focus:outline-none focus:border-[#E51923]"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="rounded-lg border border-[#47161D] bg-[#100506] p-3.5">
              <div className="flex items-center justify-between mb-1.5">
                <label htmlFor="tts-pitch-range" className="text-xs font-medium text-[#DFBFC3]">
                  Pitch Shift (Semitones)
                </label>
                <span className="font-mono text-xs text-[#FDF7F7] tabular-nums">
                  {ttsDefaults.pitch > 0 ? `+${ttsDefaults.pitch}` : ttsDefaults.pitch}
                </span>
              </div>
              <input
                id="tts-pitch-range"
                type="range"
                min={-12}
                max={12}
                step={0.1}
                value={ttsDefaults.pitch}
                onChange={(e) =>
                  onUpdateTts({ ...ttsDefaults, pitch: Number(Number(e.target.value).toFixed(1)) })
                }
                className="w-full scarlet-slider"
              />
            </div>

            <div className="rounded-lg border border-[#47161D] bg-[#100506] p-3.5">
              <div className="flex items-center justify-between mb-1.5">
                <label htmlFor="tts-rate-range" className="text-xs font-medium text-[#DFBFC3]">
                  Speech Speed (%)
                </label>
                <span className="font-mono text-xs text-[#FDF7F7] tabular-nums">
                  {ttsDefaults.rate > 0 ? `+${ttsDefaults.rate}%` : `${ttsDefaults.rate}%`}
                </span>
              </div>
              <input
                id="tts-rate-range"
                type="range"
                min={-50}
                max={50}
                step={5}
                value={ttsDefaults.rate}
                onChange={(e) =>
                  onUpdateTts({ ...ttsDefaults, rate: Number(e.target.value) })
                }
                className="w-full scarlet-slider"
              />
            </div>

            <div className="rounded-lg border border-[#47161D] bg-[#100506] p-3.5">
              <div className="flex items-center justify-between mb-1.5">
                <label htmlFor="tts-index-range" className="text-xs font-medium text-[#DFBFC3]">
                  Index Feature Ratio
                </label>
                <span className="font-mono text-xs text-[#FDF7F7] tabular-nums">
                  {ttsDefaults.indexRate.toFixed(2)}
                </span>
              </div>
              <input
                id="tts-index-range"
                type="range"
                min={0}
                max={1}
                step={0.05}
                value={ttsDefaults.indexRate}
                onChange={(e) =>
                  onUpdateTts({ ...ttsDefaults, indexRate: Number(e.target.value) })
                }
                className="w-full scarlet-slider"
              />
            </div>

            <div className="rounded-lg border border-[#47161D] bg-[#100506] p-3.5">
              <div className="flex items-center justify-between mb-1.5">
                <label htmlFor="tts-protect-range" className="text-xs font-medium text-[#DFBFC3]">
                  Consonant Protect
                </label>
                <span className="font-mono text-xs text-[#FDF7F7] tabular-nums">
                  {ttsDefaults.protect.toFixed(2)}
                </span>
              </div>
              <input
                id="tts-protect-range"
                type="range"
                min={0}
                max={0.5}
                step={0.01}
                value={ttsDefaults.protect}
                onChange={(e) =>
                  onUpdateTts({ ...ttsDefaults, protect: Number(e.target.value) })
                }
                className="w-full scarlet-slider"
              />
            </div>
          </div>

          <button
            type="button"
            onClick={handleGenerateTtsPreview}
            className="w-full rounded-lg py-2.5 text-sm font-semibold text-white hover:bg-[#FF2B35]"
            style={{ backgroundColor: ACCENT_HEX }}
          >
            Convert Text-to-Speech
          </button>

          {ttsStatus && (
            <div className="rounded-lg border border-[#47161D] bg-[#100506] px-3.5 py-2.5 text-xs font-mono text-[#DFBFC3]">
              {ttsStatus}
            </div>
          )}
        </section>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4 px-1">
        <div>
          <h2 className="font-display text-2xl font-bold text-[#FDF7F7] tracking-tight">
            {t('models.title')}
          </h2>
          <p className="text-sm text-[#DFBFC3] mt-1">
            {t('models.subtitle')}
          </p>
        </div>
        <a
          href={REPO_README_URL}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex items-center gap-1.5 rounded-lg border border-[#47161D] bg-[#160709] px-3 py-1.5 text-xs font-medium text-[#DFBFC3] hover:text-white hover:border-[#E51923] whitespace-nowrap shrink-0"
        >
          <span>{t('train.readme')}</span>
          <ExternalLink className="h-3.5 w-3.5" />
        </a>
      </div>

      {/* 1. Download Model */}
      <section className="rounded-xl border border-[#47161D] bg-[#160709] p-6 space-y-4">
        <div className="flex items-start gap-3">
          <StepBadge num={1} />
          <div>
            <h3 className="font-display text-[17px] font-semibold text-[#FDF7F7]">
              {t('models.sec1.title')}
            </h3>
            <p className="text-[13.5px] text-[#C89EA4] mt-0.5">
              Add a remote archive or checkpoint URL to sync into your Samples and TTS library.
            </p>
          </div>
        </div>

        <div>
          <label
            htmlFor="models-link-input"
            className="block text-[13.5px] font-semibold text-[#FDF7F7]"
          >
            Model Link
          </label>
          <p className="text-[13px] text-[#C89EA4] mb-1.5">
            Direct URL from Hugging Face, Pixeldrain, or Google Drive.
          </p>
          <input
            id="models-link-input"
            type="url"
            value={modelLinkUrl}
            onChange={(e) => setModelLinkUrl(e.target.value)}
            placeholder="https://huggingface.co/.../resolve/main/model.zip"
            className="w-full rounded-lg bg-[#100506] border border-[#47161D] px-3 py-2 text-xs font-mono text-[#FDF7F7] placeholder-[#AD8288]/45 focus:outline-none focus:border-[#E51923]"
          />
        </div>

        <div>
          <p className="text-xs font-medium text-[#DFBFC3] mb-1.5">Download output</p>
          <div className="rounded-lg border border-[#47161D] bg-[#100506] px-3.5 py-2.5 text-xs font-mono text-[#DFBFC3]">
            {modelDownloadOutput}
          </div>
        </div>

        <button
          type="button"
          onClick={handleDownloadModelUrl}
          className="w-full rounded-lg py-2.5 text-sm font-semibold text-white hover:bg-[#FF2B35]"
          style={{ backgroundColor: ACCENT_HEX }}
        >
          Download Model
        </button>
      </section>

      {/* 2. Drop Files */}
      <section className="rounded-xl border border-[#47161D] bg-[#160709] p-6 space-y-4">
        <div className="flex items-start gap-3">
          <StepBadge num={2} />
          <div>
            <h3 className="font-display text-[17px] font-semibold text-[#FDF7F7]">
              {t('models.sec2.title')}
            </h3>
            <p className="text-[13.5px] text-[#C89EA4] mt-0.5">
              Load local .pth weights and .index files directly from your computer.
            </p>
          </div>
        </div>

        <input
          ref={dropModelsRef}
          type="file"
          multiple
          accept=".pth,.index"
          className="hidden"
          onChange={(e) => handleDropModelFiles(e.target.files)}
        />
        <div
          onDragOver={(e) => e.preventDefault()}
          onDrop={(e) => {
            e.preventDefault();
            handleDropModelFiles(e.dataTransfer.files);
          }}
          className="rounded-xl border-2 border-dashed border-[#47161D] bg-[#100506] p-6 text-center hover:border-[#E51923] transition-colors"
        >
          <Upload className="h-6 w-6 mx-auto text-[#E51923] mb-2" />
          <p className="text-xs font-semibold text-[#FDF7F7]">
            Drag .pth weights and .index files here or click below to browse from disk.
          </p>
          <button
            type="button"
            onClick={() => dropModelsRef.current?.click()}
            className="mt-3 rounded-lg border border-[#47161D] bg-[#200B0E] px-4 py-2 text-xs font-semibold text-[#FDF7F7] hover:border-[#E51923]"
          >
            Select Model Files (.pth / .index)
          </button>
        </div>

        {/* Uploaded / Selected Model Info Inspector (strictly ignores .pth filename) */}
        <div
          data-testid="models-info-inspector"
          className="rounded-xl border border-[#47161D] bg-[#100506] p-4 space-y-3"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <p className="text-xs font-semibold text-[#FDF7F7]">
                Uploaded / Dropped Model Info Inspector
              </p>
              <p className="text-[11.5px] text-[#C89EA4]">
                Inspects internal checkpoint headers &amp; weight tensors only - ignores the model filename completely so numbers like &quot;300e&quot; in filenames never bias stats.
              </p>
            </div>
            <div className="flex items-center gap-2">
              {modelInspection && (
                <span className="rounded border border-[#47161D] bg-[#160709] px-2 py-0.5 font-mono text-[11px] text-[#DFBFC3]">
                  {modelInspection.fileFormat}
                </span>
              )}
              <input
                ref={inspectModelRef}
                type="file"
                accept=".pth"
                className="hidden"
                onChange={(e) => {
                  void handleInspectPthUpload(e.target.files?.[0]);
                  e.target.value = '';
                }}
              />
              <button
                type="button"
                onClick={() => inspectModelRef.current?.click()}
                className="inline-flex items-center gap-1.5 rounded-lg border border-[#47161D] bg-[#200B0E] px-3 py-1.5 text-xs font-semibold text-[#FDF7F7] hover:border-[#E51923] whitespace-nowrap shrink-0"
              >
                <Upload className="h-3.5 w-3.5 text-[#E51923]" />
                <span>Inspect .pth Info</span>
              </button>
            </div>
          </div>

          {modelInspection ? (
            modelInspection.isValidTorchFile ? (
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
                {(
                  [
                    { label: 'Dataset', stat: modelInspection.dataset },
                    { label: 'Batch Size', stat: modelInspection.batchSize },
                    { label: 'Epochs', stat: modelInspection.epochs },
                    { label: 'Steps', stat: modelInspection.steps },
                    { label: 'Pretrain Used', stat: modelInspection.pretrainUsed },
                  ] as const
                ).map((entry) => (
                  <div
                    key={entry.label}
                    className="rounded-lg border border-[#47161D]/75 bg-[#160709] p-3 space-y-1.5"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-[11px] font-semibold uppercase tracking-wider text-[#C89EA4]">
                        {entry.label}
                      </span>
                      <span
                        className={`rounded px-1.5 py-0.5 font-mono text-[10.5px] font-semibold tabular-nums ${
                          entry.stat.confidencePercent >= 75
                            ? 'bg-[#081A14] text-[#10B981] border border-[#10B981]/40'
                            : entry.stat.confidencePercent >= 45
                              ? 'bg-[#1B1207] text-[#F59E0B] border border-[#F59E0B]/40'
                              : 'bg-[#200B0E] text-[#DFBFC3] border border-[#47161D]'
                        }`}
                      >
                        {entry.stat.confidencePercent}% sure
                      </span>
                    </div>
                    <p className="font-mono text-xs font-semibold text-[#FDF7F7] break-words">
                      {entry.stat.value}
                    </p>
                    <p className="text-[11px] text-[#AD8288] leading-snug">
                      {entry.stat.detail}
                    </p>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-xs text-[#FF5A62] font-mono">
                {modelInspection.dataset.detail || 'Selected file is truncated or not a valid PyTorch checkpoint archive.'}
              </p>
            )
          ) : (
            <p className="text-xs text-[#AD8288]">
              Drop a <span className="font-mono text-[#DFBFC3]">.pth</span> model above or click &quot;Inspect .pth Info&quot; to inspect Dataset, Batch Size, Epochs, Steps, and Pretrain certainty.
            </p>
          )}
        </div>
      </section>

      {/* 3. Download Pretrained Models */}
      <section className="rounded-xl border border-[#47161D] bg-[#160709] p-6 space-y-4">
        <div className="flex items-start gap-3">
          <StepBadge num={3} />
          <div>
            <h3 className="font-display text-[17px] font-semibold text-[#FDF7F7]">
              {t('models.sec3.title')}
            </h3>
            <p className="text-[13.5px] text-[#C89EA4] mt-0.5">
              Queue base pretrained architectures or custom Hugging Face weights for Kaggle setup.
            </p>
          </div>
        </div>

        <div className="rounded-lg border border-[#47161D] bg-[#100506] px-4 py-3 text-xs text-[#DFBFC3] leading-relaxed">
          {t('models.recommendation')}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label
              htmlFor="pretrained-select"
              className="block text-[13.5px] font-semibold text-[#FDF7F7]"
            >
              Pretrained
            </label>
            <p className="text-[13px] text-[#C89EA4] mb-1.5">
              Choose a base pretrained voice architecture.
            </p>
            <select
              id="pretrained-select"
              value={pretrainedModel}
              onChange={(e) => setPretrainedModel(e.target.value)}
              className="w-full rounded-lg bg-[#100506] border border-[#47161D] px-3 py-2 text-sm text-[#FDF7F7] focus:outline-none focus:border-[#E51923]"
            >
              <option value={LEGACY_CORE_PRETRAIN_NAME}>Legacy Core 1.5 V2</option>
              <option value="Titan">Titan</option>
              <option value="Snowie">Snowie</option>
              <option value="KLM">KLM</option>
              <option value="Ov2Super">Ov2Super</option>
              <option value="Rin_E3">Rin_E3</option>
            </select>
          </div>

          <div>
            <label
              htmlFor="pretrained-sr-select"
              className="block text-[13.5px] font-semibold text-[#FDF7F7]"
            >
              Sampling Rate
            </label>
            <p className="text-[13px] text-[#C89EA4] mb-1.5">
              Match the target sample rate used for training.
            </p>
            <select
              id="pretrained-sr-select"
              value={pretrainedSr}
              onChange={(e) =>
                setPretrainedSr(e.target.value as '32k' | '40k' | '48k')
              }
              className="w-full rounded-lg bg-[#100506] border border-[#47161D] px-3 py-2 text-sm text-[#FDF7F7] focus:outline-none focus:border-[#E51923]"
            >
              <option value="32k">32k</option>
              <option value="40k">40k</option>
              <option value="48k">48k</option>
            </select>
          </div>
        </div>

        <label className="inline-flex items-center gap-2.5 text-xs font-medium text-[#DFBFC3] cursor-pointer">
          <input
            type="checkbox"
            checked={customPretrained}
            onChange={(e) => setCustomPretrained(e.target.checked)}
            className="h-4 w-4 rounded accent-[#E51923]"
          />
          <span>{t('customPretrain.title')}</span>
        </label>

        {customPretrained && (
          <CustomPretrainedPair
            idPrefix="models-custom-pretrained"
            gValue={customPretrainedG}
            dValue={customPretrainedD}
            onChangeG={setCustomPretrainedG}
            onChangeD={setCustomPretrainedD}
          />
        )}

        <button
          type="button"
          onClick={handleDownloadPretrained}
          className="w-full rounded-lg py-2.5 text-sm font-semibold text-white hover:bg-[#FF2B35]"
          style={{ backgroundColor: ACCENT_HEX }}
        >
          {customPretrained ? t('models.downloadPairBtn') : t('models.downloadBtn')}
        </button>

        {pretrainedProgress && (
          <div
            data-testid="pretrained-btn-progress"
            className="nr-reveal rounded-lg border border-[#47161D] bg-[#100506] px-3 py-2 space-y-1.5"
          >
            <div className="flex items-center justify-between gap-2 text-xs">
              <span className="text-[#DFBFC3]">{pretrainedProgress.label}</span>
              <span className="font-mono font-semibold text-[#FDF7F7] tabular-nums">
                {pretrainedProgress.pct}%
              </span>
            </div>
            <div className="h-1.5 w-full rounded-full bg-[#200B0E] overflow-hidden">
              <div
                className="h-full rounded-full transition-all duration-200"
                style={{
                  width: `${pretrainedProgress.pct}%`,
                  backgroundColor:
                    pretrainedProgress.tone === 'done'
                      ? '#10B981'
                      : pretrainedProgress.tone === 'error'
                        ? '#FF5A62'
                        : ACCENT_HEX,
                }}
              />
            </div>
          </div>
        )}

        {customPretrained && (
          <div>
            <p className="text-[13.5px] font-semibold text-[#FDF7F7] mb-1.5">
              {t('models.downloadLog')}
            </p>
            <pre
              data-testid="pretrained-download-log"
              className="rounded-lg border border-[#47161D] bg-[#100506] px-3.5 py-2.5 text-xs font-mono text-[#DFBFC3] whitespace-pre-wrap break-words min-h-[68px]"
            >
              {pretrainedLog.length > 0
                ? pretrainedLog.join('\n')
                : 'Waiting for pretrained download...'}
            </pre>
          </div>
        )}

        {!customPretrained &&
          modelDownloadOutput &&
          modelDownloadOutput !== 'The output information will be displayed here.' && (
            <div className="rounded-lg border border-[#47161D] bg-[#100506] px-3.5 py-2 text-xs font-mono text-[#DFBFC3]">
              {modelDownloadOutput}
            </div>
          )}

        {/* Active Boot Manifest Table */}
        <div className="pt-3 border-t border-[#47161D] overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-[#47161D] text-[13px] text-[#C89EA4]">
                <th className="py-2 pr-4 font-medium">Name</th>
                <th className="py-2 pr-4 font-medium">Type</th>
                <th className="py-2 pr-4 font-medium">Source URL</th>
                <th className="py-2 text-right font-medium">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#47161D] text-xs">
              {downloadManifest.map((item) => (
                <tr key={item.id} className="hover:bg-[#200B0E]/60">
                  <td className="py-2 pr-4 font-medium text-[#FDF7F7] whitespace-nowrap">
                    {item.name}
                  </td>
                  <td className="py-2 pr-4 text-[#DFBFC3] capitalize whitespace-nowrap">
                    {item.category}
                  </td>
                  <td className="py-2 pr-4 font-mono text-[13px] text-[#C89EA4] max-w-md truncate">
                    {item.url}
                  </td>
                  <td className="py-2 text-right">
                    <button
                      type="button"
                      onClick={() =>
                        onUpdateManifest(
                          downloadManifest.filter((d) => d.id !== item.id)
                        )
                      }
                      aria-label={`Remove ${item.name}`}
                      className="rounded-md p-1 text-[#AD8288] hover:text-[#FF2B35]"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
});
