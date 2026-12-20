"use server";

import { redirect } from "next/navigation";
import { API_URL } from "@/lib/api";
import { verifySession } from "@/lib/dal";
import { readToken } from "@/lib/session";

async function adminToken() {
  const user = await verifySession("/admin/courses");
  if (user.role !== "admin") throw new Error("Insufficient permissions");
  return readToken();
}

function lessonDuration(formData: FormData) {
  return Number(formData.get("durationMinutes")) * 60 + Number(formData.get("durationRemainder"));
}

export async function saveCourse(formData: FormData) {
  const token = await adminToken();
  const id = String(formData.get("id") ?? "");
  const edit = formData.get("edit") === "true";
  const body = {
    ...(!edit ? { id } : {}), title: String(formData.get("title") ?? ""),
    description: String(formData.get("description") ?? ""),
    credits: Number(formData.get("credits")), level: String(formData.get("level") ?? ""),
    isElective: formData.get("isElective") === "on",
  };
  const response = await fetch(`${API_URL}/courses${edit ? `/${encodeURIComponent(id)}` : ""}`, {
    method: edit ? "PUT" : "POST", headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
    body: JSON.stringify(body), cache: "no-store",
  });
  if (!response.ok) redirect(`/admin/courses?error=${encodeURIComponent(`Unable to save course (${response.status})`)}`);
  redirect("/admin/courses");
}

export async function deleteCourse(formData: FormData) {
  const token = await adminToken();
  const id = String(formData.get("id") ?? "");
  const response = await fetch(`${API_URL}/courses/${encodeURIComponent(id)}`, {
    method: "DELETE", headers: { Authorization: `Bearer ${token}` }, cache: "no-store",
  });
  if (!response.ok) redirect(`/admin/courses?error=${encodeURIComponent(`Unable to delete course (${response.status})`)}`);
  redirect("/admin/courses");
}

export async function createLesson(formData: FormData) {
  const token = await adminToken();
  const id = String(formData.get("courseId") ?? "");
  const response = await fetch(`${API_URL}/courses/${encodeURIComponent(id)}/lessons`, {
    method: "POST", headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
    body: JSON.stringify({ title: formData.get("title"), description: formData.get("description"), durationSeconds: lessonDuration(formData), position: formData.get("position") ? Number(formData.get("position")) : null, isPreview: formData.get("isPreview") === "on" }),
    cache: "no-store",
  });
  if (!response.ok) redirect(`/admin/courses/${encodeURIComponent(id)}/lessons?error=Unable%20to%20create%20lesson`);
  redirect(`/admin/courses/${encodeURIComponent(id)}/lessons`);
}

export async function updateLesson(formData: FormData) {
  const token = await adminToken();
  const courseId = String(formData.get("courseId") ?? "");
  const lessonId = String(formData.get("lessonId") ?? "");
  const response = await fetch(`${API_URL}/lessons/${encodeURIComponent(lessonId)}`, {
    method: "PUT", headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
    body: JSON.stringify({ title: formData.get("title"), description: formData.get("description"), durationSeconds: lessonDuration(formData), position: Number(formData.get("position")), isPreview: formData.get("isPreview") === "on" }),
    cache: "no-store",
  });
  const path = `/admin/courses/${encodeURIComponent(courseId)}/lessons`;
  if (!response.ok) redirect(`${path}?error=Unable%20to%20save%20lesson`);
  redirect(path);
}

export async function deleteLesson(formData: FormData) {
  const token = await adminToken();
  const courseId = String(formData.get("courseId") ?? "");
  const lessonId = String(formData.get("lessonId") ?? "");
  const response = await fetch(`${API_URL}/lessons/${encodeURIComponent(lessonId)}`, {
    method: "DELETE", headers: { Authorization: `Bearer ${token}` }, cache: "no-store",
  });
  const path = `/admin/courses/${encodeURIComponent(courseId)}/lessons`;
  if (!response.ok) redirect(`${path}?error=Unable%20to%20delete%20lesson`);
  redirect(path);
}

export async function saveTags(formData: FormData) {
  const token = await adminToken();
  const id = String(formData.get("id") ?? "");
  const names = [...new Set(String(formData.get("tags") ?? "").split(",").map(x => x.trim().toLowerCase()).filter(Boolean))];
  for (const name of names) {
    const response = await fetch(`${API_URL}/tags`, { method: "POST", headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" }, body: JSON.stringify({ name }), cache: "no-store" });
    if (!response.ok) redirect("/admin/courses?error=Invalid%20tag");
  }
  const result = await fetch(`${API_URL}/courses/${encodeURIComponent(id)}/tags`, { method: "PUT", headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" }, body: JSON.stringify({ tags: names }), cache: "no-store" });
  if (!result.ok) redirect("/admin/courses?error=Unable%20to%20save%20tags");
  redirect("/admin/courses");
}
