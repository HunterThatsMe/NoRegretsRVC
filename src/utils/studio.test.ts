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
  validateForkConfig,
} from './rvcTuning.ts';
import { createTranslator, resolveLocale } from './i18n.ts';
import { analyzeTrainingZones, parseTrainingNotebookOrLog } from './logParser.ts';
import { generateForkBundle, generateTurboTrainerPython } from './forkGenerator.ts';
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
  assert.equal(APP_VERSION, '0.4.0');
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
  assert.equal(def.loudnessNorm, true);
  assert.equal(def.loudnessTargetLufs, -23);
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

test('buildTrainPipelineCommands emits truncate silence & loudness flags when toggled on', () => {
  const withToggles = {
    ...DEFAULT_PROJECTS[0],
    name: 'TestVoice',
    datasetPath: '/kaggle/input/datasets/user/ds',
    truncateSilenceEnabled: true,
    silenceDurationMs: 450,
    loudnessNorm: true,
  };
  const trainCmd = buildTrainPipelineCommands(withToggles);
  assert.match(trainCmd, /--truncate_silence True --silence_duration_ms 450/);
  assert.match(trainCmd, /--process_effects True --loudness_target -23/);
  assert.match(trainCmd, /--fp16 True/);
  const fp32Cmd = buildTrainPipelineCommands({ ...withToggles, fp16: false });
  assert.match(fp32Cmd, /--fp16 False/);

  const noDatasetCmd = buildTrainPipelineCommands({
    ...DEFAULT_PROJECTS[0],
    name: 'TestVoice',
    datasetPath: '',
  });
  assert.match(noDatasetCmd, /--dataset_path "<NO_DATASET_PATH_SET>"/);
  assert.doesNotMatch(noDatasetCmd, /your-username/);

  const inferCmd = buildInferCliCommand(DEFAULT_STUDIO_STATE.convertAudio);
  assert.match(inferCmd, /python core\.py infer/);
  assert.match(inferCmd, /--sid 0 --f0_method rmvpe --embedder_model contentvec/);
  assert.match(inferCmd, /--protect 0\.5 --volume_envelope 1/);
  assert.match(inferCmd, /--proposed_pitch False/);

  const enhancedInferCmd = buildInferCliCommand({
    ...DEFAULT_STUDIO_STATE.convertAudio,
    proposedPitch: true,
    noiseReduction: true,
    noiseReductionStrength: 18,
    formantShiftEnabled: true,
    formantQuefrency: 1.5,
    formantTimbre: 1.2,
  });
  assert.match(enhancedInferCmd, /--proposed_pitch True/);
  assert.match(enhancedInferCmd, /--clean_audio True --clean_strength 18/);
  assert.match(enhancedInferCmd, /--formant_shifting True --formant_qfrency 1\.5 --formant_timbre 1\.2/);

  const blendCmd = buildBlendCliCommand(DEFAULT_STUDIO_STATE.blender);
  assert.match(blendCmd, /python core\.py model_blend/);
});

