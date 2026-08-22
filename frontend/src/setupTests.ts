import "@testing-library/jest-dom/vitest";

// jsdom doesn't implement ResizeObserver; recharts' ResponsiveContainer
// needs one to mount. A no-op stub is enough for tests — they don't assert
// on resize behavior.
class ResizeObserverStub {
  observe() {}
  unobserve() {}
  disconnect() {}
}
globalThis.ResizeObserver ??= ResizeObserverStub as unknown as typeof ResizeObserver;
