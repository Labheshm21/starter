import { API_URL } from "@/app/config";

// Passes the browser's request on to the API, so the API needs no CORS setup.
export async function POST(
  _request: Request,
  { params }: RouteContext<"/api/invoices/[id]/analyze">,
) {
  const { id } = await params;
  try {
    const response = await fetch(`${API_URL}/invoices/${encodeURIComponent(id)}/analyze`, {
      method: "POST",
    });
    return new Response(response.body, {
      status: response.status,
      headers: { "Content-Type": response.headers.get("Content-Type") ?? "text/plain" },
    });
  } catch {
    return Response.json({ detail: "Could not reach the API" }, { status: 502 });
  }
}
