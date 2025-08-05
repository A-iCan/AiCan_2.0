// Advanced Audio Quality Metrics Implementation for AIKara
// BSS Eval (Blind Source Separation Evaluation) metrics: SDR, SNR, SIR, SAR
// Based on research from signal processing and audio quality assessment

export interface AudioQualityMetrics {
  // BSS Eval Metrics
  sdr_db: number  // Signal-to-Distortion Ratio (overall quality)
  snr_db: number  // Signal-to-Noise Ratio
  sir_db: number  // Signal-to-Interference Ratio (vocal separation quality)
  sar_db: number  // Signal-to-Artifact Ratio
  
  // Additional Quality Metrics
  frequency_correlation: number  // 0-1, spectral similarity
  vocal_suppression_db: number   // How much vocals were suppressed
  dynamic_range: number          // Dynamic range preservation
  spectral_flatness: number      // Spectral flatness measure
  confidence_score: number       // Overall confidence 0-1
  
  // Metadata
  processing_time_ms: number
  sample_rate: number
  duration_sec: number
}

export interface AudioBuffer {
  data: Float32Array
  sampleRate: number
  channels: number
  duration: number
}

export interface AudioValidationResult {
  isValid: boolean
  quality: 'excellent' | 'good' | 'acceptable' | 'poor'
  issues: string[]
  recommendations: string[]
  metrics: AudioQualityMetrics
}

// Constants based on research thresholds
const QUALITY_THRESHOLDS = {
  excellent: { sdr: 12, snr: 25, sir: 15, vocal_suppression: -25 },
  good: { sdr: 8, snr: 20, sir: 10, vocal_suppression: -20 },
  acceptable: { sdr: 5, snr: 15, sir: 7, vocal_suppression: -15 },
  poor: { sdr: 0, snr: 10, sir: 3, vocal_suppression: -10 }
}

export class AudioQualityAnalyzer {
  private windowSize: number = 2048
  private hopSize: number = 512
  private fftSize: number = 2048

  constructor(options: { windowSize?: number, hopSize?: number } = {}) {
    this.windowSize = options.windowSize || 2048
    this.hopSize = options.hopSize || 512
  }

  /**
   * Calculate comprehensive audio quality metrics
   */
  async calculateQualityMetrics(
    originalAudio: AudioBuffer,
    processedAudio: AudioBuffer,
    referenceVocals?: AudioBuffer
  ): Promise<AudioQualityMetrics> {
    const startTime = Date.now()

    // Validate inputs
    this.validateAudioBuffers(originalAudio, processedAudio)

    // Calculate BSS Eval metrics
    const sdr = this.calculateSDR(originalAudio, processedAudio)
    const snr = this.calculateSNR(originalAudio, processedAudio)
    const sir = this.calculateSIR(originalAudio, processedAudio, referenceVocals)
    const sar = this.calculateSAR(originalAudio, processedAudio)

    // Calculate additional metrics
    const frequencyCorrelation = this.calculateSpectralCorrelation(originalAudio, processedAudio)
    const vocalSuppression = this.calculateVocalSuppression(originalAudio, processedAudio)
    const dynamicRange = this.calculateDynamicRange(processedAudio)
    const spectralFlatness = this.calculateSpectralFlatness(processedAudio)

    // Calculate overall confidence score
    const confidenceScore = this.calculateConfidenceScore({
      sdr, snr, sir, sar, frequencyCorrelation, vocalSuppression
    })

    return {
      sdr_db: sdr,
      snr_db: snr,
      sir_db: sir,
      sar_db: sar,
      frequency_correlation: frequencyCorrelation,
      vocal_suppression_db: vocalSuppression,
      dynamic_range: dynamicRange,
      spectral_flatness: spectralFlatness,
      confidence_score: confidenceScore,
      processing_time_ms: Date.now() - startTime,
      sample_rate: processedAudio.sampleRate,
      duration_sec: processedAudio.duration
    }
  }

