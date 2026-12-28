import type { Metadata } from "next";
import Script from "next/script";
import { Suspense } from "react";

export const metadata: Metadata = { title: "Sunrise Family Clinic (demo)" };

// The same invented clinic as evals/documents/synthetic_clinic.pdf.
const FEES = [
  ["General physician", "Rs. 400"],
  ["Paediatrician (Dr. Anitha Rao)", "Rs. 500"],
  ["Dentist (Dr. Imran Shaik)", "Rs. 300"],
  ["Follow-up within 7 days", "Free"],
];
const HOURS = [
  ["Monday to Saturday", "9:00 AM to 8:00 PM"],
  ["Sunday", "10:00 AM to 1:00 PM, emergencies only"],
  ["Public holidays", "Closed"],
];

function Table({ title, rows }: { title: string; rows: string[][] }) {
  return (
    <section>
      <h2 className="text-[22px] font-[650]">{title}</h2>
      <table className="mt-2 w-full border-t-2 border-t-foreground text-left">
        <tbody>
          {rows.map(([label, value]) => (
            <tr key={label} className="border-b align-baseline">
              <th scope="row" className="py-2 pr-4 font-normal">
                {label}
              </th>
              <td className="py-2 text-right font-medium">{value}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}

async function Widget({ searchParams }: { searchParams: Promise<{ key?: string | string[] }> }) {
  const { key } = await searchParams;
  if (typeof key !== "string" || !/^pk_[A-Za-z0-9_-]{10,100}$/.test(key)) {
    return (
      <p role="note" className="border-l-4 border-accent bg-card p-3">
        To try the chat, add your widget key to this address: <code>/demo?key=pk_...</code>
      </p>
    );
  }
  return <Script src="/embed.js" data-key={key} strategy="afterInteractive" />;
}

export default function Demo({
  searchParams,
}: {
  searchParams: Promise<{ key?: string | string[] }>;
}) {
  return (
    <>
      <p className="bg-accent px-4 py-1 text-sm font-medium">
        Demo page. Sunrise Family Clinic is invented; do not visit or pay.
      </p>
      <header className="border-b-4 border-primary bg-card px-4 py-6 sm:px-8">
        <h1 className="text-[40px] leading-none font-[650] text-primary">Sunrise Family Clinic</h1>
        <p className="mt-2 max-w-prose text-[18px]">
          Road Number 3, Kukatpally, Hyderabad, next to the metro station. Free two-wheeler parking
          for patients.
        </p>
      </header>
      <main className="grid max-w-4xl gap-8 px-4 pt-8 pb-24 sm:px-8 md:grid-cols-2">
        <Table title="Consultation fees" rows={FEES} />
        <Table title="Opening hours" rows={HOURS} />
        <section className="md:col-span-2">
          <h2 className="text-[22px] font-[650]">Appointments</h2>
          <p className="mt-1 max-w-prose">
            Book from the chat button, by phone or on WhatsApp. Arrive 10 minutes early. You can
            cancel or move an appointment free up to 2 hours before. We accept cash, UPI and debit
            cards.
          </p>
          <p className="mt-2 max-w-prose" lang="te">
            తెలుగులో కూడా అడగవచ్చు. <span lang="hi">हिन्दी में भी पूछ सकते हैं।</span>
          </p>
        </section>
        <div className="md:col-span-2">
          <Suspense>
            <Widget searchParams={searchParams} />
          </Suspense>
        </div>
      </main>
    </>
  );
}
