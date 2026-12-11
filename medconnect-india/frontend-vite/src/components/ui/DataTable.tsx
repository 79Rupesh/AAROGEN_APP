import React from "react";
import { EmptyState } from "./States";

export interface Column<T> {
  key: string;
  header: string;
  render: (row: T) => React.ReactNode;
  className?: string;
}

interface DataTableProps<T> {
  columns: Column<T>[];
  rows: T[];
  rowKey: (row: T) => string;
  emptyTitle?: string;
  emptyDescription?: string;
}

export function DataTable<T>({
  columns,
  rows,
  rowKey,
  emptyTitle = "No records found",
  emptyDescription = "No entries match the current view.",
}: DataTableProps<T>) {
  if (rows.length === 0) {
    return <EmptyState title={emptyTitle} description={emptyDescription} />;
  }

  return (
    <div className="overflow-x-auto rounded-lg border border-aarogen-border">
      <table className="min-w-full divide-y divide-aarogen-border text-left text-sm">
        <thead className="bg-aarogen-surface-muted text-xs font-semibold uppercase tracking-wide text-aarogen-muted">
          <tr>
            {columns.map((col) => (
              <th key={col.key} scope="col" className={`px-4 py-3 ${col.className ?? ""}`}>
                {col.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-aarogen-border bg-aarogen-surface">
          {rows.map((row) => (
            <tr key={rowKey(row)} className="hover:bg-aarogen-surface-muted/50">
              {columns.map((col) => (
                <td key={col.key} className={`px-4 py-3 text-aarogen-ink ${col.className ?? ""}`}>
                  {col.render(row)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
