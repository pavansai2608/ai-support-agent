import type { Metadata } from "next";

import { SignInForm } from "@/components/dashboard/SignInForm";

export const metadata: Metadata = { title: "Staff sign in" };

export default function LoginPage() {
  return (
    <main className="mx-auto max-w-sm px-4 py-12 sm:mx-12 sm:px-0">
      <h1 className="text-[28px] leading-tight font-[650] text-primary">Staff sign in</h1>
      <p className="mt-2">See what customers asked and what needs you.</p>
      <SignInForm />
    </main>
  );
}
