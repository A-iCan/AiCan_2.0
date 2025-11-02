export const runtime = 'nodejs'
// import { DateTime } from 'luxon' // temporarily disabled for deployment

export async function POST(req: Request){
  try{
    const body = await req.json()
    const { origin, destination, arriveByLocal, prefs } = body || {}
    if(!origin || !destination || !arriveByLocal){
      return Response.json({ ok:false, reason:'origin, destination, arriveByLocal required' }, { status:400 })
    }
    // Assume long-haul + connection behavior heuristics; real impl uses GDS/DUFFEL search
    const minLay = Number(prefs?.minLayoverMins ?? 90)
    
    // Temporary simple date handling without luxon
    const arriveDate = new Date(arriveByLocal)
    if(isNaN(arriveDate.getTime())){ 
      return Response.json({ ok:false, reason:'invalid arriveByLocal' }, { status:400 }) 
    }

    // naive estimate: 16h block time SGN->PDX w/ intl connection + buffers
    const blockHours = 16
    const earliestTime = new Date(arriveDate.getTime() - (blockHours + 6) * 60 * 60 * 1000)
    const latestTime = new Date(arriveDate.getTime() - (blockHours + Math.max(2, minLay/60)) * 60 * 60 * 1000)
    
    const earliest = earliestTime.toISOString()
    const latest = latestTime.toISOString()

    return Response.json({ ok:true, window:{ earliest, latest } })
  }catch(e){
    return Response.json({ ok:false, reason:'bad request' }, { status:400 })
  }
}
