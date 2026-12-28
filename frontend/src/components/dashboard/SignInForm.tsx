"use client";

import { useActionState, useEffect } from "react";

import { signIn } from "@/app/actions";
import { Button } from "@/components/ui/button";

import { FIELD } from "./field";

export function SignInForm() {
  const [state, action, pending] = useActionState(signIn, {});
  // A whole new page, so that nothing an earlier person looked at is still held in this tab.
  useEffect(() => {
    if (state.done) window.location.replace("/dashboard");
  }, [state.done]);
  return (
    <form action={action} className="mt-6 grid gap-4">
      <label className="grid gap-1 font-medium">
        Email
        <input name="email" type="email" autoComplete="username" required className={FIELD} />
      </label>
      <label className="grid gap-1 font-medium">
        Password
        <input
          name="password"
          type="password"
          autoComplete="current-password"
          required
          className={FIELD}
        />
      </label>
      {state.error && (
        <p role="alert" className="text-destructive">
          {state.error}
        </p>
      )}
      <Button type="submit" disabled={pending} className="text-base">
        {pending ? "Signing in" : "Sign in"}
      </Button>
    </form>
  );
}
