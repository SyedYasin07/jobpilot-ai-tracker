import type { ApplicationStatus, ReminderType } from "@/client"

export const APPLICATION_STATUSES: {
  value: ApplicationStatus
  label: string
  badgeClass: string
  columnAccent: string
}[] = [
  {
    value: "wishlist",
    label: "Wishlist",
    badgeClass:
      "bg-slate-500/15 text-slate-700 dark:text-slate-300 border-slate-500/30",
    columnAccent: "border-t-slate-400",
  },
  {
    value: "applied",
    label: "Applied",
    badgeClass:
      "bg-blue-500/15 text-blue-700 dark:text-blue-300 border-blue-500/30",
    columnAccent: "border-t-blue-500",
  },
  {
    value: "interview",
    label: "Interview",
    badgeClass:
      "bg-amber-500/15 text-amber-700 dark:text-amber-300 border-amber-500/30",
    columnAccent: "border-t-amber-500",
  },
  {
    value: "offer",
    label: "Offer",
    badgeClass:
      "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border-emerald-500/30",
    columnAccent: "border-t-emerald-500",
  },
  {
    value: "rejected",
    label: "Rejected",
    badgeClass:
      "bg-rose-500/15 text-rose-700 dark:text-rose-300 border-rose-500/30",
    columnAccent: "border-t-rose-500",
  },
]

export const STATUS_META: Record<
  ApplicationStatus,
  (typeof APPLICATION_STATUSES)[number]
> = Object.fromEntries(APPLICATION_STATUSES.map((s) => [s.value, s])) as Record<
  ApplicationStatus,
  (typeof APPLICATION_STATUSES)[number]
>

export const REMINDER_TYPE_LABELS: Record<ReminderType, string> = {
  follow_up: "Follow-up",
  deadline: "Deadline",
  custom: "Custom",
}

export function formatSalaryRange(
  min?: number | null,
  max?: number | null,
  currency = "USD",
): string | null {
  if (min == null && max == null) return null
  const fmt = new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: currency || "USD",
    maximumFractionDigits: 0,
  })
  if (min != null && max != null) {
    return `${fmt.format(min)} – ${fmt.format(max)}`
  }
  if (min != null) return `From ${fmt.format(min)}`
  return `Up to ${fmt.format(max as number)}`
}

export function formatDateShort(iso?: string | null): string {
  if (!iso) return "—"
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return "—"
  return d.toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
  })
}

export function toDateInputValue(iso?: string | null): string {
  if (!iso) return ""
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return ""
  return d.toISOString().slice(0, 10)
}
