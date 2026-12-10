import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {
  APP_VERSION,
  DEFAULT_PROJECTS,
  DEFAULT_STUDIO_STATE,
  LEGACY_CORE_PRETRAIN_D,
  LEGACY_CORE_PRETRAIN_G,
  LEGACY_CORE_PRETRAIN_NAME,
  SAMPLE_OVERTRAIN_LOG,
  SAMPLE_TRAINING_LOG,
} from '../data/defaults.ts';
import { FREE_SAMPLES } from '../data/freeSamples.ts';
import {
  autoMatchIndexPath,
  buildBlendCliCommand,
  buildCleanSampleFilename,
  buildInferCliCommand,
  buildTrainPipelineCommands,
  computeProposedPitchSemitones,
  estimateKaggleSurvival,
  estimateT4VramUsage,
  estimateTrainingCompletion,
  extractPthFilenameFromUrl,
  inferMatchingDUrl,
  inspectPthFileBytes,
  isHuggingFaceRepoUrl,
  isPretrainedZipUrl,
  resolveCustomPretrainedPath,
  resolvePerGpuBatchSize,
  sortAssetsNatural,
  sortPthOptionsLowestToHighest,
} from './rvcTuning.ts';
import { createTranslator, resolveLocale } from './i18n.ts';
import { analyzeTrainingZones, parseTrainingNotebookOrLog } from './logParser.ts';
import {
  applyBalancedAudioCleanup,
  clampCleanupStrength,
  collectUnusedBlobUrls,
  computeCleanupParameters,
  encodePcm16Wav,
  estimateProposedPitch,
  trimLeadingSilenceChannels,
} from './audioCleanup.ts';
import { buildZipArchive } from './zipBuilder.ts';

test('default project uses empty model name, 32000 SR, batch 2, save every 5, total 200, fp16, and required checkbox defaults', () => {
  const def = DEFAULT_PROJECTS[0];
  assert.equal(APP_VERSION, '0.7.0');
  assert.equal(DEFAULT_STUDIO_STATE.convertAudio.volumeEnvelope, 1);
  assert.equal(DEFAULT_STUDIO_STATE.convertAudio.protect, 0.5);
  assert.equal(DEFAULT_STUDIO_STATE.ttsDefaults.protect, 0.5);
  assert.equal(def.name, '');
  assert.equal(def.samplingRate, '32000');
  assert.equal(def.batchSize, 2);
  assert.equal(def.saveEveryEpoch, 5);
  assert.equal(def.totalEpoch, 200);
  assert.equal(def.silentTrainingFiles, 0);
  assert.equal(def.fp16, true);
  assert.equal(def.truncateSilenceEnabled, false);
  assert.equal(def.noiseFilter, false);
  assert.equal(def.loudnessNorm, false);
  assert.equal(def.datasetPath, '');
  assert.equal(def.saveOnlyLatest, true);
  assert.equal(def.saveEveryWeights, true);
  assert.equal(def.pretrained, true);
  assert.equal(def.freshTraining, false);
  assert.equal(def.cacheDatasetGpu, false);
  assert.equal(def.checkpointing, false);
  assert.equal(def.shutdownAfterFinish, false);
  assert.equal(def.customPretrained, false);
  assert.equal(def.agreedTerms, true);
  assert.equal(DEFAULT_STUDIO_STATE.convertAudio.agreedTerms, true);
  assert.equal(DEFAULT_STUDIO_STATE.generalSettings.listFilterEnabled, false);
  assert.equal(DEFAULT_STUDIO_STATE.trainingSettings.precision, 'fp16');
  assert.equal(DEFAULT_STUDIO_STATE.forkConfig.turboTraining, true);
});

test('estimateT4VramUsage flags Risk of OOM for oversized RefineGAN FP32 batch and Optimal for default', () => {
  const heavy = {
    ...DEFAULT_PROJECTS[0],
    samplingRate: '48000' as const,
    vocoder: 'RefineGAN' as const,
    batchSize: 16,
    fp16: false,
  };
  const est = estimateT4VramUsage(heavy);
  assert.equal(est.fitStatus, 'Risk of OOM');
  assert.ok(est.estimatedVramGb > 14.5);

  const defEst = estimateT4VramUsage(DEFAULT_PROJECTS[0]);
  assert.equal(defEst.fitStatus, 'Optimal');
});

test('command previews use the Applio 3.7.2 CLI (dashed flags, boolean switches)', () => {
  const withToggles = {
    ...DEFAULT_PROJECTS[0],
    name: 'TestVoice',
    datasetPath: '/kaggle/input/datasets/user/ds',
    loudnessNorm: true,
    noiseFilter: true,
  };
  const trainCmd = buildTrainPipelineCommands(withToggles);
  assert.match(trainCmd, /python core\.py preprocess/);
  assert.match(trainCmd, /--model-name "TestVoice" --dataset-path "\/kaggle\/input\/datasets\/user\/ds"/);
  assert.match(trainCmd, /--chunk-len \d+\.\d --overlap-len \d\.\d/);
  assert.match(trainCmd, /--normalization-mode pre --process-effects/);
  assert.match(trainCmd, /--save-every-epoch 5 --total-epoch 200 --batch-size 2/);
  assert.match(trainCmd, /--index-algorithm Auto/);
  assert.doesNotMatch(trainCmd, /--[a-z]+_[a-z_]+/);
  assert.doesNotMatch(trainCmd, / (True|False)\b/);
  assert.doesNotMatch(trainCmd, /--fp16|--optimizer|--truncate|--loudness_target/);

  const plainCmd = buildTrainPipelineCommands({ ...withToggles, loudnessNorm: false, noiseFilter: false, pretrained: false });
  assert.match(plainCmd, /--normalization-mode none\n/);
  assert.match(plainCmd, /--no-pretrained/);

  const noDatasetCmd = buildTrainPipelineCommands({
    ...DEFAULT_PROJECTS[0],
    name: 'TestVoice',
    datasetPath: '',
  });
  assert.match(noDatasetCmd, /--dataset-path "<NO_DATASET_PATH_SET>"/);
  assert.doesNotMatch(noDatasetCmd, /your-username/);

  const inferCmd = buildInferCliCommand(DEFAULT_STUDIO_STATE.convertAudio);
  assert.match(inferCmd, /python core\.py infer/);
  assert.match(inferCmd, /--sid 0 --f0-method rmvpe --embedder-model contentvec/);
  assert.match(inferCmd, /--protect 0\.5 --volume-envelope 1/);
  assert.doesNotMatch(inferCmd, /--proposed-pitch/);
  assert.doesNotMatch(inferCmd, /--[a-z]+_[a-z_]+/);

  const enhancedInferCmd = buildInferCliCommand({
    ...DEFAULT_STUDIO_STATE.convertAudio,
    proposedPitch: true,
    noiseReduction: true,
    noiseReductionStrength: 18,
    formantShiftEnabled: true,
    formantQuefrency: 1.5,
    formantTimbre: 1.2,
  });
  assert.match(enhancedInferCmd, /--proposed-pitch/);
  assert.match(enhancedInferCmd, /--cleanup-mode speech --cleanup-strength 18/);
  assert.match(enhancedInferCmd, /--formant-shifting --formant-qfrency 1\.5 --formant-timbre 1\.2/);

  const batchCmd = buildInferCliCommand({ ...DEFAULT_STUDIO_STATE.convertAudio, sourceMode: 'batch' });
  assert.match(batchCmd, /python core\.py batch-infer/);
  assert.match(batchCmd, /--input-folder "[^"]+" --output-folder "[^"]+"/);

  const blendCmd = buildBlendCliCommand({ ...DEFAULT_STUDIO_STATE.blender, ratio: 0.37 });
  assert.match(blendCmd, /python core\.py model-blender/);
  assert.match(blendCmd, /--pth-path-1 "[^"]+"/);
  assert.match(blendCmd, /--ratio 0\.4$/);
});

