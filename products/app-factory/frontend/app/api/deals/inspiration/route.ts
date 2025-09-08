import { host, token } from "@/lib/amadeus/client";

// GET /api/deals/inspiration?origin=SGN&maxPrice=600
export async function GET(req: Request) {
  try{
    const url = new URL(req.url);
    const origin = url.searchParams.get("origin")||"";
    const maxPrice = url.searchParams.get("maxPrice")||"";

    if (!origin) {
      return new Response(
        JSON.stringify({error:"origin required"}),
        {status:400}
      );
    }

    const t = await token();
    const q = new URLSearchParams({ origin, ...(maxPrice?{maxPrice}:{}) });
    const r = await fetch(`${host}/v1/shopping/flight-destinations?${q.toString()}`,{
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
