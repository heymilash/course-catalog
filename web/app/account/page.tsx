import Link from "next/link";
import { ArrowUpRight, BookOpen, Heart, LogOut, Settings2, Sparkles, UserRound } from "lucide-react";
import { verifySession } from "@/lib/dal";
import { getI18n } from "@/lib/i18n";
import { logout } from "./actions";

export default async function AccountPage() {
  const user = await verifySession();
  const { locale } = await getI18n();
  const ru = locale === "ru";
  return <main id="main-content" className="shell workspace-page">
    <div className="workspace-hero account-hero"><div><span className="section-kicker"><UserRound size={15} /> {ru ? "ЛИЧНОЕ ПРОСТРАНСТВО" : "YOUR LEARNING SPACE"}</span><h1>{ru ? <>Ваш <em>аккаунт.</em></> : <>Your <em>account.</em></>}</h1><p>{ru ? "Всё необходимое для вашего обучения — в одном месте." : "Everything you need for your learning journey, all in one place."}</p></div><div className="workspace-hero-art" aria-hidden="true"><span>✳</span><small>YOUR NEXT CHAPTER</small></div></div>
    <div className="account-layout"><section className="account-card"><div className="account-card-top"><div className="profile-avatar" aria-hidden="true">{user.email.charAt(0).toUpperCase()}</div><div><span className="section-kicker">{ru ? "ПРОФИЛЬ" : "PROFILE"}</span><h2>{ru ? "Рады вас видеть" : "Good to see you"}</h2></div></div><div className="account-detail"><span>E-mail</span><strong>{user.email}</strong></div><div className="account-detail"><span>{ru ? "Роль" : "Role"}</span><strong className="role-pill">{user.role}</strong></div><form action={logout}><button className="secondary-action"><LogOut size={16} aria-hidden="true" /> {ru ? "Выйти" : "Log out"}</button></form></section>
      <aside className="quick-links"><span className="section-kicker">{ru ? "ПРОДОЛЖАЙТЕ УЧИТЬСЯ" : "KEEP EXPLORING"}</span><h2>{ru ? "Куда дальше?" : "Where to next?"}</h2><Link href="/my-courses"><BookOpen /><span><strong>{ru ? "Мои курсы" : "My courses"}</strong><small>{ru ? "Продолжить обучение" : "Continue learning"}</small></span><ArrowUpRight /></Link><Link href="/favorites"><Heart /><span><strong>{ru ? "Избранное" : "Favorites"}</strong><small>{ru ? "Сохранённые курсы" : "Your saved courses"}</small></span><ArrowUpRight /></Link><Link href="/assistant"><Sparkles /><span><strong>{ru ? "Помощник" : "Course assistant"}</strong><small>{ru ? "Найти направление" : "Find your next step"}</small></span><ArrowUpRight /></Link>{user.role === "admin" && <Link href="/admin/courses"><Settings2 /><span><strong>{ru ? "Управление курсами" : "Manage courses"}</strong><small>{ru ? "Администрирование каталога" : "Catalog administration"}</small></span><ArrowUpRight /></Link>}{user.role === "admin" && <Link href="/admin/users"><UserRound /><span><strong>{ru ? "Управление аккаунтами" : "Manage accounts"}</strong><small>{ru ? "Пользователи и их данные" : "Users and their details"}</small></span><ArrowUpRight /></Link>}</aside>
    </div>
  </main>;
}