test('parseTrainingNotebookOrLog parses raw training stdout, live tqdm bar, and ipynb JSON accurately', () => {
  const rawResult = parseTrainingNotebookOrLog(SAMPLE_TRAINING_LOG);
  assert.ok(rawResult);
  assert.equal(rawResult.speakerName, 'StudioDemo');
  assert.equal(rawResult.segmentCount, 411);
  assert.equal(rawResult.epochsCompleted, 51);
  assert.equal(rawResult.lowestLoss, 14.616);

  const liveLog = [
    'DemoVoice | epoch=1 | step=107 | time=17:02:47 | training_speed=0:00:54',
    'DemoVoice | epoch=2 | step=214 | time=17:03:39 | training_speed=0:00:51 | lowest_value=29.003 (epoch 1 and step 104)',
    'epoch=3 | step=296 |  77%|█████████▏  | batch=82/107 [00:39<00:11,  2.17it/s]',
  ].join('\n');
  const parsedLive = parseTrainingNotebookOrLog(liveLog);
  assert.ok(parsedLive);
  assert.equal(parsedLive.points.length, 2);
  assert.equal(parsedLive.lowestLossEpoch, 1);
  assert.ok(parsedLive.liveProgress);
  assert.equal(parsedLive.liveProgress?.epoch, 3);
  assert.equal(parsedLive.liveProgress?.step, 296);
  assert.equal(parsedLive.liveProgress?.percent, 77);
  assert.equal(parsedLive.liveProgress?.batchDone, 82);
  assert.equal(parsedLive.liveProgress?.batchTotal, 107);
  assert.equal(parsedLive.liveProgress?.itPerSec, 2.17);
});

test('estimateKaggleSurvival stays Safe by default and flags Risk of Full if saveOnlyLatest is disabled', () => {
  const safeEst = estimateKaggleSurvival(DEFAULT_PROJECTS[0]);
  assert.equal(safeEst.diskStatus, 'Safe');
  assert.equal(safeEst.sessionStatus, 'Fits 12h');
  assert.ok(safeEst.estimatedDiskGb < 10);

  const diskHeavy = {
    ...DEFAULT_PROJECTS[0],
    saveOnlyLatest: false,
    saveEveryEpoch: 5,
    totalEpoch: 200,
  };
  const heavyEst = estimateKaggleSurvival(diskHeavy);
  assert.equal(heavyEst.diskStatus, 'Risk of Full');
  assert.ok(heavyEst.estimatedDiskGb > 20);
});

