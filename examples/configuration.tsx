// Alternate child compositions for mountConnector(root, { ...options, layout: "plain" }).
// The caller supplies authorized records and operations. No site or API identity lives here.
import { useRef, useState } from "react";
import { Button, Input } from "@dev-mainsequence/command-center-sdk/controls";
import { useCommandCenterViewport } from "@dev-mainsequence/command-center-sdk/layout";
import type { ResourceApplicationDefinition } from "@dev-mainsequence/command-center-sdk/resource";
import { DataTable, ResourceDetailShell, ResourceListPage } from "@dev-mainsequence/command-center-sdk/views";
import { FieldPicker, FormField, ReadOnlyField } from "@dev-mainsequence/erp-connector-base/fields";

type Run = { id: string; name: string; status: string };
const columns = [
  { id: "name", header: "Import", importance: "primary", getValue: (row: Run) => row.name },
  { id: "status", header: "Result", importance: "secondary", getValue: (row: Run) => row.status },
] as const;
const getId = (row: Run) => row.id;

// Use as the primary surface when the server supplies an exact total.
export function PagedHistory({ definition }: { definition: ResourceApplicationDefinition<Run, string> }) {
  return <ResourceListPage embedded tablePresentation="auto" definition={definition} />;
}

// The caller owns the next token, rejects stale responses and de-duplicates appended ids.
// Retain rows and the same token on failure. Reset both on scope changes.
export function CursorHistory({ rows, hasMore, pending, failed, next }: {
  rows: Run[]; hasMore: boolean; pending: boolean; failed: boolean; next: () => void;
}) {
  return <section aria-label="Recent imports">
    <DataTable presentation="auto" columns={columns} items={rows} getId={getId} />
    <p role="status">{rows.length} loaded. {failed ? "Could not load more imports." : !hasMore && "End of history."}</p>
    {hasMore && <Button type="button" pending={pending} onClick={next}>{failed ? "Retry" : "Load more"}</Button>}
  </section>;
}

// Bounded results and inline settings are peers. Keep the draft in their common owner.
export function Workspace({ rows, save }: {
  rows: Run[]; save: (name: string, frequency: string) => void;
}) {
  const [tab, select] = useState("settings");
  const [name, rename] = useState("");
  const [frequency, schedule] = useState("daily");
  return <ResourceDetailShell embedded contentVariant="plain" tabsLabel="Import sections"
    tabs={[{ id: "settings", label: "Settings" }, { id: "history", label: "History" }]}
    activeTabId={tab} onTabChange={select}>
    {tab === "history"
      ? <DataTable presentation="auto" items={rows} columns={columns} getId={getId} />
      : <form onSubmit={event => { event.preventDefault(); save(name, frequency); }}>
          <FormField required label="Import name" help="Shown in history." description="Use a recognizable name.">
            <Input required value={name} onChange={event => rename(event.target.value)} />
          </FormField>
          <FormField label="Frequency" help="Applies to future runs.">
            <FieldPicker fullWidth value={frequency} onValueChange={schedule}
              options={[{ value: "daily", label: "Daily" }, { value: "weekly", label: "Weekly" }]} />
          </FormField>
          <ReadOnlyField label="Latest result" value={rows[0]?.status ?? "No runs"} help="Most recent completed import." />
          <Button variant="primary" type="submit">Save settings</Button>
        </form>}
  </ResourceDetailShell>;
}

// Use siblings on wide screens. On phones the review replaces the queue.
export function ReviewQueue({ rows, approve }: { rows: Run[]; approve: (id: string) => void }) {
  const { breakpoint } = useCommandCenterViewport();
  const narrow = breakpoint === "xs" || breakpoint === "sm";
  const [id, choose] = useState<string | null>(null);
  const selected = rows.find(row => row.id === id);
  const buttons = useRef(new Map<string, HTMLButtonElement>());
  const title = useRef<HTMLHeadingElement>(null);
  return <div style={{ display: "grid", gridTemplateColumns: narrow ? "1fr" : "1fr 2fr", gap: "1rem" }}>
    {(!narrow || !selected) && <nav aria-label="Needs review">
      {rows.map(row => <Button key={row.id} type="button" variant="ghost"
        ref={node => { if (node) buttons.current.set(row.id, node); else buttons.current.delete(row.id); }}
        aria-current={row.id === id} onClick={() => { choose(row.id); requestAnimationFrame(() => title.current?.focus()); }}>
        {row.name} · {row.status}
      </Button>)}
    </nav>}
    {selected && <section>
      <h2 tabIndex={-1} ref={title}>{selected.name}</h2>
      <p>{selected.status}</p>
      <Button type="button" onClick={() => {
        choose(null);
        requestAnimationFrame(() => buttons.current.get(selected.id)?.focus());
      }}>Back to queue</Button>
      <Button type="button" variant="primary" onClick={() => approve(selected.id)}>Approve import</Button>
    </section>}
  </div>;
}
