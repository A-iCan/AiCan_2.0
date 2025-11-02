/**
 * Safe JSON parsing utility to prevent webhook crashes
 * Returns empty object if parsing fails
 */
export function safeJson(body: string): any {
  try {
    return JSON.parse(body);
  } catch (error) {
    console.warn('JSON parsing failed, returning empty object:', error);
    return {};
  }
}

/**
 * Safe request body parser for Next.js API routes
 */
export async function safeRequestJson(req: Request): Promise<any> {
  try {
    return await req.json();
  } catch (error) {
    console.warn('Request JSON parsing failed:', error);
    return {};
  }
}