import { redirect } from "next/navigation";

// The Lab 8 demo used a public, hard-coded student ID. The final project
// uses the authenticated GraphQL page instead.
export default function LegacyMyCoursesPage() {
  redirect("/my-courses");
}
