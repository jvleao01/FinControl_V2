import { useLoad } from "../lib/useLoad.js";

export default function Dashboard() {
  useLoad("/partner");
  return <h1>Resumo</h1>;
}