  /**
   * Signal-to-Distortion Ratio (SDR)
   * Measures overall quality of separation
   */
  private calculateSDR(original: AudioBuffer, processed: AudioBuffer): number {
    const originalData = original.data
    const processedData = processed.data
    const length = Math.min(originalData.length, processedData.length)

    // Calculate signal power
    let signalPower = 0
    let distortionPower = 0

    for (let i = 0; i < length; i++) {
      const signal = originalData[i]
      const distortion = originalData[i] - processedData[i]
      
      signalPower += signal * signal
      distortionPower += distortion * distortion
    }

    signalPower /= length
    distortionPower /= length

    // Avoid division by zero
    if (distortionPower < 1e-10) distortionPower = 1e-10

    const sdr = 10 * Math.log10(signalPower / distortionPower)
    return Math.max(-50, Math.min(50, sdr)) // Clamp to reasonable range
  }

  /**
   * Signal-to-Noise Ratio (SNR)
   * Measures noise level in processed audio
   */
  private calculateSNR(original: AudioBuffer, processed: AudioBuffer): number {
    const processedData = processed.data
    const length = processedData.length

    // Estimate noise as high-frequency content
    let signalPower = 0
    let noisePower = 0

    // Apply simple high-pass filter to estimate noise
    const alpha = 0.95 // High-pass filter coefficient
    let prevSample = 0

    for (let i = 0; i < length; i++) {
      const sample = processedData[i]
      const highPassOutput = alpha * (sample - prevSample)
      
      signalPower += sample * sample
      noisePower += highPassOutput * highPassOutput
      
      prevSample = sample
    }

    signalPower /= length
    noisePower /= length

    if (noisePower < 1e-10) noisePower = 1e-10

    const snr = 10 * Math.log10(signalPower / noisePower)
    return Math.max(-20, Math.min(60, snr))
  }

  /**
   * Signal-to-Interference Ratio (SIR)
   * Measures how well vocals were separated/suppressed
   */
  private calculateSIR(
    original: AudioBuffer, 
    processed: AudioBuffer, 
    referenceVocals?: AudioBuffer
  ): number {
    // If we have reference vocals, use them; otherwise estimate
    if (referenceVocals) {
      const targetData = processed.data
      const interferenceData = referenceVocals.data
      const length = Math.min(targetData.length, interferenceData.length)

      let targetPower = 0
      let interferencePower = 0

      for (let i = 0; i < length; i++) {
        targetPower += targetData[i] * targetData[i]
        interferencePower += interferenceData[i] * interferenceData[i]
      }

      targetPower /= length
      interferencePower /= length

      if (interferencePower < 1e-10) interferencePower = 1e-10

      return 10 * Math.log10(targetPower / interferencePower)
    }

    // Estimate vocal suppression by analyzing center channel energy
    return this.estimateVocalSeparationQuality(original, processed)
  }

  /**
   * Signal-to-Artifact Ratio (SAR)
   * Measures processing artifacts
   */
  private calculateSAR(original: AudioBuffer, processed: AudioBuffer): number {
    const originalData = original.data
    const processedData = processed.data
    const length = Math.min(originalData.length, processedData.length)

    // Detect artifacts as sudden spectral changes
    const frameSize = 1024
    let signalPower = 0
    let artifactPower = 0

    for (let i = 0; i < length - frameSize; i += frameSize) {
      const originalFrame = originalData.slice(i, i + frameSize)
      const processedFrame = processedData.slice(i, i + frameSize)

      const originalSpectrum = this.computeSpectrum(originalFrame)
      const processedSpectrum = this.computeSpectrum(processedFrame)

      for (let f = 0; f < originalSpectrum.length; f++) {
        const originalMag = complexMagnitude(originalSpectrum[f])
        const processedMag = complexMagnitude(processedSpectrum[f])
        
        signalPower += processedMag * processedMag
        
        // Artifacts show up as spectral inconsistencies
        const spectralDiff = Math.abs(originalMag - processedMag)
        artifactPower += spectralDiff * spectralDiff
      }
    }

    if (artifactPower < 1e-10) artifactPower = 1e-10

    const sar = 10 * Math.log10(signalPower / artifactPower)
    return Math.max(-30, Math.min(40, sar))
  }

