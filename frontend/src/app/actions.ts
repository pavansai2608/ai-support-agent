"use server";

import { revalidatePath } from "next/cache";

import { apiAddress, endSession, staffFetch, startSession } from "@/lib/server";

export type FormState = { error?: string; done?: string };

const MAX_PDF_BYTES = 10 * 1024 * 1024;

export async function signIn(_: FormState, form: FormData): Promise<FormState> {
  const email = String(form.get("email") ?? "").trim();
  const password = String(form.get("password") ?? "");
  if (!email.includes("@") || email.length > 320 || !password || password.length > 200) {
    return { error: "Enter your email address and password." };
  }
  let response: Response;
  try {
    response = await fetch(apiAddress("/v1/staff/login"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
      cache: "no-store",
      signal: AbortSignal.timeout(10_000),
    });
  } catch (error) {
    console.error("sign-in could not reach the API", error);
    return { error: "The server could not be reached. Try again in a moment." };
  }
  if (response.status === 401) return { error: "Wrong email or password." };
  if (response.status === 429) return { error: "Too many attempts. Wait a minute and try again." };
  if (!response.ok) return { error: "Sign-in failed. Try again in a moment." };
  const { token, expires_in } = await response.json();
  await startSession(token, expires_in);
  return { done: "signed in" };
}

export async function signOut() {
  const token = await endSession();
  if (token) {
    try {
      await fetch(apiAddress("/v1/staff/logout"), {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
        signal: AbortSignal.timeout(10_000),
      });
    } catch (error) {
      // The cookie is gone already; the session on the server runs out by itself.
      console.error("sign-out could not reach the API", error);
    }
  }
}

async function failure(response: Response): Promise<string> {
  if (response.status === 429) return "Too many requests. Wait a minute and try again.";
  const body = await response.json().catch(() => null);
  return typeof body?.detail === "string" ? body.detail : "That did not work. Try again.";
}

export async function uploadPdf(_: FormState, form: FormData): Promise<FormState> {
  const file = form.get("file");
  if (!(file instanceof File) || file.size === 0) return { error: "Choose a PDF file first." };
  if (file.type !== "application/pdf") return { error: "Only PDF files can be added." };
  if (file.size > MAX_PDF_BYTES) return { error: "The file is larger than 10 MB." };
  const body = new FormData();
  body.set("file", file);
  const response = await staffFetch("/v1/documents/pdf", { method: "POST", body });
  if (!response.ok) return { error: await failure(response) };
  revalidatePath("/dashboard/documents");
  return { done: `${file.name} was added.` };
}

export async function addPage(_: FormState, form: FormData): Promise<FormState> {
  const url = String(form.get("url") ?? "").trim();
  if (!/^https?:\/\/\S+\.\S+/.test(url) || url.length > 2000) {
    return { error: "Enter a full web address, starting with https://" };
  }
  const response = await staffFetch("/v1/documents/url", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url }),
  });
  if (!response.ok) return { error: await failure(response) };
  revalidatePath("/dashboard/documents");
  return { done: "The page was added." };
}

const ID = /^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i;

export async function removeDocument(_: FormState, form: FormData): Promise<FormState> {
  const id = String(form.get("id") ?? "");
  if (!ID.test(id)) return { error: "That did not work. Reload the page." };
  const response = await staffFetch(`/v1/documents/${id}`, { method: "DELETE" });
  if (!response.ok && response.status !== 404) return { error: await failure(response) };
  revalidatePath("/dashboard/documents");
  return { done: "Removed." };
}

export async function setTicketStatus(_: FormState, form: FormData): Promise<FormState> {
  const id = String(form.get("id") ?? "");
  const status = form.get("status");
  if (!ID.test(id) || (status !== "open" && status !== "closed")) {
    return { error: "That did not work. Reload the page." };
  }
  const response = await staffFetch(`/v1/dashboard/tickets/${id}/status`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ status }),
  });
  if (!response.ok) return { error: await failure(response) };
  revalidatePath("/dashboard/tickets");
  return { done: status === "closed" ? "Marked as done." : "Opened again." };
}
