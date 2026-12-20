import { API_URL } from "@/lib/api";
import { readToken } from "@/lib/session";

type Context = { params: Promise<{ id: string }> };

function filteredHeaders(response: Response) {
  const headers = new Headers();
  for (const name of ["content-type", "content-length", "content-range", "accept-ranges", "cache-control", "x-content-type-options"]) {
    const value = response.headers.get(name);
    if (value) headers.set(name, value);
  }
  return headers;
}

export async function GET(request: Request, { params }: Context) {
  const token = await readToken();
  if (!token) return Response.json({ error: "Authentication required" }, { status: 401 });
  const { id } = await params;
  const headers = new Headers({ Authorization: `Bearer ${token}` });
  const range = request.headers.get("range");
  if (range) headers.set("Range", range);
  const upstream = await fetch(`${API_URL}/lessons/${encodeURIComponent(id)}/video`, { headers, cache: "no-store" });
  return new Response(upstream.body, { status: upstream.status, headers: filteredHeaders(upstream) });
}

export async function PUT(request: Request, { params }: Context) {
  const origin = request.headers.get("origin");
  if (!origin || origin !== process.env.FRONTEND_ORIGIN) return Response.json({ error: "Invalid origin" }, { status: 403 });
  const token = await readToken();
  if (!token) return Response.json({ error: "Authentication required" }, { status: 401 });
  const { id } = await params;
  const upstream = await fetch(`${API_URL}/lessons/${encodeURIComponent(id)}/video`, {
    method: "PUT", headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/octet-stream" },
    body: request.body, duplex: "half", cache: "no-store",
  } as RequestInit & { duplex: "half" });
  return new Response(upstream.body, { status: upstream.status, headers: filteredHeaders(upstream) });
}
