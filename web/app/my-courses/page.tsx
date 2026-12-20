import Link from "next/link";
import { gql } from "@/lib/graphql";
import { verifySession } from "@/lib/dal";
import { CancelEnrollment } from "@/components/CancelEnrollment";
import { getI18n } from "@/lib/i18n";
import CourseArtwork from "@/components/CourseArtwork";
import { ArrowUpRight, BookOpen, Sparkles } from "lucide-react";

const MY_COURSES = `
  query MyCourses($id: ID!) {
    student(id: $id) {
      name
      enrollments { id enrolledAt course { id title credits level } progress { completedLessons totalLessons percent nextLessonId } }
    }
  }
`;

type MyCourses = {
  student: {
    name: string;
    enrollments: {
      id: string;
      enrolledAt: string;
      course: { id: string; title: string; credits: number; level: string };
      progress: { completedLessons: number; totalLessons: number; percent: number; nextLessonId: string | null };
    }[];
  } | null;
};

export default async function MyCoursesPage() {
  const user = await verifySession("/my-courses");
  const { locale } = await getI18n();
  const ru = locale === "ru";
  if (!user.studentId) return <main className="shell catalog-page"><h1>My courses</h1><p>No student profile is associated with this account.</p></main>;
  const { student } = await gql<MyCourses>(MY_COURSES, { id: String(user.studentId) });
  if (student === null) throw new Error("Student not found");

  return (
    <main id="main-content" className="shell workspace-page">
      <div className="workspace-hero learning-hero"><div><span className="section-kicker"><BookOpen size={15} /> {ru ? "ВАШЕ ОБУЧЕНИЕ" : "YOUR LEARNING JOURNEY"}</span><h1>{ru ? <>Продолжайте <em>в своём темпе.</em></> : <>Keep moving <em>forward.</em></>}</h1><p>{ru ? `Здравствуйте, ${student.name}! Здесь ваши курсы и прогресс.` : `Hello, ${student.name}! Your courses and progress live here.`}</p></div><div className="workspace-hero-art" aria-hidden="true"><span>↗</span><small>ONE STEP AT A TIME</small></div></div>
      <div className="section-heading"><div><span className="section-kicker">{ru ? "ВАША КОЛЛЕКЦИЯ" : "YOUR COLLECTION"}</span><h2>{ru ? "Мои курсы" : "My courses"}</h2></div><span className="count-pill">{student.enrollments.length} {ru ? "курсов" : "courses"}</span></div>
      {student.enrollments.length === 0 && <div className="empty-state"><span className="empty-icon"><Sparkles size={25} /></span><h3>{ru ? "Начнём с интереса?" : "Your next chapter starts here"}</h3><p>{ru ? "Выберите первый курс и следите за своим прогрессом." : "Explore the catalog and find a course that sparks your curiosity."}</p><Link className="primary-action" href="/courses">{ru ? "Открыть каталог" : "Browse courses"} <ArrowUpRight size={17} /></Link></div>}
      <ul className="learning-grid">
        {student.enrollments.map(({ id, course, enrolledAt, progress }) => (
          <li key={id} className="learning-card">
            <CourseArtwork id={course.id} /><div className="learning-card-content"><span className="section-kicker">{course.level} · {course.credits} {ru ? "кредитов" : "credits"}</span>
            <h3><Link href={`/courses/${encodeURIComponent(course.id)}`}>{course.title}</Link></h3>
            <p className="learning-date">{ru ? "Запись" : "Enrolled"}: {new Date(enrolledAt).toLocaleDateString()}</p>
            <label className="learning-progress">{ru ? "Прогресс" : "Progress"}: {progress.completedLessons}/{progress.totalLessons} ({progress.percent}%) <progress value={progress.percent} max={100} /></label>
            <div className="learning-actions">{progress.nextLessonId && <Link className="primary-action" href={`/courses/${encodeURIComponent(course.id)}/lessons/${progress.nextLessonId}`}>{ru ? "Продолжить" : "Continue"} <ArrowUpRight size={16} /></Link>}
            <CancelEnrollment id={id} />
            </div></div>
          </li>
        ))}
      </ul>
    </main>
  );
}
