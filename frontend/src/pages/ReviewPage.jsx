import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { apiClient } from "../api/client.js";
import { formatCurrency, formatDate } from "../utils/format.js";

function ConfidenceBadge({ confidence }) {
  if (confidence === null || confidence === undefined) return null;
  const num = Number(confidence);
  const isLow = num < 60;
  return (
    <span
      className={`confidence-badge ${isLow ? "confidence-low" : "confidence-ok"}`}
      title={isLow ? "Low OCR confidence (< 60%). Review carefully." : "Mean OCR word confidence"}
    >
      OCR Confidence: {num.toFixed(1)}%
    </span>
  );
}

function ReadOnlyField({ label, value }) {
  const display = value !== null && value !== undefined && value !== "" ? value : "—";
  return (
    <div className="field-card">
      <span className="field-label">{label}</span>
      <span className={`field-value ${display === "—" ? "field-empty" : ""}`}>{display}</span>
    </div>
  );
}

export default function ReviewPage() {
  const { id } = useParams();
  const [check, setCheck] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    apiClient
      .getCheck(id)
      .then((data) => {
        if (active) {
          setCheck(data);
          setLoading(false);
        }
      })
      .catch((err) => {
        if (active) {
          setError(err?.error?.message || "Failed to load check details.");
          setLoading(false);
        }
      });
    return () => {
      active = false;
    };
  }, [id]);

  if (loading) {
    return (
      <section className="page-container">
        <p>Loading extracted fields…</p>
      </section>
    );
  }

  if (error) {
    return (
      <section className="page-container">
        <div className="alert-banner alert-error" role="alert">
          {error}
        </div>
        <Link to="/" className="btn-secondary">
          ← Back to Home
        </Link>
      </section>
    );
  }

  const documents = check?.documents || [];

  return (
    <section className="page-container">
      <div className="stepper-bar" aria-label="Verification steps">
        <Link to={`/checks/${id}/upload`} className="step">
          1. Upload &amp; Extract
        </Link>
        <span className="step-sep">→</span>
        <span className="step active">2. Review Fields</span>
        <span className="step-sep">→</span>
        <span className="step">3. Report (M2)</span>
      </div>

      <div className="page-header-row">
        <div>
          <h1>Extracted Invoice Fields</h1>
          <p className="subtitle">
            Read-only view for Milestone M1. Field editing and validation rules arrive in M2/M3.
          </p>
        </div>
        <div className="header-actions">
          <Link to={`/checks/${id}/upload`} className="btn-secondary">
            + Upload Another Invoice
          </Link>
          <Link to="/" className="btn-secondary">
            New Check
          </Link>
        </div>
      </div>

      {documents.length === 0 ? (
        <div className="empty-card">
          <p>No documents have been uploaded for this check yet.</p>
          <Link to={`/checks/${id}/upload`} className="btn-primary">
            Upload Invoice
          </Link>
        </div>
      ) : (
        documents.map((doc, idx) => {
          const inv = doc.invoice;
          const currency = inv?.currency || "INR";
          const lineItems = inv?.line_items || [];

          return (
            <article key={doc.id} className="document-panel">
              <header className="document-panel-header">
                <div>
                  <h2>
                    Document {idx + 1}: {doc.original_filename}
                  </h2>
                  <span className="doc-meta-line">
                    Pages: {doc.page_count} · Engine: {doc.ocr_engine} · Status:{" "}
                    <strong>{doc.extraction_status}</strong>
                  </span>
                </div>
                <ConfidenceBadge confidence={doc.ocr_confidence} />
              </header>

              {doc.extraction_error ? (
                <div className="alert-banner alert-error">{doc.extraction_error}</div>
              ) : !inv ? (
                <p>No invoice data found for this document.</p>
              ) : (
                <>
                  <h3 className="section-subheading">Invoice Header &amp; Parties</h3>
                  <div className="fields-grid">
                    <ReadOnlyField label="Invoice Number" value={inv.invoice_number} />
                    <ReadOnlyField label="Invoice Date (DD/MM/YYYY)" value={formatDate(inv.invoice_date)} />
                    <ReadOnlyField label="Due Date (DD/MM/YYYY)" value={formatDate(inv.due_date)} />
                    <ReadOnlyField label="Place of Supply" value={inv.place_of_supply} />
                    <ReadOnlyField label="Vendor Name" value={inv.vendor_name} />
                    <ReadOnlyField label="Vendor GSTIN" value={inv.vendor_gstin} />
                    <ReadOnlyField label="Vendor Address" value={inv.vendor_address} />
                    <ReadOnlyField label="Currency" value={inv.currency} />
                    <ReadOnlyField label="Buyer Name" value={inv.buyer_name} />
                    <ReadOnlyField label="Buyer GSTIN" value={inv.buyer_gstin} />
                  </div>

                  <h3 className="section-subheading">Line Items ({lineItems.length})</h3>
                  {lineItems.length === 0 ? (
                    <p className="muted-text">No line items extracted.</p>
                  ) : (
                    <div className="table-scroll">
                      <table className="line-items-table">
                        <thead>
                          <tr>
                            <th>#</th>
                            <th>Description</th>
                            <th>HSN/SAC</th>
                            <th className="num-col">Qty</th>
                            <th className="num-col">Unit Price</th>
                            <th className="num-col">Tax Rate (%)</th>
                            <th className="num-col">Amount</th>
                          </tr>
                        </thead>
                        <tbody>
                          {lineItems.map((item) => (
                            <tr key={item.id || item.position}>
                              <td>{item.position}</td>
                              <td>{item.description || "—"}</td>
                              <td>{item.hsn_sac || "—"}</td>
                              <td className="num-col">{item.quantity ?? "—"}</td>
                              <td className="num-col">
                                {formatCurrency(item.unit_price, currency)}
                              </td>
                              <td className="num-col">
                                {item.tax_rate !== null && item.tax_rate !== undefined
                                  ? `${item.tax_rate}%`
                                  : "—"}
                              </td>
                              <td className="num-col">{formatCurrency(item.amount, currency)}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}

                  <h3 className="section-subheading">Tax &amp; Totals</h3>
                  <div className="fields-grid totals-grid">
                    <ReadOnlyField
                      label="Subtotal (Taxable Value)"
                      value={formatCurrency(inv.subtotal, currency)}
                    />
                    <ReadOnlyField
                      label="CGST Amount"
                      value={formatCurrency(inv.cgst_amount, currency)}
                    />
                    <ReadOnlyField
                      label="SGST Amount"
                      value={formatCurrency(inv.sgst_amount, currency)}
                    />
                    <ReadOnlyField
                      label="IGST Amount"
                      value={formatCurrency(inv.igst_amount, currency)}
                    />
                    <ReadOnlyField
                      label="Total Tax"
                      value={formatCurrency(inv.total_tax, currency)}
                    />
                    <ReadOnlyField
                      label="Grand Total"
                      value={formatCurrency(inv.total, currency)}
                    />
                  </div>
                </>
              )}
            </article>
          );
        })
      )}
    </section>
  );
}
