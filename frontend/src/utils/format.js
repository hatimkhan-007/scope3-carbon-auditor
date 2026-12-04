/** "pending_review" -> "Pending review" */
export function humanize(value) {
  const spaced = value.replace(/[_-]+/g, " ").trim();
  return spaced.charAt(0).toUpperCase() + spaced.slice(1);
}

export function formatNumber(value, maximumFractionDigits = 2) {
  return new Intl.NumberFormat("en-US", { maximumFractionDigits }).format(value);
}

export function formatTco2e(value) {
  return `${formatNumber(value, 2)} tCO₂e`;
}
