import { AnalyzeButton } from "./analyze-button";
import { API_URL } from "./config";

// Mirrors Invoice in backend/app/models.py. Amounts arrive as strings to keep precision.
type Invoice = {
  id: number;
  vendor: string;
  description: string;
  amount: string;
  currency: string;
  due_date: string;
  status: "pending" | "paid" | "overdue";
};

export default async function Page() {
  // Runs on the Next.js server, so the API needs no CORS setup.
  const response = await fetch(`${API_URL}/invoices`, { cache: "no-store" });
  if (!response.ok) throw new Error(`API returned ${response.status}`);
  const invoices: Invoice[] = await response.json();

  return (
    <main>
      <h1>Invoices</h1>
      <table>
        <thead>
          <tr>
            <th>ID</th>
            <th>Vendor</th>
            <th>Description</th>
            <th>Amount</th>
            <th>Due</th>
            <th>Status</th>
            <th>Analysis</th>
          </tr>
        </thead>
        <tbody>
          {invoices.map((invoice) => (
            <tr key={invoice.id}>
              <td>{invoice.id}</td>
              <td>{invoice.vendor}</td>
              <td>{invoice.description}</td>
              <td>
                {invoice.amount} {invoice.currency}
              </td>
              <td>{invoice.due_date}</td>
              <td>{invoice.status}</td>
              <td>
                <AnalyzeButton invoiceId={invoice.id} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </main>
  );
}
