/**
 * API Configuration with graceful degradation
 * Handles missing environment variables safely
 */

export interface ApiConfig {
  geminiApiKey: string | null;
  apiBaseUrl: string;
  isProduction: boolean;
  hasGeminiKey: boolean;
}

// Check for Gemini API key from environment
const getGeminiApiKey = (): string | null => {
  // Try multiple environment variable names for flexibility
  const key = import.meta.env.VITE_GEMINI_API_KEY ||
              import.meta.env.GEMINI_API_KEY ||
              null;

  if (!key) {
    console.warn('[API Config] Gemini API key not found in environment variables');
    console.warn('[API Config] Set VITE_GEMINI_API_KEY in Vercel dashboard');
  }

  return key;
};

// Get API base URL with fallback
const getApiBaseUrl = (): string => {
  const envBase = import.meta.env.VITE_API_BASE_URL;
  if (envBase && typeof envBase === 'string' && envBase.trim().length > 0) {
    return envBase.replace(/\/$/, '');
  }

  if (typeof window !== 'undefined' && window.location?.origin) {
    return window.location.origin;
  }

  return 'http://localhost:3001';
};

// Detect production environment
const isProductionEnvironment = (): boolean => {
  return import.meta.env.PROD === true ||
         window.location.hostname.includes('vercel.app');
};

// Create and export configuration
export const apiConfig: ApiConfig = {
  geminiApiKey: getGeminiApiKey(),
  apiBaseUrl: getApiBaseUrl(),
  isProduction: isProductionEnvironment(),
  hasGeminiKey: getGeminiApiKey() !== null
};

// Log configuration status (only in development)
if (!apiConfig.isProduction) {
  console.log('[API Config] Configuration loaded:', {
    hasGeminiKey: apiConfig.hasGeminiKey,
    apiBaseUrl: apiConfig.apiBaseUrl,
    isProduction: apiConfig.isProduction
  });
}

// Export helper function to check if API is available
export const isGeminiApiAvailable = (): boolean => {
  return apiConfig.hasGeminiKey;
};

// Export error message for missing API key
export const getMissingApiKeyMessage = (): string => {
  if (apiConfig.isProduction) {
    return 'The application is not fully configured. Please contact support.';
  } else {
    return 'Gemini API key not found. Please set VITE_GEMINI_API_KEY in your environment.';
  }
};

export default apiConfig;
