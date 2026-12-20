import { getI18n } from "@/lib/i18n";
import Link from "next/link";
import { notFound } from "next/navigation";
import { getCourse } from "@/lib/courses";
import LikeButton from "@/components/LikeButton";
import { EnrollForm } from "@/components/EnrollForm";
import CourseArtwork from "@/components/CourseArtwork";
import { getCourseDesign } from "@/lib/course-design";
import { getJson } from "@/lib/api";
import { readToken } from "@/lib/session";
import { LiveCounters } from "@/components/LiveCounters";
import { favoriteIds } from "@/lib/favorites";
import { FavoriteButton } from "@/components/FavoriteButton";
import { currentSession } from "@/lib/dal";
import { API_URL } from "@/lib/api";
import { CancelEnrollment } from "@/components/CancelEnrollment";

type LessonSummary = { id: number; title: string; durationSeconds: number; isPreview: boolean };

type CoursePageProps = {
  params: Promise<{ id: string }>;
};

export default async function CoursePage({ params }: CoursePageProps) {
  const { t, locale } = await getI18n();
  const { id } = await params;
  const course = await getCourse(id);

  if (!course) {
    notFound();
  }
  const design = getCourseDesign(id);
  const lessons = await getJson<LessonSummary[]>(`/courses/${encodeURIComponent(id)}/lessons`);
  const stats = await getJson<{ courseId: string; enrolled: number }[]>("/stats/courses");
  const token = await readToken();
  const user = await currentSession();
  const signedIn = Boolean(user);
  let enrollmentId: string | undefined;
  let progress: { completedLessonIds: number[]; percent: number; nextLessonId: number | null } | undefined;
  if (user && token) {
    const headers = { Authorization: `Bearer ${token}` };
    const progressResponse = await fetch(`${API_URL}/courses/${encodeURIComponent(id)}/progress`, { headers, cache: "no-store" });
    if (progressResponse.ok) progress = await progressResponse.json();
    if (user.studentId) {
      const enrollments = await fetch(`${API_URL}/students/${user.studentId}/enrollments`, { headers, cache: "no-store" });
      if (enrollments.ok) {
        const rows: { id: number; courseId: string }[] = await enrollments.json();
        const match = rows.find(row => row.courseId === id);
        if (match) enrollmentId = String(match.id);
      }
    }
  }
  const favorites = await favoriteIds();
  const similar = await getJson<{ courseId: string; title: string; score: number }[]>(`/courses/${encodeURIComponent(id)}/similar?limit=4`);

  return (
    <main id="main-content" className="shell detail-page">
      <Link href="/courses" className="back-link"> {t("← Назад к курсам")} </Link>
      <div className="detail-grid">
        <div className="detail-copy">
          <span className="eyebrow">{t(design.category)} {t("/ УЧЕБНЫЙ КУРС")}</span>
          <h1>{t(course.title)}</h1>
          <p className="detail-description">{t(course.description)}</p>
          <div className="detail-tags">
            <span>{course.credits} {t("кредитов")}</span>
            <span>{course.level}</span>
            <span>
              {course.isElective ? t("Курс по выбору") : t("Обязательный курс")}
            </span>
          </div>
          <section className="topics-section">
            <h2>{t("С чем познакомишься")}</h2>
            <p>{t("Ключевые темы и технологии этого направления.")}</p>
            <ol>
              {design.topics.map((topic, index) => (
                <li key={t(topic)}>
                  <span>0{index + 1}</span>
                  {t(topic)}
                  <span aria-hidden="true">↗</span>
                </li>
              ))}
            </ol>
          </section>
          <section className="topics-section">
            <h2>Lessons</h2>
            {enrollmentId && progress && <div><label>Progress: {progress.percent}% <progress value={progress.percent} max={100} /></label>{progress.nextLessonId && <p><Link href={`/courses/${encodeURIComponent(id)}/lessons/${progress.nextLessonId}`}>Start or continue</Link></p>}</div>}
            {lessons.length === 0 ? <p>No published lessons yet.</p> : <ol>
              {lessons.map(lesson => <li key={lesson.id}><Link href={`/courses/${encodeURIComponent(id)}/lessons/${lesson.id}`}>{lesson.title}</Link> · {Math.floor(lesson.durationSeconds / 60)}:{String(lesson.durationSeconds % 60).padStart(2, "0")} {lesson.isPreview ? "· Preview" : !enrollmentId && user?.role !== "admin" ? "· Locked" : ""} {progress?.completedLessonIds.includes(lesson.id) && "· Completed"}</li>)}
            </ol>}
          </section>
          <section className="topics-section"><h2>Similar courses</h2>{similar.length === 0 ? <p>No similar courses yet.</p> : <ul>{similar.map(item => <li key={item.courseId}><Link href={`/courses/${encodeURIComponent(item.courseId)}`}>{item.title}</Link></li>)}</ul>}</section>
          <Link href="/courses" className="text-link"> {t("Посмотреть другие направления")} <span aria-hidden="true">→</span>
          </Link>
        </div>
        <aside className="course-summary" aria-label={t("Информация о курсе")}>
          <CourseArtwork id={id} />
          <div className="summary-body">
            <span className="eyebrow">{t("ТВОЙ СЛЕДУЮЩИЙ ШАГ")}</span>
            <h2>{t("Начни с интереса.")}</h2>
            <p>{t("Нравится направление? Поддержи этот курс сердечком.")}</p>
            <dl>
              <div>
                <dt>{t("Направление")}</dt>
                <dd>{t(design.category)}</dd>
              </div>
              <div>
                <dt>{t("Учебная нагрузка")}</dt>
                <dd>{course.credits} {t("кредитов")}</dd>
              </div>
              <div>
                <dt>{t("Тип курса")}</dt>
                <dd>{course.isElective ? t("По выбору") : t("Обязательный")}</dd>
              </div>
            </dl>
            <LikeButton key={`${course.id}:${course.likes}`} courseId={course.id} initialLikes={course.likes} locale={locale} />
            <LiveCounters courseId={id} initialLikes={course.likes} initialEnrolled={stats.find(s => s.courseId === id)?.enrolled ?? 0} signedIn={signedIn} />
            {favorites && <FavoriteButton courseId={id} initial={favorites.includes(id)} />}
            {enrollmentId ? <CancelEnrollment id={enrollmentId} /> : <EnrollForm courseId={course.id} locale={locale} />}
          </div>
        </aside>
      </div>
    </main>
  );
}
