import { act, renderHook, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { useWebSocket } from "./useWebSocket";

class FakeWebSocket {
  static instances: FakeWebSocket[] = [];
  onopen: (() => void) | null = null;
  onclose: (() => void) | null = null;
  onmessage: ((event: { data: string }) => void) | null = null;
  closed = false;

  constructor(public url: string) {
    FakeWebSocket.instances.push(this);
  }

  emitOpen() {
    this.onopen?.();
  }

  emitMessage(data: unknown) {
    this.onmessage?.({ data: JSON.stringify(data) });
  }

  close() {
    this.closed = true;
    this.onclose?.();
  }
}

describe("useWebSocket", () => {
  beforeEach(() => {
    FakeWebSocket.instances = [];
    vi.stubGlobal("WebSocket", FakeWebSocket);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("reports connected once the socket opens", async () => {
    const { result } = renderHook(() => useWebSocket("/api/ws/events"));
    expect(result.current.connected).toBe(false);

    act(() => FakeWebSocket.instances[0].emitOpen());

    await waitFor(() => expect(result.current.connected).toBe(true));
  });

  it("parses incoming messages into lastEvent", async () => {
    const { result } = renderHook(() => useWebSocket("/api/ws/events"));

    act(() => FakeWebSocket.instances[0].emitMessage({ type: "incident.new", data: { id: 1 } }));

    await waitFor(() =>
      expect(result.current.lastEvent).toEqual({ type: "incident.new", data: { id: 1 } }),
    );
  });

  it("ignores malformed frames instead of throwing", () => {
    const { result } = renderHook(() => useWebSocket("/api/ws/events"));

    expect(() => {
      FakeWebSocket.instances[0].onmessage?.({ data: "not json" });
    }).not.toThrow();
    expect(result.current.lastEvent).toBeNull();
  });

  it("marks disconnected when the socket closes", async () => {
    const { result } = renderHook(() => useWebSocket("/api/ws/events"));
    act(() => FakeWebSocket.instances[0].emitOpen());
    await waitFor(() => expect(result.current.connected).toBe(true));

    act(() => FakeWebSocket.instances[0].close());

    await waitFor(() => expect(result.current.connected).toBe(false));
  });
});
