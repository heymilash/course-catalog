"use server";
import { API_URL } from "@/lib/api";
import { verifySession } from "@/lib/dal";
import { readToken } from "@/lib/session";

export async function setFavorite(courseId: string, selected: boolean): Promise<boolean> {
  await verifySession("/favorites");
  const token = await readToken();
  const response = await fetch(`${API_URL}/favorites/${encodeURIComponent(courseId)}`, {
    method: selected ? "PUT" : "DELETE", headers: { Authorization: `Bearer ${token}` }, cache: "no-store",
  });
  return response.ok;
}
