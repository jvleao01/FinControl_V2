import { useSubmit } from "../../lib/useSubmit.js";
import Button from "./Button.jsx";
import Modal from "./Modal.jsx";

export default function Confirm({ title, message, action, onConfirm, onClose }) {
  const { submit, error, busy } = useSubmit(async () => {
    await onConfirm();
    onClose();
  });
  return (
    <Modal title={title} onClose={onClose}>
      <p>{message}</p>
      {error && <p role="alert" className="form-error">{error}</p>}
      <div className="form-actions">
        <Button variant="quiet" onClick={onClose}>Cancelar</Button>
        <Button variant="danger" busy={busy} onClick={submit}>{action}</Button>
      </div>
    </Modal>
  );
}
