export function Title({ children }: { children: React.ReactNode }) {
  return <h1 className="text-[28px] leading-tight font-[650]">{children}</h1>;
}

export function Empty({ children }: { children: React.ReactNode }) {
  return <p className="mt-4 max-w-prose border-t-2 border-foreground pt-4">{children}</p>;
}

export function Loading() {
  return (
    <p role="status" className="text-muted-foreground">
      Loading
    </p>
  );
}
