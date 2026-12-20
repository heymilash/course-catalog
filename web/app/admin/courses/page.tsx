import Link from "next/link";
import { verifySession } from "@/lib/dal";
import { getJson } from "@/lib/api";
import { saveCourse, saveTags } from "./actions";
import { DeleteCourse } from "@/components/DeleteCourse";
import { Settings2 } from "lucide-react";

type Course = { id: string; title: string; description: string; credits: number; level: string; isElective: boolean; tags: string[] };

export default async function AdminCourses({ searchParams }: { searchParams: Promise<{ error?: string }> }) {
  const user = await verifySession("/admin/courses");
  if (user.role !== "admin") return <main className="shell catalog-page"><h1>Insufficient permissions</h1></main>;
  const courses = await getJson<Course[]>("/courses?page_size=100");
  const { error } = await searchParams;
  return <main id="main-content" className="shell workspace-page admin-workspace">
    <div className="workspace-hero"><div><span className="section-kicker"><Settings2 size={15} /> ADMIN WORKSPACE</span><h1>Build your <em>catalog.</em></h1><p>Create courses, organize lessons and keep your learning content up to date.</p></div><div className="workspace-hero-art" aria-hidden="true"><span>✳</span><small>CREATE. ORGANIZE. SHARE.</small></div></div>
    {error && <p role="alert">{error}</p>}
    <h2 className="mt-8 text-xl font-bold">Create course</h2>
    <CourseForm />
    <h2 className="mt-8 text-xl font-bold">Existing courses</h2>
    <div className="overflow-x-auto"><table className="w-full text-left"><caption>Course overview</caption><thead><tr><th scope="col">Title</th><th scope="col">Slug</th><th scope="col">Level</th><th scope="col">Credits</th></tr></thead><tbody>{courses.map(course => <tr key={course.id}><td>{course.title}</td><td>{course.id}</td><td>{course.level}</td><td>{course.credits}</td></tr>)}</tbody></table></div>
    {courses.map(course => <section key={course.id} className="my-6 rounded border p-4">
      <h3 className="font-bold">{course.title}</h3>
      <CourseForm course={course} />
      <form action={saveTags} className="my-3"><input type="hidden" name="id" value={course.id} /><label>Tags (comma separated) <input name="tags" defaultValue={course.tags.join(", ")} className="rounded border p-2" /></label><button className="ml-2 underline">Save tags</button></form>
      <Link className="mr-6 underline" href={`/admin/courses/${encodeURIComponent(course.id)}/lessons`}>Manage lessons</Link>
      <DeleteCourse id={course.id} />
    </section>)}
  </main>;
}

function CourseForm({ course }: { course?: Course }) {
  return <form action={saveCourse} className="my-4 grid max-w-xl gap-3">
    {course && <input type="hidden" name="edit" value="true" />}
    <label>Slug<input className="ml-2 rounded border p-2" name="id" required pattern="[a-z0-9]+(-[a-z0-9]+)*" maxLength={64} defaultValue={course?.id} readOnly={!!course} /></label>
    <label>Title<input className="ml-2 rounded border p-2" name="title" minLength={3} maxLength={120} defaultValue={course?.title} required /></label>
    <label>Description<textarea className="ml-2 rounded border p-2" name="description" maxLength={2000} defaultValue={course?.description} /></label>
    <label>Credits<input className="ml-2 rounded border p-2" type="number" name="credits" min={1} defaultValue={course?.credits ?? 1} required /></label>
    <label>Level<select className="ml-2 rounded border p-2" name="level" defaultValue={course?.level ?? "beginner"}><option value="beginner">Beginner</option><option value="intermediate">Intermediate</option><option value="advanced">Advanced</option></select></label>
    <label><input type="checkbox" name="isElective" defaultChecked={course?.isElective} /> Elective</label>
    <button className="rounded bg-orange-700 p-2 text-white">{course ? "Save changes" : "Create course"}</button>
  </form>;
}
