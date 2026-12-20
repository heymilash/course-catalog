"use client";
import { useRouter } from "next/navigation";

type Values = { is_elective?: string; level?: string; sort?: string; tag?: string; page?: string };
export function CatalogControls({ values, total }: { values: Values; total: number }) {
  const router = useRouter();
  const page = Math.max(1, Number(values.page) || 1);
  function update(key: string, value: string) {
    const query = new URLSearchParams();
    for (const [name, current] of Object.entries(values)) if (current && name !== key && name !== "page") query.set(name, current);
    if (value) query.set(key, value);
    router.push(`/courses?${query}`);
  }
  return <section aria-label="Catalog filters" className="my-4 flex flex-wrap gap-4">
    <label>Type <select value={values.is_elective ?? ""} onChange={event => update("is_elective", event.target.value)}><option value="">All</option><option value="true">Elective</option><option value="false">Required</option></select></label>
    <label>Level <select value={values.level ?? ""} onChange={event => update("level", event.target.value)}><option value="">All</option><option value="beginner">Beginner</option><option value="intermediate">Intermediate</option><option value="advanced">Advanced</option></select></label>
    <label>Sort <select value={values.sort ?? "popular"} onChange={event => update("sort", event.target.value)}><option value="popular">Popular</option><option value="title">Title</option></select></label>
    <span>{total} courses · page {page}</span>
    <button disabled={page <= 1} onClick={() => update("page", String(page - 1))}>Previous</button>
    <button disabled={page * 20 >= total} onClick={() => update("page", String(page + 1))}>Next</button>
  </section>;
}
