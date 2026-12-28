"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const PAGES = [
  ["/dashboard", "Overview"],
  ["/dashboard/conversations", "Conversations"],
  ["/dashboard/tickets", "Passed to you"],
  ["/dashboard/documents", "Documents"],
] as const;

export function NavLinks({ path }: { path: string }) {
  return (
    <ul className="flex justify-between overflow-x-auto px-2 sm:justify-start sm:gap-1 sm:px-4">
      {PAGES.map(([href, label]) => {
        const here = href === "/dashboard" ? path === href : path.startsWith(href);
        return (
          <li key={href}>
            <Link
              href={href}
              aria-current={here ? "page" : undefined}
              className={`flex h-11 items-center border-b-[3px] px-1.5 text-sm whitespace-nowrap sm:text-base focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-primary sm:px-3 ${
                here
                  ? "border-accent font-[650]"
                  : "border-transparent text-muted-foreground hover:text-foreground"
              }`}
            >
              {label}
            </Link>
          </li>
        );
      })}
    </ul>
  );
}

export function Nav() {
  return <NavLinks path={usePathname()} />;
}
