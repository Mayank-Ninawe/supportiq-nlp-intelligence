import type { Metadata } from "next";
import "@fontsource-variable/instrument-sans";
import "@fontsource/ibm-plex-mono/400.css";
import "@fontsource/ibm-plex-mono/500.css";
import "./globals.css";

export const metadata: Metadata = {
  title: {
    default: "SupportIQ — Customer Support Intelligence",
    template: "%s | SupportIQ",
  },
  description:
    "Understand customer-support messages with transparent NLP classification, information extraction and explainable prioritization.",
  applicationName: "SupportIQ",
  keywords: [
    "NLP",
    "customer support intelligence",
    "intent classification",
    "DistilBERT",
    "TF-IDF",
  ],
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
