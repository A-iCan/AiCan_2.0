export type Suit = 'C' | 'D' | 'H' | 'S';
export type Rank = 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14;
export type Card = {
    r: Rank;
    s: Suit;
};
export type CardStr = string;
export type FiveKind = 'straight_flush' | 'four' | 'full_house' | 'flush' | 'straight' | 'trips' | 'two_pair' | 'pair' | 'high';
export type ThreeKind = 'trips' | 'pair' | 'high';
export type FiveEval = {
    kind: FiveKind;
    key: number[];
    cards?: Card[];
};
export type ThreeEval = {
    kind: ThreeKind;
    key: number[];
    groupRank?: number;
    cards?: Card[];
};
export interface Arrangement {
    back: Card[];
    middle: Card[];
    front: Card[];
}
export interface Rules {
    perHandPoint: number;
    scoopBonus: number;
    royaltiesOnFoul: boolean;
    backRoyalty: (k: FiveKind, key: number[]) => number;
    midRoyalty: (k: FiveKind, key: number[]) => number;
    frontRoyaltyPair: (pairRank: Rank) => number;
    frontRoyaltyTrips: (tripRank: Rank) => number;
    specials?: Array<{
        name: string;
        payout: number;
        detector: (all13: Card[]) => boolean;
        precedence: number;
    }>;
}
export type ScoreBreakdown = {
    foul: boolean;
    rows?: {
        back: number;
        middle: number;
        front: number;
    };
    scoop?: 1 | -1 | 0;
    myRoyalties?: number;
    oppRoyalties?: number;
    total: number;
};
export type EVResult = {
    mean: number;
    sd: number;
    n: number;
    pScoop: number;
    ci95: [number, number];
    convergence: boolean;
    seed?: number;
};
//# sourceMappingURL=types.d.ts.map