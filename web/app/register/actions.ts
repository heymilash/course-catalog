"use server";

import { redirect } from "next/navigation";
import { API_URL } from "@/lib/api";
import { saveToken } from "@/lib/session";

type State = { error?: string; errors?: { field: string; message: string }[] } | undefined;

export async function register(_state: State, formData: FormData): Promise<State> {
  const email = String(formData.get("email") ?? "").trim().toLowerCase();
  const name = String(formData.get("name") ?? "").trim();
  const password = String(formData.get("password") ?? "");
  const response = await fetch(`${API_URL}/auth/register`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, name, password }), cache: "no-store",
  });
  if (!response.ok) {
    const problem = await response.json();
    return { error: response.status === 409 ? "This e-mail is already in use." : "Please check your details.", errors: problem.errors };
  }
  const loginResponse = await fetch(`${API_URL}/auth/login`, {
    method: "POST", body: new URLSearchParams({ username: email, password }), cache: "no-store",
  });
  if (!loginResponse.ok) return { error: "Account created. Please log in." };
  const { access_token } = await loginResponse.json();
  await saveToken(access_token, 900);
  redirect("/my-courses");
}
