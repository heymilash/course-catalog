import "server-only";
import { API_URL } from "@/lib/api";
import { readToken } from "@/lib/session";

export async function favoriteCourses(): Promise<{ id: string; title: string }[] | null> {
  const token = await readToken();
  if (!token) return null;
  const response = await fetch(`${API_URL}/favorites`, { headers: { Authorization: `Bearer ${token}` }, cache: "no-store" });
  if (response.status === 401 || response.status === 403) return null;
  if (!response.ok) throw new Error("Unable to load favorites");
  return response.json();
}

export async function favoriteIds(): Promise<string[] | null> {
  const courses = await favoriteCourses();
  return courses?.map(course => course.id) ?? null;
}