  /**
   * Calculate spectral correlation between original and processed audio
   */
  private calculateSpectralCorrelation(original: AudioBuffer, processed: AudioBuffer): number {
    const frameSize = 1024
    const originalData = original.data
    const processedData = processed.data
    const length = Math.min(originalData.length, processedData.length)

    let totalCorrelation = 0
    let frameCount = 0

    for (let i = 0; i < length - frameSize; i += frameSize) {
      const originalFrame = originalData.slice(i, i + frameSize)
      const processedFrame = processedData.slice(i, i + frameSize)

      const originalSpectrum = this.computeSpectrum(originalFrame)
      const processedSpectrum = this.computeSpectrum(processedFrame)

      const correlation = this.calculateCorrelation(
        originalSpectrum.map(c => complexMagnitude(c)),
        processedSpectrum.map(c => complexMagnitude(c))
      )

      totalCorrelation += correlation
      frameCount++
    }

    return frameCount > 0 ? totalCorrelation / frameCount : 0
  }

  /**
   * Calculate vocal suppression effectiveness
   */
  private calculateVocalSuppression(original: AudioBuffer, processed: AudioBuffer): number {
    // Analyze vocal frequency range (80Hz - 1kHz primarily)
    const vocalStartFreq = 80
    const vocalEndFreq = 1000

    const originalPower = this.calculateFrequencyRangePower(original, vocalStartFreq, vocalEndFreq)
    const processedPower = this.calculateFrequencyRangePower(processed, vocalStartFreq, vocalEndFreq)

    if (originalPower < 1e-10) return -60 // Very quiet original

    const suppression = 10 * Math.log10(processedPower / originalPower)
    return Math.max(-60, Math.min(0, suppression))
  }

  /**
   * Calculate dynamic range of processed audio
   */
  private calculateDynamicRange(audio: AudioBuffer): number {
    const data = audio.data
    const length = data.length

    // Calculate RMS in dB for different percentiles
    const samples = Array.from(data).map(s => Math.abs(s)).sort((a, b) => b - a)
    
    const peak = samples[Math.floor(samples.length * 0.01)] // 99th percentile
    const rms = samples[Math.floor(samples.length * 0.1)]   // 90th percentile

    if (rms < 1e-10) return 0

    const dynamicRange = 20 * Math.log10(peak / rms)
    return Math.max(0, Math.min(60, dynamicRange))
  }

  /**
   * Calculate spectral flatness (measure of noise-like quality)
   */
  private calculateSpectralFlatness(audio: AudioBuffer): number {
    const frameSize = 1024
    const data = audio.data
    let totalFlatness = 0
    let frameCount = 0

    for (let i = 0; i < data.length - frameSize; i += frameSize) {
      const frame = data.slice(i, i + frameSize)
      const spectrum = this.computeSpectrum(frame)
      const magnitudes = spectrum.map(c => complexMagnitude(c)).filter(m => m > 1e-10)

      if (magnitudes.length > 0) {
        const geometricMean = Math.pow(
          magnitudes.reduce((prod, mag) => prod * mag, 1),
          1 / magnitudes.length
        )
        const arithmeticMean = magnitudes.reduce((sum, mag) => sum + mag, 0) / magnitudes.length

        const flatness = geometricMean / arithmeticMean
        totalFlatness += flatness
        frameCount++
      }
    }

    return frameCount > 0 ? totalFlatness / frameCount : 0
  }

  /**
   * Calculate overall confidence score based on all metrics
   */
  public calculateConfidenceScore(metrics: {
    sdr: number, snr: number, sir: number, sar: number,
    frequencyCorrelation: number, vocalSuppression: number
  }): number {
    // Weighted scoring based on research importance
    const weights = {
      sdr: 0.3,
      snr: 0.2,
      sir: 0.25,
      sar: 0.1,
      correlation: 0.1,
      suppression: 0.05
    }

    // Normalize each metric to 0-1 scale
    const normalizedSDR = Math.max(0, Math.min(1, (metrics.sdr + 10) / 30))
    const normalizedSNR = Math.max(0, Math.min(1, (metrics.snr - 10) / 40))
    const normalizedSIR = Math.max(0, Math.min(1, (metrics.sir + 5) / 25))
    const normalizedSAR = Math.max(0, Math.min(1, (metrics.sar + 10) / 40))
    const normalizedCorrelation = Math.max(0, Math.min(1, metrics.frequencyCorrelation))
    const normalizedSuppression = Math.max(0, Math.min(1, (metrics.vocalSuppression + 30) / 30))

    const confidence = 
      weights.sdr * normalizedSDR +
      weights.snr * normalizedSNR +
      weights.sir * normalizedSIR +
      weights.sar * normalizedSAR +
      weights.correlation * normalizedCorrelation +
      weights.suppression * normalizedSuppression

    return Math.max(0, Math.min(1, confidence))
  }

