let cache:{token?:string,exp?:number} = {};

export const host = process.env.AMADEUS_HOST || "https://test.api.amadeus.com";

export async function token():Promise<string>{
  const now = Date.now()/1000;
  if(cache.token && cache.exp && cache.exp>now+30) return cache.token;
  
  const r = await fetch(host + "/v1/security/oauth2/token", {
    method:"POST",
    headers:{ "Content-Type":"application/x-www-form-urlencoded" },
    body:new URLSearchParams({
      grant_type:"client_credentials",
      client_id:process.env.AMADEUS_CLIENT_ID||"",
      client_secret:process.env.AMADEUS_CLIENT_SECRET||""
    })
  });
  
  if(!r.ok) throw new Error("amadeus_oauth_failed");
  const j = await r.json();
  cache = { token:j.access_token, exp: Math.floor(Date.now()/1000) + (j.expires_in||900) };
  return cache.token!;
}
