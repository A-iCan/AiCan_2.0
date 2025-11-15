import { Arrangement, Card, Rules } from './types';
export declare function getTValue(sampleCount: number): number;
export type EVResult = {
    mean: number;
    sd: number;
    n: number;
    pScoop: number;
    ci95: [number, number];
    convergence: boolean;
};
export declare function estimateEV(my: Arrangement, rules: Rules, samples: Card[][], all52: Card[]): EVResult;
//# sourceMappingURL=ev.d.ts.map