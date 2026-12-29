import type { Metadata } from "next";
import { Onest } from "next/font/google";
import "./globals.css";

const onest = Onest({ subsets: ["latin"], weight: ["400", "500", "600"], variable: "--font-onest" });

export const metadata: Metadata = {
  title: { default: "SkillVerity AI", template: "%s | SkillVerity AI" },
  description:
    "Prove the skills on your CV. SkillVerity scores each skill from your real work and shows employers the proof.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={onest.variable}>
      <body>{children}</body>
    </html>
  );
}