test('analyzeTrainingZones refuses fake pre-training epochs and pinpoints Best Epoch from real observed training data', () => {
  const projEvery5 = { ...DEFAULT_PROJECTS[0], name: 'TestVoice', saveEveryEpoch: 5, totalEpoch: 200 };

  // No training epochs yet -> untrained state with null epochs (no fabricated chart/zones)
  const noLogZones = analyzeTrainingZones(null, projEvery5, 'untested');
  assert.equal(noLogZones.confidence, 'untrained');
  assert.equal(noLogZones.saveEveryEpoch, 5);
  assert.equal(noLogZones.undertrainingEndEpoch, null);
  assert.equal(noLogZones.sweetSpotMinEpoch, null);
  assert.equal(noLogZones.sweetSpotMaxEpoch, null);
  assert.equal(noLogZones.sweetSpotEpoch, null);
  assert.equal(noLogZones.overtrainingStartEpoch, null);
  assert.deepEqual(noLogZones.candidateEpochs, []);

  // Still dropping sample log (saveEveryEpoch = 5) -> observed Best Epoch so far
  const parsedSample = parseTrainingNotebookOrLog(SAMPLE_TRAINING_LOG);
  assert.ok(parsedSample);
  const sampleZones = analyzeTrainingZones(parsedSample, projEvery5, 'untested');
  assert.equal(sampleZones.confidence, 'observed');
  assert.ok(sampleZones.sweetSpotEpoch !== null);
  assert.equal((sampleZones.sweetSpotEpoch ?? 0) % 5, 0);
  assert.equal((sampleZones.sweetSpotMinEpoch ?? 0) % 5, 0);
  assert.equal((sampleZones.sweetSpotMaxEpoch ?? 0) % 5, 0);

  // Plateau log with custom saveEveryEpoch = 10 -> every suggested epoch snaps to multiple of 10
  const projEvery10 = { ...DEFAULT_PROJECTS[0], saveEveryEpoch: 10, totalEpoch: 200 };
  const plateauLog = [
    'VoiceA | epoch=11 | step=1000 | time=10:01:00 | training_speed=0:00:45 | lowest_value=21.000 (epoch 11 and step 1000)',
    'VoiceA | epoch=42 | step=4000 | time=10:04:00 | training_speed=0:00:45 | lowest_value=15.200 (epoch 42 and step 4000)',
    'VoiceA | epoch=78 | step=8000 | time=10:08:00 | training_speed=0:00:45 | lowest_value=14.300 (epoch 78 and step 8000)',
    'VoiceA | epoch=122 | step=12000 | time=10:12:00 | training_speed=0:00:45 | lowest_value=14.250 (epoch 122 and step 12000)',
    'VoiceA | epoch=163 | step=16000 | time=10:16:00 | training_speed=0:00:45 | lowest_value=14.280 (epoch 163 and step 16000)',
  ].join('\n');
  const parsedPlateau = parseTrainingNotebookOrLog(plateauLog);
  assert.ok(parsedPlateau);
  const observedZones = analyzeTrainingZones(parsedPlateau, projEvery10, 'clean');
  assert.equal(observedZones.confidence, 'observed');
  assert.ok(observedZones.sweetSpotEpoch !== null);
  assert.equal((observedZones.sweetSpotEpoch ?? 0) % 10, 0);
  assert.equal((observedZones.undertrainingEndEpoch ?? 0) % 10, 0);
  assert.equal((observedZones.overtrainingStartEpoch ?? 0) % 10, 0);
  assert.ok((observedZones.candidateEpochs ?? []).includes(observedZones.sweetSpotEpoch!));

  // Overtrained sound feedback shifts sweet spot earlier and still aligns to saveEveryEpoch
  const overtrainedZones = analyzeTrainingZones(parsedPlateau, projEvery10, 'overtrained');
  assert.ok((overtrainedZones.sweetSpotEpoch ?? 999) < (observedZones.sweetSpotEpoch ?? 0));
  assert.equal((overtrainedZones.sweetSpotEpoch ?? 0) % 10, 0);
});

