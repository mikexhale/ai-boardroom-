import "./globals.css";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "AI Investment Hub",
  description: "Daily multi-agent investment council",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="bg-neutral-950 text-neutral-100 min-h-screen">
        <div className="max-w-6xl mx-auto p-6">{children}</div>
      </body>
    </html>
  );
}
