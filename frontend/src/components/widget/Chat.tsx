"use client";

import { RotateCcw, SendHorizontal, X } from "lucide-react";
import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from "react";

import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import {
  ChatError,
  getBusiness,
  sendMessage,
  webAddress,
  type ChatReply,
  type Citation,
  type Language,
} from "@/lib/api";
import { FAILURES, SUGGESTIONS, WORDS } from "@/lib/words";

import { Slip } from "./Slip";

type Message =
  | { from: "you"; text: string }
  | { from: "them"; text: string; language: Language; reply: ChatReply };

type Saved = { conversationId: string | null; messages: Message[] };

const EMPTY: Saved = { conversationId: null, messages: [] };
const MAX_LENGTH = 1000;

function restore(storageKey: string): Saved {
  try {
    return JSON.parse(sessionStorage.getItem(storageKey) ?? "null") ?? EMPTY;
  } catch {
    return EMPTY; // storage is blocked or holds something unreadable
  }
}

function sources(citations: Citation[], page: string) {
  return citations.map((citation) => {
    const address = webAddress(citation.url);
    const label = citation.page ? `${citation.source}, ${page} ${citation.page}` : citation.source;
    return (
      <li key={citation.number} className="truncate">
        {address ? (
          <a href={address} target="_blank" rel="noopener noreferrer" className="underline">
            {new URL(address).hostname}
          </a>
        ) : (
          label
        )}
      </li>
    );
  });
}

const subscribeToNothing = () => () => {};