test('FREE_SAMPLES catalog provides 6 male and 6 female speaking clips (US & British) backed by real WAV files', () => {
  assert.equal(FREE_SAMPLES.length, 12);
  assert.equal(FREE_SAMPLES.filter((s) => s.gender === 'male').length, 6);
  assert.equal(FREE_SAMPLES.filter((s) => s.gender === 'female').length, 6);

  const ids = new Set(FREE_SAMPLES.map((s) => s.id));
  const urls = new Set(FREE_SAMPLES.map((s) => s.url));
  assert.equal(ids.size, 12);
  assert.equal(urls.size, 12);

  for (const sample of FREE_SAMPLES) {
    assert.ok(sample.url.startsWith('/assets/samples/'));
    assert.ok(sample.fileName.endsWith('.wav'));
    const diskPath = path.join(process.cwd(), 'public', sample.url.replace(/^\//, ''));
    assert.ok(fs.existsSync(diskPath), `Missing sample file on disk: ${diskPath}`);
    assert.ok(fs.statSync(diskPath).size > 40_000);
  }
});

test('audioCleanup reduces quiet background hiss/rumble cleanly without crushing speech peaks', () => {
  assert.equal(clampCleanupStrength(0), 1);
  assert.equal(clampCleanupStrength(99), 30);
  assert.equal(computeCleanupParameters(12).tierLabel, 'Balanced');

  const sr = 32000;
  const totalSamples = sr; // 1.0s clip: first 0.5s quiet noise+rumble, second 0.5s speech-like tone
  const raw = new Float32Array(totalSamples);
  for (let i = 0; i < totalSamples; i++) {
    const t = i / sr;
    const rumble = 0.015 * Math.sin(2 * Math.PI * 35 * t);
    const hiss = 0.008 * Math.sin(2 * Math.PI * 5200 * t);
    const speech = i >= sr / 2 ? 0.45 * Math.sin(2 * Math.PI * 220 * t) : 0;
    raw[i] = rumble + hiss + speech;
  }

  const cleaned = applyBalancedAudioCleanup(raw, sr, 12);
  assert.equal(cleaned.length, raw.length);

  const rmsRange = (buf: Float32Array, from: number, to: number) => {
    let sum = 0;
    for (let i = from; i < to; i++) sum += buf[i] * buf[i];
    return Math.sqrt(sum / (to - from));
  };

  const quietBefore = rmsRange(raw, Math.round(sr * 0.1), Math.round(sr * 0.45));
  const quietAfter = rmsRange(cleaned, Math.round(sr * 0.1), Math.round(sr * 0.45));
  const speechBefore = rmsRange(raw, Math.round(sr * 0.6), Math.round(sr * 0.95));
  const speechAfter = rmsRange(cleaned, Math.round(sr * 0.6), Math.round(sr * 0.95));

  // Quiet floor should be meaningfully reduced (not underdoing it) yet remain non-zero (not hard-gated)
  assert.ok(quietAfter < quietBefore * 0.65, `Expected quiet RMS reduction, got ${quietAfter} vs ${quietBefore}`);
  assert.ok(quietAfter > 0.0005, `Expected natural floor retention without hard mute, got ${quietAfter}`);
  // Active vocal energy should remain intact (not overdoing it)
  assert.ok(speechAfter > speechBefore * 0.9, `Expected vocal preservation, got ${speechAfter} vs ${speechBefore}`);

  const wavBlob = encodePcm16Wav([cleaned], sr);
  assert.equal(wavBlob.type, 'audio/wav');
  assert.equal(wavBlob.size, 44 + totalSamples * 2);
});

test('estimateTrainingCompletion computes remaining time, Today/Tomorrow rollover, warmup vs stabilized accuracy %, and disclaimer', () => {
  const baseMorning = new Date(2026, 10, 20, 10, 0, 0).getTime();
  const warmup = estimateTrainingCompletion({
    currentEpoch: 1,
    totalEpoch: 50,
    batchDone: 10,
    batchTotal: 100,
    elapsedSec: 5,
    itPerSec: 2.0,
    nowMs: baseMorning,
  });
  assert.ok(warmup.remainingSeconds > 2400 && warmup.remainingSeconds < 2600);
  assert.match(warmup.remainingLabel, /~4[0-9] minutes/);
  assert.match(warmup.finishDayLabel, /^Today · /);
  assert.ok(warmup.finishTimeLabel.length >= 4);
  assert.ok(warmup.accuracyPercent >= 28 && warmup.accuracyPercent <= 45);
  assert.match(warmup.disclaimer, /warmup-filtered|live estimate/i);

  const stable = estimateTrainingCompletion({
    currentEpoch: 25,
    totalEpoch: 50,
    batchDone: 50,
    batchTotal: 100,
    elapsedSec: 1200,
    itPerSec: 2.0,
    completedEpochDurationsSec: [50, 50, 50, 50, 50, 50, 50, 50, 50, 50],
    nowMs: baseMorning,
  });
  assert.ok(stable.accuracyPercent >= 78, `Expected stabilized accuracy >= 78, got ${stable.accuracyPercent}`);
  assert.ok(stable.accuracyPercent > warmup.accuracyPercent);

  const lateNight = new Date(2026, 10, 20, 23, 50, 0).getTime();
  const rollover = estimateTrainingCompletion({
    currentEpoch: 1,
    totalEpoch: 30,
    batchDone: 0,
    batchTotal: 100,
    elapsedSec: 0,
    itPerSec: 1.0,
    nowMs: lateNight,
  });
  assert.match(rollover.finishDayLabel, /^Tomorrow · /);
});

test('i18n resolveLocale and createTranslator switch languages cleanly with Arabic RTL', () => {
  assert.equal(resolveLocale('System Auto', 'es-MX'), 'es_ES');
  assert.equal(resolveLocale('System Auto', 'pt-BR'), 'pt_BR');
  assert.equal(resolveLocale('fr_FR', 'en-US'), 'fr_FR');

  const es = createTranslator('es_ES');
  assert.equal(es.isRtl, false);
  assert.equal(es.t('nav.training'), 'Entrenamiento');
  assert.equal(es.t('nav.settings'), 'Ajustes');

  const ar = createTranslator('ar_SA');
  assert.equal(ar.isRtl, true);
  assert.equal(ar.t('nav.training'), 'التدريب');
  assert.equal(ar.t('customPretrain.uploadBtn'), 'رفع ملف .pth');
});

test('extractPthFilenameFromUrl, resolveCustomPretrainedPath, and pipeline commands support Hugging Face G & D URLs', () => {
  const gUrl = 'https://huggingface.co/lyery/test/resolve/main/G_2333333%20(6).pth?download=true';
  const dUrl = 'https://huggingface.co/lyery/test/resolve/main/D_2333333%20(6).pth?download=true';

  assert.equal(extractPthFilenameFromUrl(gUrl, 'custom_G.pth'), 'G_2333333 (6).pth');
  assert.equal(extractPthFilenameFromUrl(dUrl, 'custom_D.pth'), 'D_2333333 (6).pth');

  assert.equal(
    resolveCustomPretrainedPath(gUrl, 'G'),
    'rvc/models/pretraineds/custom/G_2333333 (6).pth'
  );
  assert.equal(
    resolveCustomPretrainedPath(dUrl, 'D'),
    'rvc/models/pretraineds/custom/D_2333333 (6).pth'
  );

  const cmd = buildTrainPipelineCommands({
    ...DEFAULT_PROJECTS[0],
    name: 'CustomPretrainTest',
    customPretrained: true,
    customPretrainedG: gUrl,
    customPretrainedD: dUrl,
  });
  assert.match(cmd, /curl -fL "https:\/\/huggingface\.co\/lyery\/test\/resolve\/main\/G_2333333%20\(6\)\.pth\?download=true" -o "rvc\/models\/pretraineds\/custom\/G_2333333 \(6\)\.pth"/);
  assert.match(cmd, /curl -fL "https:\/\/huggingface\.co\/lyery\/test\/resolve\/main\/D_2333333%20\(6\)\.pth\?download=true" -o "rvc\/models\/pretraineds\/custom\/D_2333333 \(6\)\.pth"/);
  assert.match(cmd, /--custom-pretrained --g-pretrained-path "rvc\/models\/pretraineds\/custom\/G_2333333 \(6\)\.pth" --d-pretrained-path "rvc\/models\/pretraineds\/custom\/D_2333333 \(6\)\.pth"/);
});

test('inferMatchingDUrl, HF repo detection, ZIP detection and auto-D CLI work accurately', () => {
  const gUrl = 'https://huggingface.co/lyery/test/resolve/main/G_2333333%20(6).pth?download=true';
  const expectedDUrl = 'https://huggingface.co/lyery/test/resolve/main/D_2333333%20(6).pth?download=true';

  assert.equal(inferMatchingDUrl(gUrl), expectedDUrl);
  assert.equal(inferMatchingDUrl('rvc/models/pretraineds/custom/f0G40k.pth'), 'rvc/models/pretraineds/custom/f0D40k.pth');
  assert.equal(inferMatchingDUrl('https://huggingface.co/author/pretrained'), '');
  assert.equal(inferMatchingDUrl('https://huggingface.co/author/repo/resolve/main/weights.zip'), '');

  assert.equal(isHuggingFaceRepoUrl('https://huggingface.co/author/pretrained'), true);
  assert.equal(isHuggingFaceRepoUrl(gUrl), false);
  assert.equal(isPretrainedZipUrl('https://huggingface.co/author/repo/resolve/main/weights.zip?download=true'), true);
  assert.equal(isPretrainedZipUrl(gUrl), false);

  // Auto-discovers matching D in pipeline commands when D is left blank
  const autoCmd = buildTrainPipelineCommands({
    ...DEFAULT_PROJECTS[0],
    name: 'AutoDVoice',
    customPretrained: true,
    customPretrainedG: gUrl,
    customPretrainedD: '',
  });
  assert.match(autoCmd, /curl -fL "https:\/\/huggingface\.co\/lyery\/test\/resolve\/main\/D_2333333%20\(6\)\.pth\?download=true"/);
  assert.match(autoCmd, /--d-pretrained-path "rvc\/models\/pretraineds\/custom\/D_2333333 \(6\)\.pth"/);

  // HF repo skips direct curl in shell preview & uses repo helper in notebook
  const repoCmd = buildTrainPipelineCommands({
    ...DEFAULT_PROJECTS[0],
    name: 'RepoVoice',
    customPretrained: true,
    customPretrainedG: 'https://huggingface.co/author/pretrained',
    customPretrainedD: '',
  });
  assert.doesNotMatch(repoCmd, /curl -fL "https:\/\/huggingface\.co\/author\/pretrained"/);
});

test('collectUnusedBlobUrls protects duplicate queue items and Recent Generated Samples from premature revocation', () => {
  const sharedBlob = 'blob:http://localhost:3000/shared-source-1';
  const deadConverted = 'blob:http://localhost:3000/old-converted-2';
  const savedConverted = 'blob:http://localhost:3000/still-in-saved-3';
  const staticAsset = '/assets/samples/male_sample_1.wav';

  // Removing one duplicate clip must NOT revoke sharedBlob if another clip OR saved sample references it
  const remainingQueue = [{ sourceUrl: sharedBlob, convertedUrl: '' }];
  const remainingSaved = [{ url: savedConverted }];
  const dead = collectUnusedBlobUrls(
    [sharedBlob, deadConverted, savedConverted, staticAsset],
    remainingQueue,
    remainingSaved
  );
  assert.deepEqual(dead, [deadConverted]);

  // Discarding a converted output from Recent Generated Samples leaves nothing referencing it -> revokes once
  const deadAfterClear = collectUnusedBlobUrls(
    [sharedBlob, savedConverted, savedConverted],
    [],
    []
  );
  assert.deepEqual(deadAfterClear, [sharedBlob, savedConverted]);
});

test('multi-metric logParser scores datasetMatchPercent, stabilityScore, Multi-Scale Mel, EMA, clipped grad norm, and metricBreakdown accurately', () => {
  const multiMetricLog = [
    'Using Multi-Scale Mel (512 / 1024 / 2048) | ema_decay=0.999',
    'epoch=5 | step=100 | training_speed=0:00:45 | lowest_value=24.50 (epoch 5) | mel=24.5 kl=1.45 fm=6.8 d_total=2.15 g_total=32.1 grad_norm=42.0',
    'epoch=10 | step=200 | training_speed=0:00:44 | lowest_value=17.80 (epoch 10) | mel=17.8 kl=1.10 fm=4.9 d_total=1.92 g_total=25.4 grad_norm=48.5',
    'epoch=15 | step=300 | training_speed=0:00:44 | lowest_value=13.90 (epoch 15) | mel=13.9 kl=0.88 fm=3.8 d_total=1.88 g_total=20.2 grad_norm=58.0',
  ].join('\n');

  const analysis = parseTrainingNotebookOrLog(multiMetricLog);
  assert.ok(analysis);
  assert.equal(analysis.epochsCompleted, 15);
  assert.equal(analysis.multiScaleMel, true);
  assert.equal(analysis.emaDecay, 0.999);
  assert.equal(analysis.latestGradNorm, 58);
  assert.ok(analysis.avgKlLoss != null && analysis.avgKlLoss < 1.5);
  assert.ok(analysis.avgFmLoss != null && analysis.avgFmLoss < 7);
  assert.ok(analysis.avgDiscLoss != null);
  assert.ok(analysis.avgGenLoss != null);

  const zone = analyzeTrainingZones(analysis, DEFAULT_PROJECTS[0], 'clean');
  assert.equal(zone.confidence, 'observed');
  assert.ok(zone.datasetMatchPercent != null && zone.datasetMatchPercent >= 70 && zone.datasetMatchPercent <= 99);
  assert.ok(zone.stabilityScore != null && zone.stabilityScore >= 80 && zone.stabilityScore <= 99);
  assert.ok(Array.isArray(zone.metricBreakdown) && zone.metricBreakdown.length === 8);
  assert.equal(zone.metricBreakdown[0].label, 'Multi-Scale Mel (512/1024/2048)');
  assert.equal(zone.metricBreakdown[4].label, 'EMA & Grad Norm Stability');
  assert.match(zone.metricBreakdown[4].detail, /Grad norm healthy/);
  assert.ok(Array.isArray(zone.rankedCheckpoints) && zone.rankedCheckpoints.length > 0);
  assert.equal(typeof zone.undertrainingRiskPercent, 'number');
  assert.equal(typeof zone.overtrainingRiskPercent, 'number');
});

test('raw Dual T4 batch scaling keeps per-GPU batch unsplit, outlier-trimmed ETA ignores stall spikes, and overtraining detector catches tail rebound', () => {
  const rawDual = resolvePerGpuBatchSize(8, 2);
  assert.equal(rawDual.perGpuBatchSize, 8);
  assert.equal(rawDual.totalEffectiveBatchSize, 16);
  assert.equal(rawDual.isParitySplit, false);

  const cmd = buildTrainPipelineCommands({
    ...DEFAULT_PROJECTS[0],
    name: 'DualT4Model',
    batchSize: 8,
    gpuCount: 2,
    totalEpoch: 200,
    saveEveryEpoch: 100,
  });
  assert.match(cmd, /--batch-size 8\b/);
  assert.match(cmd, /--save-every-epoch 100\b/);
  assert.match(cmd, /--total-epoch 200\b/);

  // Warmup/save stall spikes in history should be trimmed by median+MAD ETA smoothing
  const baseMorning = new Date(2026, 10, 20, 10, 0, 0).getTime();
  const cleanEta = estimateTrainingCompletion({
    currentEpoch: 11,
    totalEpoch: 111,
    batchDone: 0,
    batchTotal: 100,
    elapsedSec: 500,
    itPerSec: 2.0,
    completedEpochDurationsSec: [50, 50, 50, 50, 50, 50, 50, 50, 50, 50],
    nowMs: baseMorning,
  });
  const spikedEta = estimateTrainingCompletion({
    currentEpoch: 11,
    totalEpoch: 111,
    batchDone: 0,
    batchTotal: 100,
    elapsedSec: 800,
    itPerSec: 2.0,
    completedEpochDurationsSec: [210, 50, 50, 50, 180, 50, 50, 50, 50, 50],
    nowMs: baseMorning,
  });
  assert.ok(
    Math.abs(spikedEta.remainingSeconds - cleanEta.remainingSeconds) < 120,
    `Expected outlier-trimmed ETA near ${cleanEta.remainingSeconds}s, got ${spikedEta.remainingSeconds}s`
  );

  const overParsed = parseTrainingNotebookOrLog(SAMPLE_OVERTRAIN_LOG);
  assert.ok(overParsed);
  assert.equal(overParsed.epochsCompleted, 240);
  const overZone = analyzeTrainingZones(overParsed, { ...DEFAULT_PROJECTS[0], saveEveryEpoch: 20, totalEpoch: 240 }, 'untested');
  assert.equal(overZone.trainingVerdict, 'overtrained');
  assert.ok((overZone.overtrainingRiskPercent ?? 0) >= 50, `Expected high overtraining risk, got ${overZone.overtrainingRiskPercent}`);
  assert.ok((overZone.sweetSpotEpoch ?? 999) < 240, `Expected recommended epoch < 240, got ${overZone.sweetSpotEpoch}`);
  assert.ok(overZone.stepsPerClip !== null && overZone.stepsPerClip !== undefined && overZone.stepsPerClip > 5);
  assert.equal(overZone.rankedCheckpoints?.[0]?.epoch, overZone.sweetSpotEpoch);
});

test('v0.2.0 filename formatting, auto-index selection, filename-agnostic .pth inspection, fast ETA warmup calibration & clean-sound forgiveness work accurately', () => {
  // Clean sample filename: Model-Sample.ext, no spaces, strips epoch/step suffixes, preserves dots, collision -2/-3 suffixing
  const f1 = buildCleanSampleFilename('My Cool Voice_120e', 'British Female Speaking Test 1.wav', 'wav', []);
  assert.equal(f1, 'MyCoolVoice-BritishFemaleSpeakingTest1.wav');
  assert.doesNotMatch(f1, /\s/);
  assert.doesNotMatch(f1, /_p\d+/);
  const f2 = buildCleanSampleFilename('My Cool Voice_120e', 'British Female Speaking Test 1.wav', 'wav', [f1]);
  assert.equal(f2, 'MyCoolVoice-BritishFemaleSpeakingTest1-2.wav');
  const f3 = buildCleanSampleFilename('My Cool Voice_120e', 'British Female Speaking Test 1.wav', 'wav', [f1, f2]);
  assert.equal(f3, 'MyCoolVoice-BritishFemaleSpeakingTest1-3.wav');
  const fDot = buildCleanSampleFilename('Model.v1.5_120e_2400s', 'clip.name 1.wav', 'wav', []);
  assert.equal(fDot, 'Model.v1.5-clip.name1.wav');

  // Auto-select sole index file automatically even if filename differs
  assert.equal(autoMatchIndexPath('logs/downloads/CustomVoice.pth', ['logs/downloads/unrelated_name.index']), 'logs/downloads/unrelated_name.index');
  assert.equal(autoMatchIndexPath('', ['logs/downloads/unrelated_name.index']), 'logs/downloads/unrelated_name.index');

  // Filename-agnostic .pth binary inspector
  const badBytes = new Uint8Array([0x50, 0x4b, 0x03, 0x04, 1, 2, 3]);
  assert.equal(inspectPthFileBytes(badBytes).isValidTorchFile, false);

  const syntheticPth = new Uint8Array(2048);
  syntheticPth.set([0x50, 0x4b, 0x03, 0x04], 0); // ZIP magic (PyTorch checkpoint)
  const payload = new TextEncoder().encode('48000 enc_p.emb_phone 768 f0 120 epochs 4800 steps LegacyCore');
  syntheticPth.set(payload, 64);
  const inspected = inspectPthFileBytes(syntheticPth);
  assert.equal(inspected.isValidTorchFile, true);
  assert.equal(inspected.epochs.value, '120 epochs');
  assert.ok(inspected.epochs.confidencePercent >= 80);
  assert.equal(inspected.steps.value, '4,800 steps');
  assert.match(inspected.dataset.value, /48,000 Hz/);
  assert.equal(inspected.pretrainUsed.value, 'Legacy Core 1.5 V2');

  // Fast warmup-trimmed ETA calibration climbs quickly past 64% after Epoch 1 + 2 completed epochs
  const baseMorning = new Date(2026, 10, 20, 10, 0, 0).getTime();
  const afterTwoEpochs = estimateTrainingCompletion({
    currentEpoch: 3,
    totalEpoch: 100,
    batchDone: 30,
    batchTotal: 100,
    elapsedSec: 15,
    itPerSec: 2.0,
    completedEpochDurationsSec: [120, 50, 50], // Epoch 1 warmup=120s dropped; stable=50s
    nowMs: baseMorning,
  });
  assert.ok(afterTwoEpochs.accuracyPercent >= 66, `Expected fast ETA accuracy >= 66 after dropping warmup, got ${afterTwoEpochs.accuracyPercent}`);

  // Sound-first diagnostics: clean audio avoids false overtrained verdict when no severe explosion occurs
  const mildReboundLog = `Preprocess completed in 3.20 seconds on 00:07:10 seconds of audio.
Pitch extraction completed in 12.10 seconds (110/110 files successful).
MildVoice | epoch=20 | step=340 | training_speed=0:00:20 | lowest_value=20.100 (epoch 20 and step 340) | mel=20.10 kl=1.22 fm=5.10 d_total=2.05 g_total=25.40 grad_norm=42.0
MildVoice | epoch=80 | step=1360 | training_speed=0:00:20 | lowest_value=14.100 (epoch 80 and step 1360) | mel=14.10 kl=0.92 fm=3.80 d_total=1.92 g_total=20.20 grad_norm=36.0
MildVoice | epoch=120 | step=2040 | training_speed=0:00:20 | lowest_value=13.520 (epoch 120 and step 2040) | mel=13.52 kl=0.84 fm=3.45 d_total=1.86 g_total=19.10 grad_norm=37.5
MildVoice | epoch=160 | step=2720 | training_speed=0:00:20 | lowest_value=13.860 (epoch 120 and step 2040) | mel=13.86 kl=0.89 fm=3.62 d_total=1.74 g_total=20.10 grad_norm=54.0`;
  const mildParsed = parseTrainingNotebookOrLog(mildReboundLog);
  assert.ok(mildParsed);
  const cleanOverrideZone = analyzeTrainingZones(mildParsed, { ...DEFAULT_PROJECTS[0], saveEveryEpoch: 20, totalEpoch: 160 }, 'clean');
  assert.equal(cleanOverrideZone.trainingVerdict, 'sweet_spot');
  assert.ok((cleanOverrideZone.overtrainingRiskPercent ?? 99) <= 24);

  // Genuine severe late divergence (high rebound + unclipped grad spike) still warns
  const overParsed = parseTrainingNotebookOrLog(SAMPLE_OVERTRAIN_LOG);
  assert.ok(overParsed);
  const severeZone = analyzeTrainingZones(overParsed, { ...DEFAULT_PROJECTS[0], saveEveryEpoch: 20, totalEpoch: 240 }, 'clean');
  assert.equal(severeZone.trainingVerdict, 'overtrained');

  // Missing grad_norm + clean feedback does NOT trigger false severeLateBreak
  const noGradReboundLog = mildReboundLog.replace(/\s*\|\s*grad_norm=[\d.]+/g, '');
  const noGradParsed = parseTrainingNotebookOrLog(noGradReboundLog);
  assert.ok(noGradParsed);
  const noGradCleanZone = analyzeTrainingZones(noGradParsed, { ...DEFAULT_PROJECTS[0], saveEveryEpoch: 20, totalEpoch: 160 }, 'clean');
  assert.equal(noGradCleanZone.trainingVerdict, 'sweet_spot');

  // Early epochs before saveEveryEpoch still produce at least one ranked checkpoint
  const earlyLog = `EarlyVoice | epoch=2 | step=40 | training_speed=0:00:10 | lowest_value=24.100 (epoch 2 and step 40) | mel=24.10 kl=1.40`;
  const earlyParsed = parseTrainingNotebookOrLog(earlyLog);
  assert.ok(earlyParsed);
  const earlyZone = analyzeTrainingZones(earlyParsed, { ...DEFAULT_PROJECTS[0], saveEveryEpoch: 10, totalEpoch: 100 }, 'untested');
  assert.ok(earlyZone.rankedCheckpoints && earlyZone.rankedCheckpoints.length >= 1);
});

test('2h+ dataset ETA calibrates past warmup inside epoch 1 and includes save pauses', () => {
  // Long dataset (~2+ hours: 360 batches/epoch): calibrates past warmup inside Epoch 1 itself & includes save pauses
  const baseMorning = new Date(2026, 10, 20, 10, 0, 0).getTime();
  const longDatasetEp1 = estimateTrainingCompletion({
    currentEpoch: 1,
    totalEpoch: 100,
    batchDone: 200,
    batchTotal: 360,
    elapsedSec: 165,
    itPerSec: 1.5,
    saveEveryEpoch: 10,
    nowMs: baseMorning,
  });
  assert.ok(
    longDatasetEp1.accuracyPercent >= 62,
    `Expected 2h+ dataset intra-epoch post-warmup accuracy >= 62%, got ${longDatasetEp1.accuracyPercent}%`
  );
  // 160 remaining batches / 1.5 = 107s + 99 epochs * ~240s + 9 save pauses * 4s
  assert.ok(
    longDatasetEp1.remainingSeconds >= 23000 && longDatasetEp1.remainingSeconds <= 25500,
    `Expected realistic multi-hour ETA (~24000s), got ${longDatasetEp1.remainingSeconds}s`
  );
});

test('Proposed Pitch F0 estimator works accurately', () => {
  // Proposed pitch helper math
  assert.ok(Math.abs(computeProposedPitchSemitones(110, 155) - 5.9) <= 0.2);
  assert.ok(Math.abs(computeProposedPitchSemitones(220, 155) - (-6.1)) <= 0.2);

  // Pure F0 estimator on synthetic 110 Hz male vocal tone -> ~+5.9 st toward 155 Hz
  const sr = 16000;
  const maleBuf = new Float32Array(sr * 1.5);
  for (let i = 0; i < maleBuf.length; i++) {
    maleBuf[i] = 0.35 * Math.sin((2 * Math.PI * 110 * i) / sr);
  }
  const maleEst = estimateProposedPitch(maleBuf, sr, 155);
  assert.ok(maleEst);
  assert.ok(Math.abs(maleEst.detectedHz - 110) <= 3, `Expected ~110Hz, got ${maleEst.detectedHz}`);
  assert.ok(maleEst.recommendedSemitones >= 5.5 && maleEst.recommendedSemitones <= 6.3);

  // Synthetic 220 Hz female vocal tone -> ~-6.1 st toward 155 Hz
  const femaleBuf = new Float32Array(sr * 1.5);
  for (let i = 0; i < femaleBuf.length; i++) {
    femaleBuf[i] = 0.35 * Math.sin((2 * Math.PI * 220 * i) / sr);
  }
  const femaleEst = estimateProposedPitch(femaleBuf, sr, 155);
  assert.ok(femaleEst);
  assert.ok(Math.abs(femaleEst.detectedHz - 220) <= 5, `Expected ~220Hz, got ${femaleEst.detectedHz}`);
  assert.ok(femaleEst.recommendedSemitones <= -5.7 && femaleEst.recommendedSemitones >= -6.5);

  // Silent signal returns null
  assert.equal(estimateProposedPitch(new Float32Array(sr), sr, 155), null);
});

test('trimLeadingSilenceChannels strips abnormally long leading dead air (>180 ms) while keeping 40 ms pre-speech cushion', () => {
  const sr = 16000;
  // 800 ms leading dead silence followed by 500 ms vocal tone
  const silenceSamples = Math.round(sr * 0.8);
  const voiceSamples = Math.round(sr * 0.5);
  const buf = new Float32Array(silenceSamples + voiceSamples);
  for (let i = 0; i < voiceSamples; i++) {
    buf[silenceSamples + i] = 0.4 * Math.sin((2 * Math.PI * 210 * i) / sr);
  }
  const { channels: trimmed, trimmedMs } = trimLeadingSilenceChannels([buf], sr);
  assert.ok(trimmedMs >= 700 && trimmedMs <= 780, `Expected ~760ms trimmed, got ${trimmedMs}ms`);
  assert.ok(trimmed[0].length < buf.length);
  // Keep 40ms cushion (at ~640 samples) + 500ms voice (~8000 samples)
  assert.ok(trimmed[0].length >= voiceSamples + Math.round(sr * 0.03));

  // Short 100 ms silence should NOT be trimmed
  const shortSil = new Float32Array(Math.round(sr * 0.1) + voiceSamples);
  for (let i = 0; i < voiceSamples; i++) {
    shortSil[Math.round(sr * 0.1) + i] = 0.4 * Math.sin((2 * Math.PI * 210 * i) / sr);
  }
  const shortRes = trimLeadingSilenceChannels([shortSil], sr);
  assert.equal(shortRes.trimmedMs, 0);
  assert.equal(shortRes.channels[0].length, shortSil.length);
});

test('shipped Kaggle notebook and WebUI files are plain, Kaggle-safe and in sync', () => {
  const root = process.cwd();
  const read = (rel: string) => fs.readFileSync(path.join(root, rel), 'utf8');
  const nbText = read('NoRegretsRVC_Kaggle.ipynb');
  assert.equal(read('assets/NoRegretsRVC_Kaggle.ipynb'), nbText);
  assert.equal(read('public/NoRegretsRVC_Kaggle.ipynb'), nbText);
  const nb = JSON.parse(nbText);
  const code = nb.cells.filter((c: { cell_type: string }) => c.cell_type === 'code').map((c: { source: string[] }) => c.source.join(''));
  assert.equal(code.length, 2);
  const [setup, launch] = code;
  assert.match(setup, /GRADIO_VERSION = "6\.33\.0"/);
  assert.match(setup, /"--override"/);
  assert.match(setup, /applio_ref = "3\.7\.2"/);
  assert.match(launch, /Tunnel = "Gradio Share"/);
  assert.match(launch, /"GRADIO_SERVER_NAME": "127\.0\.0\.1"/);
  assert.match(launch, /"NR_KAGGLE_SUPERVISOR": "1"/);
  assert.doesNotMatch(launch, /Kaggle Inline|APPLIO_AUTH|app_pass|token_urlsafe/);

  const app = read('app.py');
  const theme = read('gradio_theme.py');
  const turbo = read('noregrets_turbo.py');
  for (const text of [nbText, app, theme, turbo]) {
    assert.doesNotMatch(text, /base64|b64decode|cloudflared/);
    assert.doesNotMatch(text, /\u2014/);
  }
  assert.match(app, /CRIMSON_CSS/);
  assert.match(theme, /def build_crimson_theme/);
  assert.match(turbo, /def apply\(/);
  assert.match(app, new RegExp(`APP_VERSION = "${APP_VERSION.replace(/\./g, '\\.')}"`));
  const rev = (text: string) => text.match(/NR_BUILD_REV = (\d+)/)?.[1];
  assert.ok(rev(app));
  assert.equal(rev(theme), rev(app));
  assert.equal(rev(turbo), rev(app));
  assert.doesNotMatch(app, /\bauth\s*=|import streamlit/);

  assert.match(app, /def _nrd_read_event_file\(/);
  assert.match(app, /def _nrd_profile_dataset\(/);
  assert.match(app, /nr_diag_feedback\.json/);
  assert.match(app, /# __NRD_ENGINE_END__/);
});

test('shipped Lightning AI notebook is plain, persistent and matches the WebUI', () => {
  const root = process.cwd();
  const read = (rel: string) => fs.readFileSync(path.join(root, rel), 'utf8');
  const nbText = read('NoRegretsRVC_LightningAI.ipynb');
  assert.equal(read('assets/NoRegretsRVC_LightningAI.ipynb'), nbText);
  assert.equal(read('public/NoRegretsRVC_LightningAI.ipynb'), nbText);
  assert.doesNotMatch(nbText, /base64|b64decode|cloudflared|\/kaggle\//);
  assert.doesNotMatch(nbText, /\u2014/);
  const nb = JSON.parse(nbText);
  const code = nb.cells.filter((c: { cell_type: string }) => c.cell_type === 'code').map((c: { source: string[] }) => c.source.join(''));
  assert.equal(code.length, 2);
  const [setup, launch] = code;
  assert.match(setup, /GRADIO_VERSION = "6\.33\.0"/);
  assert.match(setup, /"--override"/);
  assert.match(setup, /applio_ref = "3\.7\.2"/);
  assert.match(setup, /\/teamspace\/studios\/this_studio/);
  assert.match(setup, /"UV_PYTHON_INSTALL_DIR"/);
  assert.match(setup, /is not a NoRegretsRVC install/);
  assert.match(launch, /Tunnel = "Lightning Port"/);
  assert.match(launch, /"NR_SUPERVISOR": "1"/);
  assert.match(launch, /"NR_PLATFORM": "lightning"/);
  assert.match(launch, /"NR_HOST_PYTHON": host_python/);
  assert.match(launch, /add_ports\(/);
  assert.doesNotMatch(launch, /APPLIO_AUTH|app_pass|token_urlsafe|NR_KAGGLE_SUPERVISOR/);
  assert.match(setup, /repo_dir = work_dir \/ "NoRegretsRVC_app"/);
  assert.match(launch, /repo_dir = work_dir \/ "NoRegretsRVC_app"/);

  const app = read('app.py');
  assert.match(app, /def _detect_platform\(/);
  assert.match(app, /NR_SUPERVISOR/);
  assert.match(app, /NR_HOST_PYTHON/);
  assert.match(app, /nr_studio_off_due\.json/);
  assert.match(app, /Studio\(\)\.stop\(\)/);
});
