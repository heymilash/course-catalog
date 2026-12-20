import LoginForm from "./login-form";
import { currentSession } from "@/lib/dal";
import { redirect } from "next/navigation";
import { getI18n } from "@/lib/i18n";

export default async function LoginPage({ searchParams }: { searchParams: Promise<{ next?: string; expired?: string }> }) {
  if (await currentSession()) redirect("/my-courses");
  const { next, expired } = await searchParams;
  const { locale } = await getI18n();
  return <LoginForm next={next ?? ""} expired={expired === "1"} locale={locale} />;
}
