import Link from "next/link";
import { verifySession } from "@/lib/dal";
import { readToken } from "@/lib/session";
import { API_URL } from "@/lib/api";
import { createLesson, updateLesson } from "../../actions";
import { UploadLesson } from "@/components/UploadLesson";
import { DeleteLesson } from "@/components/DeleteLesson";

type Lesson = { id: number; title: string; description: string; position: number; durationSeconds: number; isPreview: boolean; hasVideo: boolean; videoSize: number | null };
export default async function AdminLessons({ params, searchParams }: { params: Promise<{ id: string }>; searchParams: Promise<{ error?: string }> }) {
  const { id } = await params;
  const user = await verifySession(`/admin/courses/${encodeURIComponent(id)}/lessons`);
  if (user.role !== "admin") return <main className="shell catalog-page"><h1>Insufficient permissions</h1></main>;
  const token = await readToken();
  const response = await fetch(`${API_URL}/courses/${encodeURIComponent(id)}/lessons`, { headers: { Authorization: `Bearer ${token}` }, cache: "no-store" });
  if (!response.ok) throw new Error("Unable to load lessons");
  const lessons: Lesson[] = await response.json();
  const { error } = await searchParams;
  return <main id="main-content" className="shell workspace-page admin-workspace">
    <Link href="/admin/courses" className="back-link">← Courses</Link><div className="workspace-hero admin-lesson-hero"><div><span className="section-kicker">LESSON MANAGEMENT</span><h1>Shape the <em>learning journey.</em></h1><p>Manage lessons and upload videos for {id}.</p></div><div className="workspace-hero-art" aria-hidden="true"><span>↗</span><small>SHARE WHAT YOU KNOW</small></div></div><h2 className="my-6 text-2xl font-bold">Lessons for {id}</h2>
    {error && <p role="alert">{error}</p>}
    <form action={createLesson} className="grid max-w-xl gap-3">
      <input type="hidden" name="courseId" value={id} />
      <label>Title <input name="title" minLength={3} maxLength={120} required className="rounded border p-2" /></label>
      <label>Description <textarea name="description" maxLength={2000} className="rounded border p-2" /></label>
      <label>Duration minutes <input name="durationMinutes" type="number" min={0} max={360} defaultValue={0} required className="rounded border p-2" /></label>
      <label>Duration seconds <input name="durationRemainder" type="number" min={0} max={59} defaultValue={0} required className="rounded border p-2" /></label>
      <label>Position (optional) <input name="position" type="number" min={1} className="rounded border p-2" /></label>
      <label><input type="checkbox" name="isPreview" /> Preview</label>
      <button className="rounded bg-orange-700 p-2 text-white">Create draft</button>
    </form>
    <div className="mt-6 overflow-x-auto"><table className="w-full text-left"><caption>Lessons</caption><thead><tr><th scope="col">Order</th><th scope="col">Title</th><th scope="col">Duration</th><th scope="col">Size</th><th scope="col">Preview</th><th scope="col">Video</th></tr></thead><tbody>
      {lessons.map(lesson => <tr key={lesson.id}><td>{lesson.position}</td><td>{lesson.title}</td><td>{Math.floor(lesson.durationSeconds / 60)}:{String(lesson.durationSeconds % 60).padStart(2, "0")}</td><td>{lesson.videoSize === null ? "—" : `${lesson.videoSize} bytes`}</td><td>{lesson.isPreview ? "Yes" : "No"}</td><td>{lesson.hasVideo ? "Available" : "No video — draft"}</td></tr>)}
    </tbody></table></div>
    {lessons.map(lesson => <section key={lesson.id} className="my-4 rounded border p-4">
      <h2 className="font-bold">{lesson.position}. {lesson.title}</h2><p>{lesson.hasVideo ? `${lesson.videoSize} bytes` : "No video — draft"}</p>
      <form action={updateLesson} className="my-3 grid max-w-xl gap-2">
        <input type="hidden" name="courseId" value={id} /><input type="hidden" name="lessonId" value={lesson.id} />
        <label>Title <input name="title" defaultValue={lesson.title} minLength={3} maxLength={120} required className="rounded border p-2" /></label>
        <label>Description <textarea name="description" defaultValue={lesson.description} maxLength={2000} className="rounded border p-2" /></label>
        <label>Duration minutes <input name="durationMinutes" type="number" defaultValue={Math.floor(lesson.durationSeconds / 60)} min={0} max={360} required className="rounded border p-2" /></label>
        <label>Duration seconds <input name="durationRemainder" type="number" defaultValue={lesson.durationSeconds % 60} min={0} max={59} required className="rounded border p-2" /></label>
        <label>Position <input name="position" type="number" defaultValue={lesson.position} min={1} required className="rounded border p-2" /></label>
        <label><input type="checkbox" name="isPreview" defaultChecked={lesson.isPreview} /> Preview</label>
        <button className="rounded bg-orange-700 p-2 text-white">Save lesson</button>
      </form>
      <UploadLesson id={lesson.id} maxMB={Number(process.env.MAX_VIDEO_MB ?? "50")} /><DeleteLesson courseId={id} lessonId={lesson.id} />
    </section>)}
  </main>;
}
