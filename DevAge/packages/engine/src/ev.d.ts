import { Arrangement, Card, Rules } from './types';
export type EVResult = {
    mean: number;
    sd: number;
    n: number;
    pScoop: number;
    ci95: [number, number]; // 95% confidence interval for mean
    convergence: boolean;    // Has the estimate converged? (CI width < 0.5)
};
export declare function estimateEV(my: Arrangement, rules: Rules, samples: Card[][], all52: Card[]): EVResult;
export declare const T_VALUES_95: Record<number, number>;
export declare function getTValue(n: number): number;
//# sourceMappingURL=ev.d.ts.map