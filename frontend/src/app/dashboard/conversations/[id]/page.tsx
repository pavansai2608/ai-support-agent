import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";

import { Loading, Title } from "@/components/dashboard/parts";
import { channelName, type ConversationDetail, seconds, sentence, usd, when } from "@/lib/dashboard";
import { load } from "@/lib/server";

type Params = { params: Promise<{ id: string }> };

const ID = /^[0-9a-f-]{36}$/;

async function Transcript({ params }: Params) {
  const { id } = await params;
  const found = ID.test(id)
    ? await load<ConversationDetail>(`/v1/dashboard/conversations/${id}`)
    : null;
  if (!found) notFound();
  return (
    <>
      <Title>
        {channelName(found.channel)} conversation, {when(found.started_at)}
      </Title>
      <p className="mt-1 text-muted-foreground">Model cost {usd(found.cost_usd)} at list price</p>

      {found.tickets.map((ticket) => (
        <div key={ticket.id} className="mt-4 max-w-2xl border-l-4 border-accent bg-card p-3">
          <p className="font-[650]">Passed to you: {sentence(ticket.reason)}</p>
          {ticket.contact && <p>Contact: {ticket.contact}</p>}
        </div>
      ))}

      <ol className="mt-6 grid max-w-2xl gap-3">
        {found.messages.map((message, index) => {
          const customer = message.role === "user";
          return (
            <li key={index} className={customer ? "justify-self-end" : "justify-self-start"}>
              <p className="sr-only">{customer ? "Customer" : "Assistant"}</p>
              <p
                className={`max-w-[34rem] rounded-bubble px-3 py-2 break-words whitespace-pre-wrap ${
                  customer
                    ? "rounded-br-none bg-primary text-primary-foreground"
                    : "rounded-bl-none border bg-card"
                }`}
              >
                {message.content}
              </p>
              {!customer && message.latency_ms !== null && (
                <p className="text-sm text-muted-foreground">
                  Replied in {seconds(message.latency_ms)}
                </p>
              )}
            </li>
          );
        })}
      </ol>
    </>
  );
}

export default function ConversationPage({ params }: Params) {
  return (
    <>
      <Link href="/dashboard/conversations" className="inline-flex min-h-11 items-center underline">
        All conversations
      </Link>
      <Suspense fallback={<Loading />}>
        <Transcript params={params} />
      </Suspense>
    </>
  );
}
