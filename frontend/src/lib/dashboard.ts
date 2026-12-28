// The shapes the API returns, and how they are written on screen.

export type Overview = {
  days: number;
  conversations: number;
  questions: number;
  passed_on: number;
  open_tickets: number;
  cost_usd: number;
  cost_per_conversation_usd: number;
  median_response_ms: number | null;
  slow_response_ms: number | null;
  daily: { day: string; conversations: number }[];
};

export type ConversationRow = {
  id: string;
  channel: string;
  started_at: string;
  first_question: string;
  questions: number;
  cost_usd: number;
  average_response_ms: number | null;
  has_ticket: boolean;
};

export type ConversationPage = { items: ConversationRow[]; total: number; page_size: number };

export type Ticket = {
  id: string;
  conversation_id: string;
  reason: string;
  summary: string;
  status: string;
  contact: string | null;
  created_at: string;
};

export type Message = {
  role: string;
  content: string;
  answered: boolean | null;
  latency_ms: number | null;
  created_at: string;
};

export type ConversationDetail = {
  id: string;
  channel: string;
  started_at: string;
  cost_usd: number;
  messages: Message[];
  tickets: Ticket[];
};

export type Document = {
  id: string;
  source_type: string;
  source: string;
  status: string;
  error: string | null;
  chunk_count: number;
  created_at: string;
};

const CHANNELS: Record<string, string> = {
  widget: "Website",
  whatsapp: "WhatsApp",
  voice: "Phone call",
  api: "API",
};

export const channelName = (channel: string) => CHANNELS[channel] ?? channel;

export const sentence = (text: string) => text.charAt(0).toUpperCase() + text.slice(1);

/** Model costs are fractions of a cent, so they need more places than money usually does. */
export const usd = (amount: number) =>
  `US$${amount.toFixed(amount !== 0 && Math.abs(amount) < 1 ? 4 : 2)}`;

export const seconds = (milliseconds: number | null) =>
  milliseconds === null ? "No replies yet" : `${(milliseconds / 1000).toFixed(1)} s`;

export const when = (moment: string) =>
  new Intl.DateTimeFormat("en-IN", {
    day: "numeric",
    month: "short",
    hour: "numeric",
    minute: "2-digit",
    timeZone: process.env.BUSINESS_TIMEZONE || "Asia/Kolkata",
  }).format(new Date(moment));
