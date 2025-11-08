/**
 * Utility functions
 */

/**
 * Generates all combinations of a specific size from an array.
 * @param array - The array to generate combinations from.
 * @param size - The size of each combination.
 * @returns An array of combinations.
 */
export function combinations<T>(array: T[], size: number): T[][] {
  const result: T[][] = [];
  function backtrack(combination: T[], start: number) {
    if (combination.length === size) {
      result.push([...combination]);
      return;
    }
    for (let i = start; i < array.length; i++) {
      combination.push(array[i]);
      backtrack(combination, i + 1);
      combination.pop();
    }
  }
  backtrack([], 0);
  return result;
}
