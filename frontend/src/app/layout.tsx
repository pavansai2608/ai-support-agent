import "@fontsource-variable/anek-latin";
import "@fontsource-variable/anek-telugu";
import "@fontsource-variable/anek-devanagari";
import type { Metadata, Viewport } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Support agent",
  description: "Customer support in Telugu, Hindi and English",
};

export const viewport: Viewport = { width: "device-width", initialScale: 1 };

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
