"use client";

import { Button } from "@/components/ui/button";

export default function DashboardError({ retry }: { error: Error; retry: () => void }) {
  return (
    <div role="alert" className="max-w-prose">
      <p className="text-destructive">
        This page could not be loaded. Wait a moment, then try again.
      </p>
      <Button type="button" variant="outline" className="mt-3 text-base" onClick={() => retry()}>
        Try again
      </Button>
    </div>
  );
}
