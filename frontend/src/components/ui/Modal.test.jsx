import { fireEvent, render, screen } from "@testing-library/react";
import { expect, test, vi } from "vitest";
import Modal from "./Modal.jsx";

test("cancelar a escolha de arquivo nao fecha a janela", () => {
  const onClose = vi.fn();
  render(<Modal title="Teste" onClose={onClose}><input type="file" aria-label="Logo" /></Modal>);
  const cancel = () => new Event("cancel", { bubbles: true, cancelable: true });
  fireEvent(screen.getByLabelText("Logo"), cancel());
  expect(onClose).not.toHaveBeenCalled();
  fireEvent(screen.getByRole("dialog"), cancel());
  expect(onClose).toHaveBeenCalledOnce();
});
