"use server";
import { API_URL } from "@/lib/api";
import { verifySession } from "@/lib/dal";
import { readToken } from "@/lib/session";

type Item = { courseId: string; title?: string; reason?: string; score?: number };
export type AssistantResult = { items?: Item[]; answer?: string; error?: string };

export async function askAssistant(kind: "recommend" | "search" | "ask", text: string): Promise<AssistantResult> {
  await verifySession("/assistant");
  const token = await readToken();
  const headers = { Authorization: `Bearer ${token}`, "Content-Type": "application/json" };
  const url = kind === "search" ? `${API_URL}/search?q=${encodeURIComponent(text)}` : `${API_URL}/ai/${kind}`;
  try {
    const response = await fetch(url, {
      method: kind === "search" ? "GET" : "POST", headers, cache: "no-store",
      ...(kind === "search" ? {} : { body: JSON.stringify(kind === "ask" ? { question: text } : { interests: text }) }),
    });
    if (!response.ok) return { error: response.status === 429 ? "Too many requests. Please try later." : "The assistant is unavailable or the input is invalid." };
    const data = await response.json();
    if (kind === "search") return { items: data };
    if (kind === "ask") return { answer: data.answer, items: data.sources };
    const catalog = await fetch(`${API_URL}/courses?page_size=100`, { cache: "no-store" });
    if (!catalog.ok) return { items: data.recommendations };
    const courses: { id: string; title: string }[] = await catalog.json();
    const titles = new Map(courses.map(course => [course.id, course.title]));
    return { items: (data.recommendations as Item[]).map(item => ({ ...item, title: titles.get(item.courseId) ?? item.courseId })) };
  } catch {
    return { error: "The assistant is unavailable. Please try again later." };
  }
}
