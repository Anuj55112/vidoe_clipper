import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";
import QueryProvider from "@/components/providers/QueryProvider";
import { Sidebar } from "@/components/Sidebar";
import { TopBar } from "@/components/TopBar";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "Clip Me Daddy — Content Rewards Automation Studio",
  description: "Locally automate short-form clipping, face tracking, caption generation, and campaign brief compliance.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}>
      <body className="h-full bg-background text-foreground flex overflow-hidden selection:bg-indigo-600/15 selection:text-indigo-900 relative">
        {/* Cinematic Backdrop Accents */}
        <div className="absolute inset-0 grid-bg pointer-events-none opacity-[0.4] z-0" />
        <div className="absolute top-[-20%] left-[-10%] w-[600px] h-[600px] rounded-full bg-purple-200/20 blur-[150px] pointer-events-none z-0" />
        <div className="absolute bottom-[-10%] right-[-10%] w-[500px] h-[500px] rounded-full bg-cyan-200/20 blur-[150px] pointer-events-none z-0" />

        <QueryProvider>
          <Sidebar />
          <div className="flex-1 flex flex-col overflow-hidden relative z-10">
            <TopBar />
            <main className="flex-1 overflow-y-auto relative">
              {children}
            </main>
          </div>
        </QueryProvider>
      </body>
    </html>
  );
}
