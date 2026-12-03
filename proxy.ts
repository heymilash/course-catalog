import { NextResponse, type NextRequest } from "next/server";

// Optimistic routing only. verifySession and the API make the actual decision.
export function proxy(request: NextRequest) {
  if (!request.cookies.has("session")) {
    return NextResponse.redirect(new URL("/login", request.url));
  }
  return NextResponse.next();
}

export const config = { matcher: ["/account/:path*"] };