test('validateForkConfig catches missing Horizon ID and invalid customRepoUrl', () => {
  const issues = validateForkConfig({
    ...DEFAULT_STUDIO_STATE.forkConfig,
    tunnelMode: 'Horizon',
    horizonId: '',
    customRepoUrl: 'not-a-github-url',
  });
  assert.ok(issues.some((i) => i.field === 'horizonId' && i.severity === 'warning'));
  assert.ok(issues.some((i) => i.field === 'customRepoUrl' && i.severity === 'warning'));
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

test('generateForkBundle produces locked NoRegretsRVC Gradio WebUI (app.py + gradio_theme.py), turbo trainer, Samples & Models tabs, and ZIP archive', () => {
  const files = generateForkBundle(
    DEFAULT_STUDIO_STATE.forkConfig,
    DEFAULT_PROJECTS[0],
    DEFAULT_STUDIO_STATE.downloadManifest
  );
  assert.equal(files.length, 5);
  const nbFile = files.find((f) => f.id === 'notebook');
  assert.ok(nbFile);
  const parsedNb = JSON.parse(nbFile.content);
  assert.equal(parsedNb.nbformat, 4);
  assert.match(nbFile.content, /noregrets_turbo\.py/);
  assert.match(nbFile.content, /gradio>=4\.44\.0/);
  assert.match(nbFile.content, /edge-tts/);
  assert.match(nbFile.content, /app\.py/);
  assert.match(nbFile.content, /gradio_theme\.py/);
  assert.match(nbFile.content, /NoRegretsRVC Live Monitor/);
  assert.match(nbFile.content, /Lowest Loss/);
  assert.match(nbFile.content, /deque\(maxlen=25\)/);
  const cell1Py = parsedNb.cells[2].source.join('');
  const cell2Py = parsedNb.cells[4].source.join('');
  assert.match(cell2Py, /app_cmd = \[py_exec, "-u", "app\.py"\]/);
  assert.match(cell1Py, /_cfg_d\["precision"\] = "fp16"/);
  assert.match(cell1Py, /_cfg_d\["discord_presence"\] = False/);
  assert.doesNotMatch(nbFile.content, /streamlit|stcore|_install_static_retry_sw/i);
  assert.doesNotMatch(nbFile.content, /core_backup\.py/);
  assert.doesNotMatch(nbFile.content, /filebrowser/i);
  assert.doesNotMatch(nbFile.content, /hf_token/);

  const turboFile = files.find((f) => f.id === 'turbo-py');
  assert.ok(turboFile);
  assert.match(turboFile.content, /NR_BUILD_REV = 2026120601/);
  assert.match(turboFile.content, /cudnn\.benchmark = True/);
  assert.match(turboFile.content, /kwargs\["foreach"\] = True/);
  assert.doesNotMatch(turboFile.content, /fused=True/);
  assert.match(turboFile.content, /NR_DDP_LR_SCALE/);
  assert.match(turboFile.content, /destroy_process_group/);
  assert.match(turboFile.content, /gradient_as_bucket_view/);
  assert.match(turboFile.content, /_MIN_SYSTEM_FREE_RAM_BYTES/);
  assert.doesNotMatch(turboFile.content, /allow_tf32/);

  const turboDisabledFiles = generateForkBundle(
    { ...DEFAULT_STUDIO_STATE.forkConfig, turboTraining: false },
    DEFAULT_PROJECTS[0],
    DEFAULT_STUDIO_STATE.downloadManifest
  );
  const disabledNb = turboDisabledFiles.find((f) => f.id === 'notebook');
  assert.ok(disabledNb);
  assert.doesNotMatch(disabledNb.content, /noregrets_turbo\.apply\(\)/);

  const turboPy = generateTurboTrainerPython();
  assert.match(turboPy, /def apply\(\) -> None:/);

  const themeFile = files.find((f) => f.id === 'theme-py');
  assert.ok(themeFile);
  assert.equal(themeFile.zipPath, 'gradio_theme.py');
  assert.match(themeFile.content, /NR_BUILD_REV = 2026120601/);
  assert.match(themeFile.content, /def build_crimson_theme\(\)/);
  assert.match(themeFile.content, /CRIMSON_CSS = """/);
  assert.match(themeFile.content, /#E51923/);
  assert.match(themeFile.content, /#100506/);
  assert.match(themeFile.content, /#160709/);
  assert.match(themeFile.content, /@keyframes nrPanelFade/);
  assert.match(themeFile.content, /overflow-anchor:\s*none\s*!important/);

  const appFile = files.find((f) => f.id === 'app-py');
  assert.ok(appFile);
  assert.equal(appFile.zipPath, 'app.py');
  assert.match(appFile.content, /import gradio as gr/);
  assert.match(appFile.content, /from gradio_theme import CRIMSON_CSS, build_crimson_theme/);
  assert.match(appFile.content, /gr\.Blocks\(/);
  assert.match(appFile.content, /nr-topbar/);
  assert.match(appFile.content, /nr-panel-wrap/);
  assert.match(appFile.content, /_gr_tab\(_tr\("Samples"\), "tab_samples"\)/);
  assert.match(appFile.content, /_gr_tab\(_tr\("Free Samples"\), "tab_free_samples"\)/);
  assert.match(appFile.content, /_gr_tab\(_tr\("Models"\), "tab_models"\)/);
  assert.match(appFile.content, /_gr_tab\(_tr\("Diagnostics"\), "tab_diagnostics"\)/);
  assert.match(appFile.content, /_gr_tab\(_tr\("Voice Blender"\), "tab_voice_blender"\)/);
  assert.match(appFile.content, /_gr_tab\(_tr\("TTS"\), "tab_tts"\)/);
  assert.match(appFile.content, /_gr_tab\(_tr\("Settings"\), "tab_settings"\)/);
  assert.doesNotMatch(appFile.content, /import streamlit|@st\.cache_data|@st\.fragment|st\.rerun/);
  assert.doesNotMatch(appFile.content, /"tab_extra"|"tab_tensorboard"/);
  assert.doesNotMatch(appFile.content, /none_strict/);
  assert.match(appFile.content, /nr_main_tabs/);
  assert.match(appFile.content, /"System Auto"/);
  assert.match(appFile.content, /def _resolve_lang\(/);
  assert.match(appFile.content, /\("ar_SA", "Arabic/);
  assert.match(appFile.content, /Download Pretrained Weights/);
  assert.match(appFile.content, /Verifies your installed NoRegretsRVC build/);
  assert.match(appFile.content, /nr_precision_initialized/);
  assert.match(appFile.content, /label="Silent Training Files", value=0/);
  assert.match(appFile.content, /label="Batch Size"/);
  assert.match(appFile.content, /label="Save Every Epoch"/);
  assert.match(appFile.content, /label="Total Epoch"/);
  assert.match(appFile.content, /label="Truncate Silence", value=False/);
  assert.match(appFile.content, /label="Loudness Norm \(-23 LUFS, On by default\)", value=True/);
  assert.match(appFile.content, /\("en_US", "English"\)/);
  assert.match(appFile.content, /start_new_session=True/);
  assert.match(appFile.content, /"nr_model_name": ""/);
  assert.doesNotMatch(themeFile.content, /backdrop-filter:\s*blur/i);
  assert.match(appFile.content, /def _start_core_task_bg/);
  assert.match(appFile.content, /def _poll_core_tasks/);
  assert.match(appFile.content, /✔ Preprocess complete!/);
  assert.match(appFile.content, /✔ Feature extraction complete!/);
  assert.match(appFile.content, /✔ Index generation complete!/);
  assert.match(appFile.content, /✔ Training complete!/);
  assert.match(appFile.content, /Best Epoch Analyzer/);
  assert.match(appFile.content, /Waiting for Training Data/);
  assert.match(appFile.content, /python core\.py infer/);
  assert.match(appFile.content, /Load All 12 in Samples/);
  assert.match(appFile.content, /Download All 12 \(\.zip\)/);
  assert.match(appFile.content, /FP16 is enabled by default for faster Kaggle T4 training/);
  assert.match(appFile.content, /\.args\.json/);
  assert.match(appFile.content, /def _start_pretrain_download_bg/);
  assert.match(appFile.content, /Pretrained download complete!/);
  assert.match(appFile.content, /gr\.Timer\(1\.5/);
  assert.match(appFile.content, /demo\.queue\(/);
  assert.match(appFile.content, /demo\.launch\(/);
  assert.match(appFile.content, /"Pitch & Settings"/);
  assert.match(appFile.content, /"Convert & Output"/);
  assert.match(appFile.content, /"Clip Pitch Override \(Semitones\)"/);
  assert.match(appFile.content, /"Override pitch, index, model & advanced \(optional\)"/);
  assert.match(appFile.content, /"View Generated core\.py CLI Command"/);
  assert.match(nbFile.content, /NameError:/);
  assert.match(nbFile.content, /GRADIO_SERVER_NAME/);
  assert.match(nbFile.content, /GRADIO_SERVER_PORT/);
  assert.match(nbFile.content, /NR_GRADIO_SHARE/);
  assert.match(nbFile.content, /⏳ Downloading pretrained/);

  // Performance & bugfix assertions
  assert.doesNotMatch(themeFile.content, /background-attachment:\s*fixed/i);
  assert.match(appFile.content, /def _next_clip_id\(/);
  assert.match(appFile.content, /def _read_tail_text\(/);
  assert.match(appFile.content, /os\.walk\(str\(base\),\s*followlinks=True\)/);

  const zipBytes = buildZipArchive(files.map((f) => ({ path: f.zipPath, content: f.content })));
  assert.equal(zipBytes[0], 0x50);
  assert.equal(zipBytes[1], 0x4b);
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
  assert.match(cmd, /--custom_pretrained True --g_pretrained_path "rvc\/models\/pretraineds\/custom\/G_2333333 \(6\)\.pth" --d_pretrained_path "rvc\/models\/pretraineds\/custom\/D_2333333 \(6\)\.pth"/);

  const bundle = generateForkBundle(
    DEFAULT_STUDIO_STATE.forkConfig,
    {
      ...DEFAULT_PROJECTS[0],
      customPretrained: true,
      customPretrainedG: gUrl,
      customPretrainedD: dUrl,
    },
    DEFAULT_STUDIO_STATE.downloadManifest
  );
  const nb = bundle.find((f) => f.id === 'notebook');
  assert.ok(nb);
  assert.match(nb.content, /custom_pretrain_dir/);
  assert.match(nb.content, /G_2333333%20\(6\)\.pth\?download=true/);
  assert.match(nb.content, /D_2333333%20\(6\)\.pth\?download=true/);
});

test('inferMatchingDUrl, HF repo detection, ZIP detection, auto-D CLI & Gradio crimson scrollbar CSS work accurately', () => {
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
  assert.match(autoCmd, /--d_pretrained_path "rvc\/models\/pretraineds\/custom\/D_2333333 \(6\)\.pth"/);

  // HF repo skips direct curl in shell preview & uses repo helper in notebook
  const repoCmd = buildTrainPipelineCommands({
    ...DEFAULT_PROJECTS[0],
    name: 'RepoVoice',
    customPretrained: true,
    customPretrainedG: 'https://huggingface.co/author/pretrained',
    customPretrainedD: '',
  });
  assert.doesNotMatch(repoCmd, /curl -fL "https:\/\/huggingface\.co\/author\/pretrained"/);

  const bundle = generateForkBundle(
    DEFAULT_STUDIO_STATE.forkConfig,
    {
      ...DEFAULT_PROJECTS[0],
      customPretrained: true,
      customPretrainedG: gUrl,
      customPretrainedD: '',
    },
    DEFAULT_STUDIO_STATE.downloadManifest
  );
  const nb = bundle.find((f) => f.id === 'notebook');
  assert.ok(nb);
  assert.match(nb.content, /_download_hf_repo_pretrains/);
  assert.match(nb.content, /zipfile\.ZipFile/);
  assert.match(nb.content, /D_2333333%20\(6\)\.pth\?download=true/);

  const themePy = bundle.find((f) => f.id === 'theme-py');
  assert.ok(themePy);
  assert.match(themePy.content, /scrollbar-color:\s*#e51923\s+#100506/i);
  assert.match(themePy.content, /::-webkit-scrollbar-thumb/);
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
  assert.match(cmd, /--batch_size 8\b/);
  assert.match(cmd, /--save_every_epoch 100\b/);
  assert.match(cmd, /--total_epoch 200\b/);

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

test('generated Gradio WebUI, noregrets_turbo.py, and notebook include all backend fixes and Legacy Core 1.5 V2 defaults', () => {
  assert.equal(LEGACY_CORE_PRETRAIN_NAME, 'Legacy Core 1.5 V2');
  assert.match(LEGACY_CORE_PRETRAIN_G, /G_LegacyCore1\.5v2\.pth/);
  assert.match(LEGACY_CORE_PRETRAIN_D, /D_LegacyCore1\.5v2\.pth/);

  const bundle = generateForkBundle(
    DEFAULT_STUDIO_STATE.forkConfig,
    DEFAULT_PROJECTS[0],
    DEFAULT_STUDIO_STATE.downloadManifest
  );
  const appFile = bundle.find((f) => f.id === 'app-py');
  const nbFile = bundle.find((f) => f.id === 'notebook');
  const turboFile = bundle.find((f) => f.id === 'turbo-py');
  assert.ok(appFile && nbFile && turboFile);

  // Gradio WebUI checks
  assert.match(appFile.content, /Lossless Turbo Training/);
  assert.match(appFile.content, /NR_TURBO_ENABLED/);
  assert.match(appFile.content, /Dual T4 Effective:/);
  assert.match(appFile.content, /Raw 2x per-GPU batch/);
  assert.doesNotMatch(appFile.content, /1-GPU Applio Batch Parity/);
  assert.doesNotMatch(appFile.content, /nr_batch_parity/);
  assert.match(appFile.content, /Legacy Core 1\.5 V2/);
  assert.match(appFile.content, /G_LegacyCore1\.5v2\.pth/);
  assert.match(appFile.content, /D_LegacyCore1\.5v2\.pth/);
  assert.match(appFile.content, /ETA Accuracy:/);
  assert.match(appFile.content, /fin_ms/);
  assert.doesNotMatch(appFile.content, /window\.parent\.document/);
  assert.doesNotMatch(appFile.content, /Default 1-Click Pretrain/);
  assert.match(appFile.content, /0 completed epochs/);
  assert.match(appFile.content, /No dataset detected yet/);
  assert.match(appFile.content, /-23 LUFS, On by default/);
  assert.match(appFile.content, /tr_loud_norm = gr\.Checkbox\(label="Loudness Norm \(-23 LUFS, On by default\)", value=True\)/);
  assert.doesNotMatch(appFile.content, /"nr_dataset_path":\s*"\/kaggle\/input/);
  assert.match(appFile.content, /Dataset audio profile \(measured from your sliced clips\)/);
  assert.doesNotMatch(appFile.content, /Dataset Similarity Fit/);
  assert.match(appFile.content, /Apply WebUI Update & Restart/);
  assert.match(appFile.content, /Restart NoRegretsRVC/);
  assert.doesNotMatch(appFile.content, /Restart Applio/);
  assert.match(appFile.content, /nr-badge-img/);
  assert.match(appFile.content, /def _collapse_cr_text/);
  assert.match(appFile.content, /NR_STATE_DIR = Path\(now_dir\) \/ "\.nr_state"/);
  assert.doesNotMatch(appFile.content, /LOGS_DIR \/ "\.nr_/);
  assert.match(appFile.content, /def _resolve_pretrain_path/);
  assert.match(appFile.content, /SimpleNamespace/);
  assert.match(appFile.content, /Voice Similarity \(Index Rate\)/);
  assert.match(appFile.content, /Follow Step 3 Defaults/);
  assert.match(appFile.content, /Load in Samples/);
  assert.match(appFile.content, /Recommended Best Epoch/);
  assert.match(appFile.content, /Instability Onset/);
  assert.doesNotMatch(appFile.content, /Undertrained Risk|Overtrained Risk/);

  // noregrets_turbo.py sync exported weight save fix + EMA + Multi-Scale Mel + FAISS nprobe + -23 LUFS (no grad clipping)
  assert.match(turboFile.content, /NR_TURBO_ENABLED/);
  assert.match(turboFile.content, /WORLD_SIZE/);
  assert.match(turboFile.content, /def flush_saves/);
  assert.match(turboFile.content, /fname\.startswith\(\("G_", "D_"\)\)/);
  assert.match(turboFile.content, /def _patch_loudness_target/);
  assert.match(turboFile.content, /-23\.0/);
  assert.match(turboFile.content, /def _patch_multiscale_mel/);
  assert.match(turboFile.content, /512, 1024, 2048/);
  assert.match(turboFile.content, /def _patch_faiss_nprobe/);
  assert.doesNotMatch(turboFile.content, /clip_grad_norm_|NR_GRAD_CLIP_MAX/);
  assert.doesNotMatch(appFile.content, /NR_GRAD_CLIP_MAX/);
  assert.match(turboFile.content, /nprobe/);
  assert.match(turboFile.content, /def _patch_generator_ema/);

  // Kaggle Notebook Cell 1 & Cell 2 checks (.nr_state, saved_epochs fix, dismissible error card, empty dataset path)
  assert.match(nbFile.content, /raw\.githubusercontent\.com\/HunterThatsMe\/NoRegretsRVC\/main/);
  assert.match(nbFile.content, /display_id=\\"nr_live_monitor\\"/);
  assert.match(nbFile.content, /color:#E51923/);
  assert.match(nbFile.content, /background:#E51923/);
  assert.doesNotMatch(nbFile.content, /🟥|⬛/);
  assert.doesNotMatch(nbFile.content, /Dataset Path.*your-username/);
  assert.match(nbFile.content, /\(saved\)/);
  assert.match(nbFile.content, /saved_epochs/);
  assert.doesNotMatch(nbFile.content, /save_pending/);
  assert.match(nbFile.content, /nr-err-box/);
  assert.match(nbFile.content, /nr_err_dis/);
  assert.match(nbFile.content, /Dismiss errors/);
  assert.match(nbFile.content, /\.nr_state/);
  assert.match(nbFile.content, /Training Stopped/);
  assert.match(nbFile.content, /Training Resumed/);
  assert.match(nbFile.content, /Training Complete/);
  assert.match(nbFile.content, /Idle — waiting for next epoch batches\.\.\./);
  assert.match(nbFile.content, /_free_port_6969/);
  assert.match(nbFile.content, /_pick_py/);

  // Hardening checks
  assert.match(appFile.content, /def _nrd_load_scalars/);
  assert.match(appFile.content, /@_ttl_cache\(300\)\ndef _gpu_info_lines/);
  assert.match(appFile.content, /noregrets_turbo\.flush_saves\(\)/);
  assert.match(appFile.content, /extract_model/);
  assert.match(appFile.content, /raw\.githubusercontent\.com\/HunterThatsMe\/NoRegretsRVC\/main/);
  assert.match(nbFile.content, /def _valid_overlay_text/);
  assert.match(nbFile.content, /_overlay_targets/);
  assert.doesNotMatch(nbFile.content, /base64\.b64decode/);
  assert.doesNotMatch(nbFile.content, /cloudflared/);
  assert.doesNotMatch(nbFile.content, /trycloudflare\.com/);
  assert.doesNotMatch(nbFile.content, /0\.0\.0\.0/);
  assert.doesNotMatch(nbFile.content, /data:image\/gif;base64/);
  assert.match(nbFile.content, /127\.0\.0\.1/);
  assert.match(nbFile.content, /Gradio Share \(gradio\.live\)/);
  assert.match(nbFile.content, /Localtunnel/);
  assert.match(nbFile.content, /Ngrok/);
  assert.match(nbFile.content, /_lt_watchdog/);
  assert.match(nbFile.content, /_fetch_public_ipv4/);
  assert.match(nbFile.content, /monitor_lock/);
  assert.match(appFile.content, /webui-lt\.log/);
  assert.match(appFile.content, /def _estimate_proposed_pitch/);
  assert.match(appFile.content, /Proposed Pitch/);

  // Pretrain download NameError regression checks
  assert.doesNotMatch(appFile.content, /\bLEGACY_CORE_PRETRAIN_G\b/);
  assert.doesNotMatch(appFile.content, /\bLEGACY_CORE_PRETRAIN_D\b/);
  assert.match(appFile.content, /LEGACY_CORE_G_URL =/);
  assert.match(appFile.content, /LEGACY_CORE_D_URL =/);
  assert.match(appFile.content, /def _dl_url/);
  assert.match(appFile.content, /def _is_d_file/);

  // Release & update hardening checks
  assert.match(appFile.content, /Update available!/);
  assert.match(appFile.content, /releases\/latest/);
  assert.match(appFile.content, /NR_KAGGLE_SUPERVISOR/);
  const parsedNb2 = JSON.parse(nbFile.content);
  const cell1Py2 = parsedNb2.cells[2].source.join('');
  const cell2Py2 = parsedNb2.cells[4].source.join('');
  assert.match(cell2Py2, /"NR_KAGGLE_SUPERVISOR": "1"/);
  assert.match(cell2Py2, /def _wait_port_6969_free/);
  assert.match(cell2Py2, /legacy_restart_flag_p = repo_dir \/ "logs" \/ "\.nr_restart_webui"/);
  assert.match(cell2Py2, /app\.py\.bak/);
  assert.match(cell2Py2, /gradio_theme\.py\.bak/);

  // Release feature checks
  assert.doesNotMatch(appFile.content, /MRF HiFi-GAN/);
  assert.doesNotMatch(cell2Py2, /Local UI URL/);
  assert.match(cell2Py2, /#FACC15/);
  assert.match(cell2Py2, /Copy Errors/);
  assert.match(cell2Py2, /TRANSFORMERS_NO_TORCHVISION/);
  assert.match(cell1Py2, /_repair_torch_asset/);
  assert.match(appFile.content, /ESTIMATED FINISH TIME/);
  assert.match(appFile.content, /Completed \{completed_ep\}\/\{tot_ep_cur\}/);
  assert.match(appFile.content, /def _inspect_pth_model/);
  assert.match(appFile.content, /def _clean_sample_filename/);
  assert.match(appFile.content, /def _polish_inferred_audio/);
  assert.match(appFile.content, /def _ensure_valid_predictors_and_model/);
  assert.match(appFile.content, /en-GB-RyanNeural/);
  assert.match(appFile.content, /en-GB-SoniaNeural/);

  // Bug audit regression checks
  assert.doesNotMatch(appFile.content, /ok_p\s*,\s*why_p\s*=\s*_is_valid_torch_file/);
  assert.match(appFile.content, /if not _is_valid_torch_file\(dst,\s*min_bytes=1024\):/);
  assert.match(cell2Py2, /if "⏳ Starting training" in line:[\s\S]{0,200}last_completed_epoch = 0/);
  assert.match(appFile.content, /from scipy\.signal import lfilter/);
  assert.match(appFile.content, /\.nr_polish_/);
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

test('calmed breath-preserving audio polish, Models-tab Inspector, auto-stop hide behavior & 2h+ dataset ETA work cleanly', () => {
  const bundle = generateForkBundle(
    DEFAULT_STUDIO_STATE.forkConfig,
    DEFAULT_PROJECTS[0],
    DEFAULT_STUDIO_STATE.downloadManifest
  );
  const appFile = bundle.find((f) => f.id === 'app-py');
  const nbFile = bundle.find((f) => f.id === 'notebook');
  assert.ok(appFile && nbFile);

  // Calmed pause-grunt-only polish: gentle 35Hz subsonic + <90Hz near-silence filter, zero soft-knee breath suppression
  const polishSlice = appFile.content.slice(
    appFile.content.indexOf('def _polish_inferred_audio'),
    appFile.content.indexOf('def _clean_file_token')
  );
  assert.match(polishSlice, /35\.0/);
  assert.match(polishSlice, /90\.0/);
  assert.match(polishSlice, /0\.045/);
  assert.match(polishSlice, /0\.35 \+ 0\.65/);
  assert.doesNotMatch(polishSlice, /180\.0/);
  assert.doesNotMatch(polishSlice, /0\.891/);

  // Model Inspector moved to Tab 2 (Models) and removed from Tab 3 (Samples) Step 1
  const modelsTabSlice = appFile.content.slice(
    appFile.content.indexOf('# TAB 2: MODELS'),
    appFile.content.indexOf('# TAB 3: SAMPLES')
  );
  const samplesStep1Slice = appFile.content.slice(
    appFile.content.indexOf('# --- STEP 1: VOICE MODEL ---'),
    appFile.content.indexOf('# --- STEP 2: AUDIO CLIPS ---')
  );
  assert.match(modelsTabSlice, /Uploaded Model Info Inspector/);
  assert.match(modelsTabSlice, /md_insp_sel/);
  assert.doesNotMatch(samplesStep1Slice, /Uploaded Model Info Inspector/);
  assert.doesNotMatch(samplesStep1Slice, /_inspect_pth_model/);

  // Auto-stop and hide meter/ETA as soon as final epoch or .pth checkpoint saves
  assert.match(appFile.content, /def _is_final_epoch_or_pth_saved/);
  assert.match(nbFile.content, /✔ Final checkpoint exported:/);
  assert.match(nbFile.content, /is_fin_ep = ep_int >= tot_ep_cur and is_saved/);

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

test('Kaggle compliance (zero base64/cloudflared, 127.0.0.1 bind, Gradio Share/Localtunnel/Horizon/Ngrok/Inline) & Proposed Pitch F0 estimator work accurately', () => {
  assert.equal(DEFAULT_STUDIO_STATE.forkConfig.tunnelMode, 'Gradio Share (gradio.live)');
  assert.equal(DEFAULT_STUDIO_STATE.forkConfig.ngrokAuthToken, '');

  const shareIssues = validateForkConfig({
    ...DEFAULT_STUDIO_STATE.forkConfig,
    tunnelMode: 'Gradio Share (gradio.live)',
  });
  assert.equal(shareIssues.length, 0);

  const shareBundle = generateForkBundle(
    { ...DEFAULT_STUDIO_STATE.forkConfig, tunnelMode: 'Gradio Share (gradio.live)' },
    DEFAULT_PROJECTS[0],
    DEFAULT_STUDIO_STATE.downloadManifest
  );
  const shareNb = shareBundle.find((f) => f.id === 'notebook');
  assert.ok(shareNb);
  const parsedShare = JSON.parse(shareNb.content);
  const shareCell2Py = parsedShare.cells[4].source.join('');
  assert.match(shareCell2Py, /Tunnel = "Gradio Share \(gradio\.live\)"/);
  assert.match(shareCell2Py, /"NR_GRADIO_SHARE": "1"/);
  assert.match(shareCell2Py, /GRADIO_SHARE_RE/);

  const ltBundle = generateForkBundle(
    { ...DEFAULT_STUDIO_STATE.forkConfig, tunnelMode: 'Localtunnel' },
    DEFAULT_PROJECTS[0],
    DEFAULT_STUDIO_STATE.downloadManifest
  );
  const ltNb = ltBundle.find((f) => f.id === 'notebook');
  assert.ok(ltNb);
  const parsedLt = JSON.parse(ltNb.content);
  const ltCell1Py = parsedLt.cells[2].source.join('');
  const ltCell2Py = parsedLt.cells[4].source.join('');
  assert.match(ltCell1Py, /npm", "install", "-g", "localtunnel"/);
  assert.match(ltCell2Py, /Tunnel = "Localtunnel"/);
  assert.match(ltCell2Py, /--local-host", "127\.0\.0\.1", "--port", "6969"/);
  assert.match(ltCell2Py, /webui-lt-url\.txt/);
  assert.match(ltCell2Py, /Tunnel Password \(VM IP\)/);
  assert.match(ltCell2Py, /def _lt_watchdog/);
  assert.doesNotMatch(ltNb.content, /base64\.b64decode|cloudflared|trycloudflare|0\.0\.0\.0/);

  const ngrokMissing = validateForkConfig({
    ...DEFAULT_STUDIO_STATE.forkConfig,
    tunnelMode: 'Ngrok',
    ngrokAuthToken: '',
  });
  assert.ok(ngrokMissing.some((i) => i.severity === 'warning' && /Ngrok/i.test(i.message)));

  const inlineIssues = validateForkConfig({
    ...DEFAULT_STUDIO_STATE.forkConfig,
    tunnelMode: 'Kaggle Inline (No Tunnel)',
  });
  assert.equal(inlineIssues.length, 0);

  const ngrokBundle = generateForkBundle(
    { ...DEFAULT_STUDIO_STATE.forkConfig, tunnelMode: 'Ngrok', ngrokAuthToken: 'tok_demo' },
    DEFAULT_PROJECTS[0],
    DEFAULT_STUDIO_STATE.downloadManifest
  );
  const ngrokNb = ngrokBundle.find((f) => f.id === 'notebook');
  assert.ok(ngrokNb);
  const parsedNgrok = JSON.parse(ngrokNb.content);
  const ngrokCell1Py = parsedNgrok.cells[2].source.join('');
  const ngrokCell2Py = parsedNgrok.cells[4].source.join('');
  assert.match(ngrokCell1Py, /"pyngrok"/);
  assert.match(ngrokCell2Py, /Tunnel = "Ngrok"/);
  assert.match(ngrokCell2Py, /"GRADIO_SERVER_NAME": "127\.0\.0\.1"/);
  assert.doesNotMatch(ngrokCell2Py, /"0\.0\.0\.0"/);
  assert.doesNotMatch(ngrokNb.content, /base64\.b64decode|cloudflared|trycloudflare/);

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

test('Beta v0.4.0 Gradio migration: Applio-smooth tab panels, 1060px topbar + 800px panels, persistent zero-flicker slots, lowest-to-highest .pth sorting, BS.1770 loudness, and zero Clipped Grad', () => {
  const bundle = generateForkBundle(
    { ...DEFAULT_STUDIO_STATE.forkConfig, tunnelMode: 'Gradio Share (gradio.live)' },
    DEFAULT_PROJECTS[0],
    DEFAULT_STUDIO_STATE.downloadManifest
  );
  const appPy = bundle.find((f) => f.id === 'app-py')?.content || '';
  const themePy = bundle.find((f) => f.id === 'theme-py')?.content || '';
  const turboPy = bundle.find((f) => f.id === 'turbo-py')?.content || '';
  const nbJson = bundle.find((f) => f.id === 'notebook')?.content || '';
  const parsedNb = JSON.parse(nbJson);
  const cell1Py = parsedNb.cells[2].source.join('');
  const cell2Py = parsedNb.cells[4].source.join('');

  // Version & build revision alignment
  assert.match(appPy, /NR_BUILD_REV = 2026120601/);
  assert.match(themePy, /NR_BUILD_REV = 2026120601/);
  assert.match(turboPy, /NR_BUILD_REV = 2026120601/);
  assert.match(appPy, /APP_VERSION = "0\.4\.0"/);
  assert.doesNotMatch(appPy, /Clipped Grad|clip <=50|Clipped gradient norms/i);

  // Friend Bug #1: safe rescue .pth extraction via inspect.signature(extract_model), iteration->epoch, weights_only=False
  assert.match(appPy, /weights_only=False/);
  assert.match(appPy, /ckpt\.get\('iteration'\)/);
  assert.match(appPy, /_rescued\.pth/);
  assert.match(appPy, /inspect\.signature\(extract_model\)/);
  assert.doesNotMatch(appPy, /overtrain=False/);
  assert.doesNotMatch(appPy, /torch\.save\(\{'weight':/);

  // Friend Bug #2 & #3: decoupled direct-to-file child logging, active work restart guard, and monitor tailer
  assert.match(appPy, /training_speed=/);
  assert.match(appPy, /res_failed = isinstance/);
  assert.match(appPy, /stdout=lf/);
  assert.match(appPy, /if _has_active_bg_work\(\):/);
  assert.match(cell2Py, /def _detached_train_tailer\(\)/);
  assert.match(cell2Py, /monitor_lock = threading\.RLock\(\)/);

  // ITU-R BS.1770 K-weighted loudness normalization + soundfile hook + true-peak ceiling
  assert.match(turboPy, /def _bs1770_k_weight/);
  assert.match(turboPy, /def _measure_gated_lufs/);
  assert.match(turboPy, /def _apply_lufs_and_true_peak/);
  assert.match(turboPy, /import soundfile as sf/);
  assert.match(appPy, /_patch_loudness_target\(\)/);

  // Lowest-to-highest .pth sorting, dataset-calibrated Proposed Pitch, manual pitch inputs, pre-allocated slots, persistent ETA cache
  const sortedPths = sortPthOptionsLowestToHighest([
    'logs/Voice/Voice_200e_4000s.pth',
    'logs/Voice/Voice_10e_200s.pth',
    'logs/Voice/Voice_100e_2000s.pth',
    'logs/Voice/Voice_20e_400s.pth',
  ]);
  assert.deepEqual(sortedPths, [
    'logs/Voice/Voice_10e_200s.pth',
    'logs/Voice/Voice_20e_400s.pth',
    'logs/Voice/Voice_100e_2000s.pth',
    'logs/Voice/Voice_200e_4000s.pth',
  ]);

  const sortedAssets = sortAssetsNatural(['clip_10.wav', 'clip_2.wav', 'clip_1.wav']);
  assert.deepEqual(sortedAssets, ['clip_1.wav', 'clip_2.wav', 'clip_10.wav']);

  assert.match(appPy, /def _extract_pth_sort_order/);
  assert.match(appPy, /def _estimate_dataset_target_f0/);
  assert.match(appPy, /"proposed_pitch_threshold": float\(_estimate_dataset_target_f0/);
  assert.match(appPy, /nr_eta_cache/);
  assert.match(appPy, /MAX_QUEUE_SLOTS = 16/);
  assert.match(appPy, /MAX_SAVED_SLOTS = 12/);
  assert.match(appPy, /clip_pitch_nm/);
  assert.match(appPy, /smp_pitch_nm/);
  assert.match(appPy, /smp_pp_btn/);

  // Smooth CSS geometry, zero smooth-scroll jump, silent npm, Gradio health gate
  assert.match(themePy, /max-width:\s*1060px\s*!important/);
  assert.match(themePy, /max-width:\s*800px\s*!important/);
  assert.match(themePy, /overflow-anchor:\s*none\s*!important/);
  assert.match(themePy, /scroll-behavior:\s*auto\s*!important/);
  assert.doesNotMatch(themePy, /border-left:\s*4px/);
  assert.match(cell2Py, /--silent", "--no-fund", "--no-audit"/);
  assert.match(cell1Py, /DEVNULL/);
  assert.match(cell2Py, /clear_output\(wait=True\)/);
  assert.match(cell2Py, /def _wait_gradio_healthy/);
  assert.match(cell2Py, /NR_GRADIO_SHARE/);

  // Gradio 6 launch theme/css handling, gr.Column cards matching Streamlit visual layout, & leading silence trimming
  assert.match(appPy, /GRADIO_6 =/);
  assert.match(appPy, /if GRADIO_6:\s*\n\s*if theme_obj is not None:/);
  assert.match(appPy, /gr\.Column\(elem_classes=\["nr-card"\]\)/);
  assert.doesNotMatch(appPy, /gr\.Group\([^)]*nr-(?:sub)?card/);
  assert.match(appPy, /Active Model & VRAM Info/);
  assert.match(appPy, /nr_shutdown_after_finish/);
  assert.match(appPy, /min_trim_trigger = int\(round\(sr \* 0\.18\)\)/);
  assert.match(appPy, /public\/assets\/samples/);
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

test('Gradio Diagnostics uses the measured-data engine and ships none of the old invented scoring', () => {
  const files = generateForkBundle(
    DEFAULT_STUDIO_STATE.forkConfig,
    DEFAULT_PROJECTS[0],
    DEFAULT_STUDIO_STATE.downloadManifest
  );
  const appPy = files.find((f) => f.id === 'app-py')!.content;
  // real data paths
  assert.match(appPy, /def _nrd_read_event_file\(/);
  assert.match(appPy, /events\.out\.tfevents/);
  assert.match(appPy, /def _nrd_profile_dataset\(/);
  assert.match(appPy, /def _nrd_analyze\(/);
  assert.match(appPy, /nr_diag_feedback\.json/);
  assert.match(appPy, /_nrd_run\(m_raw/);
  // Gradio tab wiring: per-epoch listening tests, secondary metric compare, dataset re-analysis
  assert.match(appPy, /def _build_diagnostics_bundle\(/);
  assert.match(appPy, /dg_rate_dd = gr\.Dropdown/);
  assert.match(appPy, /dg_sec_dd = gr\.Dropdown/);
  assert.match(appPy, /dg_reprofile_btn/);
  assert.match(appPy, /dg_ranked_state = gr\.State/);
  assert.match(appPy, /_nrd_feedback_save\(m_raw, new_r\)/);
  // old fabricated analysis is gone
  assert.doesNotMatch(appPy, /def _analyze_zones\(/);
  assert.doesNotMatch(appPy, /def _read_tb_metrics_for_model\(/);
  assert.doesNotMatch(appPy, /mel_level_score|mel_drop_score|Inferred from mel curve|estimated against your dataset profile/);
  assert.doesNotMatch(appPy, /nr_diag_sound/);
  // the generated app is syntactically complete around the engine markers
  assert.match(appPy, /# __NRD_ENGINE_END__/);
  // Gradio build stays Gradio
  assert.doesNotMatch(appPy, /import streamlit|st\.session_state/);
});
