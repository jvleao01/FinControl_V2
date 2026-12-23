import { useLoad } from "../lib/useLoad.js";

export default function Partner() {
  useLoad("/partner");
  return <h1>Parceiro</h1>;
}
