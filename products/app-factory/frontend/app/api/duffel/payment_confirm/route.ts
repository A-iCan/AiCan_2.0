import { authHeaders } from "@/lib/duffel/client";
// POST { payment_intent_id }
export async function POST(req: Request) {
  try{
    const { payment_intent_id } = await req.json();
    const r = await fetch(`https://api.duffel.com/payments/payment_intents/${payment_intent_id}/actions/confirm`, { method:"POST", headers: authHeaders() });
    const txt = await r.text();
    return new Response(txt, { status: r.status, headers: { "Content-Type":"application/json" }});
  }catch(e:any){ return Response.json({ ok:false, error:e.message }, { status:400 }); }
}
