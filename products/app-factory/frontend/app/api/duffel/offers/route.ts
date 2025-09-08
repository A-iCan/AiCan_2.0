import { authHeaders } from "@/lib/duffel/client";
// POST { date, origin, destination, pax:["adult"|"child"|"infant_without_seat"], preferCarrier? }
export async function POST(req: Request) {
  try{
    const { date, origin, destination, pax, preferCarrier } = await req.json();
    const passengers = pax.map((t:string, i:number)=>({ id:`pas_${i+1}`, type:t }));
    const payload = { data: { cabin_class:"economy", passengers, slices:[{ origin, destination, departure_date: date }] } };
    const r = await fetch("https://api.duffel.com/air/offer_requests?return_offers=true",{ method:"POST", headers: authHeaders(), body: JSON.stringify(payload) });
    const txt = await r.text(); if(!r.ok) return new Response(txt, { status:r.status });
    const j:any = JSON.parse(txt); let offers = j?.data?.offers ?? [];
    if (preferCarrier) {
      offers = offers.filter((o:any)=>
        o.owner?.iata_code===preferCarrier ||
        o.slices?.some((s:any)=>s.segments?.some((seg:any)=>seg.marketing_carrier?.iata_code===preferCarrier || seg.operating_carrier?.iata_code===preferCarrier)));
    }
    if(!offers.length) return Response.json({ ok:false, reason:"no_offers" }, { status:404 });
    offers.sort((a:any,b:any)=> Number(a.total_amount)-Number(b.total_amount));
    const best = offers[0];
    return Response.json({ ok:true, offer:{ id:best.id, amount:best.total_amount, currency:best.total_currency, owner:best.owner?.iata_code }});
  }catch(e:any){ return Response.json({ ok:false, error:e.message }, { status:400 }); }
}
