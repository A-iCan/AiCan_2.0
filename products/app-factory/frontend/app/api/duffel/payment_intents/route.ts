import { authHeaders } from "@/lib/duffel/client";
// POST { amount, currency } -> { id, client_token }
export async function POST(req: Request) {
  try{
    const { amount, currency } = await req.json();
    const r = await fetch("https://api.duffel.com/payments/payment_intents",{
      method:"POST", headers: authHeaders(), body: JSON.stringify({ data:{ amount:String(amount), currency }})
    });
    const txt = await r.text(); if(!r.ok) return new Response(txt, { status:r.status });
    const j:any = JSON.parse(txt);
    return Response.json({ ok:true, id:j.data.id, client_token:j.data.client_token });
  }catch(e:any){ return Response.json({ ok:false, error:e.message }, { status:400 }); }
}
