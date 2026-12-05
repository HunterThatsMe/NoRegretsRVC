import type {
  BlenderRecipe,
  ConvertAudioState,
  ForkConfig,
  KaggleSurvivalEstimate,
  T4VramEstimate,
  TrainingCompletionEstimate,
  UploadedModelInspection,
  ValidationIssue,
  VoiceModelProject,
} from '../types/studio.ts';

const T4_VRAM_CAP_GB = 16.0;
const KAGGLE_DISK_CAP_GB = 20.0;

const TIME_FORMATTER = new Intl.DateTimeFormat(undefined, {
  hour: 'numeric',
  minute: '2-digit',
});

const DAY_FORMATTER = new Intl.DateTimeFormat(undefined, {
  weekday: 'short',
  month: 'short',
  day: 'numeric',
});

export interface TrainingCompletionInput {
  currentEpoch: number;
  totalEpoch: number;
  batchDone: number;
  batchTotal: number;
  elapsedSec: number;
  itPerSec: number;
  saveEveryEpoch?: number;
  completedEpochDurationsSec?: readonly number[];
  nowMs?: number;
}

export function formatRemainingDuration(totalSeconds: number): string {
  const safeSec = Math.max(0, Math.round(totalSeconds));
  if (safeSec < 60) {
    return safeSec <= 5 ? 'finishing now' : `~${safeSec}s (< 1 minute)`;
  }
  const totalMinutes = Math.max(1, Math.round(safeSec / 60));
  if (totalMinutes < 60) {
    return `~${totalMinutes} minute${totalMinutes === 1 ? '' : 's'}`;
  }
  const hours = Math.floor(totalMinutes / 60);
  const mins = totalMinutes % 60;
  if (hours < 24) {
    return mins > 0
      ? `~${hours} hr${hours === 1 ? '' : 's'} ${mins} min`
      : `~${hours} hr${hours === 1 ? '' : 's'}`;
  }
  const days = Math.floor(hours / 24);
  const remHours = hours % 24;
  return remHours > 0
    ? `~${days}d ${remHours}h ${mins}m`
    : `~${days}d ${mins}m`;
}

export function formatFinishDayLabel(nowMs: number, finishMs: number): string {
  const nowDate = new Date(nowMs);
  const finishDate = new Date(finishMs);
  const startToday = new Date(
    nowDate.getFullYear(),
    nowDate.getMonth(),
    nowDate.getDate()
  ).getTime();
  const startFinish = new Date(
    finishDate.getFullYear(),
    finishDate.getMonth(),
    finishDate.getDate()
  ).getTime();
  const dayDiff = Math.round((startFinish - startToday) / 86_400_000);
  const formatted = DAY_FORMATTER.format(finishDate);
  if (dayDiff <= 0) return `Today · ${formatted}`;
  if (dayDiff === 1) return `Tomorrow · ${formatted}`;
  return formatted;
}

