import { Moon, Sun } from "lucide-react";
import { setTheme } from "@/app/actions";
import type { Locale } from "@/lib/translations";

export function ThemeSwitcher({ dark, locale }: { dark: boolean; locale: Locale }) {
  const label = dark ? (locale === "ru" ? "Включить светлую тему" : "Switch to light theme") : (locale === "ru" ? "Включить тёмную тему" : "Switch to dark theme");
  return <form action={setTheme}><button className="theme-switcher" type="submit" name="theme" value={dark ? "light" : "dark"} aria-label={label} title={label}>{dark ? <Sun size={19} /> : <Moon size={19} />}</button></form>;
}
