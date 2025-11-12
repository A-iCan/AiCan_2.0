// tests/engine.ordering.spec.ts
import { isLegalArrangement } from '../packages/engine/src/legality';
import { Card } from '../packages/engine/src/types';

function cs(xs: [number,string][]): Card[] { return xs.map(([r,s])=>({ r: r as any, s: s as any })); }

describe('Legality: Front vs Middle Bridge Rule', () => {
  it('Front QQx vs Middle QQxxx with worse kickers is legal', ()=>{
    const front = cs([[12,'H'],[12,'D'],[14,'C']]); // Q,Q,A
    const middle = cs([[12,'S'],[12,'C'],[7,'C'],[4,'D'],[2,'S']]);
    const back = cs([[14,'H'],[13,'H'],[11,'H'],[10,'H'],[9,'H']]); // strong back
    expect(isLegalArrangement({ back, middle, front })).toBe(true);
  });

  it('Front 999 vs Middle trips 888 is foul', ()=>{
    const front = cs([[9,'C'],[9,'D'],[9,'S']]);
    const middle = cs([[8,'C'],[8,'D'],[8,'S'],[2,'H'],[3,'D']]);
    const back = cs([[14,'H'],[13,'H'],[11,'H'],[10,'H'],[9,'H']]);
    expect(isLegalArrangement({ back, middle, front })).toBe(false);
  });
});

