"use server";

import { API_URL } from "@/lib/api";
import { verifySession } from "@/lib/dal";
import { readToken } from "@/lib/session";

export async function likeCourse(courseId: string): Promise<{ likes?: number; error?: string }> {
  await verifySession(`/courses/${encodeURIComponent(courseId)}`);
  const token = await readToken();
  const response = await fetch(`${API_URL}/courses/${encodeURIComponent(courseId)}/like`, {
    method: "POST", headers: { Authorization: `Bearer ${token}` }, cache: "no-store",
  });
  if (!response.ok) return { error: "Could not like this course." };
  const course = await response.json();
  return { likes: course.likes };
}

export async function enrollCourse(courseId: string): Promise<{ success?: boolean; error?: string }> {
  const user = await verifySession(`/courses/${encodeURIComponent(courseId)}`);
  if (!user.studentId) return { error: "A student profile is required." };
  const token = await readToken();
  const response = await fetch(`${API_URL}/enrollments`, {
    method: "POST", headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
    body: JSON.stringify({ courseId, studentId: user.studentId }), cache: "no-store",
  });
  if (response.status === 409) return { error: "You are already enrolled." };
  if (!response.ok) return { error: "Could not enroll in this course." };
  return { success: true };
}

export async function cancelEnrollment(id: string): Promise<{ success?: boolean; error?: string }> {
  await verifySession("/my-courses");
  const token = await readToken();
  const response = await fetch(`${API_URL}/enrollments/${encodeURIComponent(id)}`, {
    method: "DELETE", headers: { Authorization: `Bearer ${token}` }, cache: "no-store",
  });
  return response.ok ? { success: true } : { error: "Could not cancel the enrollment." };
}

export async function setLessonProgress(courseId: string, lessonId: number, completed: boolean): Promise<{ success?: boolean; error?: string }> {
  await verifySession(`/courses/${encodeURIComponent(courseId)}/lessons/${lessonId}`);
  const token = await readToken();
  const response = await fetch(`${API_URL}/lessons/${lessonId}/progress`, {
    method: "PUT", headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
    body: JSON.stringify({ completed }), cache: "no-store",
  });
  return response.ok ? { success: true } : { error: "Could not save progress." };
}

export async function getRealtimeTicket(): Promise<string | null> {
  const token = await readToken();
  if (!token) return null;
  const response = await fetch(`${API_URL}/ws/ticket`, {
    method: "POST", headers: { Authorization: `Bearer ${token}` }, cache: "no-store",
  });
  if (!response.ok) return null;
  const result: { ticket: string } = await response.json();
  return result.ticket;
}
