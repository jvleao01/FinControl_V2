import { useLoad } from "../lib/useLoad.js";

export default function Profile() {
  useLoad("/partner");
  return <h1>Perfil</h1>;
}
