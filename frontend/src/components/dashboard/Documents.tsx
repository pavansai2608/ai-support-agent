"use client";

import { useRouter } from "next/navigation";
import { useActionState, useEffect } from "react";

import { addPage, type FormState, uploadPdf } from "@/app/actions";
import { Button } from "@/components/ui/button";

import { FIELD } from "./field";

function Result({ state }: { state: FormState }) {
  if (state.error) {
    return (
      <p role="alert" className="text-destructive">
        {state.error}
      </p>
    );
  }
  return (
    <p role="status" className="text-primary">
      {state.done}
    </p>
  );
}

export function AddDocuments() {
  const [pdf, upload, uploading] = useActionState(uploadPdf, {});
  const [page, add, adding] = useActionState(addPage, {});
  return (
    <div className="mt-4 grid gap-6 md:grid-cols-2">
      <form action={upload} className="grid content-start gap-2">
        <label className="grid gap-1 font-medium">
          PDF file, up to 10 MB
          <input
            name="file"
            type="file"
            accept="application/pdf"
            required
            className={`${FIELD} py-2 text-sm`}
          />
        </label>
        <Button type="submit" disabled={uploading} className="justify-self-start text-base">
          {uploading ? "Uploading" : "Upload PDF"}
        </Button>
        <Result state={pdf} />
      </form>
      <form action={add} className="grid content-start gap-2">
        <label className="grid gap-1 font-medium">
          Web page address
          <input name="url" type="url" placeholder="https://" required className={FIELD} />
        </label>
        <Button type="submit" disabled={adding} className="justify-self-start text-base">
          {adding ? "Adding" : "Add page"}
        </Button>
        <Result state={page} />
      </form>
    </div>
  );
}

/** Asks again while something is still being read. Slow enough to stay inside the rate limit. */
export function RefreshWhileReading() {
  const router = useRouter();
  useEffect(() => {
    const timer = setInterval(() => router.refresh(), 6000);
    return () => clearInterval(timer);
  }, [router]);
  return null;
}
