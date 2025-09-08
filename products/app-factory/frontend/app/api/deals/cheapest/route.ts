import { host, token } from "@/lib/amadeus/client";

// GET /api/deals/cheapest?origin=SGN&destination=PDX
export async function GET(req: Request) {
  try{
    const url = new URL(req.url);
    const origin = url.searchParams.get("origin")||"";
    const destination = url.searchParams.get("destination")||"";

    if (!origin || !destination) {
      return new Response(
        JSON.stringify({error:"origin & destination required"}),
        {status:400}
      );
    }

    const t = await token();
    const q = new URLSearchParams({ origin, destination });
    const r = await fetch(`${host}/v1/shopping/flight-dates?${q.toString()}`,{
      headers:{ "Authorization":`Bearer ${t}` }
    });

    const txt = await r.text();
    return new Response(txt,{
      status:r.status,
      headers:{
        "Content-Type":"application/json",
        "Cache-Control":"no-store"
      }
    });
  }catch(e:any){
    return new Response(
      JSON.stringify({error:e.message}),
      {status:400}
    );
  }
}
