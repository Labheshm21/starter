import { API_URL } from "../config";

// Mirrors DraftReview in backend/app/models.py. Amounts arrive as strings to keep precision.
type Review = {
  invoice: string;
  work_order: string;
  customer: string;
  total: string;
  status: "Ready" | "Has a problem" | "Needs Dana";
  checks: {
    name: string;
    result: "passed" | "failed" | "needs_dana";
    invoice_value: string;
    expected_value: string;
  }[];
  technician_notes: string;
  contract_notes: string;
};

export default async function DraftsPage() {
  const response = await fetch(`${API_URL}/drafts`, { cache: "no-store" });
  if (!response.ok) throw new Error(`API returned ${response.status}`);
  const reviews: Review[] = await response.json();

  return (
    <main>
      <h1>Draft invoices</h1>
      {reviews.map((review) => {
        const open = review.checks.filter((check) => check.result !== "passed");
        return (
          <section key={review.invoice}>
            <h2>
              {review.invoice}: {review.status}
            </h2>
            <p>
              {review.customer}, {review.work_order}, total {review.total}
            </p>
            <p>Technician&apos;s notes: {review.technician_notes || "none"}</p>
            {review.contract_notes && <p>Contract notes: {review.contract_notes}</p>}
            {open.length === 0 ? (
              <p>All {review.checks.length} checks passed.</p>
            ) : (
              <table border={1}>
                <thead>
                  <tr>
                    <th>Check</th>
                    <th>Result</th>
                    <th>Found</th>
                    <th>Expected</th>
                  </tr>
                </thead>
                <tbody>
                  {open.map((check) => (
                    <tr key={check.name}>
                      <td>{check.name}</td>
                      <td>{check.result === "failed" ? "Failed" : "Needs Dana"}</td>
                      <td>{check.invoice_value}</td>
                      <td>{check.expected_value}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </section>
        );
      })}
    </main>
  );
}
