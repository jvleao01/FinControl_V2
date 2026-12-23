import AnimatedContent from "./AnimatedContent.jsx";

export default function Panel({ title, action, className = "", children }) {
  return (
    <AnimatedContent as="section" className={`panel ${className}`}>
      {(title || action) && (
        <header className="panel-header">
          {title && <h2>{title}</h2>}
          {action}
        </header>
      )}
      {children}
    </AnimatedContent>
  );
}
