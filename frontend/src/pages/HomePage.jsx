import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { apiClient } from "../api/client.js";

export default function HomePage() {
  const navigate = useNavigate();
  const [creatingType, setCreatingType] = useState(null);
  const [error, setError] = useState(null);

  async function handleStartCheck(docType) {
    setError(null);
    setCreatingType(docType);
    try {
      const check = await apiClient.createCheck(docType);
      navigate(`/checks/${check.id}/upload`);
    } catch (err) {
      setError(err?.error?.message || "Could not create check. Is the backend server running?");
      setCreatingType(null);
    }
  }

  return (
    <section className="page-container">
      <div className="hero-header">
        <h1>Document Verification &amp; Review</h1>
        <p className="subtitle">
          Upload invoices or KYC documents to extract structured fields and check for errors.
        </p>
      </div>

      {error && (
        <div className="alert-banner alert-error" role="alert">
          {error}
        </div>
      )}

      <div className="type-card-grid">
        <button
          type="button"
          className="type-card"
          onClick={() => handleStartCheck("invoice")}
          disabled={creatingType !== null}
        >
          <span className="type-card-badge">MVP M1 Ready</span>
          <h2>Check an Invoice</h2>
          <p>
            Upload 1–10 GST invoices (PDF, JPG, PNG). Extracts vendor details, GSTIN, line items,
            taxes, and totals.
          </p>
          <span className="type-card-cta">
            {creatingType === "invoice" ? "Creating check…" : "Start Invoice Check →"}
          </span>
        </button>

        <button
          type="button"
          className="type-card type-card-secondary"
          onClick={() => handleStartCheck("kyc")}
          disabled={creatingType !== null}
        >
          <span className="type-card-badge badge-muted">Milestone M4</span>
          <h2>Verify KYC</h2>
          <p>
            Verify PAN, Aadhaar, Address Proof, Passport, Driving Licence, and Selfie for one
            applicant case.
          </p>
          <span className="type-card-cta">
            {creatingType === "kyc" ? "Creating check…" : "Start KYC Case →"}
          </span>
        </button>
      </div>

      <p className="privacy-note">
        <strong>Privacy notice:</strong> Use synthetic sample documents only. Raw uploaded files are
        deleted immediately after text extraction.
      </p>
    </section>
  );
}
