"use server";

import { redirect } from "next/navigation";
import { API_URL } from "@/lib/api";
import { saveToken } from "@/lib/session";
import { safeNext } from "@/lib/safe-next";

export type LoginState = { error?: string; email?: string } | undefined;

export async function login(_prev: LoginState, formData: FormData): Promise<LoginState> {
  const email = String(formData.get("email") ?? "");
  const response = await fetch(`${API_URL}/auth/login`, {
    method: "POST",
    body: new URLSearchParams({
      username: email,
      password: String(formData.get("password") ?? ""),
    }),
    cache: "no-store",
  });
  if (!response.ok) return { error: "Invalid e-mail or password", email };
  const { access_token } = await response.json();
  await saveToken(access_token, 15 * 60);
  redirect(safeNext(formData.get("next")));
}
