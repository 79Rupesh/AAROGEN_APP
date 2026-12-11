import React from "react";

interface CardProps {
  title?: string;
  subtitle?: string;
  actions?: React.ReactNode;
  children: React.ReactNode;
  className?: string;
}

export function Card({ title, subtitle, actions, children, className = "" }: CardProps) {
  return (
    <section
      className={`rounded-xl border border-aarogen-border bg-aarogen-surface shadow-sm ${className}`}
    >
      {(title || subtitle || actions) && (
        <header className="flex flex-wrap items-start justify-between gap-3 border-b border-aarogen-border px-5 py-4">
          <div>
            {title && <h2 className="text-base font-semibold text-aarogen-navy">{title}</h2>}
            {subtitle && <p className="mt-0.5 text-xs text-aarogen-muted">{subtitle}</p>}
          </div>
          {actions && <div className="flex items-center gap-2">{actions}</div>}
        </header>
      )}
      <div className="p-5">{children}</div>
    </section>
  );
}
