import { useLoad } from "./useLoad.js";

export function useCategories() {
  const { data } = useLoad("/categories");
  const list = data ?? [];
  return { list, nameOf: (slug) => list.find((c) => c.slug === slug)?.name ?? slug };
}
