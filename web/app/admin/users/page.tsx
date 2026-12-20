import Link from "next/link";
import { UsersRound } from "lucide-react";
import { API_URL } from "@/lib/api";
import { verifySession } from "@/lib/dal";
import { readToken } from "@/lib/session";
import { getI18n } from "@/lib/i18n";
import { DeleteUser } from "@/components/DeleteUser";
import { editUser } from "./actions";

type Account = { id: number; name: string | null; email: string; role: string; studentId: number | null };
type AccountPage = { total: number; page: number; users: Account[] };

export default async function AdminUsers({ searchParams }: { searchParams: Promise<{ page?: string; q?: string; error?: string; success?: string }> }) {
  const user = await verifySession("/admin/users");
  const { locale } = await getI18n();
  const ru = locale === "ru";
  if (user.role !== "admin") return <main id="main-content" className="shell workspace-page"><h1>{ru ? "Доступ запрещён" : "Insufficient permissions"}</h1></main>;
  const params = await searchParams;
  const page = Math.max(1, Math.min(100000, Number.parseInt(params.page ?? "1", 10) || 1));
  const query = (params.q ?? "").trim().slice(0, 320);
  const pageUrl = (number: number) => `/admin/users?${new URLSearchParams({ page: String(number), ...(query ? { q: query } : {}) })}`;
  const token = await readToken();
  const response = await fetch(`${API_URL}/admin/users?${new URLSearchParams({ page: String(page), page_size: "25", q: query })}`, { headers: { Authorization: `Bearer ${token}` }, cache: "no-store" });
  if (!response.ok) throw new Error("Unable to load accounts");
  const data: AccountPage = await response.json();
  return <main id="main-content" className="shell workspace-page admin-workspace">
    <div className="workspace-hero"><div><span className="section-kicker"><UsersRound size={15} /> {ru ? "АДМИНИСТРИРОВАНИЕ" : "ADMIN WORKSPACE"}</span><h1>{ru ? <>Управление <em>аккаунтами.</em></> : <>Manage <em>accounts.</em></>}</h1><p>{ru ? "Просматривайте пользователей, обновляйте данные студентов и управляйте доступом." : "View users, update student details and manage accounts."}</p></div><div className="workspace-hero-art" aria-hidden="true"><span>✳</span><small>PEOPLE & LEARNING</small></div></div>
    {params.error && <p role="alert" className="form-notice">{params.error === "conflict" ? (ru ? "Этот адрес уже используется." : "This email is already in use.") : (ru ? "Не удалось выполнить действие. Проверьте данные и попробуйте снова." : "Unable to complete the action. Check the details and try again.")}</p>}
    {params.success && <p role="status" className="form-notice">{params.success === "deleted" ? (ru ? "Аккаунт удалён." : "Account deleted.") : (ru ? "Данные сохранены." : "Changes saved.")}</p>}
    <div className="section-heading"><div><span className="section-kicker">{ru ? "ПОЛЬЗОВАТЕЛИ" : "PEOPLE"}</span><h2>{ru ? "Аккаунты" : "Accounts"}</h2></div><span className="count-pill">{data.total}</span></div>
    <form action="/admin/users" className="users-search" role="search"><label htmlFor="account-search">{ru ? "Поиск по имени или почте" : "Search by name or email"}</label><div><input id="account-search" name="q" type="search" maxLength={320} defaultValue={query} placeholder={ru ? "Имя или e-mail" : "Name or email"} /><button className="secondary-action">{ru ? "Найти" : "Search"}</button>{query && <Link href="/admin/users">{ru ? "Сбросить" : "Clear"}</Link>}</div></form>
    {data.users.length === 0 && <p className="user-protected" role="status">{ru ? "Аккаунты не найдены." : "No accounts found."}</p>}
    <div className="users-list">{data.users.map(account => <section className="user-card" key={account.id}>
      <div className="user-card-heading"><div><strong>{account.name ?? (ru ? "Администратор" : "Administrator")}</strong><span>{account.email}</span></div><span className="role-pill">{account.role}</span></div>
      {account.role === "student" && account.studentId !== null ? <><form action={editUser} className="user-edit"><input type="hidden" name="id" value={account.id} /><label>{ru ? "Имя" : "Name"}<input name="name" required minLength={2} maxLength={120} defaultValue={account.name ?? ""} /></label><label>E-mail<input name="email" type="email" required maxLength={320} defaultValue={account.email} /></label><button className="secondary-action">{ru ? "Сохранить" : "Save"}</button></form><DeleteUser id={account.id} ru={ru} /></> : <p className="user-protected">{ru ? "Администратор защищён от изменений на этой странице." : "Administrator accounts are protected on this page."}</p>}
    </section>)}</div>
    <nav className="users-pagination" aria-label={ru ? "Страницы пользователей" : "Account pages"}>{page > 1 && <Link href={pageUrl(page - 1)}>{ru ? "Назад" : "Previous"}</Link>}<span>{ru ? "Страница" : "Page"} {page}</span>{page * 25 < data.total && <Link href={pageUrl(page + 1)}>{ru ? "Далее" : "Next"}</Link>}</nav>
  </main>;
}
