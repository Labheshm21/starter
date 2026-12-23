"use client";

import { useState } from "react";

// Mirrors InvoiceAnalysis in backend/app/models.py.
type Analysis = {
  summary: string;
  category: string;
  needs_review: boolean;
  review_reasons: string[];
};

type State =
  | { status: "idle" | "loading" }
  | { status: "error"; message: string }
  | { status: "done"; analysis: Analysis };

export function AnalyzeButton({ invoiceId }: { invoiceId: number }) {
  const [state, setState] = useState<State>({ status: "idle" });

  async function analyze() {
    setState({ status: "loading" });
    try {
      const response = await fetch(`/api/invoices/${invoiceId}/analyze`, { method: "POST" });
      if (!response.ok) {
        // Errors the API raises on purpose are JSON; a crash is plain text.
        const body = await response.json().catch(() => null);
        throw new Error(body?.detail ?? `Request failed (${response.status})`);
      }
      setState({ status: "done", analysis: await response.json() });
    } catch (error) {
      setState({
        status: "error",
        message: error instanceof Error ? error.message : "Request failed",
      });
    }
  }

  return (
    <>
      <button onClick={analyze} disabled={state.status === "loading"}>
        {state.status === "loading" ? "Analyzing…" : "Analyze"}
      </button>
      {state.status === "error" && <p role="alert">Error: {state.message}</p>}
      {state.status === "done" && (
        <div>
          <p>{state.analysis.summary}</p>
          <p>Category: {state.analysis.category}</p>
          <p>Needs review: {state.analysis.needs_review ? "yes" : "no"}</p>
          <ul>
            {state.analysis.review_reasons.map((reason, index) => (
              <li key={index}>{reason}</li>
            ))}
          </ul>
        </div>
      )}
    </>
  );
}
