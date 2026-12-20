export type Course = {
  id: string;
  title: string;
  description: string;
  credits: number;
  isElective: boolean;
  likes: number;
  tags: string[];
  lessonsCount: number;
  durationSeconds: number;
  level: string;
};

export type Enrollment = {
  id: number;
  courseId: string;
  studentName: string;
};

const API_URL = process.env.API_URL;
if (!API_URL) throw new Error("API_URL is not set: create .env.local");

export async function getCourses(params: Record<string, string | undefined> = {}): Promise<{ courses: Course[]; total: number }> {
  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) if (value) query.set(key, value);
  const res = await fetch(`${API_URL}/courses?${query}`, { cache: "no-store" });
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return { courses: await res.json(), total: Number(res.headers.get("x-total-count") ?? 0) };
}

export async function getCourse(id: string): Promise<Course | undefined> {
  const res = await fetch(`${API_URL}/courses/${encodeURIComponent(id)}`, {
    cache: "no-store",
  });
  if (res.status === 404) return undefined;
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}
