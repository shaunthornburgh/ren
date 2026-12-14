/**
 * Directory constants and formatters ported verbatim from the Floko Events
 * reference (lib/types.ts, lib/digest-regions.ts, lib/format.ts, lib/fees.ts)
 * so the homepage filters and cards read exactly the same.
 */

export const REGIONS = [
  'Exeter & Devon',
  'Bristol & Somerset',
  'Cornwall',
  'Dorset',
  'Online / UK-Wide',
] as const

export const CATEGORIES = [
  'Breakfast & Coffee',
  'Morning Events',
  'Women in Business',
  'Property & Construction',
  'Tech & Digital',
  'Leadership & Coaching',
  'Lunch Events',
  'Afternoon Events',
  'Evening Events',
  'Award Ceremonies',
  'Business Trade Shows',
] as const

export const ROOM_SIZES = ['Intimate (8-15)', 'Medium (15-40)', 'Big Room (40+)'] as const

export const NOISE_LEVELS = ['Quiet & easy to hear', 'Lively buzz', 'Loud bar / social'] as const

export const ONLINE_UK_WIDE_REGION = 'Online / UK-Wide'

/** A region-less item (all Ren events today) only matches "All Regions". */
export function matchesRegionFilter(
  itemRegion: string | null | undefined,
  selectedRegion: string,
): boolean {
  if (!selectedRegion || selectedRegion === 'All Regions' || selectedRegion === 'all') {
    return true
  }
  if (selectedRegion === ONLINE_UK_WIDE_REGION) {
    return itemRegion === ONLINE_UK_WIDE_REGION
  }
  return itemRegion === selectedRegion || itemRegion === ONLINE_UK_WIDE_REGION
}

const UK_TIMEZONE = 'Europe/London'

export function formatEventDateShort(iso: string): string {
  const date = new Date(iso)
  if (Number.isNaN(date.getTime())) return 'Date TBC'
  return new Intl.DateTimeFormat('en-GB', {
    timeZone: UK_TIMEZONE,
    weekday: 'short',
    day: 'numeric',
    month: 'short',
  }).format(date)
}

export function formatEventTimeRange(startIso: string, endIso: string): string {
  const start = new Date(startIso)
  const end = new Date(endIso)
  if (Number.isNaN(start.getTime())) return 'Time TBC'
  const fmt = new Intl.DateTimeFormat('en-GB', {
    timeZone: UK_TIMEZONE,
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  })
  if (Number.isNaN(end.getTime())) return `${fmt.format(start)} UK`
  return `${fmt.format(start)}–${fmt.format(end)} UK`
}

export function formatFormatLabel(format: string): string {
  if (format === 'online') return 'Online'
  if (format === 'hybrid') return 'Hybrid'
  return 'In-Person'
}

export function formatGBP(
  pence: number,
  options?: { showZeroAsFree?: boolean; compactWhole?: boolean },
): string {
  const safe = Number.isFinite(pence) ? Math.round(pence) : 0
  if (safe === 0 && options?.showZeroAsFree) return 'Free'
  const pounds = safe / 100
  if (options?.compactWhole && safe % 100 === 0) {
    return `£${pounds.toLocaleString('en-GB', { maximumFractionDigits: 0 })}`
  }
  return `£${pounds.toLocaleString('en-GB', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
}
