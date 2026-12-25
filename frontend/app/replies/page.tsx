"use client";

import { useState } from "react";

// Mirrors ReplyDecision in backend/app/models.py.
type Decision = {
  type: string;
  quote: string;
  action: string;
  needs_person: boolean;
};

type State =
  | { status: "idle" | "loading" | "failed" }
  | { status: "done"; decisions: Decision[] };

export default function RepliesPage() {
  const [message, setMessage] = useState("");
  const [state, setState] = useState<State>({ status: "idle" });

  async function analyze() {
    setState({ status: "loading" });
    try {
      const response = await fetch("/api/replies/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message }),
      });
      if (!response.ok) throw new Error(`Request failed (${response.status})`);
      setState({ status: "done", decisions: await response.json() });
    } catch {
      // Whatever went wrong, a person has to read the reply. The API log has the reason.
      setState({ status: "failed" });
    }
  }

  return (
    <main>
      <h1>Customer reply</h1>
      <textarea
        aria-label="Customer reply"
        rows={8}
        cols={80}
        maxLength={5000}
        value={message}
        onChange={(event) => setMessage(event.target.value)}
      />
      <p>
        <button onClick={analyze} disabled={state.status === "loading" || !message.trim()}>
          {state.status === "loading" ? "Analyzing…" : "Analyze"}
        </button>
      </p>
      {state.status === "failed" && <p role="alert">Needs review</p>}
      {state.status === "done" && (
        <table>
          <thead>
            <tr>
              <th>Type</th>
              <th>Exact words</th>
              <th>Action</th>
              <th>Person needed</th>
            </tr>
          </thead>
          <tbody>
            {state.decisions.map((decision, index) => (
              <tr key={index}>
                <td>{decision.type}</td>
                <td>{decision.quote}</td>
                <td>{decision.action}</td>
                <td>{decision.needs_person ? "yes" : "no"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </main>
  );
}