  /**
   * Validate audio quality and provide recommendations
   */
  validateAudioQuality(metrics: AudioQualityMetrics): AudioValidationResult {
    const issues: string[] = []
    const recommendations: string[] = []
    
    let quality: 'excellent' | 'good' | 'acceptable' | 'poor'

    // Determine quality level
    if (metrics.sdr_db >= QUALITY_THRESHOLDS.excellent.sdr &&
        metrics.snr_db >= QUALITY_THRESHOLDS.excellent.snr &&
        metrics.sir_db >= QUALITY_THRESHOLDS.excellent.sir) {
      quality = 'excellent'
    } else if (metrics.sdr_db >= QUALITY_THRESHOLDS.good.sdr &&
               metrics.snr_db >= QUALITY_THRESHOLDS.good.snr &&
               metrics.sir_db >= QUALITY_THRESHOLDS.good.sir) {
      quality = 'good'
    } else if (metrics.sdr_db >= QUALITY_THRESHOLDS.acceptable.sdr &&
               metrics.snr_db >= QUALITY_THRESHOLDS.acceptable.snr &&
               metrics.sir_db >= QUALITY_THRESHOLDS.acceptable.sir) {
      quality = 'acceptable'
    } else {
      quality = 'poor'
    }

    // Identify specific issues
    if (metrics.sdr_db < QUALITY_THRESHOLDS.acceptable.sdr) {
      issues.push(`Low signal-to-distortion ratio: ${metrics.sdr_db.toFixed(1)} dB`)
      recommendations.push('Consider using higher quality source audio or different processing algorithm')
    }

    if (metrics.snr_db < QUALITY_THRESHOLDS.acceptable.snr) {
      issues.push(`High noise level: ${metrics.snr_db.toFixed(1)} dB SNR`)
      recommendations.push('Apply noise reduction preprocessing or use cleaner source material')
    }

    if (metrics.sir_db < QUALITY_THRESHOLDS.acceptable.sir) {
      issues.push(`Poor vocal separation: ${metrics.sir_db.toFixed(1)} dB SIR`)
      recommendations.push('Try different vocal separation method or adjust algorithm parameters')
    }

    if (metrics.vocal_suppression_db > QUALITY_THRESHOLDS.acceptable.vocal_suppression) {
      issues.push(`Insufficient vocal suppression: ${metrics.vocal_suppression_db.toFixed(1)} dB`)
      recommendations.push('Increase vocal suppression strength or use stereo-specific processing')
    }

    if (metrics.frequency_correlation < 0.7) {
      issues.push(`Low spectral correlation: ${(metrics.frequency_correlation * 100).toFixed(0)}%`)
      recommendations.push('Adjust processing to better preserve original frequency content')
    }

    if (metrics.confidence_score < 0.6) {
      issues.push(`Low overall confidence: ${(metrics.confidence_score * 100).toFixed(0)}%`)
      recommendations.push('Consider reprocessing with different settings or higher quality source')
    }

    return {
      isValid: quality !== 'poor',
      quality,
      issues,
      recommendations,
      metrics
    }
  }

  // Helper methods
  private validateAudioBuffers(audio1: AudioBuffer, audio2: AudioBuffer): void {
    if (!audio1.data || !audio2.data) {
      throw new Error('Invalid audio buffer data')
    }
    if (audio1.sampleRate !== audio2.sampleRate) {
      throw new Error('Sample rates must match')
    }
  }

  private computeSpectrum(frame: Float32Array): Complex[] {
    // Simple DFT implementation (in production, use FFT library)
    const N = frame.length
    const spectrum: Complex[] = []

    for (let k = 0; k < N; k++) {
      let real = 0
      let imag = 0

      for (let n = 0; n < N; n++) {
        const angle = -2 * Math.PI * k * n / N
        real += frame[n] * Math.cos(angle)
        imag += frame[n] * Math.sin(angle)
      }

      spectrum.push({ real, imag })
    }

    return spectrum
  }

