/** Pakistan payment channels used for filters and labels. */

export const PAKISTAN_CHANNELS = [
  { value: '', label: 'All channels' },
  { value: 'raast_p2p', label: 'Raast P2P' },
  { value: 'raast_p2m', label: 'Raast P2M' },
  { value: 'ibft', label: 'IBFT / 1LINK' },
  { value: 'mobile_banking', label: 'Mobile banking' },
  { value: 'internet_banking', label: 'Internet banking' },
  { value: 'branchless_banking', label: 'Branchless banking' },
  { value: 'atm', label: 'ATM' },
  { value: 'pos', label: 'POS' },
  { value: 'ecommerce', label: 'Ecommerce' },
  { value: 'bill_payment', label: 'Bill payment' },
  { value: 'mobile_topup', label: 'Mobile top-up' },
] as const

export function channelLabel(value?: string | null): string {
  if (!value) return '—'
  const found = PAKISTAN_CHANNELS.find((c) => c.value === value)
  return found?.label ?? value
}
