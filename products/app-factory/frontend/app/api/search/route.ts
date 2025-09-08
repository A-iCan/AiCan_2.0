import { NextResponse } from 'next/server'
import { AggregatorAgent } from '@/lib/aggregator'
import { SkyscannerStub } from '@/lib/providers/skyscanner.stub'

export const runtime = 'nodejs'

export async function POST(req: Request){
  try{
    const body = await req.json()
    const required = ['origin','destination','arriveByLocal','destinationTz','minDurationMins','maxDurationMins']
    for (const k of required) if (!(k in body)) throw new Error(`missing_${k}`)
    const agg = new AggregatorAgent([SkyscannerStub]) // add real providers later
    const data = await agg.planByArrival(body)
    return NextResponse.json(data)
  }catch(e:any){
    return NextResponse.json({ ok:false, error: e?.message ?? 'bad_request' }, { status: 400 })
  }
}