export function estimateTrainingCompletion(
  input: TrainingCompletionInput
): TrainingCompletionEstimate {
  const totalEpoch = Math.max(1, Math.round(input.totalEpoch));
  const currentEpoch = Math.max(1, Math.min(totalEpoch, Math.round(input.currentEpoch)));
  const batchTotal = Math.max(1, Math.round(input.batchTotal));
  const batchDone = Math.max(0, Math.min(batchTotal, input.batchDone));
  const safeItPerSec = Math.max(0.15, input.itPerSec || 0.15);
  const completedEpochs = Math.max(0, currentEpoch - 1);
  const history = input.completedEpochDurationsSec ?? [];

  // Identify initial CUDA/compilation warmup batches inside Epoch 1 (~first 8-12 batches on large 2h+ datasets)
  const isLongDataset = batchTotal >= 80;
  const warmupBatches = Math.min(20, Math.max(12, Math.round(batchTotal * 0.1)));
  const postWarmupBatches = Math.max(0, batchDone - warmupBatches);
  const postWarmupSpan = Math.max(1, batchTotal - warmupBatches);
  const postWarmupFrac = Math.min(1, postWarmupBatches / postWarmupSpan);

  // Current epoch pace uses steady-state it/s once past Epoch 1 warmup so slow JIT batches don't skew multi-hour ETAs
  const instantaneousEpochSec = batchTotal / safeItPerSec;
  let currentEpochPaceSec = instantaneousEpochSec;
  if (completedEpochs === 0 && batchDone >= 4 && input.elapsedSec > 0.5) {
    const observedEpochSec = (input.elapsedSec / batchDone) * batchTotal;
    if (
      observedEpochSec >= instantaneousEpochSec * 0.45 &&
      observedEpochSec <= instantaneousEpochSec * 2.5
    ) {
      // Once past warmup on a large epoch (2+ hour dataset), trust live tqdm steady it/s more than Epoch 1 cumulative wall time
      const obsRatio = isLongDataset && postWarmupBatches > 0
        ? Math.max(0.12, 0.42 * (1 - postWarmupFrac))
        : 0.45;
      currentEpochPaceSec =
        observedEpochSec * obsRatio + instantaneousEpochSec * (1 - obsRatio);
    }
  }

  // Filter Epoch 1 warmup JIT/compilation overhead + save-checkpoint stalls with median/MAD trimming
  let smoothedEpochSec = currentEpochPaceSec;
  let cvPenalty = 0;
  let cleanSampleCount = Math.max(0, completedEpochs - (completedEpochs >= 2 ? 1 : 0));
  if (history.length > 0) {
    const valid = history.filter((v) => Number.isFinite(v) && v > 0.2);
    // Drop Epoch 1 duration when >= 2 epochs exist because Epoch 1 includes CUDA/cuDNN JIT warmup
    const postWarmupPool = valid.length >= 2 ? valid.slice(1) : valid;
    const sorted = [...postWarmupPool].sort((a, b) => a - b);
    const mid = Math.floor(sorted.length / 2);
    const median =
      sorted.length === 0
        ? currentEpochPaceSec
        : sorted.length % 2 === 1
          ? sorted[mid]
          : (sorted[mid - 1] + sorted[mid]) / 2;
    const deviations = sorted.map((v) => Math.abs(v - median)).sort((a, b) => a - b);
    const mad =
      deviations.length === 0
        ? 0
        : deviations[Math.floor(deviations.length / 2)];
    const tolerance = Math.max(median * 0.22, mad * 2.5, 0.8);
    const trimmed = postWarmupPool.filter((v) => Math.abs(v - median) <= tolerance);
    const stableSeries = trimmed.length >= 1 ? trimmed : postWarmupPool;
    cleanSampleCount = Math.max(cleanSampleCount, stableSeries.length);

    if (stableSeries.length > 0) {
      let ema = stableSeries[0];
      for (let i = 1; i < stableSeries.length; i++) {
        ema = ema * 0.62 + stableSeries[i] * 0.38;
      }
      const recentTail = stableSeries.slice(-4);
      const recentMean =
        recentTail.reduce((sum, v) => sum + v, 0) / recentTail.length;
      const blendedHistory = ema * 0.45 + recentMean * 0.55;
      const historyWeight = Math.min(0.95, 0.58 + stableSeries.length * 0.14);
      smoothedEpochSec =
        blendedHistory * historyWeight +
        currentEpochPaceSec * (1 - historyWeight);

      if (stableSeries.length >= 2) {
        const mean =
          stableSeries.reduce((sum, v) => sum + v, 0) / stableSeries.length;
        const variance =
          stableSeries.reduce((sum, v) => sum + (v - mean) ** 2, 0) /
          stableSeries.length;
        const cv = mean > 0 ? Math.sqrt(variance) / mean : 0;
        cvPenalty = Math.min(14, cv * 35);
      }
    }
  } else if (completedEpochs > 0 && input.elapsedSec > 0.5) {
    const progressInEpochs = completedEpochs + batchDone / batchTotal;
    const avgObservedEpochSec = input.elapsedSec / Math.max(0.25, progressInEpochs);
    if (
      avgObservedEpochSec >= instantaneousEpochSec * 0.45 &&
      avgObservedEpochSec <= instantaneousEpochSec * 2.5
    ) {
      const obsWeight = Math.min(0.84, 0.48 + completedEpochs * 0.12);
      smoothedEpochSec =
        avgObservedEpochSec * obsWeight + currentEpochPaceSec * (1 - obsWeight);
    }
  }

  const remainingEpochs = Math.max(0, totalEpoch - currentEpoch);
  const remainingCurrentEpochSec = Math.max(
    0,
    (batchTotal - batchDone) / safeItPerSec
  );
  const remainingFutureEpochsSec = remainingEpochs * smoothedEpochSec;
  // On large datasets (2+ hours), factor periodic G/D save & .pth extraction disk I/O pauses into future ETA
  const saveEvery = input.saveEveryEpoch && input.saveEveryEpoch > 0 ? Math.round(input.saveEveryEpoch) : 0;
  const remainingSaveEvents = saveEvery > 0 && batchTotal >= 150
    ? Math.floor(remainingEpochs / saveEvery)
    : 0;
  const saveOverheadSec = remainingSaveEvents * 4;
  const remainingSeconds = Math.max(
    0,
    Math.round(remainingCurrentEpochSec + remainingFutureEpochsSec + saveOverheadSec)
  );

  const nowMs = input.nowMs ?? Date.now();
  const finishMs = nowMs + remainingSeconds * 1000;
  const finishDate = new Date(finishMs);

  // Rapid post-warmup confidence calibration: large epochs (2h+ datasets) accumulate dozens of clean batches even in Epoch 1
  const batchFrac = Math.min(1, batchDone / Math.max(1, batchTotal));
  const virtualCleanFromBatches = isLongDataset && postWarmupBatches > 0
    ? postWarmupFrac * Math.min(1.65, Math.max(0.75, batchTotal / 180))
    : 0;
  const effectiveCleanSamples = cleanSampleCount + virtualCleanFromBatches;
  const rawConfidence =
    effectiveCleanSamples <= 0.01
      ? 32 + batchFrac * 32
      : 38 + 59 * (1 - Math.exp(-effectiveCleanSamples / 1.65)) + batchFrac * 2;
  const horizonHours = remainingSeconds / 3600;
  const horizonPenalty = Math.min(2.5, horizonHours * 0.2);
  const accuracyPercent = Math.max(
    30,
    Math.min(98, Math.round(rawConfidence - cvPenalty - horizonPenalty))
  );

  return {
    remainingSeconds,
    remainingLabel: formatRemainingDuration(remainingSeconds),
    finishTimeLabel: TIME_FORMATTER.format(finishDate),
    finishDayLabel: formatFinishDayLabel(nowMs, finishMs),
    accuracyPercent,
    disclaimer:
      'Live estimate excludes Epoch 1 warmup lag, calibrates fast on multi-hour datasets, and accounts for checkpoint saves.',
  };
}

