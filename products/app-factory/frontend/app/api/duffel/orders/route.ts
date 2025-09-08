import { authHeaders } from "@/lib/duffel/client";
// POST { offer_id, passengers:[{id,type,given_name,family_name,born_on,infant_on_adult_id?}] }
export async function POST(req: Request) {
  try{
    const { offer_id, passengers } = await req.json();
    const data:any = {
      type:"orders",
      selected_offers:[offer_id],
      passengers: passengers.map((p:any)=>({
        id:p.id, type:p.type, title:p.title ?? "mr",
        given_name:p.given_name, family_name:p.family_name, born_on:p.born_on,
        infant_on_adult: p.infant_on_adult_id ? { id:p.infant_on_adult_id } : undefined
      }))
    };
    const r = await fetch("https://api.duffel.com/air/orders",{ method:"POST", headers: authHeaders(), body: JSON.stringify({ data }) });
    const txt = await r.text();
    return new Response(txt, { status: r.status, headers: { "Content-Type":"application/json" }});
  }catch(e:any){ return Response.json({ ok:false, error:e.message }, { status:400 }); }
}
