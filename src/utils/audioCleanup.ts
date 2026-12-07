export interface CleanupCalibration {
  highpassHz: number;
  maxAttenuationDb: number;
  thresholdMultiplier: number;
  dryBlend: number;
  tierLabel: 'Subtle' | 'Balanced' | 'Strong';
  description: string;
}

export function clampCleanupStrength(strengthDb: number): number {
  if (!Number.isFinite(strengthDb)) return 12;
  return Math.max(1, Math.min(30, Math.round(strengthDb)));
}

/**
 * Maps a 1..30 dB user setting onto a conservative, natural-sounding cleanup curve
 * so light room hum is removed without hollowing vocals or chopping consonant tails.
 */
export function computeCleanupParameters(strengthDb: number): CleanupCalibration {
  const s = clampCleanupStrength(strengthDb);
  const norm = (s - 1) / 29; // 0..1

  const highpassHz = Math.round(65 + norm * 30); // 65 Hz .. 95 Hz (~76 Hz at 12 dB)
  const maxAttenuationDb = Number((3.5 + norm * 14.5).toFixed(2)); // 3.5 dB .. 18.0 dB (~9.0 dB at 12 dB)
  const thresholdMultiplier = Number((1.35 + norm * 1.15).toFixed(3)); // 1.35x .. 2.5x noise floor
  const dryBlend = Number((0.26 - norm * 0.14).toFixed(3)); // 26% .. 12% dry ambience retention

  if (s <= 8) {
    return {
      highpassHz,
      maxAttenuationDb,
      thresholdMultiplier,
      dryBlend,
      tierLabel: 'Subtle',
      description: 'Subtle cleanup - trims low rumble and light hum while keeping full room ambience.',
    };
  }
  if (s <= 18) {
    return {
      highpassHz,
      maxAttenuationDb,
      thresholdMultiplier,
      dryBlend,
      tierLabel: 'Balanced',
      description: 'Balanced cleanup (recommended) - cleans background hiss without dulling speech.',
    };
  }
  return {
    highpassHz,
    maxAttenuationDb,
    thresholdMultiplier,
    dryBlend,
    tierLabel: 'Strong',
    description: 'Strong cleanup - stronger hiss reduction for noisy mics while guarding against gating.',
  };
}

/**
 * Pure PCM cleanup pipeline:
 * 1) 1st-order high-pass filter (65–95 Hz) for DC + low rumble removal
 * 2) Percentile noise-floor estimation over 20 ms windows
 * 3) Smooth downward expander with soft knee, fast attack (~8 ms), gentle release (~120 ms),
 *    and dry ambience retention so voices never sound robotic or choppy.
 */
