import Link from "next/link";
import { notFound } from "next/navigation";
import { API_URL } from "@/lib/api";
import { readToken } from "@/lib/session";
import { verifySession } from "@/lib/dal";
import { LessonPlayer } from "@/components/LessonPlayer";
import { EnrollForm } from "@/components/EnrollForm";
import { getI18n } from "@/lib/i18n";

type Lesson = { id: number; courseId: string; title: string; description: string };
type Summary = { id: number; title: string };
type Progress = { completedLessonIds: number[]; totalLessons: number };

export default async function LessonPage({ params }: { params: Promise<{ id: string; lessonId: string }> }) {
  const { id, lessonId } = await params;
  const currentPath = `/courses/${encodeURIComponent(id)}/lessons/${encodeURIComponent(lessonId)}`;
  const user = await verifySession(currentPath);
  const token = await readToken();
  const headers = { Authorization: `Bearer ${token}` };
  const response = await fetch(`${API_URL}/lessons/${encodeURIComponent(lessonId)}`, { headers, cache: "no-store" });
  if (response.status === 403) {
    const { locale } = await getI18n();
    return <main id="main-content" className="shell catalog-page"><h1>Enrollment required</h1><p>Enroll in this course to watch this lesson.</p><EnrollForm courseId={id} locale={locale} /><Link href={`/courses/${encodeURIComponent(id)}`}>Go to course</Link></main>;
  }
  if (response.status === 404) notFound();
  if (!response.ok) throw new Error("Unable to load lesson");
  const lesson: Lesson = await response.json();
  if (lesson.courseId !== id) notFound();
  const [listResponse, progressResponse] = await Promise.all([
    fetch(`${API_URL}/courses/${encodeURIComponent(id)}/lessons`, { headers, cache: "no-store" }),
    fetch(`${API_URL}/courses/${encodeURIComponent(id)}/progress`, { headers, cache: "no-store" }),
  ]);
  if (!listResponse.ok || !progressResponse.ok) throw new Error("Unable to load lesson progress");
  const lessons: Summary[] = await listResponse.json();
  const progress: Progress = await progressResponse.json();
  const index = lessons.findIndex(item => item.id === lesson.id);
  const sourceIndex = lesson.description.indexOf("Source:");
  const hasCredits = sourceIndex >= 0 && lesson.description.includes("CC BY", sourceIndex);
  const description = hasCredits ? lesson.description.slice(0, sourceIndex).trim() : lesson.description;
  const credits = hasCredits ? lesson.description.slice(sourceIndex) : null;
  return <main id="main-content" className="shell workspace-page lesson-workspace">
    <Link className="back-link" href={`/courses/${encodeURIComponent(id)}`}>← Back to course</Link>
    <div className="lesson-heading"><span className="section-kicker">YOUR LEARNING JOURNEY · LESSON {index + 1}</span><h1>{lesson.title}</h1><p>{description}</p></div>
    <section className="lesson-player-card" aria-label="Lesson video"><LessonPlayer lessonId={lesson.id} courseId={id} completed={progress.completedLessonIds.includes(lesson.id)} canComplete={user.role === "student" && progress.totalLessons > 0} /></section>
    {credits && <details className="mt-4"><summary>Video source and license</summary><p className="mt-2 break-words">{credits}</p></details>}
    <nav className="mt-6 flex gap-6" aria-label="Lesson navigation">
      {index > 0 && <Link href={`/courses/${encodeURIComponent(id)}/lessons/${lessons[index - 1].id}`}>← {lessons[index - 1].title}</Link>}
      {index >= 0 && index < lessons.length - 1 && <Link href={`/courses/${encodeURIComponent(id)}/lessons/${lessons[index + 1].id}`}>{lessons[index + 1].title} →</Link>}
    </nav>
  </main>;
}
