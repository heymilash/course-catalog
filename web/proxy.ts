import { NextResponse, type NextRequest } from "next/server";

// Optimistic routing only. verifySession and the API make the actual decision.
export function proxy(request: NextRequest) {
  const protectedPath = ["/account", "/my-courses", "/my-courses-rest", "/assistant", "/favorites", "/admin"].some(path => request.nextUrl.pathname === path || request.nextUrl.pathname.startsWith(`${path}/`));
  if (protectedPath && !request.cookies.has("session")) {
    const login = new URL("/login", request.url);
    login.searchParams.set("next", request.nextUrl.pathname + request.nextUrl.search);
    login.searchParams.set("expired", "1");
    return NextResponse.redirect(login);
  }
  const nonce = btoa(crypto.randomUUID());
  const development = process.env.NODE_ENV !== "production";
  const api = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
  const websocket = process.env.NEXT_PUBLIC_WS_URL || `${api.replace(/^http/, "ws")}/ws`;
  const policy = [
    "default-src 'self'", `script-src 'self' 'nonce-${nonce}'${development ? " 'unsafe-eval'" : ""}`,
    "style-src 'self' 'unsafe-inline'", "img-src 'self' data:", "font-src 'self'",
    `connect-src 'self' ${api} ${websocket}`, "media-src 'self'", "object-src 'none'",
    "base-uri 'self'", "frame-ancestors 'none'", "form-action 'self'",
  ].join("; ");
  const headers = new Headers(request.headers);
  headers.set("x-nonce", nonce);
  headers.set("Content-Security-Policy", policy);
  const response = NextResponse.next({ request: { headers } });
  response.headers.set("Content-Security-Policy", policy);
  response.headers.set("X-Content-Type-Options", "nosniff");
  response.headers.set("Referrer-Policy", "strict-origin-when-cross-origin");
  if (!development) response.headers.set("Strict-Transport-Security", "max-age=31536000; includeSubDomains");
  return response;
}

export const config = { matcher: ["/((?!api|_next/static|_next/image|favicon.ico).*)"] };
