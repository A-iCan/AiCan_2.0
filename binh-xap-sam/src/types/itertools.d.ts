declare module 'itertools' {
  export function combinations<T>(iterable: Iterable<T>, r: number): IterableIterator<T[]>;
}