export function applyBalancedAudioCleanup(
  input: Float32Array,
  sampleRate: number,
  strengthDb: number
): Float32Array {
  const len = input.length;
  const out = new Float32Array(len);
  if (len === 0 || sampleRate <= 0) return out;

  const cal = computeCleanupParameters(strengthDb);

  // 1. Gentle single-pole high-pass filter to remove DC & sub-vocal rumble
  const rc = 1 / (2 * Math.PI * cal.highpassHz);
  const dt = 1 / sampleRate;
  const alphaHp = rc / (rc + dt);

  const hp = new Float32Array(len);
  let prevX = input[0];
  let prevY = 0;
  hp[0] = 0;
  for (let i = 1; i < len; i++) {
    const x = input[i];
    const y = alphaHp * (prevY + x - prevX);
    hp[i] = y;
    prevX = x;
    prevY = y;
  }

  // 2. Estimate noise floor from 20 ms frame RMS percentiles
  const frameSize = Math.max(64, Math.round(sampleRate * 0.02));
  const frameRmsList: number[] = [];
  for (let start = 0; start < len; start += frameSize) {
    const end = Math.min(len, start + frameSize);
    let sumSq = 0;
    for (let i = start; i < end; i++) {
      const v = hp[i];
      sumSq += v * v;
    }
    const rms = Math.sqrt(sumSq / (end - start));
    if (rms > 1e-6) {
      frameRmsList.push(rms);
    }
  }

  if (frameRmsList.length === 0) {
    return hp;
  }

  frameRmsList.sort((a, b) => a - b);
  const p15Index = Math.min(
    frameRmsList.length - 1,
    Math.floor(frameRmsList.length * 0.15)
  );
  const p90Index = Math.min(
    frameRmsList.length - 1,
    Math.floor(frameRmsList.length * 0.9)
  );
  const noiseFloor = frameRmsList[p15Index];
  const speechPeak = frameRmsList[p90Index];

  // Guard: if clip has virtually no dynamic contrast (e.g. uniform tone or already dead quiet),
  // keep cleanup very gentle so we never pump or crush steady signal.
  const dynamicRatio = speechPeak / Math.max(noiseFloor, 1e-6);
  const effectiveFloor =
    dynamicRatio < 1.8 ? noiseFloor * 0.45 : noiseFloor;
  const threshold = effectiveFloor * cal.thresholdMultiplier;
  const minGain = Math.pow(10, -cal.maxAttenuationDb / 20);

  // 3. Envelope follower + soft-knee downward expander + mid-silence low-band anti-grunt guard
  const envAttack = Math.exp(-1 / Math.max(1, sampleRate * 0.008));
  const envRelease = Math.exp(-1 / Math.max(1, sampleRate * 0.09));
  const gainAttack = Math.exp(-1 / Math.max(1, sampleRate * 0.008)); // fast open on speech
  const gainRelease = Math.exp(-1 / Math.max(1, sampleRate * 0.12)); // smooth tail fade
  const lpRc = 1 / (2 * Math.PI * 180);
  const lpAlpha = dt / (lpRc + dt);
  const pauseThresh = Math.max(noiseFloor * 1.45, speechPeak * 0.045);

  let env = effectiveFloor;
  let smoothGain = 1;
  let gruntLp = 0;

  for (let i = 0; i < len; i++) {
    const sample = hp[i];
    gruntLp += lpAlpha * (sample - gruntLp);
    const absVal = Math.abs(sample);
    env = absVal > env
      ? envAttack * env + (1 - envAttack) * absVal
      : envRelease * env + (1 - envRelease) * absVal;

    let targetGain = 1;
    if (threshold > 1e-7 && env < threshold) {
      const ratio = Math.max(0, env / threshold);
      // Soft knee curve (squared ratio) clamped to maxAttenuationDb
      const curve = ratio * ratio;
      targetGain = minGain + (1 - minGain) * curve;
    }

    // Fast upward opening when speech starts, smooth downward release during pauses
    smoothGain =
      targetGain > smoothGain
        ? gainAttack * smoothGain + (1 - gainAttack) * targetGain
        : gainRelease * smoothGain + (1 - gainRelease) * targetGain;

    // Attenuate low-frequency (< 180 Hz) vocal-fry/grunt bumps exclusively in quiet pauses
    const pauseFactor = env < pauseThresh ? Math.max(0, 1 - env / Math.max(pauseThresh, 1e-7)) : 0;
    const deGrunted = sample - gruntLp * (0.72 * pauseFactor);

    const wetSample = deGrunted * smoothGain;
    let mixed = wetSample * (1 - cal.dryBlend) + deGrunted * cal.dryBlend;

    // Gentle -1.0 dBTP (0.891) soft knee limiter above 0.84 to prevent harsh clipping
    const absM = Math.abs(mixed);
    if (absM > 0.84) {
      const excess = (absM - 0.84) / 0.16;
      const shaped = 0.84 + 0.051 * Math.tanh(excess);
      mixed = mixed >= 0 ? shaped : -shaped;
    }
    out[i] = mixed;
  }

  return out;
}

export function encodePcm16Wav(channels: Float32Array[], sampleRate: number): Blob {
  const numChannels = Math.max(1, channels.length);
  const numFrames = channels[0]?.length ?? 0;
  const bytesPerSample = 2;
  const blockAlign = numChannels * bytesPerSample;
  const byteRate = sampleRate * blockAlign;
  const dataSize = numFrames * blockAlign;
  const buffer = new ArrayBuffer(44 + dataSize);
  const view = new DataView(buffer);

  const writeAscii = (offset: number, str: string) => {
    for (let i = 0; i < str.length; i++) {
      view.setUint8(offset + i, str.charCodeAt(i));
    }
  };

  writeAscii(0, 'RIFF');
  view.setUint32(4, 36 + dataSize, true);
  writeAscii(8, 'WAVE');
  writeAscii(12, 'fmt ');
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true); // PCM
  view.setUint16(22, numChannels, true);
  view.setUint32(24, sampleRate, true);
  view.setUint32(28, byteRate, true);
  view.setUint16(32, blockAlign, true);
  view.setUint16(34, 16, true);
  writeAscii(36, 'data');
  view.setUint32(40, dataSize, true);

  let offset = 44;
  for (let i = 0; i < numFrames; i++) {
    for (let ch = 0; ch < numChannels; ch++) {
      const sample = Math.max(-1, Math.min(1, channels[ch][i] ?? 0));
      view.setInt16(
        offset,
        sample < 0 ? Math.round(sample * 0x8000) : Math.round(sample * 0x7fff),
        true
      );
      offset += 2;
    }
  }

  return new Blob([buffer], { type: 'audio/wav' });
}

