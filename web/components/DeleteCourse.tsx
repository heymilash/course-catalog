"use client";
import { deleteCourse } from "@/app/admin/courses/actions";

export function DeleteCourse({ id }: { id: string }) {
  return <form action={deleteCourse} className="inline" onSubmit={event => { if (!window.confirm("Delete this course?")) event.preventDefault(); }}>
    <input type="hidden" name="id" value={id} /><button type="submit" className="underline">Delete</button>
  </form>;
}
