import { Arrangement, Rules, ScoreBreakdown } from './types';
import { isLegalArrangement } from './legality';
import { rank5, cmp5 } from './rank5';
import { rank3, cmp3 } from './rank3';

function rowPoint(x: number, p: number): number { return x>0 ? +p : x<0 ? -p : 0; }

function royaltiesOf(a: Arrangement, rules: Rules): number {
  const rb = rank5(a.back); const rm = rank5(a.middle); const rf = rank3(a.front);
  let sum = 0;
  sum += rules.backRoyalty(rb.kind, rb.key);
  sum += rules.midRoyalty(rm.kind, rm.key);
  if (rf.kind === 'trips') sum += rules.frontRoyaltyTrips(rf.key[0] as any);
  if (rf.kind === 'pair')  sum += rules.frontRoyaltyPair(rf.key[0] as any);
  return sum;
}

export function scoreHeadsUp(my: Arrangement, opp: Arrangement, rules: Rules): ScoreBreakdown {
  const myLegal = isLegalArrangement(my);
  const opLegal = isLegalArrangement(opp);

  if (!myLegal || !opLegal) {
    if (myLegal && !opLegal) return { foul:false, rows:{back:0,middle:0,front:0}, scoop:1, myRoyalties: rules.royaltiesOnFoul? royaltiesOf(my, rules):0, oppRoyalties:0, total: 3*rules.perHandPoint + rules.scoopBonus + (rules.royaltiesOnFoul? royaltiesOf(my, rules):0) };
    if (!myLegal && opLegal) return { foul:true,  rows:{back:0,middle:0,front:0}, scoop:-1, myRoyalties:0, oppRoyalties: rules.royaltiesOnFoul? royaltiesOf(opp, rules):0, total: -(3*rules.perHandPoint + rules.scoopBonus) - (rules.royaltiesOnFoul? royaltiesOf(opp, rules):0) };
    return { foul:true, total:0 };
  }

  const b = rowPoint(cmp5(rank5(my.back),   rank5(opp.back)),   rules.perHandPoint);
  const m = rowPoint(cmp5(rank5(my.middle), rank5(opp.middle)), rules.perHandPoint);
  const f = rowPoint(cmp3(rank3(my.front),  rank3(opp.front)),  rules.perHandPoint);
  const scoop = (b>0 && m>0 && f>0) ? 1 : (b<0 && m<0 && f<0) ? -1 : 0;
  const myR = royaltiesOf(my, rules);
  const opR = rules.royaltiesBothSides ? royaltiesOf(opp, rules) : 0;
  const total = b + m + f + (scoop ? scoop*rules.scoopBonus : 0) + (myR - opR);
  return { foul:false, rows:{back:b,middle:m,front:f}, scoop, myRoyalties:myR, oppRoyalties:opR, total };
}

