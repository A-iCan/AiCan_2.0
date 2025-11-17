import { Card, ThreeEval } from './types';
export declare function rank3(cs: Card[]): ThreeEval;
export declare function cmp3(a: ThreeEval, b: ThreeEval): number;
export declare function middleAsFrontClass(middle5: Card[]): {
    kind: 'trips' | 'pair' | 'high';
    groupRank?: number;
};
//# sourceMappingURL=rank3.d.ts.map