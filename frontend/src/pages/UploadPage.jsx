import { useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { apiClient } from "../api/client.js";
import { formatFileSize } from "../utils/format.js";

const ALLOWED_TYPES = ["application/pdf", "image/jpeg", "image/png"];
const MAX_FILES = 10;
const MAX_SIZE_BYTES = 10 * 1024 * 1024;

export default function UploadPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const fileInputRef = useRef(null);

  const [items, setItems] = useState([]);
  const [isDragging, setIsDragging] = useState(false);
  const [isExtracting, setIsExtracting] = useState(false);
  const [globalError, setGlobalError] = useState(null);
  const [statusAnnouncement, setStatusAnnouncement] = useState("");

  function addFiles(fileList) {
    setGlobalError(null);
    const incoming = Array.from(fileList || []);
    if (!incoming.length) return;

    setItems((prev) => {
      const next = [...prev];
      for (const file of incoming) {
        if (next.length >= MAX_FILES) {
          setGlobalError(`Maximum ${MAX_FILES} files allowed per invoice check.`);
          break;
        }
        const ext = file.name.toLowerCase().split(".").pop();
        const validExt = ["pdf", "jpg", "jpeg", "png"].includes(ext);
        if (!ALLOWED_TYPES.includes(file.type) && !validExt) {
          setGlobalError(`"${file.name}" is not supported. Only PDF, JPG, and PNG files are allowed.`);
          continue;
        }
        if (file.size > MAX_SIZE_BYTES) {
          setGlobalError(`"${file.name}" exceeds the 10 MB file size limit.`);
          continue;
        }
        next.push({
          localId: `${file.name}-${file.size}-${Date.now()}-${Math.random()}`,
          file,
          status: "pending", // pending | extracting | done | failed
          error: null,
          document: null,
        });
      }
      return next;
    });
  }

  function handleDrop(e) {
    e.preventDefault();
    setIsDragging(false);
    if (isExtracting) return;
    addFiles(e.dataTransfer.files);
  }

  function removeItem(localId) {
    setItems((prev) => prev.filter((item) => item.localId !== localId));
  }

  async function extractSingleItem(item) {
    setItems((prev) =>
      prev.map((entry) =>
        entry.localId === item.localId ? { ...entry, status: "extracting", error: null } : entry
      )
    );
    setStatusAnnouncement(`Extracting fields from ${item.file.name}`);

    const formData = new FormData();
    formData.append("file", item.file);
    formData.append("label", "invoice");

    try {
      const doc = await apiClient.uploadDocument(id, formData);
      setItems((prev) =>
        prev.map((entry) =>
          entry.localId === item.localId
            ? { ...entry, status: "done", document: doc, error: null }
            : entry
        )
      );
      return true;
    } catch (err) {
      const msg = err?.error?.message || "Extraction failed.";
      setItems((prev) =>
        prev.map((entry) =>
          entry.localId === item.localId ? { ...entry, status: "failed", error: msg } : entry
        )
      );
      return false;
    }
  }

  async function handleExtractAll() {
    setGlobalError(null);
    setIsExtracting(true);
    let allSucceeded = true;

    for (const item of items) {
      if (item.status === "done") continue;
      const ok = await extractSingleItem(item);
      if (!ok) {
        allSucceeded = false;
      }
    }

    setIsExtracting(false);
    if (allSucceeded && items.length > 0) {
      setStatusAnnouncement("All files extracted. Opening review page.");
      navigate(`/checks/${id}/review`);
    } else {
      setStatusAnnouncement("Extraction finished with one or more errors.");
    }
  }

  const completedCount = items.filter((i) => i.status === "done").length;
  const hasPendingOrFailed = items.some((i) => i.status === "pending" || i.status === "failed");

  return (
    <section className="page-container">
      <div className="stepper-bar" aria-label="Verification steps">
        <span className="step active">1. Upload &amp; Extract</span>
        <span className="step-sep">→</span>
        <span className="step">2. Review Fields</span>
        <span className="step-sep">→</span>
        <span className="step">3. Report</span>
      </div>

      <div className="page-header-row">
        <div>
          <h1>Upload Invoice Documents</h1>
          <p className="subtitle">
            Upload 1–10 invoice files (PDF, JPG, PNG · max 10 MB, max 5 pages per PDF).
          </p>
        </div>
      </div>

      <div className="visually-hidden" role="status" aria-live="polite">
        {statusAnnouncement}
      </div>

      {globalError && (
        <div className="alert-banner alert-error" role="alert">
          {globalError}
        </div>
      )}

      <div
        className={`dropzone ${isDragging ? "dropzone-active" : ""}`}
        onDragOver={(e) => {
          e.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={handleDrop}
        onClick={() => !isExtracting && fileInputRef.current?.click()}
      >
        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept=".pdf,.jpg,.jpeg,.png,application/pdf,image/jpeg,image/png"
          onChange={(e) => {
            addFiles(e.target.files);
            e.target.value = "";
          }}
          hidden
        />
        <p className="dropzone-title">Drag &amp; drop invoice files here, or click to browse</p>
        <p className="dropzone-hint">
          Supported: PDF (unlocked, up to 5 pages), JPG, PNG · Max 10 MB per file
        </p>
      </div>

      {items.length > 0 && (
        <div className="upload-list-card">
          <div className="upload-list-header">
            <span>
              Selected Files ({items.length}/{MAX_FILES})
            </span>
            {isExtracting && (
              <div className="overall-progress-wrap">
                <label htmlFor="overall-extract-progress" className="progress-label">
                  Extracting ({completedCount}/{items.length})
                </label>
                <progress
                  id="overall-extract-progress"
                  className="styled-progress"
                  max={items.length}
                  value={completedCount}
                />
              </div>
            )}
          </div>

          <ul className="file-list">
            {items.map((item) => (
              <li key={item.localId} className="file-row">
                <div className="file-info">
                  <span className="file-name">{item.file.name}</span>
                  <span className="file-size">{formatFileSize(item.file.size)}</span>
                </div>

                <div className="file-status-area">
                  {item.status === "pending" && (
                    <span className="status-pill pill-neutral">Ready</span>
                  )}
                  {item.status === "extracting" && (
                    <div className="file-extracting-box">
                      <span className="status-pill pill-info">Reading &amp; Extracting…</span>
                      <progress
                        className="styled-progress file-progress"
                        aria-label={`Extracting ${item.file.name}`}
                      />
                    </div>
                  )}
                  {item.status === "done" && (
                    <span className="status-pill pill-success">Extracted</span>
                  )}
                  {item.status === "failed" && (
                    <div className="file-error-group">
                      <span className="status-pill pill-danger">Failed</span>
                      <button
                        type="button"
                        className="btn-inline"
                        onClick={() => extractSingleItem(item)}
                        disabled={isExtracting}
                      >
                        Retry
                      </button>
                    </div>
                  )}

                  {!isExtracting && item.status !== "done" && (
                    <button
                      type="button"
                      className="btn-remove"
                      onClick={() => removeItem(item.localId)}
                      aria-label={`Remove ${item.file.name}`}
                    >
                      Remove
                    </button>
                  )}
                </div>

                {item.error && <p className="file-error-msg">{item.error}</p>}
              </li>
            ))}
          </ul>

          <div className="upload-actions">
            {completedCount > 0 && !hasPendingOrFailed ? (
              <button
                type="button"
                className="btn-primary"
                onClick={() => navigate(`/checks/${id}/review`)}
              >
                View Extracted Fields →
              </button>
            ) : (
              <button
                type="button"
                className="btn-primary"
                onClick={handleExtractAll}
                disabled={isExtracting || items.length === 0}
              >
                {isExtracting ? "Extracting with Tesseract + Gemini…" : "Extract"}
              </button>
            )}
            {completedCount > 0 && hasPendingOrFailed && !isExtracting && (
              <button
                type="button"
                className="btn-secondary"
                onClick={() => navigate(`/checks/${id}/review`)}
              >
                Review {completedCount} Extracted Document(s) →
              </button>
            )}
          </div>
        </div>
      )}
    </section>
  );
}
