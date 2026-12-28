import { Button, buttonVariants } from "@/components/ui/button";
import { webAddress, type Slip as SlipData } from "@/lib/api";
import type { Words } from "@/lib/words";

type Props = {
  slip: SlipData;
  words: Words;
  /** Set only on the slip that is waiting for an answer. */
  onAnswer?: (word: string) => void;
};

/** A booking drawn as a counter token slip. */
export function Slip({ slip, words, onAnswer }: Props) {
  const booked = slip.state === "booked";
  const payment = webAddress(slip.payment_url);
  const rows = [
    [words.service, slip.service],
    [words.day, slip.date],
    [words.time, slip.time],
    [words.amount, slip.price],
    ...(slip.reference ? [[words.reference, slip.reference]] : []),
  ];
  return (
    <section aria-label={booked ? words.bookedTitle : words.confirmTitle} className="w-full">
      <div className="torn border-x border-t-4 border-t-accent bg-card px-4 pt-3 pb-5">
        <h2 className="text-[18px] font-[650]">
          {booked ? words.bookedTitle : words.confirmTitle}
        </h2>
        <dl className="mt-2 divide-y divide-dashed">
          {rows.map(([label, value]) => (
            <div key={label} className="flex items-baseline justify-between gap-4 py-1">
              <dt className="text-sm text-muted-foreground">{label}</dt>
              <dd className="text-right font-medium">{value}</dd>
            </div>
          ))}
        </dl>
        {booked && payment && (
          <a
            href={payment}
            target="_blank"
            rel="noopener noreferrer"
            className={buttonVariants({ className: "mt-3 w-full" })}
          >
            {words.pay(slip.price)}
          </a>
        )}
        {booked && !payment && slip.payment_due && <p className="mt-3 text-sm">{words.payLater}</p>}
        {!booked && onAnswer && (
          <div className="mt-3 flex gap-2">
            <Button className="flex-1" onClick={() => onAnswer(words.yes)}>
              {words.confirm}
            </Button>
            <Button variant="outline" onClick={() => onAnswer(words.no)}>
              {words.decline}
            </Button>
          </div>
        )}
      </div>
    </section>
  );
}
