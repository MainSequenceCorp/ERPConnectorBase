import { useEffect, useId, useRef, type ReactNode } from "react";
import { Button } from "@dev-mainsequence/command-center-sdk/controls";
import { useCommandCenterViewport } from "@dev-mainsequence/command-center-sdk/layout";
import "./window.css";

export function ConnectorWindow({ title, children, onClose, returnFocusId }: {
  title: string;
  children: ReactNode;
  onClose: () => void;
  returnFocusId: string;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const titleId = useId();
  const size = useCommandCenterViewport().coarsePointer ? "medium" : "small";
  useEffect(() => {
    const element = dialog.current!;
    element.showModal();
    return () => {
      element.close();
      document.getElementById(returnFocusId)?.focus();
    };
  }, [returnFocusId]);
  return <dialog ref={dialog} className="erp-connector-window" aria-labelledby={titleId}
    onCancel={event => { event.preventDefault(); onClose(); }}>
    <header className="erp-connector-window__header">
      <h2 id={titleId}>{title}</h2>
      <Button size={size} onClick={onClose}>Close</Button>
    </header>
    <div className="erp-connector-window__body">{children}</div>
  </dialog>;
}
