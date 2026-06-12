export function formatMoney(amount: number): string {
  if (amount >= 100_000_000) {
    return `¥${(amount / 100_000_000).toFixed(2)}亿`;
  } else if (amount >= 10_000) {
    return `¥${(amount / 10_000).toFixed(2)}万`;
  }
  return `¥${amount.toFixed(2)}`;
}

export function formatPercent(value: number): string {
  const sign = value >= 0 ? "+" : "";
  return `${sign}${value.toFixed(2)}%`;
}

export function getColorForValue(value: number): string {
  if (value > 0) return "var(--up-color)";
  if (value < 0) return "var(--down-color)";
  return "var(--text-secondary)";
}

export function getLevelColor(level: string): string {
  const colors: Record<string, string> = {
    S: "#f59e0b",
    A: "#22c55e",
    B: "#3b82f6",
    C: "#6b7280",
  };
  return colors[level] || "#6b7280";
}

export function getTempColor(temp: string): string {
  const colors: Record<string, string> = {
    "热": "#ef4444",
    "常温": "#f59e0b",
    "冷": "#3b82f6",
  };
  return colors[temp] || "#6b7280";
}

export function cn(...classes: (string | undefined | false)[]): string {
  return classes.filter(Boolean).join(" ");
}
