export const runtime = 'nodejs'
// Initiates a Duffel test purchase if DUFFEL_TOKEN set; else returns 501
export async function POST(req: Request){
  if(!process.env.DUFFEL_TOKEN){
    return Response.json({ ok:false, reason:'DUFFEL_TOKEN not configured' }, { status:501 })
  }
  const payload = await req.json().catch(()=>({}))
  // TODO: Map payload -> Duffel offer selection; for now echo
  return Response.json({ ok:true, mode:'test', received: payload })
}
