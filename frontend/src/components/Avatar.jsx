export default function Avatar({ person, src, size = 40 }) {
  const style = { width: size, height: size };
  if (person.has_avatar) return <img className="avatar" style={style} src={src} alt="" />;
  return <span className="avatar" style={style} aria-hidden="true">{person.display_name.slice(0, 1).toUpperCase()}</span>;
}
