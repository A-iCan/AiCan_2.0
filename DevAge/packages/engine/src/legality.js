import { rank5, cmp5 } from './rank5';
import { rank3, middleAsFrontClass } from './rank3';
export function isLegalArrangement(a) {
    if (a.back.length !== 5 || a.middle.length !== 5 || a.front.length !== 3)
        return false;
    // Back ≥ Middle (5v5 poker compare)
    const rb = rank5(a.back), rm = rank5(a.middle);
    if (cmp5(rb, rm) < 0)
        return false;
    // Middle ≥ Front (3v5 bridge): class then group-rank only; NO kickers
    const rf = rank3(a.front);
    const mf = middleAsFrontClass(a.middle);
    // If front is trips, middle must be trips and groupRank ≥ front.groupRank
    if (rf.kind === 'trips') {
        if (mf.kind !== 'trips')
            return false;
        if ((mf.groupRank ?? 0) < (rf.groupRank ?? 0))
            return false;
        return true;
    }
    // If front is pair, middle must be ≥ pair; if pair, compare pair ranks only.
    if (rf.kind === 'pair') {
        if (mf.kind === 'high')
            return false;
        if (mf.kind === 'pair' && (mf.groupRank ?? 0) < (rf.groupRank ?? 0))
            return false;
        return true;
    }
    // Front high: any middle class (high/pair/trips) is ≥ high
    return true;
}
//# sourceMappingURL=legality.js.map