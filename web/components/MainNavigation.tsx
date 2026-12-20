"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { Locale } from "@/lib/translations";

export function MainNavigation({ locale }: { locale: Locale }) {
  const pathname = usePathname();
  const ru = locale === "ru";
  const links = [
    { href: "/", label: ru ? "Главная" : "Home" },
    { href: "/courses", label: ru ? "Курсы" : "Courses" },
    { href: "/filter", label: ru ? "Фильтр" : "Filter" },
    { href: "/about", label: ru ? "О проекте" : "About" },
    { href: "/my-courses", label: ru ? "Мои курсы" : "My courses" },
    { href: "/favorites", label: ru ? "Избранное" : "Favorites" },
    { href: "/assistant", label: ru ? "Помощник" : "Assistant" },
    { href: "/account", label: ru ? "Аккаунт" : "Account" },
  ];
  return <nav aria-label={ru ? "Основная навигация" : "Main navigation"} className="main-nav">
    {links.map(({ href, label }) => {
      const active = pathname === href || (href !== "/" && pathname.startsWith(`${href}/`)) || (href === "/my-courses" && pathname === "/my-courses-rest");
      return <Link key={href} href={href} className="nav-link" aria-current={active ? "page" : undefined}>{label}</Link>;
    })}
  </nav>;
}
