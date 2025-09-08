import { NextResponse } from 'next/server'
import { computeDepartureWindow } from '@/lib/arrivals'
export const runtime = 'nodejs'
export async function POST(req: Request){
  try{
    const body = await req.json()
    const result = computeDepartureWindow(body)
    return NextResponse.json({ ok:true, result })
  }catch(e:any){
    return NextResponse.json({ ok:false, error: e?.message ?? 'bad request' }, { status: 400 })
  }
}
