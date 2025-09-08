import { NextRequest, NextResponse } from "next/server";
import { SearchRequestSchema } from "@/lib/search/contracts";
import { aggregateSearch } from "@/lib/search/aggregate";

export const dynamic = "force-dynamic";

export async function POST(req: NextRequest){
  try{
    const body = await req.json();
    const parsed = SearchRequestSchema.parse(body);
    const resp = await aggregateSearch(parsed);
    return NextResponse.json(resp, { status: 200 });
  }catch(err:any){
    return NextResponse.json({ ok:false, error:"search_error", detail: err?.message ?? "unknown" }, { status: 400 });
  }
}
