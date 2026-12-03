import { verifySession } from "@/lib/dal";
import { logout } from "./actions";

export default async function AccountPage() {
  const user = await verifySession();

  return (
    <main id="main-content" className="shell catalog-page">
      <h1 className="text-3xl font-bold">Account</h1>
      <p className="mt-4">{user.email} В· role: {user.role}</p>
      <form action={logout} className="mt-6">
        <button className="rounded border px-5 py-3">Log out</button>
      </form>
    </main>
  );
}
