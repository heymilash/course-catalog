import { getI18n } from "@/lib/i18n";
import type { Metadata } from "next";
import Link from "next/link";
import "./fonts.css";
import "./globals.css";
import LanguageSwitcher from "@/components/LanguageSwitcher";
import { MainNavigation } from "@/components/MainNavigation";
import { AssistantWidget } from "@/components/AssistantWidget";
import { readToken } from "@/lib/session";
import { cookies } from "next/headers";
import { ThemeSwitcher } from "@/components/ThemeSwitcher";

export async function generateMetadata(): Promise<Metadata> {
 const { t } = await getI18n();
 return {
  title: t("Course — каталог учебных курсов"),
  description:
    t("Найди своё направление в современной веб-разработке: frontend, backend, базы данных и AI."),
};
}

export default async function RootLayout({ children }: LayoutProps<"/">) {
  const { t, locale } = await getI18n();
  const signedIn = Boolean(await readToken());
  const dark = (await cookies()).get("course-theme")?.value === "dark";
  return (
    <html
      lang={locale}
      data-theme={dark ? "dark" : "light"}
      className="antialiased"
    >
      <body>
        <a href="#main-content" className="skip-link"> {t("Перейти к содержимому")} </a>
        <header className="site-header">
          <div className="shell header-inner">
            <Link href="/" className="brand">
              <span className="brand-symbol" aria-hidden="true">
                c<span>↗</span>
              </span>
              course<span className="brand-dot">.</span>
            </Link>
            <MainNavigation locale={locale} />
            <LanguageSwitcher />
            <ThemeSwitcher dark={dark} locale={locale} />
            <span className="header-note">
              <span /> {t("Учись. Создавай. Развивайся.")} </span>
          </div>
        </header>
        {children}
        <AssistantWidget signedIn={signedIn} locale={locale} />
        <footer className="site-footer">
          <div className="shell footer-inner">
            <Link href="/" className="footer-brand">
              course<span>.</span>
            </Link>
            <p>{t("Маленький шаг сегодня. Большие возможности завтра.")}</p>
            <span>Advanced Web Technologies · 2026</span>
          </div>
        </footer>
      </body>
    </html>
  );
}
