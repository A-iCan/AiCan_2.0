// Dual-mode Search (arrival-based + departure-based) with simple 1- or 2-leg combos
// Virtual interlining-ready: swap mock with GDS/Skyscanner later; keep contract stable.
function iso(s){ try { return new Date(s).toISOString() } catch { return null } }
function dt(s){ return new Date(s) }

const MOCK_LEGS = [
  // SFO -> hubs
  { from:'SFO', to:'ORD', depart:'2025-09-10T05:30:00-07:00', arrive:'2025-09-10T11:50:00-05:00', carrier:'UA', price:180 },
  { from:'SFO', to:'DFW', depart:'2025-09-10T06:10:00-07:00', arrive:'2025-09-10T11:50:00-05:00', carrier:'AA', price:160 },
  { from:'SFO', to:'ATL', depart:'2025-09-10T07:00:00-07:00', arrive:'2025-09-10T15:05:00-04:00', carrier:'DL', price:170 },
  // hubs -> JFK
  { from:'ORD', to:'JFK', depart:'2025-09-10T13:30:00-05:00', arrive:'2025-09-10T16:40:00-04:00', carrier:'UA', price:120 },
  { from:'DFW', to:'JFK', depart:'2025-09-10T14:10:00-05:00', arrive:'2025-09-10T18:30:00-04:00', carrier:'AA', price:130 },
  { from:'ATL', to:'JFK', depart:'2025-09-10T17:40:00-04:00', arrive:'2025-09-10T19:52:00-04:00', carrier:'DL', price:110 },
  // directs
  { from:'SFO', to:'JFK', depart:'2025-09-10T08:30:00-07:00', arrive:'2025-09-10T17:00:00-04:00', carrier:'DL', price:399 },
  { from:'SFO', to:'JFK', depart:'2025-09-10T10:00:00-07:00', arrive:'2025-09-10T18:00:00-04:00', carrier:'AA', price:412 }
]

function combineTwoLegs(from,to,opts={minLay:50,maxLay:300}) {
  const first = MOCK_LEGS.filter(l=>l.from===from)
  const second = MOCK_LEGS.filter(l=>l.to===to)
  const out=[]
  for (const a of first) for (const b of second) {
    if (a.to!==b.from) continue
    const lay = (dt(b.depart) - dt(a.arrive))/60000
    if (lay < opts.minLay || lay > opts.maxLay) continue
    out.push({ legs:[a,b], from, to,
      depart:a.depart, arrive:b.arrive,
      virtualInterline:true, layoverMin:lay, price:(a.price+b.price)*0.98 /* VI discount */
    })
  }
  return out
}

function fmt(it){ return ({...it, departISO: iso(it.depart), arriveISO: iso(it.arrive)}) }

export default function handler(req,res){
  const { from='SFO', to='JFK', mode='arrive', arrive_by, depart_at } = req.query
  const direct = MOCK_LEGS.filter(l=>l.from===from && l.to===to).map(l=>({legs:[l],...l,virtualInterline:false}))
  const vi = combineTwoLegs(from,to)
  let all = direct.concat(vi).map(fmt)

  if (mode==='arrive' && arrive_by) {
    all = all.filter(x=> dt(x.arrive) <= dt(arrive_by))
      .sort((a,b)=> dt(a.arrive)-dt(b.arrive) || a.price-b.price)
  } else if (mode==='depart' && depart_at) {
    all = all.filter(x=> dt(x.depart) >= dt(depart_at))
      .sort((a,b)=> dt(a.depart)-dt(b.depart) || a.price-b.price)
  } else {
    all = all.sort((a,b)=> a.price-b.price)
  }
  
  res.status(200).json({
    mode, from, to, count: all.length,
    results: all.slice(0,6),
    policy: { minLayoverMin:50, maxLayoverMin:300, missedConnectionProtection:'planned' }
  })
}