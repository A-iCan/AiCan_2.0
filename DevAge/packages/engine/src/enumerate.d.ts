import { Arrangement, Card } from './types';
export declare function combos5(n: number): number[][];
export type BeamParams = {
    backTopK?: number;
    middleTopK?: number;
};
export declare function enumerateArrangements(cards13: Card[], beam?: BeamParams): Arrangement[];
//# sourceMappingURL=enumerate.d.ts.map