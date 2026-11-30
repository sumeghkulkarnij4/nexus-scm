export function formatINR(amount: number, compact = false): string {
  if (!Number.isFinite(amount)) return '₹0';
  if (compact) {
    const abs = Math.abs(amount);
    if (abs >= 1e7) {
      return `₹${(amount / 1e7).toFixed(2)} Cr`;
    }
    if (abs >= 1e5) {
      return `₹${(amount / 1e5).toFixed(2)} L`;
    }
  }
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(amount);
}

export function formatNumber(n: number): string {
  if (!Number.isFinite(n)) return '0';
  return new Intl.NumberFormat('en-IN').format(Math.round(n));
}

export function formatDateDDMMMYYYY(isoOrDate: string | Date): string {
  const d = typeof isoOrDate === 'string' ? new Date(isoOrDate) : isoOrDate;
  if (Number.isNaN(d.getTime())) return String(isoOrDate);
  return d.toLocaleDateString('en-GB', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
  });
}

export function cn(...classes: Array<string | false | null | undefined>): string {
  return classes.filter(Boolean).join(' ');
}
