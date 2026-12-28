import Link from "next/link";

const SNIPPET = `<script src="https://YOUR-SERVER/embed.js" data-key="pk_..." defer></script>`;

export default function Home() {
  return (
    <main className="max-w-2xl px-4 py-10 sm:px-8">
      <h1 className="text-[40px] leading-tight font-[650] text-primary">Support agent</h1>
      <p className="mt-3 text-[18px]">
        Answers your customers in Telugu, Hindi and English from your own documents, books their
        appointments, and passes the rest to your team.
      </p>
      <h2 className="mt-8 text-[22px] font-[650]">Add the chat to your website</h2>
      <p className="mt-1">Paste this before the closing body tag, with your widget key.</p>
      <pre className="mt-3 whitespace-pre-wrap break-words border-l-4 border-accent bg-card p-4 text-sm">
        <code>{SNIPPET}</code>
      </pre>
      <p className="mt-6">
        <Link href="/demo" className="font-medium text-primary underline underline-offset-4">
          Open the demo clinic page
        </Link>
      </p>
      <p className="mt-2">
        <Link href="/login" className="font-medium text-primary underline underline-offset-4">
          Staff sign in
        </Link>
      </p>
    </main>
  );
}
