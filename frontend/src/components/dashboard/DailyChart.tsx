"use client";

import { useState } from "react";

type Day = { day: string; conversations: number };

const short = (day: string) =>
  new Intl.DateTimeFormat("en-IN", { day: "numeric", month: "short", timeZone: "UTC" }).format(
    new Date(day),
  );

const counted = (count: number) => `${count} ${count === 1 ? "conversation" : "conversations"}`;

/** A round number at or above the busiest day, so the gridlines read cleanly. */
function ceiling(most: number) {
  const step = 10 ** Math.floor(Math.log10(Math.max(most, 4)));
  return [1, 2, 4, 5, 10].map((factor) => factor * step).find((top) => top >= Math.max(most, 4))!;
}

export function DailyChart({ days }: { days: Day[] }) {
  const [picked, setPicked] = useState<number | null>(null);
  const top = ceiling(Math.max(...days.map((day) => day.conversations)));
  const shown = picked === null ? null : days[picked];

  function step(event: React.KeyboardEvent) {
    const move = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
    if (!move) return;
    event.preventDefault();
    const last = days.length - 1;
    // The first press reads today, the day people look for.
    setPicked(picked === null ? last : Math.min(last, Math.max(0, picked + move)));
  }

  return (
    <figure className="mt-3">
      <p className="h-6 text-sm text-muted-foreground" aria-live="polite">
        {shown ? `${short(shown.day)}: ${counted(shown.conversations)}` : ""}
      </p>
      <div className="grid grid-cols-[2rem_1fr] gap-x-2">
        <div aria-hidden className="relative h-44 text-right text-sm text-muted-foreground">
          {[top, top / 2, 0].map((tick, index) => (
            <span
              key={tick}
              className="absolute right-0 -translate-y-1/2"
              style={{ top: `${index * 50}%` }}
            >
              {tick}
            </span>
          ))}
        </div>
        <div
          role="group"
          aria-label="Conversations per day. Use the left and right arrow keys to read each day."
          tabIndex={0}
          onKeyDown={step}
          onPointerLeave={() => setPicked(null)}
          className="relative h-44 rounded-sm focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-primary"
        >
          {[0, 50, 100].map((line) => (
            <div
              key={line}
              aria-hidden
              className="absolute inset-x-0 border-t"
              style={{ top: `${line}%` }}
            />
          ))}
          <div className="absolute inset-0 flex items-end gap-[2px]">
            {days.map((day, index) => (
              <div
                key={day.day}
                data-testid="bar"
                onPointerEnter={() => setPicked(index)}
                className={`flex h-full flex-1 items-end justify-center ${
                  picked === index ? "bg-primary/10" : ""
                }`}
              >
                <div
                  className="w-full max-w-6 rounded-t-[4px] bg-primary"
                  style={{ height: `${(day.conversations / top) * 100}%` }}
                />
              </div>
            ))}
          </div>
        </div>
        <span />
        <div aria-hidden className="mt-1 flex justify-between text-sm text-muted-foreground">
          <span>{short(days[0].day)}</span>
          <span>{short(days[Math.floor(days.length / 2)].day)}</span>
          <span>{short(days[days.length - 1].day)}</span>
        </div>
      </div>
      <details className="mt-3 text-sm">
        <summary className="inline-flex min-h-11 cursor-pointer items-center text-primary underline underline-offset-4">
          Show as a table
        </summary>
        <table className="w-full max-w-xs tabular-nums">
          <thead>
            <tr className="border-b-2 border-foreground text-left">
              <th scope="col">Day</th>
              <th scope="col" className="text-right">
                Conversations
              </th>
            </tr>
          </thead>
          <tbody>
            {days.map((day) => (
              <tr key={day.day} className="border-b">
                <td>{short(day.day)}</td>
                <td className="text-right">{day.conversations}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </figure>
  );
}
