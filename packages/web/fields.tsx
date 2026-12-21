import { useEffect, useId, useRef, useState, type ComponentProps, type ReactElement } from "react";
import { Button, Field, useFieldControlProps } from "@dev-mainsequence/command-center-sdk/controls";
import { ResourcePicker, type ResourcePickerProps } from "@dev-mainsequence/command-center-sdk/views";
import "./fields.css";

export type FormFieldProps = ComponentProps<typeof Field> & { help?: string; helpLabel?: string };

export function FieldPicker(props: Exclude<ResourcePickerProps, { mode: "action" }>) {
  const field = useFieldControlProps();
  return <ResourcePicker presentation="auto" {...props} id={field.id ?? props.id}
    disabled={field.disabled || props.disabled} />;
}

function SavedValue({ value }: { value: string | ReactElement }) {
  const field = useFieldControlProps();
  return <output className="erp-readonly-value" id={field.id} aria-describedby={field["aria-describedby"]}>{value}</output>;
}

export function ReadOnlyField({ label, value, help, helpLabel }: {
  label: string; value: string | ReactElement; help: string; helpLabel?: string;
}) {
  return <FormField label={label} help={help} helpLabel={helpLabel}><SavedValue value={value} /></FormField>;
}

function FieldHelp({ name, text }: { name: string; text: string }) {
  const id = useId();
  const [mode, setMode] = useState<"preview" | "pinned" | null>(null);
  const trigger = useRef<HTMLButtonElement>(null);
  const bubble = useRef<HTMLSpanElement>(null);
  const timer = useRef<number>(undefined);
  const open = mode !== null;
  const cancel = () => window.clearTimeout(timer.current);

  useEffect(() => cancel, []);
  useEffect(() => {
    if (!open) return;
    function outside(event: MouseEvent) {
      if (event.target instanceof Node && !trigger.current?.contains(event.target) && !bubble.current?.contains(event.target)) setMode(null);
    }
    function escape(event: KeyboardEvent) {
      if (event.key === "Escape" && !event.defaultPrevented) {
        event.preventDefault();
        setMode(null);
      }
    }
    // A touch on another action must reach that action before the help row collapses.
    document.addEventListener("click", outside);
    document.addEventListener("keydown", escape);
    return () => {
      document.removeEventListener("click", outside);
      document.removeEventListener("keydown", escape);
    };
  }, [open]);

  function preview() {
    cancel();
    setMode(current => current ?? "preview");
  }
  function leave() {
    cancel();
    timer.current = window.setTimeout(() => {
      if (!trigger.current?.matches(":hover, :focus-visible") && !bubble.current?.matches(":hover")) {
        setMode(current => current === "preview" ? null : current);
      }
    }, 180);
  }

  return <>
    <Button ref={trigger} type="button" variant="ghost" iconOnly className="erp-form-field__help-button"
      aria-label={name} aria-expanded={open} aria-controls={id} aria-describedby={id}
      onFocus={event => { if (event.currentTarget.matches(":focus-visible")) preview(); }}
      onBlur={leave}
      onPointerEnter={event => { if (event.pointerType !== "touch") preview(); }}
      onPointerLeave={leave}
      onClick={() => setMode(current => current === "pinned" ? null : "pinned")}>
      <svg aria-hidden="true" viewBox="0 0 20 20" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.5">
        <circle cx="10" cy="10" r="8" />
        <path d="M10 9v5M10 6v.25" strokeLinecap="round" />
      </svg>
    </Button>
    <span ref={bubble} role="tooltip" className="erp-form-field__help" id={id} hidden={!open}
      onPointerEnter={cancel} onPointerLeave={leave}>{text}</span>
  </>;
}

export function FormField({ help, helpLabel, requiredIndicator = "*", ...props }: FormFieldProps) {
  const label = typeof props.label === "string" ? props.label : null;
  const field = <Field {...props} requiredIndicator={requiredIndicator}
    className={["erp-form-control", props.className].filter(Boolean).join(" ")} />;
  if (!help) return field;
  return <div className="erp-form-field">
    {field}
    <FieldHelp name={helpLabel ?? (label ? "Help for " + label : "Field help")} text={help} />
  </div>;
}
