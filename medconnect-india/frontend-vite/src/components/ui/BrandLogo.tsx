import { Link } from "react-router-dom";

interface BrandLogoProps {
  to?: string;
  compact?: boolean;
}

export function BrandLogo({ to = "/", compact = false }: BrandLogoProps) {
  return (
    <Link
      to={to}
      className="inline-flex items-center gap-2.5 rounded-lg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-aarogen-blue"
      aria-label="AAROGEN Home"
    >
      <img
        src="/branding/aarogen-logo.png"
        alt="AAROGEN"
        className="h-9 w-9 rounded-lg object-contain bg-white p-0.5 border border-aarogen-border"
      />
      {!compact && (
        <div className="flex flex-col leading-tight">
          <span className="text-base font-bold tracking-tight text-aarogen-navy">AAROGEN</span>
          <span className="text-[11px] font-medium text-aarogen-muted">
            Longitudinal Health & Diagnostics
          </span>
        </div>
      )}
    </Link>
  );
}
