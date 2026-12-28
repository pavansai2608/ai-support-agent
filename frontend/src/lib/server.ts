// Talks to the API from the web server. The staff token stays in an HttpOnly cookie, so scripts
// in the browser never see it.
import "server-only";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";

const COOKIE = "staff_session";
const TIMEOUT_MS = 10_000;

export function apiAddress(path: string): string {
  const base = process.env.API_INTERNAL_URL;
  if (!base) throw new Error("API_INTERNAL_URL is not set");
  return `${base}${path}`;
}

export async function startSession(token: string, seconds: number) {
  (await cookies()).set(COOKIE, token, {
    httpOnly: true,
    sameSite: "lax",
    secure: process.env.SECURE_COOKIES !== "false",
    path: "/",
    maxAge: seconds,
  });
}

export async function endSession() {
  const jar = await cookies();
  const token = jar.get(COOKIE)?.value;
  jar.delete(COOKIE);
  return token;
}

/** A call made as the signed-in member of staff. Sends them to sign in when there is none. */
export async function staffFetch(path: string, init: RequestInit = {}): Promise<Response> {
  const token = (await cookies()).get(COOKIE)?.value;
  if (!token) redirect("/login");
  const response = await fetch(apiAddress(path), {
    ...init,
    headers: { ...init.headers, Authorization: `Bearer ${token}` },
    cache: "no-store",
    signal: AbortSignal.timeout(TIMEOUT_MS),
  });
  if (response.status === 401) redirect("/login");
  return response;
}

export async function load<T>(path: string): Promise<T | null> {
  const response = await staffFetch(path);
  if (response.status === 404) return null;
  if (!response.ok) throw new Error(`The API answered ${response.status}`);
  return (await response.json()) as T;
}
