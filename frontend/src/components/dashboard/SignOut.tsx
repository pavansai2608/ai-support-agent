"use client";

import { signOut } from "@/app/actions";

export function SignOut() {
  async function leave() {
    await signOut();
    // A whole new page, so that nothing read here stays in the tab for the next person.
    window.location.replace("/login");
  }
  return (
    <form action={leave}>
      <button
        type="submit"
        className="h-11 rounded-md border border-primary-foreground/50 px-3 hover:bg-primary-foreground/10 focus-visible:outline-2 focus-visible:outline-accent"
      >
        Sign out
      </button>
    </form>
  );
}
