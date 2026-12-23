import { createContext, useCallback, useContext, useEffect, useState } from "react";

const ToastContext = createContext(() => {});

export function ToastProvider({ children }) {
  const [toast, setToast] = useState(null);
  const show = useCallback((text) => setToast({ text, key: Date.now() }), []);
  useEffect(() => {
    if (!toast) return undefined;
    const timer = setTimeout(() => setToast(null), 4000);
    return () => clearTimeout(timer);
  }, [toast]);
  return (
    <ToastContext value={show}>
      {children}
      <div className="toast-area" role="status">{toast && <p key={toast.key} className="toast">{toast.text}</p>}</div>
    </ToastContext>
  );
}

export const useToast = () => useContext(ToastContext);
