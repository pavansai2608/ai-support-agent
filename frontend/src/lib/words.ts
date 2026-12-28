/** Interface words that follow the language of the conversation.
 * Telugu and Hindi have not been checked by a native speaker. */
import type { Failure, Language } from "./api";

export type Words = {
  confirmTitle: string;
  bookedTitle: string;
  service: string;
  day: string;
  time: string;
  amount: string;
  reference: string;
  confirm: string;
  decline: string;
  yes: string; // the word sent for the confirm button
  no: string;
  pay: (price: string) => string;
  payLater: string;
  page: string;
};

export const WORDS: Record<Language, Words> = {
  en: {
    confirmTitle: "Please check your booking",
    bookedTitle: "Booked",
    service: "Service",
    day: "Day",
    time: "Time",
    amount: "Amount",
    reference: "Reference",
    confirm: "Yes, book it",
    decline: "No",
    yes: "yes",
    no: "no",
    pay: (price) => `Pay ${price}`,
    payLater: "Our team will tell you how to pay.",
    page: "page",
  },
  hi: {
    confirmTitle: "अपनी बुकिंग जाँच लें",
    bookedTitle: "बुक हो गया",
    service: "सेवा",
    day: "दिन",
    time: "समय",
    amount: "राशि",
    reference: "रेफ़रेंस",
    confirm: "हाँ, बुक करें",
    decline: "नहीं",
    yes: "हाँ",
    no: "नहीं",
    pay: (price) => `${price} भुगतान करें`,
    payLater: "भुगतान कैसे करना है, हमारी टीम बताएगी।",
    page: "पेज",
  },
  "hi-latin": {
    confirmTitle: "Apni booking check karein",
    bookedTitle: "Book ho gaya",
    service: "Service",
    day: "Din",
    time: "Samay",
    amount: "Raashi",
    reference: "Reference",
    confirm: "Haan, book karein",
    decline: "Nahi",
    yes: "haan",
    no: "nahi",
    pay: (price) => `${price} pay karein`,
    payLater: "Payment kaise karna hai, hamari team batayegi.",
    page: "page",
  },
  te: {
    confirmTitle: "మీ బుకింగ్ సరిచూడండి",
    bookedTitle: "బుక్ అయింది",
    service: "సేవ",
    day: "రోజు",
    time: "సమయం",
    amount: "మొత్తం",
    reference: "రిఫరెన్స్",
    confirm: "అవును, బుక్ చేయండి",
    decline: "వద్దు",
    yes: "అవును",
    no: "వద్దు",
    pay: (price) => `${price} చెల్లించండి`,
    payLater: "ఎలా చెల్లించాలో మా బృందం చెబుతుంది.",
    page: "పేజీ",
  },
  "te-latin": {
    confirmTitle: "Mee booking sarichudandi",
    bookedTitle: "Book ayindi",
    service: "Service",
    day: "Roju",
    time: "Time",
    amount: "Mottam",
    reference: "Reference",
    confirm: "Avunu, book cheyandi",
    decline: "Vaddu",
    yes: "avunu",
    no: "vaddu",
    pay: (price) => `${price} pay cheyandi`,
    payLater: "Ela pay cheyalo maa team cheptundi.",
    page: "page",
  },
};

export const FAILURES: Record<Exclude<Failure, "key" | "gone">, string> = {
  busy: "Too many messages at once. Wait a minute, then send it again.",
  offline: "Your message did not reach us. Check your connection and send it again.",
};

export const SUGGESTIONS = [
  { lang: "en", text: "When are you open?" },
  { lang: "hi", text: "फीस कितनी है?" },
  { lang: "te", text: "అపాయింట్‌మెంట్ బుక్ చేయాలి" },
];
