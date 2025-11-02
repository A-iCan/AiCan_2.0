export function authHeaders(){
  const apiKey = process.env.DUFFEL_API_KEY || process.env.DUFFEL_ACCESS_TOKEN;
  if(!apiKey) throw new Error('DUFFEL_API_KEY / DUFFEL_ACCESS_TOKEN missing');
  return {
    Authorization: `Bearer ${apiKey}`,
    Accept: 'application/json',
    'Content-Type': 'application/json',
    'Duffel-Version': 'v2'
  } as const;
}
