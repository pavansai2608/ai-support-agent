import { Suspense } from "react";

import { AddDocuments, RefreshWhileReading } from "@/components/dashboard/Documents";
import { Empty, Loading, Title } from "@/components/dashboard/parts";
import { RemoveDocument } from "@/components/dashboard/RowActions";
import { type Document, when } from "@/lib/dashboard";
import { load } from "@/lib/server";

const STATUS: Record<string, string> = {
  processing: "Being read",
  ready: "Ready",
  failed: "Failed",
};

async function List() {
  const documents = (await load<Document[]>("/v1/documents"))!;
  if (!documents.length) {
    return <Empty>Nothing added yet. The assistant can only answer from what you add here.</Empty>;
  }
  return (
    <>
      {documents.some((document) => document.status === "processing") && <RefreshWhileReading />}
      <ul className="mt-4 border-t-2 border-foreground">
        {documents.map((document) => (
          <li key={document.id} className="grid gap-x-4 border-b py-3 md:grid-cols-[1fr_auto]">
            <span className="min-w-0 font-medium break-all">{document.source}</span>
            <span className={document.status === "failed" ? "text-destructive" : ""}>
              {STATUS[document.status] ?? document.status}
            </span>
            <span className="text-sm text-muted-foreground">
              {document.source_type === "pdf" ? "PDF" : "Web page"}, added{" "}
              {when(document.created_at)}
              {document.status === "ready" && `, ${document.chunk_count} passages`}
              {document.error && `. ${document.error}`}
            </span>
            {document.status !== "processing" && (
              <div className="mt-2 md:col-start-2 md:justify-self-end">
                <RemoveDocument id={document.id} name={document.source} />
              </div>
            )}
          </li>
        ))}
      </ul>
    </>
  );
}

export default function DocumentsPage() {
  return (
    <>
      <Title>Documents</Title>
      <p className="mt-1 max-w-prose text-muted-foreground">
        Price lists, timings and policies. Customers get answers only from these.
      </p>
      <AddDocuments />
      <h2 className="mt-8 text-lg font-[650]">Added so far</h2>
      <Suspense fallback={<Loading />}>
        <List />
      </Suspense>
    </>
  );
}
