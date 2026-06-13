import { memoize } from "@/lib/performance/memoize";

describe("memoize", () => {
  it("should cache function results", () => {
    let callCount = 0;
    const expensiveFn = (x: number) => {
      callCount++;
      return x * 2;
    };

    const memoizedFn = memoize(expensiveFn);

    expect(memoizedFn(5)).toBe(10);
    expect(callCount).toBe(1);

    expect(memoizedFn(5)).toBe(10);
    expect(callCount).toBe(1); // Should not call again
  });

  it("should handle different arguments separately", () => {
    let callCount = 0;
    const expensiveFn = (x: number) => {
      callCount++;
      return x * 2;
    };

    const memoizedFn = memoize(expensiveFn);

    memoizedFn(5);
    memoizedFn(10);
    memoizedFn(5);

    expect(callCount).toBe(2);
  });

  it("should handle multiple arguments", () => {
    let callCount = 0;
    const expensiveFn = (a: number, b: number) => {
      callCount++;
      return a + b;
    };

    const memoizedFn = memoize(expensiveFn);

    memoizedFn(1, 2);
    memoizedFn(1, 2);

    expect(callCount).toBe(1);
  });
});
