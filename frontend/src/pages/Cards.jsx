import { useLoad } from "../lib/useLoad.js";

export default function Cards() {
  useLoad("/partner");
  return <h1>Cartões</h1>;
}
