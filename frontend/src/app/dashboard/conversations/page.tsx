import Link from "next/link";
import { Suspense } from "react";

import { Empty, Loading, Title } from "@/components/dashboard/parts";
import { channelName, type ConversationPage, seconds, usd, when } from "@/lib/dashboard";
import { load } from "@/lib/server";

type Search = { searchParams: Promise<{ page?: string }> };

async function List({ searchParams }: Search) {
  const page = Math.max(1, Math.floor(Number((await searchParams).page)) || 1);
  const found = (await load<ConversationPage>(`/v1/dashboard/conversations?page=${page}`))!;
  const pages = Math.max(1, Math.ceil(found.total / found.page_size));
  if (!found.total) {
    return <Empty>No one has written yet. Conversations appear here as soon as they do.</Empty>;
  }
  return (
    <>
      <ul className="mt-4 border-t-2 border-foreground">
        {found.items.map((row) => (
          <li key={row.id} className="border-b">
            <Link
              href={`/dashboard/conversations/${row.id}`}
              className="grid gap-x-4 gap-y-1 py-3 hover:bg-card focus-visible:outline-2 focus-visible:outline-primary md:grid-cols-[9rem_1fr_auto]"
            >
              <span className="text-sm text-muted-foreground">
                {when(row.started_at)}
                <br className="hidden md:block" /> {channelName(row.channel)}
              </span>
              <span className="min-w-0">
                <span className="line-clamp-2 font-medium">{row.first_question}</span>
                {row.has_ticket && (
                  <span className="border-l-4 border-accent pl-2 text-sm">Passed to you</span>
                )}
              </span>
              <span className="text-sm text-muted-foreground tabular-nums md:text-right">
                {row.questions} {row.questions === 1 ? "question" : "questions"}, replies in{" "}
                {seconds(row.average_response_ms)}
                <br />
                {usd(row.cost_usd)}
              </span>
            </Link>
          </li>
        ))}
      </ul>
      {pages > 1 && (
        <nav aria-label="Pages" className="mt-4 flex items-center gap-4">
          {page > 1 && (
            <Link className="text-primary underline" href={`?page=${page - 1}`}>
              Newer
            </Link>
          )}
          <span>
            Page {page} of {pages}
          </span>
          {page < pages && (
            <Link className="text-primary underline" href={`?page=${page + 1}`}>
              Older
            </Link>
          )}
        </nav>
      )}
    </>
  );
}

export default function ConversationsPage({ searchParams }: Search) {
  return (
    <>
      <Title>Conversations</Title>
      <Suspense fallback={<Loading />}>
        <List searchParams={searchParams} />
      </Suspense>
    </>
  );
}