export function trimLeadingSilenceChannels(
  channels: Float32Array[],
  sampleRate: number
): { channels: Float32Array[]; trimmedMs: number } {
  const numChannels = channels.length;
  const nSamples = channels[0]?.length ?? 0;
  if (numChannels === 0 || nSamples < 64 || sampleRate <= 0) {
    return { channels, trimmedMs: 0 };
  }

  const win = Math.max(64, Math.round(sampleRate * 0.01)); // 10 ms frames
  const nFrames = Math.max(1, Math.ceil(nSamples / win));
  const frameRms = new Float32Array(nFrames);

  for (let f = 0; f < nFrames; f++) {
    const start = f * win;
    const end = Math.min(nSamples, start + win);
    let sumSq = 0;
    const count = Math.max(1, end - start);
    for (let i = start; i < end; i++) {
      let sampleSum = 0;
      for (let ch = 0; ch < numChannels; ch++) {
        sampleSum += channels[ch][i] ?? 0;
      }
      const monoVal = sampleSum / numChannels;
      sumSq += monoVal * monoVal;
    }
    frameRms[f] = Math.sqrt(sumSq / count);
  }

  const sortedRms = Float32Array.from(frameRms).sort();
  const p85Idx = Math.min(sortedRms.length - 1, Math.floor(sortedRms.length * 0.85));
  const speechRef = sortedRms[p85Idx] ?? 0.1;
  const leadThresh = Math.max(0.0025, Math.min(0.014, speechRef * 0.032));

  let firstActiveFrame = -1;
  for (let f = 0; f < nFrames; f++) {
    if (frameRms[f] >= leadThresh) {
      firstActiveFrame = f;
      break;
    }
  }
  if (firstActiveFrame < 0) {
    return { channels, trimmedMs: 0 };
  }

  const firstActiveSample = firstActiveFrame * win;
  const minTrimTrigger = Math.round(sampleRate * 0.18); // >180 ms
  const cushion = Math.round(sampleRate * 0.04); // keep 40 ms pre-speech cushion
  const minTailRemain = Math.round(sampleRate * 0.15);

  if (firstActiveSample <= minTrimTrigger || nSamples - firstActiveSample <= minTailRemain) {
    return { channels, trimmedMs: 0 };
  }

  const trimStart = Math.max(0, firstActiveSample - cushion);
  if (trimStart <= Math.round(sampleRate * 0.1)) {
    return { channels, trimmedMs: 0 };
  }

  const outLen = nSamples - trimStart;
  const fadeN = Math.min(outLen, Math.max(1, Math.round(sampleRate * 0.008)));
  const trimmedChannels: Float32Array[] = [];
  for (let ch = 0; ch < numChannels; ch++) {
    const sliced = channels[ch].slice(trimStart);
    for (let i = 0; i < fadeN; i++) {
      sliced[i] *= (i + 1) / fadeN;
    }
    trimmedChannels.push(sliced);
  }

  return {
    channels: trimmedChannels,
    trimmedMs: Math.round((trimStart / sampleRate) * 1000),
  };
}

