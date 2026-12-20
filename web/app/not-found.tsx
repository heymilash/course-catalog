import Link from "next/link";

export default function NotFound() {
  return <main id="main-content" className="shell catalog-page"><h1>Page not found</h1><p>Check the address or <Link className="underline" href="/courses">browse the catalog</Link>.</p></main>;
}
