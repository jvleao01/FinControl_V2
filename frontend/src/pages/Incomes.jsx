import { useLoad } from "../lib/useLoad.js";

export default function Incomes() {
  useLoad("/partner");
  return <h1>Entradas</h1>;
}
