import "@testing-library/jest-dom/vitest";
import { configure } from "@testing-library/react";
import { afterEach, vi } from "vitest";

// A primeira importacao da pagina com graficos passa de 1 segundo.
configure({ asyncUtilTimeout: 5000 });

afterEach(() => {
  vi.unstubAllGlobals();
  localStorage.clear();
});

// O jsdom nao tem estas APIs, usadas pelo menu e pelo grafico.
globalThis.matchMedia ??= () => ({ matches: true, addEventListener() {}, removeEventListener() {} });
globalThis.ResizeObserver ??= class { observe() {} unobserve() {} disconnect() {} };
Element.prototype.animate ??= () => ({ cancel() {} });
