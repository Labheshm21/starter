import { API_URL } from "@/app/config";

// Passes the browser's request on to the API, so the API needs no CORS setup.
export async function POST(request: Request) {
  try {
    const response = await fetch(`${API_URL}/replies/analyze`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: await request.text(),
    });
    return new Response(response.body, {
      status: response.status,
      headers: { "Content-Type": response.headers.get("Content-Type") ?? "text/plain" },
    });
  } catch {
    return Response.json({ detail: "Could not reach the API" }, { status: 502 });
  }
}