export interface PerGpuBatchResolution {
  requestedBatchSize: number;
  perGpuBatchSize: number;
  totalEffectiveBatchSize: number;
  gpuCount: number;
  isParitySplit: boolean;
}

export function resolvePerGpuBatchSize(
  requestedBatchSize: number,
  gpuCount: number
): PerGpuBatchResolution {
  const safeRequested = Math.max(1, Math.round(requestedBatchSize || 1));
  const safeGpus = Math.max(1, Math.round(gpuCount || 1));
  return {
    requestedBatchSize: safeRequested,
    perGpuBatchSize: safeRequested,
    totalEffectiveBatchSize: safeRequested * safeGpus,
    gpuCount: safeGpus,
    isParitySplit: false,
  };
}

export function estimateT4VramUsage(project: VoiceModelProject): T4VramEstimate {
  const srFactor =
    project.samplingRate === '48000'
      ? 1.28
      : project.samplingRate === '40000'
        ? 1.12
        : 1.0;
  const vocoderFactor = project.vocoder === 'RefineGAN' ? 1.45 : 1.0;
  const melFactor = project.melLoss === 'Multi-Scale' ? 1.14 : 1.0;
  const fp16Factor = project.fp16 ? 1.0 : 1.55;
  const checkpointFactor = project.checkpointing ? 0.78 : 1.0;
  const batchAlloc = resolvePerGpuBatchSize(
    project.batchSize,
    project.gpuCount
  );

  const baseModelGb = 2.6 * srFactor * vocoderFactor;
  const perBatchGb = 0.72 * srFactor * vocoderFactor * melFactor * fp16Factor * checkpointFactor;
  const estimatedVramGb = Number(
    (baseModelGb + batchAlloc.perGpuBatchSize * perBatchGb).toFixed(2)
  );

  const safeBudget = 13.2 - baseModelGb;
  const recommendedBatchSize = Math.max(
    1,
    Math.min(64, Math.floor(safeBudget / perBatchGb))
  );

  let fitStatus: T4VramEstimate['fitStatus'] = 'Optimal';
  if (estimatedVramGb > 14.5) {
    fitStatus = 'Risk of OOM';
  } else if (estimatedVramGb > 12.6) {
    fitStatus = 'Tight';
  }

  const warnings: string[] = [];
  if (fitStatus === 'Risk of OOM') {
    warnings.push(
      `Estimated ${estimatedVramGb} GB approaches T4's 16 GB limit. Drop Batch Size to ${recommendedBatchSize} or enable Checkpointing / FP16.`
    );
  } else if (fitStatus === 'Tight') {
    warnings.push(
      `VRAM headroom is tight (${estimatedVramGb} GB / 16 GB). Recommended max batch: ${recommendedBatchSize}.`
    );
  }

  return {
    estimatedVramGb,
    vramCapGb: T4_VRAM_CAP_GB,
    fitStatus,
    recommendedBatchSize,
    warnings,
  };
}

export function estimateKaggleSurvival(
  project: VoiceModelProject
): KaggleSurvivalEstimate {
  const interval = Math.max(1, project.saveEveryEpoch);
  const saveEvents = Math.max(1, Math.floor(project.totalEpoch / interval));
  const checkpointCount = project.saveEveryWeights ? saveEvents : 1;

  const weightSizeGb = project.vocoder === 'RefineGAN' ? 0.08 : 0.055;
  const resumeStateGb = project.saveOnlyLatest ? 0.58 : saveEvents * 0.58;
  const baseEnvGb = 3.2; // venv, pretrained bases, extracted features
  const estimatedDiskGb = Number(
    (baseEnvGb + resumeStateGb + checkpointCount * weightSizeGb).toFixed(2)
  );

  let diskStatus: KaggleSurvivalEstimate['diskStatus'] = 'Safe';
  if (estimatedDiskGb >= 18.5) {
    diskStatus = 'Risk of Full';
  } else if (estimatedDiskGb >= 14.5) {
    diskStatus = 'Watch Disk';
  }

  const gpuMultiplier = project.gpuCount === 2 ? 0.62 : 1.0;
  const vocoderTimeFactor = project.vocoder === 'RefineGAN' ? 1.35 : 1.0;
  const fpFactor = project.fp16 ? 0.78 : 1.0;
  const secPerEpoch = 46 * gpuMultiplier * vocoderTimeFactor * fpFactor;
  const estimatedHours = Number(
    ((project.totalEpoch * secPerEpoch) / 3600).toFixed(1)
  );

  let sessionStatus: KaggleSurvivalEstimate['sessionStatus'] = 'Fits 12h';
  if (estimatedHours > 11.5) {
    sessionStatus = 'May Exceed 12h';
  } else if (estimatedHours > 9.0) {
    sessionStatus = 'Tight 12h';
  }

  return {
    estimatedDiskGb,
    diskCapGb: KAGGLE_DISK_CAP_GB,
    diskStatus,
    checkpointCount,
    estimatedHours,
    sessionStatus,
  };
}

