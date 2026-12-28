import type { Metadata } from "next";
import { connection } from "next/server";
import { Suspense } from "react";

import { Chat } from "@/components/widget/Chat";

export const metadata: Metadata = { title: "Chat", robots: { index: false } };

const WIDGET_KEY = /^pk_[A-Za-z0-9_-]{10,100}$/;

type Search = { searchParams: Promise<{ key?: string | string[] }> };

async function Widget({ searchParams }: Search) {
  await connection(); // the API address is read when the page is requested, not when built
  const { key } = await searchParams;
  const apiUrl = process.env.PUBLIC_API_URL;
  if (!apiUrl || typeof key !== "string" || !WIDGET_KEY.test(key)) {
    return (
      <main className="p-4">
        <h1 className="text-[22px] font-[650]">This chat is not set up</h1>
        <p className="mt-1">The page needs a widget key. Copy the widget code again.</p>
      </main>
    );
  }
  return <Chat apiUrl={apiUrl} widgetKey={key} />;
}

export default function WidgetPage({ searchParams }: Search) {
  return (
    <Suspense fallback={<main className="p-4 text-muted-foreground">Opening the chat</main>}>
      <Widget searchParams={searchParams} />
    </Suspense>
  );
}
