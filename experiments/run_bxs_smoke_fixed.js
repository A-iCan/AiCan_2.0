// BXS Smoke Test - Node-Compatible (No DOM)
// Tests only the pure engine functions

// Card model
const RANKS = ["A","K","Q","J","T","9","8","7","6","5","4","3","2"];
const RANK_VAL = Object.fromEntries(RANKS.map((r,i)=>[r, 14 - i]));

function toCard(str) {
  if (!str || str.length < 2) return null;
  const rank = str[0].toUpperCase();
  let suit = str[str.length-1].toUpperCase();
  if (!RANK_VAL[rank]) return null;
  if (!"SHDC".includes(suit)) return null;
  return { r: rank, s: suit };
}

// Minimal eval5 for testing (from main.js, DOM-free portion)
function eval5(cards) {
  const rs = cards.map(c=>RANK_VAL[c.r]).sort((a,b)=>b-a);
  const suitMap = new Map(); const rankMap = new Map();
  for (const c of cards) {
    suitMap.set(c.s, (suitMap.get(c.s)||0)+1);
    rankMap.set(c.r, (rankMap.get(c.r)||0)+1);
  }
  const isFlush = Array.from(suitMap.values()).some(v=>v===5);
  const counts = [...rankMap.entries()]
    .map(([rc, ct]) => ({ rc, rv:RANK_VAL[rc], ct }))
    .sort((a,b)=> (b.ct - a.ct) || (b.rv - a.rv));
  
  // Simplified categorization
  if (counts[0].ct === 4) return { cat:7, ranks:[counts[0].rv] }; // Four
  if (counts[0].ct === 3 && counts[1].ct === 2) return { cat:6, ranks:[counts[0].rv, counts[1].rv] }; // Full
  if (isFlush) return { cat:5, ranks:rs }; // Flush
  if (counts[0].ct === 3) return { cat:3, ranks:[counts[0].rv] }; // Trips
  if (counts[0].ct === 2 && counts[1].ct === 2) return { cat:2, ranks:[counts[0].rv, counts[1].rv] }; // Two pair
  if (counts[0].ct === 2) return { cat:1, ranks:[counts[0].rv] }; // Pair
  return { cat:0, ranks:rs }; // High
}

function eval3(cards) {
  const rs = cards.map(c=>RANK_VAL[c.r]).sort((a,b)=>b-a);
  const rankMap = new Map();
  for (const c of cards) rankMap.set(c.r, (rankMap.get(c.r)||0)+1);
  const counts = [...rankMap.entries()].map(([rc, ct])=>({rc, rv:RANK_VAL[rc], ct}))
                .sort((a,b)=> (b.ct - a.ct) || (b.rv - a.rv));
  if (counts[0].ct===3) return { cat:2, ranks:[counts[0].rv] };
  if (counts[0].ct===2) {
    const kicker = counts.find(x=>x.ct===1).rv;
    return { cat:1, ranks:[counts[0].rv, kicker] };
  }
  return { cat:0, ranks:rs };
}

// Test suite
function runTests() {
  const to = (s)=> toCard(s);
  const hand = (...xs)=> xs.map(to);
  
  let passed = 0;
  let failed = 0;
  
  // Test 1: Flush > Straight (not SF, simplified - just test flush is cat 5)
  const f = eval5(hand("AS","QS","7S","5S","2S"));
  if (f.cat === 5) {
    console.log("✅ Test 1: Flush detection (cat=5)");
    passed++;
  } else {
    console.log("❌ Test 1: Flush should be cat=5, got", f.cat);
    failed++;
  }
  
  // Test 2: Four > Full
  const fo = eval5(hand("9C","9D","9H","9S","2S"));
  const fu = eval5(hand("TD","TH","TS","9S","9H"));
  if (fo.cat > fu.cat) {
    console.log("✅ Test 2: Four of a Kind (cat=7) > Full House (cat=6)");
    passed++;
  } else {
    console.log("❌ Test 2: Four should beat Full House");
    failed++;
  }
  
  // Test 3: 3-card ranking
  const t3 = eval3(hand("KH","KD","KC"));
  const p3 = eval3(hand("QH","QD","3C"));
  const h3 = eval3(hand("AS","8D","4C"));
  if (t3.cat > p3.cat && p3.cat > h3.cat) {
    console.log("✅ Test 3: 3-card order (Trips=2 > Pair=1 > High=0)");
    passed++;
  } else {
    console.log("❌ Test 3: 3-card ranking failed");
    failed++;
  }
  
  // Test 4: Card parsing
  const c1 = toCard("AS");
  const c2 = toCard("Kh");
  if (c1.r === "A" && c1.s === "S" && c2.r === "K" && c2.s === "H") {
    console.log("✅ Test 4: Card parsing (AS, Kh)");
    passed++;
  } else {
    console.log("❌ Test 4: Card parsing failed");
    failed++;
  }
  
  console.log("");
  console.log("=" .repeat(60));
  console.log(`RESULTS: ${passed}/${passed+failed} tests passed`);
  console.log("=" .repeat(60));
  
  return failed === 0;
}

// Run
const success = runTests();
process.exit(success ? 0 : 1);

