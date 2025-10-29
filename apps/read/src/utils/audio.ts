export const decode = (base64: string): Uint8Array => {
  // Normalize Base64: remove whitespace, fix URL-safe chars, and pad
  let normalized = (base64 || "").replace(/[\r\n\s]/g, "").replace(/-/g, "+").replace(/_/g, "/");
  const pad = normalized.length % 4;
  if (pad) normalized = normalized + "=".repeat(4 - pad);

  const binary = atob(normalized);
  const len = binary.length;
  const bytes = new Uint8Array(len);
  for (let i = 0; i < len; i++) {
    bytes[i] = binary.charCodeAt(i);
  }
  return bytes;
};

export async function decodeAudioData(data: Uint8Array, ctx: AudioContext, sampleRate: number, numChannels: number): Promise<AudioBuffer> {
  if (!data || !data.byteLength) {
    throw new Error("decodeAudioData: empty input");
  }
  if (!Number.isFinite(sampleRate) || sampleRate <= 0) {
    throw new Error("decodeAudioData: invalid sampleRate");
  }
  if (!Number.isInteger(numChannels) || numChannels < 1 || numChannels > 8) {
    throw new Error("decodeAudioData: invalid numChannels");
  }

  // Treat input as interleaved 16-bit little-endian PCM
  const view = new DataView(data.buffer, data.byteOffset, data.byteLength);
  const totalSamples = Math.floor(view.byteLength / 2); // 2 bytes per sample
  const frameCount = Math.floor(totalSamples / numChannels);

  if (frameCount <= 0) {
    throw new Error("decodeAudioData: insufficient data for specified channel count");
  }

  const buffer = ctx.createBuffer(numChannels, frameCount, sampleRate);

  // Convert to Float32 [-1.0, 1.0)
  // Map int16 range [-32768, 32767] to [-1.0, 1.0)
  const denomNeg = 32768;
  const denomPos = 32767;

  for (let ch = 0; ch < numChannels; ch++) {
    const channelData = buffer.getChannelData(ch);
    let writeIdx = 0;
    for (let i = 0; i < frameCount; i++) {
      const sampleIndexBytes = (i * numChannels + ch) * 2;
      const s = view.getInt16(sampleIndexBytes, true); // little-endian
      const f = s < 0 ? s / denomNeg : s / denomPos; // symmetric mapping
      // Clamp for safety
      channelData[writeIdx++] = Math.max(-1.0, Math.min(0.9999695, f));
    }
  }

  return buffer;
}
