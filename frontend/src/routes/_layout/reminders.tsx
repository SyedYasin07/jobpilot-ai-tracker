import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { createFileRoute } from "@tanstack/react-router"
import {
  AlertCircle,
  Bell,
  CheckCircle2,
  RotateCcw,
  Trash2,
} from "lucide-react"
import { useState } from "react"

import { ApplicationsService, RemindersService } from "@/client"
import { REMINDER_TYPE_LABELS } from "@/components/Applications/constants"
import { AddReminderDialog } from "@/components/Reminders/AddReminderDialog"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Checkbox } from "@/components/ui/checkbox"
import { Label } from "@/components/ui/label"
import { Skeleton } from "@/components/ui/skeleton"
import useCustomToast from "@/hooks/useCustomToast"
import { handleError } from "@/utils"

export const Route = createFileRoute("/_layout/reminders")({
  component: RemindersPage,
  head: () => ({
    meta: [{ title: "Reminders - JobPilot AI" }],
  }),
})

function RemindersPage() {
  const queryClient = useQueryClient()
  const { showSuccessToast, showErrorToast } = useCustomToast()
  const [upcomingOnly, setUpcomingOnly] = useState(false)
  const [includeDismissed, setIncludeDismissed] = useState(false)

  const {
    data: remindersRes,
    isLoading,
    isError,
    error,
    refetch,
  } = useQuery({
    queryKey: ["reminders", { upcomingOnly, includeDismissed }],
    queryFn: async () =>
      (
        await RemindersService.readReminders({
          query: {
            upcoming_only: upcomingOnly,
            include_dismissed: includeDismissed,
          },
        })
      ).data,
  })

  const { data: appsRes } = useQuery({
    queryKey: ["applications", { limit: 200 }],
    queryFn: async () =>
      (await ApplicationsService.readApplications({ query: { limit: 200 } }))
        .data,
  })

  const appMap = new Map((appsRes?.data ?? []).map((a) => [a.id, a]))

  const toggleDismissMutation = useMutation({
    mutationFn: ({ id, is_dismissed }: { id: string; is_dismissed: boolean }) =>
      RemindersService.updateReminder({
        path: { id },
        body: { is_dismissed },
      }),
    onSuccess: () => {
      showSuccessToast("Reminder updated")
      queryClient.invalidateQueries({ queryKey: ["reminders"] })
    },
    onError: handleError.bind(showErrorToast),
  })

  const deleteMutation = useMutation({
    mutationFn: (id: string) =>
      RemindersService.deleteReminder({ path: { id } }),
    onSuccess: () => {
      showSuccessToast("Reminder deleted")
      queryClient.invalidateQueries({ queryKey: ["reminders"] })
    },
    onError: handleError.bind(showErrorToast),
  })

  const reminders = remindersRes?.data ?? []

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Reminders</h1>
          <p className="text-muted-foreground">
            Stay on top of follow-ups and application deadlines
          </p>
        </div>
        <AddReminderDialog />
      </div>

      <div className="flex flex-wrap items-center gap-6 rounded-lg border bg-card px-4 py-3">
        <div className="flex items-center gap-2">
          <Checkbox
            id="upcoming-only"
            checked={upcomingOnly}
            onCheckedChange={(v) => setUpcomingOnly(Boolean(v))}
          />
          <Label htmlFor="upcoming-only" className="font-normal">
            Upcoming only
          </Label>
        </div>
        <div className="flex items-center gap-2">
          <Checkbox
            id="include-dismissed"
            checked={includeDismissed}
            onCheckedChange={(v) => setIncludeDismissed(Boolean(v))}
          />
          <Label htmlFor="include-dismissed" className="font-normal">
            Show dismissed
          </Label>
        </div>
      </div>

      {isLoading ? (
        <div className="space-y-3">
          {[1, 2, 3].map((n) => (
            <Skeleton key={n} className="h-20 w-full rounded-lg" />
          ))}
        </div>
      ) : isError ? (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertTitle>Failed to load reminders</AlertTitle>
          <AlertDescription className="flex items-center justify-between gap-4">
            <span>{(error as Error)?.message || "Unexpected error"}</span>
            <Button variant="outline" size="sm" onClick={() => refetch()}>
              Retry
            </Button>
          </AlertDescription>
        </Alert>
      ) : reminders.length === 0 ? (
        <div className="flex flex-col items-center justify-center rounded-xl border border-dashed py-16 text-center">
          <div className="mb-4 rounded-full bg-muted p-4">
            <Bell className="h-8 w-8 text-muted-foreground" />
          </div>
          <h3 className="text-lg font-semibold">No reminders</h3>
          <p className="mt-1 max-w-sm text-sm text-muted-foreground">
            Schedule follow-ups or deadline alerts so you never miss an
            opportunity.
          </p>
          <div className="mt-4">
            <AddReminderDialog />
          </div>
        </div>
      ) : (
        <div className="space-y-3">
          {reminders.map((r) => {
            const app = appMap.get(r.application_id)
            return (
              <div
                key={r.id}
                className="flex flex-col justify-between gap-3 rounded-lg border bg-card p-4 sm:flex-row sm:items-center"
              >
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge variant="outline">
                      {REMINDER_TYPE_LABELS[r.reminder_type ?? "follow_up"]}
                    </Badge>
                    {r.is_sent && <Badge variant="secondary">Sent</Badge>}
                    {r.is_dismissed && (
                      <Badge variant="secondary">Dismissed</Badge>
                    )}
                    <span className="text-xs text-muted-foreground">
                      {new Date(r.remind_at).toLocaleString()}
                    </span>
                  </div>
                  <p className="font-medium">{r.message}</p>
                  {app && (
                    <p className="text-xs text-muted-foreground">
                      {app.title} • {app.company?.name ?? "Unknown"}
                    </p>
                  )}
                </div>

                <div className="flex items-center gap-2">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() =>
                      toggleDismissMutation.mutate({
                        id: r.id,
                        is_dismissed: !r.is_dismissed,
                      })
                    }
                    disabled={toggleDismissMutation.isPending}
                  >
                    {r.is_dismissed ? (
                      <>
                        <RotateCcw className="mr-1.5 h-3.5 w-3.5" />
                        Restore
                      </>
                    ) : (
                      <>
                        <CheckCircle2 className="mr-1.5 h-3.5 w-3.5" />
                        Dismiss
                      </>
                    )}
                  </Button>
                  <Button
                    variant="ghost"
                    size="icon-sm"
                    onClick={() => deleteMutation.mutate(r.id)}
                    disabled={deleteMutation.isPending}
                    aria-label="Delete reminder"
                  >
                    <Trash2 className="h-4 w-4 text-destructive" />
                  </Button>
                </div>
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