export async function trimAudioUrlLeadingSilence(
  sourceUrl: string
): Promise<{ blob: Blob; trimmedMs: number }> {
  const response = await fetch(sourceUrl);
  if (!response.ok) {
    throw new Error(`Failed to read source audio (${response.status})`);
  }
  const arrayBuf = await response.arrayBuffer();
  const AudioCtx =
    window.AudioContext ||
    (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
  if (!AudioCtx) {
    throw new Error('Web Audio API unavailable');
  }

  const ctx = new AudioCtx();
  try {
    const decoded = await ctx.decodeAudioData(arrayBuf.slice(0));
    const channels: Float32Array[] = [];
    for (let ch = 0; ch < decoded.numberOfChannels; ch++) {
      channels.push(new Float32Array(decoded.getChannelData(ch)));
    }
    const { channels: trimmed, trimmedMs } = trimLeadingSilenceChannels(
      channels,
      decoded.sampleRate
    );
    return {
      blob: encodePcm16Wav(trimmed, decoded.sampleRate),
      trimmedMs,
    };
  } finally {
    void ctx.close().catch(() => {});
  }
}

export async function processAudioUrlWithCleanup(
  sourceUrl: string,
  strengthDb: number
): Promise<Blob> {
  const response = await fetch(sourceUrl);
  if (!response.ok) {
    throw new Error(`Failed to read source audio (${response.status})`);
  }
  const arrayBuf = await response.arrayBuffer();
  const AudioCtx =
    window.AudioContext ||
    (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
  if (!AudioCtx) {
    throw new Error('Web Audio API unavailable');
  }

  const ctx = new AudioCtx();
  try {
    const decoded = await ctx.decodeAudioData(arrayBuf.slice(0));
    const cleanedChannels: Float32Array[] = [];
    for (let ch = 0; ch < decoded.numberOfChannels; ch++) {
      const raw = decoded.getChannelData(ch);
      cleanedChannels.push(
        applyBalancedAudioCleanup(raw, decoded.sampleRate, strengthDb)
      );
    }
    const { channels: trimmedChannels } = trimLeadingSilenceChannels(
      cleanedChannels,
      decoded.sampleRate
    );
    return encodePcm16Wav(trimmedChannels, decoded.sampleRate);
  } finally {
    void ctx.close().catch(() => {});
  }
}

export function collectUnusedBlobUrls(
  candidateUrls: Iterable<string | undefined | null>,
  remainingQueue: ReadonlyArray<{ sourceUrl?: string; convertedUrl?: string }>,
  remainingSavedSamples: ReadonlyArray<{ url?: string }>
): string[] {
  const activeRefs = new Set<string>();
  for (const clip of remainingQueue) {
    if (clip.sourceUrl) activeRefs.add(clip.sourceUrl);
    if (clip.convertedUrl) activeRefs.add(clip.convertedUrl);
  }
  for (const sample of remainingSavedSamples) {
    if (sample.url) activeRefs.add(sample.url);
  }

  const unused: string[] = [];
  const seen = new Set<string>();
  for (const raw of candidateUrls) {
    if (!raw || !raw.startsWith('blob:') || seen.has(raw)) continue;
    seen.add(raw);
    if (!activeRefs.has(raw)) {
      unused.push(raw);
    }
  }
  return unused;
}

export interface ProposedPitchAnalysis {
  detectedHz: number;
  targetHz: number;
  recommendedSemitones: number;
  confidence: number;
  voicedFrames: number;
}

/**
 * Estimates median voiced F0 (65-500 Hz) via normalized autocorrelation across 40ms frames
 * and calculates Applio's Proposed Pitch semitone shift toward targetThresholdHz (default 155 Hz).
 */
export function estimateProposedPitch(
  samples: Float32Array,
  sampleRate: number,
  targetThresholdHz = 155
): ProposedPitchAnalysis | null {
  if (!samples || samples.length < 1024 || sampleRate < 4000) return null;

  const targetSr = sampleRate > 24000 ? 16000 : sampleRate;
  const stride = Math.max(1, Math.round(sampleRate / targetSr));
  const effSr = sampleRate / stride;
  const maxAnalyzeSamples = Math.min(samples.length, Math.round(sampleRate * 18));
  const monoLen = Math.floor(maxAnalyzeSamples / stride);
  if (monoLen < Math.round(effSr * 0.08)) return null;

  const mono = new Float32Array(monoLen);
  let meanAcc = 0;
  for (let i = 0; i < monoLen; i++) {
    const v = samples[i * stride];
    mono[i] = v;
    meanAcc += v;
  }
  const dc = meanAcc / monoLen;
  for (let i = 0; i < monoLen; i++) {
    mono[i] -= dc;
  }

  const winSize = Math.max(256, Math.round(effSr * 0.04));
  const hopSize = Math.max(128, Math.round(effSr * 0.02));
  const minLag = Math.max(8, Math.floor(effSr / 500));
  const maxLag = Math.min(winSize - 16, Math.ceil(effSr / 65));
  if (maxLag <= minLag) return null;

  const f0Samples: number[] = [];
  const confidences: number[] = [];

  const lagLen = maxLag - minLag + 1;
  const corrs = new Float32Array(lagLen);
  const fixedLimit = Math.max(64, winSize - maxLag);

  for (let start = 0; start + winSize <= monoLen; start += hopSize) {
    let energy = 0;
    for (let i = 0; i < winSize; i++) {
      const s = mono[start + i];
      energy += s * s;
    }
    const rms = Math.sqrt(energy / winSize);
    if (rms < 0.008) continue;

    let maxCorr = 0;
    let denA = 0;
    for (let i = 0; i < fixedLimit; i++) {
      const a = mono[start + i];
      denA += a * a;
    }
    if (denA <= 1e-9) continue;

    for (let idx = 0; idx < lagLen; idx++) {
      const lag = minLag + idx;
      let num = 0;
      let denB = 0;
      for (let i = 0; i < fixedLimit; i++) {
        const a = mono[start + i];
        const b = mono[start + i + lag];
        num += a * b;
        denB += b * b;
      }
      const denom = Math.sqrt(denA * denB);
      const c = denom > 1e-9 ? num / denom : 0;
      corrs[idx] = c;
      if (c > maxCorr) maxCorr = c;
    }

    if (maxCorr < 0.45) continue;
    const threshold = Math.max(0.45, maxCorr * 0.9);
    let chosenLag = -1;
    let chosenCorr = 0;
    for (let idx = 1; idx < lagLen - 1; idx++) {
      const c = corrs[idx];
      if (c >= threshold && c >= corrs[idx - 1] && c >= corrs[idx + 1]) {
        chosenLag = minLag + idx;
        chosenCorr = c;
        break;
      }
    }
    if (chosenLag < 0) {
      let bestIdx = 0;
      for (let idx = 1; idx < lagLen; idx++) {
        if (corrs[idx] > corrs[bestIdx]) bestIdx = idx;
      }
      chosenLag = minLag + bestIdx;
      chosenCorr = corrs[bestIdx];
    }

    if (chosenLag > 0 && chosenCorr >= 0.45) {
      f0Samples.push(effSr / chosenLag);
      confidences.push(chosenCorr);
    }
  }

  if (f0Samples.length === 0) return null;

  f0Samples.sort((a, b) => a - b);
  const midIdx = Math.floor(f0Samples.length / 2);
  const medianHz =
    f0Samples.length % 2 === 1
      ? f0Samples[midIdx]
      : (f0Samples[midIdx - 1] + f0Samples[midIdx]) / 2;
  const avgConf =
    confidences.reduce((acc, v) => acc + v, 0) / confidences.length;
  const rawShift = 12 * Math.log2(targetThresholdHz / medianHz);
  const clampedShift = Math.max(-24, Math.min(24, rawShift));

  return {
    detectedHz: Math.round(medianHz * 10) / 10,
    targetHz: targetThresholdHz,
    recommendedSemitones: Math.round(clampedShift * 10) / 10,
    confidence: Math.round(Math.min(0.99, avgConf) * 100),
    voicedFrames: f0Samples.length,
  };
}

export async function analyzeAudioUrlProposedPitch(
  sourceUrl: string,
  targetThresholdHz = 155
): Promise<ProposedPitchAnalysis | null> {
  if (!sourceUrl) return null;
  const response = await fetch(sourceUrl);
  if (!response.ok) return null;
  const arrayBuf = await response.arrayBuffer();
  const AudioCtx =
    window.AudioContext ||
    (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
  if (!AudioCtx) return null;

  const ctx = new AudioCtx();
  try {
    const decoded = await ctx.decodeAudioData(arrayBuf.slice(0));
    const len = decoded.length;
    const chCount = decoded.numberOfChannels;
    if (len === 0 || chCount === 0) return null;
    const mono = new Float32Array(len);
    for (let ch = 0; ch < chCount; ch++) {
      const chData = decoded.getChannelData(ch);
      for (let i = 0; i < len; i++) {
        mono[i] += chData[i] / chCount;
      }
    }
    return estimateProposedPitch(mono, decoded.sampleRate, targetThresholdHz);
  } finally {
    void ctx.close().catch(() => {});
  }
}


