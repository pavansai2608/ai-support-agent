import Link from "next/link";
import { Suspense } from "react";

import { DailyChart } from "@/components/dashboard/DailyChart";
import { Loading, Title } from "@/components/dashboard/parts";
import { type Overview, seconds, usd } from "@/lib/dashboard";
import { load } from "@/lib/server";

const PERIODS = [7, 30, 90];

type Search = { searchParams: Promise<{ days?: string }> };

function Figure({ label, value, note }: { label: string; value: string | number; note?: string }) {
  return (
    <div className="border-b py-3">
      <dt className="text-muted-foreground">{label}</dt>
      <dd className="text-[28px] leading-tight font-[650] tabular-nums">{value}</dd>
      {note && <dd className="text-sm text-muted-foreground">{note}</dd>}
    </div>
  );
}

async function Figures({ searchParams }: Search) {
  const asked = Number((await searchParams).days);
  const days = PERIODS.includes(asked) ? asked : 30;
  const overview = (await load<Overview>(`/v1/dashboard/overview?days=${days}`))!;
  return (
    <>
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <Title>Last {days} days</Title>
        <ul className="flex" aria-label="Period">
          {PERIODS.map((period) => (
            <li key={period}>
              <Link
                href={`/dashboard?days=${period}`}
                aria-current={period === days ? "true" : undefined}
                className={`flex h-11 items-center border-y border-l px-3 last:border-r ${
                  period === days ? "bg-primary text-primary-foreground" : "bg-card"
                }`}
              >
                {period} days
              </Link>
            </li>
          ))}
        </ul>
      </div>

      <dl className="mt-4 grid grid-cols-2 gap-x-6 border-t-2 border-foreground md:grid-cols-4">
        <Figure label="Conversations" value={overview.conversations} />
        <Figure label="Questions asked" value={overview.questions} />
        <Figure
          label="Passed to you"
          value={overview.passed_on}
          note={`${overview.open_tickets} still open in all`}
        />
        <Figure
          label="Typical reply time"
          value={seconds(overview.median_response_ms)}
          note={
            overview.slow_response_ms === null
              ? undefined
              : `95 in 100 within ${seconds(overview.slow_response_ms)}`
          }
        />
      </dl>

      <h2 className="mt-8 text-lg font-[650]">Conversations per day</h2>
      <DailyChart days={overview.daily} />

      <h2 className="mt-8 text-lg font-[650]">Model cost</h2>
      <dl className="mt-2 grid grid-cols-2 gap-x-6 border-t-2 border-foreground md:grid-cols-4">
        <Figure label="Per conversation" value={usd(overview.cost_per_conversation_usd)} />
        <Figure label={`All ${days} days`} value={usd(overview.cost_usd)} />
      </dl>
      <p className="max-w-prose text-sm text-muted-foreground">
        List price of the tokens used. On a free tier nothing is billed.
      </p>
    </>
  );
}

export default function OverviewPage({ searchParams }: Search) {
  return (
    <Suspense fallback={<Loading />}>
      <Figures searchParams={searchParams} />
    </Suspense>
  );
}
