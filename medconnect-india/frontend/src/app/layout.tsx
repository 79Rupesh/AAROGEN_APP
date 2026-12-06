import type { Metadata, Viewport } from "next";
import "./globals.css";
import { AuthProvider } from "@/lib/auth-context";
import { PwaRegistrar } from "@/components/PwaRegistrar";
import { AppShell } from "@/components/AppShell";

export const metadata: Metadata = {
  title: "AAROGEN — Connected Healthcare Platform",
  description: "Unified Zero-Knowledge Digital Healthcare & Pathology Platform for India",
  manifest: "/manifest.webmanifest",
  appleWebApp: {
    capable: true,
    statusBarStyle: "default",
    title: "AAROGEN",
  },
  icons: {
    icon: [
      { url: "/branding/aarogen-logo.png", sizes: "1254x1254", type: "image/png" },
    ],
    apple: [{ url: "/branding/aarogen-logo.png", sizes: "1254x1254", type: "image/png" }],
  },
};

export const viewport: Viewport = {
  themeColor: "#0756B8",
  width: "device-width",
  initialScale: 1,
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="antialiased bg-[#F5F9FC] text-[#172B36] font-sans">
        <AuthProvider>
          <PwaRegistrar />
          <AppShell>{children}</AppShell>
        </AuthProvider>
      </body>
    </html>
  );
}
