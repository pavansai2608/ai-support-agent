/** Calls to the support API with the public widget key. */

export type Language = "en" | "hi" | "hi-latin" | "te" | "te-latin";

export type Citation = {
  number: number;
  source: string;
  page: number | null;
  url: string | null;
};

export type Slip = {
  state: "confirm" | "booked";
  service: string;
  date: string;
  time: string;
  price: string;
  reference: string | null;
  payment_url: string | null;
  payment_due?: boolean;
};

export type ChatReply = {
  conversation_id: string;
  reply: string;
  language: Language;
  citations: Citation[];
  booking: Slip | null;
};

/** key: not set up. busy: too many requests. gone: unknown conversation. offline: the rest. */
export type Failure = "key" | "busy" | "gone" | "offline";

export class ChatError extends Error {
  constructor(readonly failure: Failure) {
    super(failure);
  }
}

async function call(url: string, key: string, body?: object): Promise<unknown> {
  let response: Response;
  try {
    response = await fetch(url, {
      method: body ? "POST" : "GET",
      headers: {
        Authorization: `Bearer ${key}`,
        ...(body ? { "Content-Type": "application/json" } : {}),
      },
      body: body ? JSON.stringify(body) : undefined,
      signal: AbortSignal.timeout(60_000),
    });
  } catch {
    throw new ChatError("offline");
  }
  if (response.ok) return response.json();
  const failures: Record<number, Failure> = { 401: "key", 404: "gone", 429: "busy" };
  throw new ChatError(failures[response.status] ?? "offline");
}

export async function getBusiness(apiUrl: string, key: string): Promise<string> {
  const info = (await call(`${apiUrl}/v1/widget-info`, key)) as { business: string };
  return info.business;
}

export async function sendMessage(
  apiUrl: string,
  key: string,
  message: string,
  conversationId: string | null,
): Promise<ChatReply> {
  const body = conversationId ? { message, conversation_id: conversationId } : { message };
  return (await call(`${apiUrl}/v1/chat`, key, body)) as ChatReply;
}

/** Only web addresses become links; anything else stays plain text. */
export function webAddress(value: string | null): string | null {
  return value && /^https?:\/\//i.test(value) ? value : null;
}
