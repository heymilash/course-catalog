"use client";

export default function GlobalError({ reset }: { error: Error & { digest?: string }; reset: () => void }) {
  return <main id="main-content" className="shell catalog-page"><h1>Unable to load this page</h1><p>Please check your connection and try again.</p><button type="button" onClick={reset} className="mt-4 rounded bg-orange-700 p-3 text-white">Retry</button></main>;
}
