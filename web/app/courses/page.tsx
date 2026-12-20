import { getI18n } from "@/lib/i18n";
import CourseCard from "@/components/CourseCard";
import Link from "next/link";
import { getCourses } from "@/lib/courses";
import { favoriteIds } from "@/lib/favorites";
import { FavoriteButton } from "@/components/FavoriteButton";
import { getJson } from "@/lib/api";
import { CatalogControls } from "@/components/CatalogControls";

export default async function CoursesPage({ searchParams }: { searchParams: Promise<{ tag?: string; is_elective?: string; level?: string; sort?: string; page?: string }> }) {
  const { t } = await getI18n();
  const values = await searchParams;
  const { courses, total } = await getCourses(values);
  const tags = await getJson<{ name: string; courses: number }[]>("/tags");
  const favorites = await favoriteIds();
  return (
    <main id="main-content" className="shell catalog-page">
      <div className="page-intro">
        <span className="eyebrow">{t("КАТАЛОГ НАПРАВЛЕНИЙ")}</span>
        <h1> {t("Знания, которые")} <br />
          <span className="accent-text">{t("открывают возможности.")}</span>
        </h1>
        <p> {t("Выбери, что хочешь создавать. Мы собрали ключевые направления")} <br className="desktop-break" /> {t("современной веб-разработки в одном месте.")} </p>
      </div>
      <div className="catalog-toolbar">
        <span className="catalog-pill"> {t("Все курсы")} <span>{courses.length}</span>
        </span>
        <span>{t("От интерфейсов до искусственного интеллекта")}</span>
      </div>
      <CatalogControls values={values} total={total} />
      <nav aria-label="Popular tags" className="my-4 flex flex-wrap gap-3"><Link href="/courses">All tags</Link>{tags.map(item => <Link key={item.name} href={`/courses?tag=${encodeURIComponent(item.name)}`}>{item.name} ({item.courses})</Link>)}</nav>
      {courses.length === 0 && <p>No courses found. <Link href="/courses">Clear the filter</Link>.</p>}
      <ul className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {courses.map((course) => (
          <li key={course.id} className="min-w-0">
            <CourseCard {...course} />
            <p>{course.lessonsCount} lessons · {Math.ceil(course.durationSeconds / 60)} min · {course.level}</p>
            {course.tags.length > 0 && <p>Tags: {course.tags.join(", ")}</p>}
            {favorites && <FavoriteButton courseId={course.id} initial={favorites.includes(course.id)} />}
          </li>
        ))}
      </ul>
      <div className="catalog-note">
        <span aria-hidden="true">↗</span>
        <p> {t("Не знаешь, с чего начать?")} <LinkStart />
        </p>
      </div>
    </main>
  );
}
async function LinkStart() {
  const { t } = await getI18n();
  return (
    <Link href="/courses/modern-frontend" className="inline-course-link"> {t("Познакомься с frontend-разработкой.")} </Link>
  );
}
