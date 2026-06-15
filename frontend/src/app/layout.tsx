import type { Metadata } from "next";
import { Fraunces, Archivo } from "next/font/google";
import { Toaster } from "@/components/ui/sonner";
import "./globals.css";

// Warm-modernist type pairing (Olivetti-flavoured): Fraunces for display,
// Archivo for body/UI.
const archivo = Archivo({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-archivo",
});

const fraunces = Fraunces({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-fraunces",
});

export const metadata: Metadata = {
  title: "LocalEdge - Competitive Analysis",
  description: "Analyze a place's local competitive landscape from Google reviews—radius insights, topic gaps, and actionable positioning recommendations.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body
        className={`${archivo.variable} ${fraunces.variable} antialiased`}
      >
        {children}
        <Toaster />
      </body>
    </html>
  );
}
