import { useLoad } from "../lib/useLoad.js";

export default function Expenses() {
  useLoad("/partner");
  return <h1>Gastos</h1>;
}
