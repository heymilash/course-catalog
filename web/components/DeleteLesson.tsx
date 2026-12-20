"use client";
import { deleteLesson } from "@/app/admin/courses/actions";

export function DeleteLesson({ courseId, lessonId }: { courseId: string; lessonId: number }) {
  return <form action={deleteLesson} onSubmit={event => { if (!window.confirm("Delete this lesson and its video?")) event.preventDefault(); }}>
    <input type="hidden" name="courseId" value={courseId} /><input type="hidden" name="lessonId" value={lessonId} />
    <button type="submit" className="underline">Delete lesson</button>
  </form>;
}
