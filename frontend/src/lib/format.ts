export function formatINR(value: string | number) {
  const amount = typeof value === 'number' ? value : Number(value)
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 2,
  }).format(Number.isFinite(amount) ? amount : 0)
}

export const MAX_DATE_INPUT = new Date().toISOString().slice(0, 10)
export const CURRENT_YEAR = new Date().getFullYear()
