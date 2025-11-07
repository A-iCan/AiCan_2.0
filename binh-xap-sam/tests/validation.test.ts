import { tokenizeCards, validateCardTokens, Cards13 } from '../src/validation/manualCards';

describe('Card Tokenization and Validation', () => {
  describe('tokenizeCards', () => {
    it('handles space-separated input', () => {
      const result = tokenizeCards('As Kh Qd Jc 10h 9h 8s 7d 6c 5c 4s 3d 2h');
      expect(result).toEqual(['As', 'Kh', 'Qd', 'Jc', '10h', '9h', '8s', '7d', '6c', '5c', '4s', '3d', '2h']);
    });

    it('handles comma-separated input', () => {
      const result = tokenizeCards('As,Kh,Qd,Jc,10h,9h,8s,7d,6c,5c,4s,3d,2h');
      expect(result).toEqual(['As', 'Kh', 'Qd', 'Jc', '10h', '9h', '8s', '7d', '6c', '5c', '4s', '3d', '2h']);
    });

    it('handles mixed separators', () => {
      const result = tokenizeCards('As, Kh Qd, Jc 10h');
      expect(result).toEqual(['As', 'Kh', 'Qd', 'Jc', '10h']);
    });

    it('returns empty array for empty input', () => {
      expect(tokenizeCards('')).toEqual([]);
      expect(tokenizeCards('   ')).toEqual([]);
    });

    it('handles null/undefined gracefully', () => {
      expect(tokenizeCards(null as any)).toEqual([]);
      expect(tokenizeCards(undefined as any)).toEqual([]);
    });
  });

  describe('validateCardTokens', () => {
    it('validates exactly 13 unique cards', () => {
      const tokens = ['As', 'Kh', 'Qd', 'Jc', '10h', '9h', '8s', '7d', '6c', '5c', '4s', '3d', '2h'];
      const result = validateCardTokens(tokens);
      expect(result.success).toBe(true);
      if (result.success) {
        expect(result.data).toHaveLength(13);
      }
    });

    it('rejects empty array', () => {
      const result = validateCardTokens([]);
      expect(result.success).toBe(false);
      if (!result.success) {
        expect(result.error).toContain('exactly 13 cards');
      }
    });

    it('rejects wrong count (too few)', () => {
      const result = validateCardTokens(['As', 'Kh', 'Qd']);
      expect(result.success).toBe(false);
      if (!result.success) {
        expect(result.error).toContain('exactly 13 cards');
      }
    });

    it('rejects wrong count (too many)', () => {
      const tokens = ['As', 'Kh', 'Qd', 'Jc', '10h', '9h', '8s', '7d', '6c', '5c', '4s', '3d', '2h', 'Ac'];
      const result = validateCardTokens(tokens);
      expect(result.success).toBe(false);
      if (!result.success) {
        expect(result.error).toContain('exactly 13 cards');
      }
    });

    it('rejects duplicate cards', () => {
      const tokens = ['As', 'As', 'Kh', 'Qd', 'Jc', '10h', '9h', '8s', '7d', '6c', '5c', '4s', '3d'];
      const result = validateCardTokens(tokens);
      expect(result.success).toBe(false);
      if (!result.success) {
        expect(result.error).toContain('unique');
      }
    });

    it('rejects invalid card format', () => {
      const tokens = ['INVALID', 'Kh', 'Qd', 'Jc', '10h', '9h', '8s', '7d', '6c', '5c', '4s', '3d', '2h'];
      const result = validateCardTokens(tokens);
      expect(result.success).toBe(false);
      if (!result.success) {
        expect(result.error).toContain('tokens like');
      }
    });

    it('accepts valid 10 rank', () => {
      const tokens = ['10h', 'As', 'Kh', 'Qd', 'Jc', '9h', '8s', '7d', '6c', '5c', '4s', '3d', '2h'];
      const result = validateCardTokens(tokens);
      expect(result.success).toBe(true);
    });

    it('is case-insensitive for uniqueness check', () => {
      const tokens = ['As', 'as', 'Kh', 'Qd', 'Jc', '10h', '9h', '8s', '7d', '6c', '5c', '4s', '3d'];
      const result = validateCardTokens(tokens);
      expect(result.success).toBe(false);
      if (!result.success) {
        expect(result.error).toContain('unique');
      }
    });
  });

  describe('Cards13 schema', () => {
    it('validates correct format via Zod', () => {
      const result = Cards13.safeParse(['As', 'Kh', 'Qd', 'Jc', '10h', '9h', '8s', '7d', '6c', '5c', '4s', '3d', '2h']);
      expect(result.success).toBe(true);
    });

    it('rejects via Zod when count wrong', () => {
      const result = Cards13.safeParse(['As', 'Kh']);
      expect(result.success).toBe(false);
    });
  });
});

