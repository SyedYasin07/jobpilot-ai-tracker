import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import {
  BellPlus,
  Building2,
  Calendar,
  Clock,
  ExternalLink,
  MapPin,
  Pencil,
  Trash2,
} from "lucide-react"
import { useState } from "react"

import {
  type ApplicationStatus,
  ApplicationsService,
  type JobApplicationPublic,
  RemindersService,
  type ReminderType,
} from "@/client"
import {
  APPLICATION_STATUSES,
  formatDateShort,
  formatSalaryRange,
  REMINDER_TYPE_LABELS,
  STATUS_META,
} from "@/components/Applications/constants"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { LoadingButton } from "@/components/ui/loading-button"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { Separator } from "@/components/ui/separator"
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from "@/components/ui/sheet"
import { Skeleton } from "@/components/ui/skeleton"
import useCustomToast from "@/hooks/useCustomToast"
import { handleError } from "@/utils"

interface ApplicationDetailDrawerProps {
  applicationId: string | null
  open: boolean
  onOpenChange: (open: boolean) => void
  onEdit: (app: JobApplicationPublic) => void
  onDelete: (app: JobApplicationPublic) => void
}

export function ApplicationDetailDrawer({
  applicationId,
  open,
  onOpenChange,
  onEdit,
  onDelete,
}: ApplicationDetailDrawerProps) {
  const queryClient = useQueryClient()
  const { showSuccessToast, showErrorToast } = useCustomToast()
  const [reminderMessage, setReminderMessage] = useState("")
  const [reminderDate, setReminderDate] = useState("")
  const [reminderType, setReminderType] = useState<ReminderType>("follow_up")

  const { data: detail, isLoading } = useQuery({
    queryKey: ["application", applicationId],
    queryFn: async () =>
      (
        await ApplicationsService.readApplication({
          path: { id: applicationId as string },
        })
      ).data,
    enabled: open && Boolean(applicationId),
  })

  const statusMutation = useMutation({
    mutationFn: (status: ApplicationStatus) =>
      ApplicationsService.moveApplicationStatus({
        path: { id: applicationId as string },
        body: { status, position: detail?.position ?? 0 },
      }),
    onSuccess: () => {
      showSuccessToast("Status updated")
      queryClient.invalidateQueries({ queryKey: ["applications"] })
      queryClient.invalidateQueries({
        queryKey: ["application", applicationId],
      })
    },
    onError: handleError.bind(showErrorToast),
  })

  const addReminderMutation = useMutation({
    mutationFn: () =>
      RemindersService.createReminder({
        body: {
          application_id: applicationId as string,
          reminder_type: reminderType,
          remind_at: new Date(reminderDate).toISOString(),
          message: reminderMessage.trim(),
        },
      }),
    onSuccess: () => {
      showSuccessToast("Reminder scheduled")
      setReminderMessage("")
      setReminderDate("")
      queryClient.invalidateQueries({
        queryKey: ["application", applicationId],
      })
      queryClient.invalidateQueries({ queryKey: ["reminders"] })
    },
    onError: handleError.bind(showErrorToast),
  })

  const deleteReminderMutation = useMutation({
    mutationFn: (id: string) =>
      RemindersService.deleteReminder({ path: { id } }),
    onSuccess: () => {
      showSuccessToast("Reminder removed")
      queryClient.invalidateQueries({
        queryKey: ["application", applicationId],
      })
      queryClient.invalidateQueries({ queryKey: ["reminders"] })
    },
    onError: handleError.bind(showErrorToast),
  })

  const salary = detail
    ? formatSalaryRange(
        detail.salary_min,
        detail.salary_max,
        detail.salary_currency,
      )
    : null

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent side="right" className="w-full overflow-y-auto sm:max-w-xl">
        {isLoading || !detail ? (
          <div className="space-y-4 p-4">
            <Skeleton className="h-7 w-2/3" />
            <Skeleton className="h-4 w-1/3" />
            <Skeleton className="h-32 w-full" />
          </div>
        ) : (
          <>
            <SheetHeader>
              <div className="flex items-start justify-between gap-4 pr-6">
                <div>
                  <SheetTitle className="text-xl">{detail.title}</SheetTitle>
                  <SheetDescription className="mt-1 flex items-center gap-2">
                    <Building2 className="h-4 w-4" />
                    <span>{detail.company?.name ?? "Unknown Company"}</span>
                  </SheetDescription>
                </div>
                <div className="flex gap-1.5">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => onEdit(detail)}
                  >
                    <Pencil className="mr-1.5 h-3.5 w-3.5" />
                    Edit
                  </Button>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => onDelete(detail)}
                  >
                    <Trash2 className="h-3.5 w-3.5 text-destructive" />
                  </Button>
                </div>
              </div>
            </SheetHeader>

            <div className="space-y-6 px-4 pb-8">
              <div className="flex flex-wrap items-center gap-3">
                <Select
                  value={detail.status ?? "wishlist"}
                  onValueChange={(v) =>
                    statusMutation.mutate(v as ApplicationStatus)
                  }
                  disabled={statusMutation.isPending}
                >
                  <SelectTrigger className="w-[150px]">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {APPLICATION_STATUSES.map((s) => (
                      <SelectItem key={s.value} value={s.value}>
                        {s.label}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>

                {detail.url && (
                  <Button variant="outline" size="sm" asChild>
                    <a href={detail.url} target="_blank" rel="noreferrer">
                      <ExternalLink className="mr-1.5 h-3.5 w-3.5" />
                      Job Posting
                    </a>
                  </Button>
                )}
              </div>

              <div className="grid grid-cols-2 gap-3 rounded-lg border bg-muted/20 p-3 text-sm">
                <div className="flex items-center gap-2 text-muted-foreground">
                  <MapPin className="h-4 w-4 shrink-0" />
                  <span>{detail.location || "No location"}</span>
                </div>
                <div className="font-medium">
                  {salary || "Salary not specified"}
                </div>
                <div className="flex items-center gap-2 text-muted-foreground">
                  <Calendar className="h-4 w-4 shrink-0" />
                  <span>Applied: {formatDateShort(detail.applied_at)}</span>
                </div>
                <div className="flex items-center gap-2 text-muted-foreground">
                  <Clock className="h-4 w-4 shrink-0" />
                  <span>Deadline: {formatDateShort(detail.deadline)}</span>
                </div>
              </div>

              {(detail.tags ?? []).length > 0 && (
                <div className="flex flex-wrap gap-1.5">
                  {detail.tags?.map((tag) => (
                    <Badge
                      key={tag.id}
                      variant="outline"
                      style={{ borderColor: tag.color, color: tag.color }}
                    >
                      {tag.name}
                    </Badge>
                  ))}
                </div>
              )}

              {detail.notes && (
                <div>
                  <h4 className="mb-1.5 text-sm font-semibold">Notes</h4>
                  <p className="whitespace-pre-wrap rounded-md border bg-muted/20 p-3 text-sm text-muted-foreground">
                    {detail.notes}
                  </p>
                </div>
              )}

              {detail.job_description && (
                <div>
                  <h4 className="mb-1.5 text-sm font-semibold">
                    Job Description
                  </h4>
                  <div className="max-h-48 overflow-y-auto whitespace-pre-wrap rounded-md border bg-muted/20 p-3 text-xs leading-relaxed text-muted-foreground">
                    {detail.job_description}
                  </div>
                </div>
              )}

              <Separator />

              <div>
                <h4 className="mb-3 flex items-center gap-2 text-sm font-semibold">
                  <BellPlus className="h-4 w-4" />
                  Reminders
                </h4>
                <form
                  onSubmit={(e) => {
                    e.preventDefault()
                    if (!reminderMessage.trim() || !reminderDate) return
                    addReminderMutation.mutate()
                  }}
                  className="mb-3 grid gap-2 sm:grid-cols-12"
                >
                  <Input
                    className="sm:col-span-5"
                    placeholder="Follow up with recruiter"
                    value={reminderMessage}
                    onChange={(e) => setReminderMessage(e.target.value)}
                    required
                  />
                  <Input
                    className="sm:col-span-4"
                    type="datetime-local"
                    value={reminderDate}
                    onChange={(e) => setReminderDate(e.target.value)}
                    required
                  />
                  <Select
                    value={reminderType}
                    onValueChange={(v) => setReminderType(v as ReminderType)}
                  >
                    <SelectTrigger className="sm:col-span-3">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="follow_up">Follow-up</SelectItem>
                      <SelectItem value="deadline">Deadline</SelectItem>
                      <SelectItem value="custom">Custom</SelectItem>
                    </SelectContent>
                  </Select>
                  <LoadingButton
                    type="submit"
                    size="sm"
                    className="sm:col-span-12"
                    loading={addReminderMutation.isPending}
                  >
                    Schedule Reminder
                  </LoadingButton>
                </form>

                {(detail.reminders ?? []).length === 0 ? (
                  <p className="text-xs text-muted-foreground">
                    No reminders scheduled for this role.
                  </p>
                ) : (
                  <div className="space-y-2">
                    {detail.reminders?.map((r) => (
                      <div
                        key={r.id}
                        className="flex items-center justify-between rounded-md border px-3 py-2 text-xs"
                      >
                        <div>
                          <div className="font-medium">{r.message}</div>
                          <div className="text-muted-foreground">
                            {
                              REMINDER_TYPE_LABELS[
                                r.reminder_type ?? "follow_up"
                              ]
                            }{" "}
                            • {new Date(r.remind_at).toLocaleString()}
                          </div>
                        </div>
                        <Button
                          variant="ghost"
                          size="icon-sm"
                          onClick={() => deleteReminderMutation.mutate(r.id)}
                        >
                          <Trash2 className="h-3.5 w-3.5 text-destructive" />
                        </Button>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <Separator />

              <div>
                <h4 className="mb-3 text-sm font-semibold">Status History</h4>
                <div className="space-y-2.5">
                  {(detail.status_history ?? []).map((entry) => {
                    const toMeta = STATUS_META[entry.to_status]
                    const fromMeta = entry.from_status
                      ? STATUS_META[entry.from_status]
                      : null
                    return (
                      <div
                        key={entry.id}
                        className="flex items-start justify-between gap-2 rounded-md border px-3 py-2 text-xs"
                      >
                        <div>
                          <div className="flex items-center gap-1.5">
                            {fromMeta ? (
                              <>
                                <Badge
                                  variant="outline"
                                  className="text-[10px]"
                                >
                                  {fromMeta.label}
                                </Badge>
                                <span>→</span>
                              </>
                            ) : null}
                            <Badge
                              variant="outline"
                              className={`text-[10px] ${toMeta.badgeClass}`}
                            >
                              {toMeta.label}
                            </Badge>
                          </div>
                          {entry.note && (
                            <p className="mt-1 text-muted-foreground">
                              {entry.note}
                            </p>
                          )}
                        </div>
                        <span className="shrink-0 text-muted-foreground">
                          {new Date(entry.changed_at).toLocaleDateString()}
                        </span>
                      </div>
                    )
                  })}
                </div>
              </div>
            </div>
          </>
        )}
      </SheetContent>
    </Sheet>
  )
}
