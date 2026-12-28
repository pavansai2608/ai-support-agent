import Link from "next/link";
import { Suspense } from "react";

import { Empty, Loading, Title } from "@/components/dashboard/parts";
import { sentence, type Ticket, when } from "@/lib/dashboard";
import { load } from "@/lib/server";

async function List() {
  const tickets = (await load<Ticket[]>("/v1/dashboard/tickets"))!;
  if (!tickets.length) {
    return (
      <Empty>
        Nothing is waiting. Questions the documents cannot answer, and requests for a person, appear
        here.
      </Empty>
    );
  }
  return (
    <ul className="mt-4 grid max-w-3xl gap-3">
      {tickets.map((ticket) => (
        <li
          key={ticket.id}
          className={`border-l-4 bg-card p-3 ${
            ticket.status === "open" ? "border-accent" : "border-border"
          }`}
        >
          <p className="text-sm text-muted-foreground">
            {when(ticket.created_at)}. {sentence(ticket.reason)}. Reference{" "}
            {ticket.id.slice(0, 8).toUpperCase()}.
            {ticket.status !== "open" && ` ${sentence(ticket.status)}.`}
          </p>
          <p className="mt-1 font-medium break-words whitespace-pre-wrap">{ticket.summary}</p>
          {ticket.contact && <p className="mt-1">Contact: {ticket.contact}</p>}
          <Link
            href={`/dashboard/conversations/${ticket.conversation_id}`}
            className="inline-flex min-h-11 items-center text-primary underline underline-offset-4"
          >
            Read the conversation
          </Link>
        </li>
      ))}
    </ul>
  );
}

export default function TicketsPage() {
  return (
    <>
      <Title>Passed to you</Title>
      <Suspense fallback={<Loading />}>
        <List />
      </Suspense>
    </>
  );
}
