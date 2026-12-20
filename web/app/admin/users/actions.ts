"use server";

import { redirect } from "next/navigation";
import { API_URL } from "@/lib/api";
import { readToken } from "@/lib/session";
import { verifySession } from "@/lib/dal";

async function update(formData: FormData, method: "PUT" | "DELETE") {
  const admin = await verifySession("/admin/users");
  if (admin.role !== "admin") throw new Error("Insufficient permissions");
  const id = String(formData.get("id") ?? "");
  if (!/^\d+$/.test(id)) redirect("/admin/users?error=invalid");
  const token = await readToken();
  const response = await fetch(`${API_URL}/admin/users/${id}`, {
    method, headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" }, cache: "no-store",
    ...(method === "PUT" ? { body: JSON.stringify({ name: formData.get("name"), email: formData.get("email") }) } : {}),
  });
  if (!response.ok) redirect(`/admin/users?error=${response.status === 409 ? "conflict" : "failed"}`);
  redirect(`/admin/users?success=${method === "PUT" ? "saved" : "deleted"}`);
}

export async function editUser(formData: FormData) { await update(formData, "PUT"); }
export async function deleteUser(formData: FormData) { await update(formData, "DELETE"); }
