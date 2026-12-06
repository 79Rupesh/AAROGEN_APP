import Image from "next/image";

type BrandLogoProps = {
  size?: number;
  priority?: boolean;
  className?: string;
};

/** The approved artwork stays separate from the AAROGEN wordmark. */
export function BrandLogo({ size = 40, priority = false, className = "" }: BrandLogoProps) {
  return (
    <Image
      src="/branding/aarogen-logo.png"
      alt="AAROGEN ribbon, leaf and heartbeat logo"
      width={size}
      height={size}
      priority={priority}
      className={`shrink-0 object-contain ${className}`}
    />
  );
}