export function Chat({ apiUrl, widgetKey }: { apiUrl: string; widgetKey: string }) {
  const storageKey = `support-chat:${widgetKey}`;
  const embedded = useSyncExternalStore(
    subscribeToNothing,
    () => window.parent !== window,
    () => false,
  );
  const [business, setBusiness] = useState<string | null>(null);
  const [setUp, setSetUp] = useState(true);
  const [unreachable, setUnreachable] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const [saved, setSaved] = useState<Saved>(EMPTY);
  const [draft, setDraft] = useState("");
  const [waiting, setWaiting] = useState(false);
  const [failure, setFailure] = useState<{ text: string; message: string } | null>(null);
  const end = useRef<HTMLDivElement>(null);

  useEffect(() => {
    getBusiness(apiUrl, widgetKey)
      .then((name) => {
        setBusiness(name);
        setUnreachable(false);
        setSaved(restore(storageKey));
      })
      .catch((error) => {
        if (error instanceof ChatError && error.failure === "key") setSetUp(false);
        else setUnreachable(true);
      });
  }, [apiUrl, widgetKey, storageKey, attempt]);

  useEffect(() => {
    end.current?.scrollIntoView({ block: "end" });
  }, [saved, waiting, failure]);

  useEffect(() => {
    if (saved !== EMPTY) sessionStorage.setItem(storageKey, JSON.stringify(saved));
  }, [saved, storageKey]);

  const close = useCallback(() => {
    // The message carries nothing private, and the page embedding us can be on any site.
    window.parent.postMessage({ type: "support-widget:close" }, "*");
  }, []);

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape" && window.parent !== window) close();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [close]);

  async function send(text: string, retry = false) {
    const message = text.trim().slice(0, MAX_LENGTH);
    if (!message || waiting || !business) return;
    setFailure(null);
    setWaiting(true);
    setDraft("");
    if (!retry) {
      setSaved((now) => ({ ...now, messages: [...now.messages, { from: "you", text: message }] }));
    }
    try {
      let reply: ChatReply;
      try {
        reply = await sendMessage(apiUrl, widgetKey, message, saved.conversationId);
      } catch (error) {
        if (!(error instanceof ChatError && error.failure === "gone")) throw error;
        reply = await sendMessage(apiUrl, widgetKey, message, null); // start afresh
      }
      setSaved((now) => ({
        conversationId: reply.conversation_id,
        messages: [
          ...now.messages,
          { from: "them", text: reply.reply, language: reply.language, reply },
        ],
      }));
    } catch (error) {
      const kind = error instanceof ChatError ? error.failure : "offline";
      if (kind === "key") setSetUp(false);
      else setFailure({ text: FAILURES[kind === "busy" ? "busy" : "offline"], message });
    } finally {
      setWaiting(false);
    }
  }

  const header = (
    <header className="flex min-h-14 items-center justify-between gap-2 bg-primary px-4 py-2 text-primary-foreground">
      <div className="min-w-0">
        <h1 className="truncate text-[18px] leading-tight font-[650]">{business ?? "Chat"}</h1>
        <p className="text-sm">
          <span lang="te">తెలుగు</span>, <span lang="hi">हिन्दी</span>, English
        </p>
      </div>
      {embedded && (
        <button
          type="button"
          onClick={close}
          aria-label="Close chat"
          className="grid size-11 shrink-0 cursor-pointer place-items-center rounded-md hover:bg-white/10 focus-visible:outline-2 focus-visible:outline-accent"
        >
          <X aria-hidden className="size-5" />
        </button>
      )}
    </header>
  );

  if (!setUp) {
    return (
      <main className="flex h-dvh flex-col bg-card">
        {header}
        <div className="p-4">
          <h2 className="text-[18px] font-[650]">This chat is not set up</h2>
          <p className="mt-1">
            The key in this page is not recognised. If this is your website, copy the widget code
            again.
          </p>
        </div>
      </main>
    );
  }

  const last = saved.messages.at(-1);
  return (
    <main className="flex h-dvh flex-col bg-background">
      {header}
      <div className="flex-1 overflow-y-auto px-3 py-4">
        {unreachable && !business && (
          <div role="alert" className="rounded-md border border-destructive bg-card p-3">
            <p className="text-destructive">The chat could not connect. Check your connection.</p>
            <Button
              variant="outline"
              className="mt-2"
              onClick={() => {
                setUnreachable(false);
                setAttempt((count) => count + 1);
              }}
            >
              <RotateCcw aria-hidden /> Try again
            </Button>
          </div>
        )}
        {saved.messages.length === 0 && business && (
          <div className="flex flex-col items-start gap-2">
            <p className="pb-1">Ask about {business}, or book a time.</p>
            {SUGGESTIONS.map((suggestion) => (
              <Button
                key={suggestion.lang}
                variant="outline"
                lang={suggestion.lang}
                className="bg-card font-normal"
                onClick={() => send(suggestion.text)}
              >
                {suggestion.text}
              </Button>
            ))}
          </div>
        )}
        <div role="log" aria-label="Conversation" className="flex flex-col gap-3">
          {saved.messages.map((message, index) => {
            if (message.from === "you") {
              return (
                <p
                  key={index}
                  className="max-w-[85%] self-end rounded-bubble rounded-br-none bg-primary px-3 py-2 break-words whitespace-pre-wrap text-primary-foreground"
                >
                  {message.text}
                </p>
              );
            }
            const words = WORDS[message.language] ?? WORDS.en;
            const { booking, citations } = message.reply;
            if (booking) {
              return (
                <Slip
                  key={index}
                  slip={booking}
                  words={words}
                  onAnswer={message === last && !waiting ? (word) => send(word) : undefined}
                />
              );
            }
            return (
              <div key={index} className="max-w-[85%] self-start">
                <p className="rounded-bubble rounded-bl-none border bg-card px-3 py-2 break-words whitespace-pre-wrap">
                  {message.text}
                </p>
                {citations.length > 0 && (
                  <ul className="mt-1 px-1 text-sm text-muted-foreground">
                    {sources(citations, words.page)}
                  </ul>
                )}
              </div>
            );
          })}
        </div>
        {waiting && (
          <p role="status" className="mt-3 flex w-fit gap-1 rounded-bubble border bg-card px-4 py-4">
            <span className="sr-only">Replying</span>
            {[0, 150, 300].map((delay) => (
              <span
                key={delay}
                aria-hidden
                className="size-2 animate-pulse rounded-full bg-muted-foreground"
                style={{ animationDelay: `${delay}ms` }}
              />
            ))}
          </p>
        )}
        {failure && (
          <div role="alert" className="mt-3 rounded-md border border-destructive bg-card p-3">
            <p className="text-destructive">{failure.text}</p>
            <Button variant="outline" className="mt-2" onClick={() => send(failure.message, true)}>
              <RotateCcw aria-hidden /> Send again
            </Button>
          </div>
        )}
        <div ref={end} />
      </div>
      <form
        className="flex items-end gap-2 border-t bg-card p-3"
        onSubmit={(event) => {
          event.preventDefault();
          send(draft);
        }}
      >
        <label htmlFor="message" className="sr-only">
          Your message
        </label>
        <Textarea
          id="message"
          rows={1}
          maxLength={MAX_LENGTH}
          value={draft}
          placeholder="Type your message"
          className="max-h-32 min-h-11 flex-1 resize-none md:text-base"
          onChange={(event) => setDraft(event.target.value)}
          onKeyDown={(event) => {
            // Telugu and Hindi keyboards use Enter to accept a word while composing it.
            if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
              event.preventDefault();
              send(draft);
            }
          }}
        />
        <Button
          type="submit"
          aria-label="Send"
          className="size-11 px-0"
          disabled={!draft.trim() || waiting || !business}
        >
          <SendHorizontal aria-hidden />
        </Button>
      </form>
    </main>
  );
}
