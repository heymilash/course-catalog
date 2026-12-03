"use client";

import { useActionState } from "react";
import { login } from "./actions";

export default function LoginPage() {
  const [state, action, pending] = useActionState(login, undefined);

  return (
    <main id="main-content" className="mx-auto min-h-[60vh] w-full max-w-sm px-6 py-16">
      <h1 className="text-3xl font-bold">Log in</h1>
      <form action={action} className="mt-6 flex flex-col gap-4">
        <label className="flex flex-col gap-2">
          E-mail
          <input name="email" type="email" autoComplete="username" required
            defaultValue={state?.email} placeholder="E-mail" className="rounded border p-3" />
        </label>
        <label className="flex flex-col gap-2">
          Password
          <input name="password" type="password" autoComplete="current-password" required
            placeholder="Password" className="rounded border p-3" />
        </label>
        {state?.error && <p role="alert" className="text-red-600">{state.error}</p>}
        <button disabled={pending} className="rounded bg-orange-700 p-3 font-semibold text-white disabled:opacity-60">
          {pending ? "Logging in…" : "Log in"}
        </button>
      </form>
    </main>
  );
}
