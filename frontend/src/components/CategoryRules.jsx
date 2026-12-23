import { api } from "../lib/api.js";
import { useCategories } from "../lib/useCategories.js";
import { useLoad } from "../lib/useLoad.js";
import { LoadState, useToast } from "./ui/index.js";

export default function CategoryRules() {
  const load = useLoad("/category-rules");
  const { list } = useCategories();
  const toast = useToast();
  async function change(rule, category) {
    try {
      await api.patch(`/category-rules/${rule.id}`, { category });
      toast(`Próximos gastos com ${rule.normalized_name} usarão o novo tipo`);
    } catch (error) {
      toast(error.message);
    }
    load.reload();
  }
  return (
    <LoadState load={load}>
      {(rules) => rules.length === 0 ? <p className="empty">As regras aparecem aqui quando você registra o primeiro gasto.</p> : (
        <ul className="rows">
          {rules.map((rule) => (
            <li key={rule.id}>
              <span>{rule.normalized_name}</span>
              <select aria-label={`Tipo de ${rule.normalized_name}`} value={rule.category} onChange={(e) => change(rule, e.target.value)}>
                {list.map((c) => <option key={c.slug} value={c.slug}>{c.name}</option>)}
              </select>
            </li>
          ))}
        </ul>
      )}
    </LoadState>
  );
}
