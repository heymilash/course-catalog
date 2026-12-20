import { redirect } from "next/navigation";
import { currentSession } from "@/lib/dal";
import RegisterForm from "./register-form";
import { getI18n } from "@/lib/i18n";

export default async function RegisterPage() {
  if (await currentSession()) redirect("/my-courses");
  const { locale } = await getI18n();
  return <RegisterForm locale={locale} />;
}
