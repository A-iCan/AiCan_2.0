export const runtime = 'nodejs'
export async function POST(req: Request){
  if(!process.env.DUFFEL_TOKEN){
    return Response.json({ ok:false, reason:'DUFFEL_TOKEN not configured' }, { status:501 })
  }
  const payload = await req.json().catch(()=>({}))
  // TODO: call Duffel orders API in test mode
  return Response.json({ ok:true, confirmation: { id: 'TEST-ORDER-123', at: new Date().toISOString(), echo: payload } })
}
