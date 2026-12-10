export function formatCurrency(amount, currency = "INR") {
  if (amount === null || amount === undefined || amount === "") {
    return "—";
  }
  const num = Number(amount);
  if (Number.isNaN(num)) {
    return String(amount);
  }
  const formatted = num.toLocaleString("en-IN", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
  return currency === "INR" ? `Rs ${formatted}` : `${currency} ${formatted}`;
}

export function formatDate(isoDateString) {
  if (!isoDateString) {
    return "—";
  }
  const parts = String(isoDateString).split("-");
  if (parts.length === 3) {
    const [year, month, day] = parts;
    return `${day}/${month}/${year}`;
  }
  return String(isoDateString);
}

export function formatFileSize(bytes) {
  if (typeof bytes !== "number" || Number.isNaN(bytes)) {
    return "";
  }
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}
