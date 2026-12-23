import { act, renderHook, waitFor } from "@testing-library/react";
import { expect, test, vi } from "vitest";
import { useLoad } from "./useLoad.js";

test("nao mostra dados de um caminho sob outro, mas mantem ao recarregar", async () => {
  const pending = [];
  vi.stubGlobal("fetch", vi.fn(() => new Promise((resolve) => pending.push((v) => resolve(new Response(JSON.stringify(v)))))));
  const { result, rerender } = renderHook(({ path }) => useLoad(path), { initialProps: { path: "/a" } });
  await act(async () => pending[0]("dados de a"));
  await waitFor(() => expect(result.current.data).toBe("dados de a"));
  act(() => result.current.reload());
  expect(result.current.data).toBe("dados de a");
  rerender({ path: "/b" });
  expect(result.current.data).toBeNull();
});
