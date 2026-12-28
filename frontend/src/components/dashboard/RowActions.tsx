"use client";

import { useActionState, useState } from "react";

import { removeDocument, setTicketStatus } from "@/app/actions";
import { Button } from "@/components/ui/button";

function Problem({ text }: { text?: string }) {
  return text ? (
    <p role="alert" className="text-sm text-destructive">
      {text}
    </p>
  ) : null;
}

/** Asks once more before removing: answers stop coming from the document at once. */
export function RemoveDocument({ id, name }: { id: string; name: string }) {
  const [state, remove, removing] = useActionState(removeDocument, {});
  const [asking, setAsking] = useState(false);
  if (!asking) {
    return (
      <Button
        variant="outline"
        className="h-11"
        aria-label={`Remove ${name}`}
        onClick={() => setAsking(true)}
      >
        Remove
      </Button>
    );
  }
  return (
    <form action={remove} className="flex flex-wrap items-center gap-2">
      <input type="hidden" name="id" value={id} />
      <span className="text-sm">Answers will stop using it.</span>
      <Button type="submit" variant="destructive" className="h-11" disabled={removing}>
        {removing ? "Removing" : "Yes, remove"}
      </Button>
      <Button type="button" variant="outline" className="h-11" onClick={() => setAsking(false)}>
        Keep
      </Button>
      <Problem text={state.error} />
    </form>
  );
}

export function TicketStatus({ id, open }: { id: string; open: boolean }) {
  const [state, change, changing] = useActionState(setTicketStatus, {});
  return (
    <form action={change} className="flex flex-wrap items-center gap-2">
      <input type="hidden" name="id" value={id} />
      <input type="hidden" name="status" value={open ? "closed" : "open"} />
      <Button type="submit" variant="outline" className="h-11" disabled={changing}>
        {open ? "Mark as done" : "Open again"}
      </Button>
      <Problem text={state.error} />
    </form>
  );
}