  private calculateCorrelation(x: number[], y: number[]): number {
    if (x.length !== y.length) return 0

    const n = x.length
    const sumX = x.reduce((sum, val) => sum + val, 0)
    const sumY = y.reduce((sum, val) => sum + val, 0)
    const sumXY = x.reduce((sum, val, i) => sum + val * y[i], 0)
    const sumXX = x.reduce((sum, val) => sum + val * val, 0)
    const sumYY = y.reduce((sum, val) => sum + val * val, 0)

    const numerator = n * sumXY - sumX * sumY
    const denominator = Math.sqrt((n * sumXX - sumX * sumX) * (n * sumYY - sumY * sumY))

    return denominator > 0 ? numerator / denominator : 0
  }

  private calculateFrequencyRangePower(
    audio: AudioBuffer, 
    startFreq: number, 
    endFreq: number
  ): number {
    const frameSize = 1024
    const data = audio.data
    const sampleRate = audio.sampleRate
    let totalPower = 0
    let frameCount = 0

    for (let i = 0; i < data.length - frameSize; i += frameSize) {
      const frame = data.slice(i, i + frameSize)
      const spectrum = this.computeSpectrum(frame)

      const startBin = Math.floor(startFreq * frameSize / sampleRate)
      const endBin = Math.floor(endFreq * frameSize / sampleRate)

      let framePower = 0
      for (let bin = startBin; bin <= Math.min(endBin, spectrum.length - 1); bin++) {
        const magnitude = complexMagnitude(spectrum[bin])
        framePower += magnitude * magnitude
      }

      totalPower += framePower
      frameCount++
    }

    return frameCount > 0 ? totalPower / frameCount : 0
  }

  private estimateVocalSeparationQuality(original: AudioBuffer, processed: AudioBuffer): number {
    // Estimate vocal separation by comparing center channel energy
    // This is a simplified approach - in production use more sophisticated methods
    const vocalFreqRange = this.calculateFrequencyRangePower(processed, 200, 2000)
    const fullRange = this.calculateFrequencyRangePower(processed, 20, 20000)

    if (fullRange < 1e-10) return 0

    const vocalRatio = vocalFreqRange / fullRange
    return 10 * Math.log10(Math.max(0.01, vocalRatio))
  }
}

interface Complex {
  real: number
  imag: number
}

// Helper function to calculate magnitude of complex number
function complexMagnitude(c: Complex): number {
  return Math.sqrt(c.real * c.real + c.imag * c.imag)
}

// Export utility functions
export function createAudioBuffer(
  data: Float32Array, 
  sampleRate: number, 
  channels: number = 1
): AudioBuffer {
  return {
    data,
    sampleRate,
    channels,
    duration: data.length / sampleRate
  }
}

export function createMockAudioMetrics(quality: 'excellent' | 'good' | 'acceptable' | 'poor'): AudioQualityMetrics {
  const baseMetrics = {
    excellent: { sdr: 15, snr: 30, sir: 18, sar: 20, correlation: 0.95, suppression: -30 },
    good: { sdr: 10, snr: 22, sir: 12, sar: 15, correlation: 0.85, suppression: -22 },
    acceptable: { sdr: 6, snr: 16, sir: 8, sar: 10, correlation: 0.75, suppression: -16 },
    poor: { sdr: 2, snr: 10, sir: 4, sar: 5, correlation: 0.60, suppression: -8 }
  }

  const metrics = baseMetrics[quality]
  const analyzer = new AudioQualityAnalyzer()

  return {
    sdr_db: metrics.sdr + (Math.random() - 0.5) * 2,
    snr_db: metrics.snr + (Math.random() - 0.5) * 3,
    sir_db: metrics.sir + (Math.random() - 0.5) * 2,
    sar_db: metrics.sar + (Math.random() - 0.5) * 2,
    frequency_correlation: metrics.correlation + (Math.random() - 0.5) * 0.1,
    vocal_suppression_db: metrics.suppression + (Math.random() - 0.5) * 3,
    dynamic_range: 20 + Math.random() * 15,
    spectral_flatness: 0.3 + Math.random() * 0.4,
    confidence_score: analyzer.calculateConfidenceScore({
      sdr: metrics.sdr,
      snr: metrics.snr,
      sir: metrics.sir,
      sar: metrics.sar,
      frequencyCorrelation: metrics.correlation,
      vocalSuppression: metrics.suppression
    }),
    processing_time_ms: 100 + Math.random() * 500,
    sample_rate: 44100,
    duration_sec: 180 + Math.random() * 120
  }
}

// Export singleton instance
export const audioQualityAnalyzer = new AudioQualityAnalyzer()