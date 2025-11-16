function isFlush(cs) {
    if (cs.length === 0)
        return false;
    const s = cs[0].s;
    return cs.every(c => c.s === s);
}
function straightHigh(cs) {
    const ranks = [...new Set(cs.map(c => c.r))].sort((a, b) => b - a);
    if (ranks.length !== 5)
        return 0;
    const hi = ranks[0];
    // normal straight
    const ok = ranks.every((r, i) => r === hi - i);
    if (ok)
        return hi;
    // wheel (A,5,4,3,2)
    const wheel = JSON.stringify(ranks) === JSON.stringify([14, 5, 4, 3, 2]);
    return wheel ? 5 : 0;
}
export function rank5(cs) {
    if (cs.length !== 5)
        throw new Error('rank5 needs 5 cards');
    const counts = new Map();
    cs.forEach(c => counts.set(c.r, (counts.get(c.r) ?? 0) + 1));
    const entries = [...counts.entries()].sort((a, b) => b[1] - a[1] || b[0] - a[0]);
    const groups = entries.map(([r, c]) => ({ r, c }));
    const flush = isFlush(cs);
    const sh = straightHigh(cs);
    if (flush && sh)
        return { kind: 'straight_flush', key: [sh, ...cs.map(c => c.r).sort((a, b) => b - a)] };
    if (groups[0].c === 4)
        return { kind: 'four', key: [groups[0].r, groups[1].r] };
    if (groups[0].c === 3 && groups[1].c === 2)
        return { kind: 'full_house', key: [groups[0].r, groups[1].r] };
    if (flush)
        return { kind: 'flush', key: cs.map(c => c.r).sort((a, b) => b - a) };
    if (sh)
        return { kind: 'straight', key: [sh] };
    if (groups[0].c === 3) {
        const kickers = entries.filter(e => e[1] === 1).map(e => e[0]).sort((a, b) => b - a);
        return { kind: 'trips', key: [groups[0].r, ...kickers] };
    }
    if (groups[0].c === 2 && groups[1].c === 2) {
        const pairHi = Math.max(groups[0].r, groups[1].r);
        const pairLo = Math.min(groups[0].r, groups[1].r);
        const kickerEntry = entries.find(e => e[1] === 1);
        if (!kickerEntry)
            throw new Error('two_pair requires a kicker');
        return { kind: 'two_pair', key: [pairHi, pairLo, kickerEntry[0]] };
    }
    if (groups[0].c === 2) {
        const pair = groups[0].r;
        const kickers = entries.filter(e => e[1] === 1).map(e => e[0]).sort((a, b) => b - a);
        return { kind: 'pair', key: [pair, ...kickers] };
    }
    return { kind: 'high', key: cs.map(c => c.r).sort((a, b) => b - a) };
}
export function cmp5(a, b) {
    const order = ['high', 'pair', 'two_pair', 'trips', 'straight', 'flush', 'full_house', 'four', 'straight_flush'];
    const ca = order.indexOf(a.kind), cb = order.indexOf(b.kind);
    if (ca !== cb)
        return Math.sign(ca - cb); // higher index is stronger
    const la = a.key, lb = b.key;
    for (let i = 0; i < Math.max(la.length, lb.length); i++) {
        const d = (la[i] ?? 0) - (lb[i] ?? 0);
        if (d !== 0)
            return Math.sign(d);
    }
    return 0;
}
//# sourceMappingURL=rank5.js.map