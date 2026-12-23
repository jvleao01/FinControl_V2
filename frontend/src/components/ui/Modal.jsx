import { useEffect, useId, useRef } from "react";

/** Montar para abrir, desmontar para fechar. */
export default function Modal({ title, onClose, children }) {
  const ref = useRef(null);
  const id = useId();
  useEffect(() => {
    const dialog = ref.current;
    if (dialog.showModal) dialog.showModal();
    else dialog.setAttribute("open", "");
    return () => dialog.close?.();
  }, []);
  return (
    <dialog
      ref={ref}
      className="modal"
      aria-labelledby={id}
      onCancel={(event) => {
        // O seletor de arquivo tambem emite cancel, e ele chega ate aqui.
        if (event.target !== ref.current) return;
        event.preventDefault();
        onClose();
      }}
      onMouseDown={(event) => event.target === ref.current && onClose()}
    >
      <div className="modal-body">
        <header className="panel-header">
          <h2 id={id}>{title}</h2>
          <button type="button" className="button button-quiet" onClick={onClose}>Fechar</button>
        </header>
        {children}
      </div>
    </dialog>
  );
}