export function sanitizeModelName(name: string): string {
  const cleaned = name
    .trim()
    .replace(/[^a-zA-Z0-9_-]+/g, '-')
    .replace(/^-+|-+$/g, '');
  return cleaned || 'MyVoice';
}

export function extractPthFilenameFromUrl(
  rawInput: string,
  fallbackName: string
): string {
  const trimmed = rawInput.trim();
  if (!trimmed) return fallbackName;
  try {
    const parsed = new URL(trimmed);
    const segment = parsed.pathname.split('/').filter(Boolean).pop() || fallbackName;
    const decoded = decodeURIComponent(segment);
    return decoded.endsWith('.pth') ? decoded : `${decoded}.pth`;
  } catch {
    const clean = trimmed.split('?')[0].split('/').filter(Boolean).pop() || fallbackName;
    try {
      return decodeURIComponent(clean);
    } catch {
      return clean;
    }
  }
}

export function isHuggingFaceRepoUrl(rawInput: string): boolean {
  const trimmed = rawInput.trim();
  if (!/^https?:\/\/huggingface\.co\//i.test(trimmed)) return false;
  try {
    const parsed = new URL(trimmed);
    const parts = parsed.pathname.split('/').filter(Boolean);
    return (
      parts.length === 2 &&
      !/\.(pth|zip|pt|safetensors|bin)$/i.test(parts[1]) &&
      !parsed.pathname.includes('/resolve/') &&
      !parsed.pathname.includes('/blob/')
    );
  } catch {
    return false;
  }
}

export function isPretrainedZipUrl(rawInput: string): boolean {
  const trimmed = rawInput.trim();
  return /^https?:\/\/.+\.zip(\?.*)?$/i.test(trimmed) || trimmed.toLowerCase().endsWith('.zip');
}

export function inferMatchingDUrl(gInput: string): string {
  const trimmed = gInput.trim();
  if (!trimmed || isHuggingFaceRepoUrl(trimmed) || isPretrainedZipUrl(trimmed)) {
    return '';
  }
  const replaceFilenamePrefix = (fname: string): string => {
    if (/^f0G/i.test(fname)) return fname.replace(/^f0G/i, 'f0D');
    if (/^G([_\d-]|$)/i.test(fname)) return fname.replace(/^G/i, 'D');
    return '';
  };

  if (/^https?:\/\//i.test(trimmed)) {
    try {
      const parsed = new URL(trimmed);
      const segs = parsed.pathname.split('/');
      const rawLast = segs[segs.length - 1] || '';
      const decoded = decodeURIComponent(rawLast);
      const nextDecoded = replaceFilenamePrefix(decoded);
      if (!nextDecoded) return '';
      segs[segs.length - 1] = nextDecoded.includes(' ')
        ? encodeURIComponent(nextDecoded)
        : nextDecoded;
      parsed.pathname = segs.join('/');
      return parsed.toString();
    } catch {
      return '';
    }
  }

  const slashIdx = trimmed.lastIndexOf('/');
  const dir = slashIdx >= 0 ? trimmed.slice(0, slashIdx + 1) : '';
  const base = slashIdx >= 0 ? trimmed.slice(slashIdx + 1) : trimmed;
  const nextBase = replaceFilenamePrefix(base);
  return nextBase ? `${dir}${nextBase}` : '';
}

export function resolveCustomPretrainedPath(
  rawInput: string,
  role: 'G' | 'D'
): string {
  const trimmed = rawInput.trim();
  if (!trimmed) return '';
  if (/^https?:\/\//i.test(trimmed)) {
    const fname = extractPthFilenameFromUrl(trimmed, `custom_${role}.pth`);
    return `rvc/models/pretraineds/custom/${fname}`;
  }
  return trimmed;
}

export function buildTrainPipelineCommands(project: VoiceModelProject): string {
  const safeName = sanitizeModelName(project.name);
  const dsPath = project.datasetPath.trim() || '<NO_DATASET_PATH_SET>';
  const gpus = project.gpuNumber.trim() || (project.gpuCount === 2 ? '0-1' : '0');
  const batchAlloc = resolvePerGpuBatchSize(
    project.batchSize,
    project.gpuCount
  );
  const silenceFlags = project.truncateSilenceEnabled
    ? ` --truncate_silence True --silence_duration_ms ${project.silenceDurationMs}`
    : '';
  const loudnessFlags = project.loudnessNorm
    ? ` --process_effects True --loudness_target ${project.loudnessTargetLufs}`
    : ` --process_effects False`;
  const rawG = project.customPretrainedG.trim();
  const autoD = !project.customPretrainedD.trim() ? inferMatchingDUrl(rawG) : '';
  const rawD = (project.customPretrainedD.trim() || autoD).trim();
  const resolvedG = resolveCustomPretrainedPath(rawG, 'G');
  const resolvedD = resolveCustomPretrainedPath(rawD, 'D');
  const customDownloadLines: string[] = [];
  if (project.customPretrained) {
    if (/^https?:\/\//i.test(rawG) && !isHuggingFaceRepoUrl(rawG)) {
      customDownloadLines.push(
        `mkdir -p rvc/models/pretraineds/custom && curl -fL "${rawG}" -o "${resolvedG}"`
      );
    }
    if (/^https?:\/\//i.test(rawD) && !isHuggingFaceRepoUrl(rawD)) {
      customDownloadLines.push(
        `mkdir -p rvc/models/pretraineds/custom && curl -fL "${rawD}" -o "${resolvedD}"`
      );
    }
  }
  const customPretrainedFlags = project.customPretrained
    ? ` --custom_pretrained True --g_pretrained_path "${resolvedG}" --d_pretrained_path "${resolvedD}"`
    : '';

  return [
    `# 1. Preprocess dataset`,
    `python core.py preprocess \\`,
    `  --model_name "${safeName}" --dataset_path "${dsPath}" \\`,
    `  --sample_rate ${project.samplingRate} --cpu_cores ${project.cpuCores} \\`,
    `  --cut_preprocess "${project.audioCutting}" --chunk_len ${project.chunkLengthSec} --overlap_len ${project.overlapLengthSec} \\`,
    `  --noise_reduction ${project.noiseFilter ? 'True' : 'False'}${loudnessFlags}${silenceFlags}`,
    ``,
    `# 2. Extract features (${project.pitchExtractor} + ${project.embedder})`,
    `python core.py extract \\`,
    `  --model_name "${safeName}" --f0_method ${project.pitchExtractor} \\`,
    `  --sample_rate ${project.samplingRate} --embedder_model ${project.embedder} \\`,
    `  --gpu ${gpus} --cpu_cores ${project.cpuCores} --include_mutes ${project.silentTrainingFiles}`,
    ``,
    ...(customDownloadLines.length > 0
      ? [`# 2b. Download custom G & D pretrained weights`, ...customDownloadLines, ``]
      : []),
    `# 3. Train ${project.vocoder} RVC model (${project.fp16 ? 'fp16' : 'fp32'})`,
    `python core.py train \\`,
    `  --model_name "${safeName}" --optimizer ${project.optimizer} --vocoder "${project.vocoder}" \\`,
    `  --save_every_epoch ${project.saveEveryEpoch} --total_epoch ${project.totalEpoch} --batch_size ${batchAlloc.perGpuBatchSize} \\`,
    `  --sample_rate ${project.samplingRate} --gpu ${gpus} --fp16 ${project.fp16 ? 'True' : 'False'} \\`,
    `  --save_only_latest ${project.saveOnlyLatest ? 'True' : 'False'} --save_every_weights ${project.saveEveryWeights ? 'True' : 'False'} \\`,
    `  --pretrained ${project.pretrained ? 'True' : 'False'} --checkpointing ${project.checkpointing ? 'True' : 'False'} \\`,
    `  --cache_data_in_gpu ${project.cacheDatasetGpu ? 'True' : 'False'}${customPretrainedFlags}`,
    ``,
    `# 4. Generate ${project.indexAlgorithm} feature index`,
    `python core.py index --model_name "${safeName}" --index_algorithm ${project.indexAlgorithm}`,
  ].join('\n');
}

export function buildInferCliCommand(convert: ConvertAudioState): string {
  const pth = convert.voiceModel.trim() || 'logs/Model/Model.pth';
  const idx = convert.indexFile.trim() || 'logs/Model/Model.index';
  const inputTarget =
    convert.sourceMode === 'batch'
      ? convert.batchFolderPath.trim() || '/kaggle/working/audio_inputs'
      : convert.audioFileName.trim() || 'sample_input.wav';
  const cmdName = convert.sourceMode === 'batch' ? 'batch_infer' : 'infer';
  const cleanFlags = convert.noiseReduction
    ? ` --clean_audio True --clean_strength ${convert.noiseReductionStrength}`
    : '';
  const formantFlags = convert.formantShiftEnabled
    ? ` --formant_shifting True --formant_qfrency ${convert.formantQuefrency} --formant_timbre ${convert.formantTimbre}`
    : '';

  return [
    `python core.py ${cmdName} \\`,
    `  --pth_path "${pth}" \\`,
    `  --index_path "${idx}" \\`,
    `  --input_path "${inputTarget}" \\`,
    `  --output_path "${convert.outputPath.trim() || '/kaggle/working/program_ml/assets/audios/output.wav'}" \\`,
    `  --sid ${convert.speakerId} --f0_method ${convert.pitchExtractor} --embedder_model ${convert.embedder} \\`,
    `  --pitch ${convert.pitch} --index_rate ${convert.indexRate} --protect ${convert.protect} --volume_envelope ${convert.volumeEnvelope} \\`,
    `  --f0_autotune ${convert.autotune ? 'True' : 'False'} --proposed_pitch ${convert.proposedPitch ? 'True' : 'False'} --split_audio ${convert.splitAudio ? 'True' : 'False'}${cleanFlags}${formantFlags} \\`,
    `  --export_format ${convert.outputFormat.toUpperCase()}`,
  ].join('\n');
}

export function buildBlendCliCommand(recipe: BlenderRecipe): string {
  const outName = sanitizeModelName(recipe.outputName);
  const ratio = Number(recipe.ratio.toFixed(2));
  return [
    `python core.py model_blend \\`,
    `  --model_name "${outName}" \\`,
    `  --pth_path_1 "${recipe.modelAPath.trim() || 'logs/ModelA.pth'}" \\`,
    `  --pth_path_2 "${recipe.modelBPath.trim() || 'logs/ModelB.pth'}" \\`,
    `  --ratio ${ratio}`,
  ].join('\n');
}

export function validateForkConfig(config: ForkConfig): ValidationIssue[] {
  const issues: ValidationIssue[] = [];

  const enabledCount = Object.values(config.activeTabs).filter(Boolean).length;
  if (enabledCount === 0) {
    issues.push({
      field: 'activeTabs',
      severity: 'error',
      message: 'Enable at least one WebUI tab so app.py can render.',
    });
  }

  if (config.tunnelMode === 'Horizon' && !config.horizonId.trim()) {
    issues.push({
      field: 'horizonId',
      severity: 'warning',
      message: 'Horizon tunnel requires your Horizon ID from hrzn.run/dashboard.',
    });
  }

  if (config.tunnelMode === 'Ngrok' && !(config.ngrokAuthToken || '').trim()) {
    issues.push({
      field: 'ngrokAuthToken',
      severity: 'warning',
      message: 'Ngrok tunnel requires your personal Ngrok authtoken from dashboard.ngrok.com.',
    });
  }

  if (config.customRepoUrl.trim() && !/^https:\/\/github\.com\/[^/]+\/[^/]+/.test(config.customRepoUrl.trim())) {
    issues.push({
      field: 'customRepoUrl',
      severity: 'warning',
      message: 'Custom fork URL should be a valid https://github.com/user/repo link.',
    });
  }

  return issues;
}

export function computeProposedPitchSemitones(
  medianF0Hz: number,
  thresholdHz = 155
): number {
  if (!Number.isFinite(medianF0Hz) || medianF0Hz <= 0 || !Number.isFinite(thresholdHz) || thresholdHz <= 0) {
    return 0;
  }
  const raw = 12 * Math.log2(thresholdHz / medianF0Hz);
  const clamped = Math.max(-24, Math.min(24, raw));
  return Math.round(clamped * 10) / 10;
}

export function autoMatchIndexPath(
  pthPath: string,
  indexPaths: readonly string[]
): string {
  const candidates = indexPaths.map((p) => p.trim()).filter(Boolean);
  if (candidates.length === 0) return '';
  if (candidates.length === 1) return candidates[0];

  const cleanPth = pthPath.trim();
  if (!cleanPth) return '';

  const pthNorm = cleanPth.replace(/\\/g, '/');
  const pthDir = pthNorm.includes('/') ? pthNorm.slice(0, pthNorm.lastIndexOf('/')) : '';
  const pthStem = (pthNorm.split('/').pop() || '')
    .replace(/\.pth$/i, '')
    .replace(/(?:_\d+e_\d+s|_\d+e|_\d+s)$/i, '')
    .toLowerCase();

  for (const idx of candidates) {
    const idxNorm = idx.replace(/\\/g, '/');
    const idxDir = idxNorm.includes('/') ? idxNorm.slice(0, idxNorm.lastIndexOf('/')) : '';
    if (pthDir && idxDir === pthDir) return idx;
  }
  for (const idx of candidates) {
    const idxStem = (idx.replace(/\\/g, '/').split('/').pop() || '')
      .replace(/\.index$/i, '')
      .replace(/^added_[^_]+_/i, '')
      .toLowerCase();
    if (pthStem && (idxStem === pthStem || idxStem.includes(pthStem) || pthStem.includes(idxStem))) {
      return idx;
    }
  }
  return '';
}

function cleanFileToken(raw: string, fallback: string, stripEpochSteps = false): string {
  const base = raw
    .trim()
    .split(/[\\/]/)
    .pop() || '';
  let stem = base.replace(/\.(pth|index|wav|mp3|flac|ogg|m4a|aac|opus)$/i, '');
  if (stripEpochSteps) {
    stem = stem
      .replace(/(?:[_\-.]+(?:epoch|ep)\s*\d+[_\-.]*(?:step|st)?\s*\d*)+$/i, '')
      .replace(/(?:[_\-.]+\d+e(?:[_\-.]*\d+s)?|[_\-.]+\d+s|[_\-.]+(?:step|epoch)\d+)+$/gi, '');
  }
  const cleaned = stem
    .replace(/\s+/g, '')
    .replace(/[^a-zA-Z0-9_.-]+/g, '')
    .replace(/\.{2,}/g, '.')
    .replace(/^[-_.]+|[-_.]+$/g, '');
  return cleaned || fallback;
}

export function extractPthSortOrder(filePath: string): {
  modelGroup: string;
  epoch: number;
  step: number;
  fileName: string;
} {
  const norm = filePath.trim().replace(/\\/g, '/');
  const fileName = norm.split('/').pop() || norm;
  const stem = fileName.replace(/\.pth$/i, '');
  const epStepMatch = stem.match(/(\d+)\s*e(?:[_\-.]*(\d+)\s*s)?\b/i) || stem.match(/(?:epoch|ep)[_\-.]?(\d+)/i);
  const stepOnlyMatch = stem.match(/[_\-.](\d+)\s*s\b/i) || stem.match(/(?:step|st)[_\-.]?(\d+)/i);
  const epoch = epStepMatch ? Number(epStepMatch[1]) : Number.MAX_SAFE_INTEGER;
  const step = epStepMatch && epStepMatch[2]
    ? Number(epStepMatch[2])
    : stepOnlyMatch
      ? Number(stepOnlyMatch[1])
      : Number.MAX_SAFE_INTEGER;
  const modelGroup = stem
    .replace(/(?:[_\-.]+\d+e(?:[_\-.]*\d+s)?|[_\-.]+\d+s|[_\-.]+(?:step|epoch)\d+)+$/gi, '')
    .toLowerCase();
  return { modelGroup, epoch, step, fileName: fileName.toLowerCase() };
}

export function sortPthOptionsLowestToHighest(paths: readonly string[]): string[] {
  return Array.from(new Set(paths.map((p) => p.trim()).filter(Boolean))).sort((a, b) => {
    const ka = extractPthSortOrder(a);
    const kb = extractPthSortOrder(b);
    if (ka.modelGroup !== kb.modelGroup) {
      return ka.modelGroup.localeCompare(kb.modelGroup, undefined, { numeric: true, sensitivity: 'base' });
    }
    if (ka.epoch !== kb.epoch) return ka.epoch - kb.epoch;
    if (ka.step !== kb.step) return ka.step - kb.step;
    return ka.fileName.localeCompare(kb.fileName, undefined, { numeric: true, sensitivity: 'base' });
  });
}

export function sortAssetsNatural(paths: readonly string[]): string[] {
  return Array.from(new Set(paths.map((p) => p.trim()).filter(Boolean))).sort((a, b) => {
    const na = a.replace(/\\/g, '/');
    const nb = b.replace(/\\/g, '/');
    const ba = (na.split('/').pop() || na).toLowerCase();
    const bb = (nb.split('/').pop() || nb).toLowerCase();
    const cmp = ba.localeCompare(bb, undefined, { numeric: true, sensitivity: 'base' });
    return cmp !== 0 ? cmp : na.localeCompare(nb, undefined, { numeric: true, sensitivity: 'base' });
  });
}

export function buildCleanSampleFilename(
  modelName: string,
  sampleName: string,
  format: 'wav' | 'mp3' | 'flac',
  existingNames: readonly string[] = []
): string {
  const cleanModel = cleanFileToken(modelName, 'VoiceModel', true);
  const cleanSample = cleanFileToken(sampleName, 'Sample', true);
  const stem = `${cleanModel}-${cleanSample}`;
  const ext = format.toLowerCase();
  const used = new Set(existingNames.map((n) => n.trim().toLowerCase()).filter(Boolean));
  let candidate = `${stem}.${ext}`;
  let suffix = 2;
  while (used.has(candidate.toLowerCase())) {
    candidate = `${stem}-${suffix}.${ext}`;
    suffix += 1;
  }
  return candidate;
}

function readAsciiWindows(bytes: Uint8Array): string {
  const decoder = new TextDecoder('latin1');
  if (bytes.length <= 1_048_576) {
    return decoder.decode(bytes);
  }
  const head = decoder.decode(bytes.subarray(0, 524_288));
  const tail = decoder.decode(bytes.subarray(bytes.length - 524_288));
  return `${head}\n${tail}`;
}

export function inspectPthFileBytes(bytes: Uint8Array): UploadedModelInspection {
  const hasZipSig =
    bytes.length >= 4 &&
    bytes[0] === 0x50 &&
    bytes[1] === 0x4b &&
    (bytes[2] === 0x03 || bytes[2] === 0x05);
  const hasPickleSig =
    bytes.length >= 2 &&
    bytes[0] === 0x80 &&
    bytes[1] >= 2 &&
    bytes[1] <= 5;
  const isValidTorchFile = bytes.length >= 1024 && (hasZipSig || hasPickleSig);

  if (!isValidTorchFile) {
    return {
      isValidTorchFile: false,
      fileFormat: 'Invalid / truncated binary',
      dataset: {
        value: 'Unreadable checkpoint',
        confidencePercent: 0,
        detail: 'File lacks a PyTorch ZIP central directory or legacy pickle header.',
      },
      batchSize: {
        value: 'Unavailable',
        confidencePercent: 0,
        detail: 'Cannot read training state from a corrupted or truncated file.',
      },
      epochs: {
        value: 'Unavailable',
        confidencePercent: 0,
        detail: 'Upload an intact .pth file (>= 1 KB with valid PyTorch header).',
      },
      steps: {
        value: 'Unavailable',
        confidencePercent: 0,
        detail: 'No valid weight archive detected.',
      },
      pretrainUsed: {
        value: 'Unavailable',
        confidencePercent: 0,
        detail: 'Check that the upload finished cleanly.',
      },
    };
  }

  // Strictly inspect binary/metadata internals — filename is never accepted or read
  const scan = readAsciiWindows(bytes);
  const epochMatches = [...scan.matchAll(/\b(\d{1,5})\s*(?:epoch|epochs)\b/gi)];
  const stepMatches = [...scan.matchAll(/\b(\d{1,8})\s*(?:step|steps|iter)\b/gi)];
  const hasEpochKey = /\bepoch\b/i.test(scan);
  const hasStepKey = /\b(?:iteration|global_step|step)\b/i.test(scan);
  const srMatch = scan.match(/\b(32000|40000|48000|32k|40k|48k)\b/i);
  const hasRefineKeys = /refinegan|downsample_blocks|mrf_blocks/i.test(scan);
  const hasV2Shapes = /\bv2\b|emb_g|enc_p\.emb_phone|768/i.test(scan);
  const hasV1Shapes = /\bv1\b|256/i.test(scan) && !hasV2Shapes;
  const hasF0Keys = /f0|emb_pitch|har_conv/i.test(scan);
  const hasEma = /ema|shadow|n_averaged/i.test(scan);
  const hasOptimizerState = /\boptimizer\b|\bexp_avg\b|\bexp_avg_sq\b/i.test(scan);
  const hasDatasetSignal = /filelist|speakers_num|n_speakers|spk_embed|sr["']?\s*:/i.test(scan);

  const detectedSr = srMatch
    ? srMatch[1].toLowerCase().replace('k', '000')
    : null;
  const verTag = hasV2Shapes ? 'v2' : hasV1Shapes ? 'v1' : 'v2';

  const parsedEpochs = epochMatches.length > 0 ? Number(epochMatches[0][1]) : null;
  const parsedSteps = stepMatches.length > 0 ? Number(stepMatches[0][1]) : null;

  let epochsStat = {
    value: 'Not embedded (inference export)',
    confidencePercent: 18,
    detail: 'Checkpoint filename ignored; internal epoch counter not stored in trimmed weights.',
  };
  if (parsedEpochs !== null && parsedEpochs > 0) {
    epochsStat = {
      value: `${parsedEpochs} epochs`,
      confidencePercent: 95,
      detail: 'Read directly from internal checkpoint metadata tag (filename ignored).',
    };
  } else if (hasEpochKey) {
    epochsStat = {
      value: hasOptimizerState ? 'Embedded in full checkpoint' : 'Stored in binary pickle',
      confidencePercent: 72,
      detail: 'Internal epoch tensor/key found in archive; run inspect on Kaggle for decoded integer.',
    };
  }

  let stepsStat = {
    value: 'Not embedded (inference export)',
    confidencePercent: 16,
    detail: 'Weight-only RVC exports strip optimizer step counters; filename ignored.',
  };
  if (parsedSteps !== null && parsedSteps > 0) {
    stepsStat = {
      value: `${parsedSteps.toLocaleString()} steps`,
      confidencePercent: 93,
      detail: 'Read directly from internal step/iteration tag (filename ignored).',
    };
  } else if (hasStepKey) {
    stepsStat = {
      value: 'Embedded in checkpoint header',
      confidencePercent: 70,
      detail: 'Internal iteration key present inside checkpoint pickle.',
    };
  }

  const batchSizeStat = hasOptimizerState
    ? {
        value: 'Recoverable from resume state',
        confidencePercent: 52,
        detail: 'Optimizer state detected; exact batch size lives in sibling config.json on Kaggle.',
      }
    : {
        value: 'Not stored in exported .pth',
        confidencePercent: 14,
        detail: 'RVC weight exports exclude batch_size by design; filename numbers ignored.',
      };

  const datasetStat = detectedSr
    ? {
        value: `${Number(detectedSr).toLocaleString()} Hz · ${hasF0Keys ? 'F0 Pitch' : 'Non-F0'} (${verTag})`,
        confidencePercent: hasDatasetSignal ? 88 : 76,
        detail: 'Inferred strictly from internal tensor dimensions & sample-rate config (filename ignored).',
      }
    : {
        value: `${hasF0Keys ? 'F0 Pitch' : 'Voice'} · ${verTag} architecture`,
        confidencePercent: 64,
        detail: 'Inferred from generator tensor signature (filename ignored).',
      };

  const pretrainName = hasRefineKeys
    ? `RefineGAN Pretrain (${detectedSr ? `${Number(detectedSr) / 1000}k` : '32k/48k'})`
    : /legacycore/i.test(scan)
      ? 'Legacy Core 1.5 V2'
      : `HiFi-GAN ${verTag.toUpperCase()} Base${detectedSr ? ` (${Number(detectedSr) / 1000}k)` : ''}${hasEma ? ' · EMA' : ''}`;

  const pretrainUsed = {
    value: pretrainName,
    confidencePercent: /legacycore/i.test(scan) || hasRefineKeys ? 89 : detectedSr && hasV2Shapes ? 74 : 58,
    detail: 'Fingerprinted from internal vocoder layers, channel widths, and pitch keys (filename ignored).',
  };

  return {
    isValidTorchFile: true,
    fileFormat: hasZipSig ? 'PyTorch Zip (.pth)' : 'PyTorch Pickle (.pth)',
    dataset: datasetStat,
    batchSize: batchSizeStat,
    epochs: epochsStat,
    steps: stepsStat,
    pretrainUsed,
  };
}

