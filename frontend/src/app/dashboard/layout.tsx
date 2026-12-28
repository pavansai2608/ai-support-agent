import type { Metadata } from "next";
import { Suspense } from "react";

import { Nav, NavLinks } from "@/components/dashboard/Nav";
import { SignOut } from "@/components/dashboard/SignOut";
import { load } from "@/lib/server";

export const metadata: Metadata = { title: "Dashboard", robots: { index: false } };

async function BusinessName() {
  const me = await load<{ business: string }>("/v1/staff/me");
  return <>{me?.business}</>;
}

export default function DashboardLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <div className="min-h-dvh">
      <header className="flex items-center justify-between gap-4 bg-primary px-4 py-2 text-primary-foreground sm:px-6">
        <p className="truncate text-lg font-[650]">
          <Suspense fallback="Dashboard">
            <BusinessName />
          </Suspense>
        </p>
        <SignOut />
      </header>
      <nav aria-label="Dashboard" className="border-b bg-card">
        <Suspense fallback={<NavLinks path="" />}>
          <Nav />
        </Suspense>
      </nav>
      <main className="max-w-5xl px-4 py-6 sm:px-6">{children}</main>
    </div>
  );
}
