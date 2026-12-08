import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { createFileRoute } from "@tanstack/react-router"
import {
  AlertCircle,
  Briefcase,
  Kanban,
  List,
  Plus,
  Search,
  X,
} from "lucide-react"
import { useState } from "react"

import {
  type ApplicationStatus,
  ApplicationsService,
  type JobApplicationPublic,
  TagsService,
} from "@/client"
import { ApplicationDetailDrawer } from "@/components/Applications/ApplicationDetailDrawer"
import { ApplicationFormDialog } from "@/components/Applications/ApplicationFormDialog"
import { ApplicationsTable } from "@/components/Applications/ApplicationsTable"
import { APPLICATION_STATUSES } from "@/components/Applications/constants"
import { KanbanBoard } from "@/components/Applications/KanbanBoard"
import { TagManagerDialog } from "@/components/Applications/TagManagerDialog"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { LoadingButton } from "@/components/ui/loading-button"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { Skeleton } from "@/components/ui/skeleton"
import useCustomToast from "@/hooks/useCustomToast"
import { handleError } from "@/utils"

export const Route = createFileRoute("/_layout/applications")({
  component: ApplicationsPage,
  head: () => ({
    meta: [{ title: "Applications - JobPilot AI" }],
  }),
})

type ViewMode = "board" | "table"
type SortBy =
  | "created_at"
  | "updated_at"
  | "applied_at"
  | "deadline"
  | "title"
  | "salary_max"
  | "position"
type SortDir = "asc" | "desc"

const PAGE_SIZE = 20

function ApplicationsPage() {
  const queryClient = useQueryClient()
  const { showSuccessToast, showErrorToast } = useCustomToast()

  const [viewMode, setViewMode] = useState<ViewMode>("board")
  const [search, setSearch] = useState("")
  const [statusFilter, setStatusFilter] = useState<ApplicationStatus | "all">(
    "all",
  )
  const [tagFilter, setTagFilter] = useState<string>("all")
  const [dateFrom, setDateFrom] = useState("")
  const [dateTo, setDateTo] = useState("")
  const [sortBy, setSortBy] = useState<SortBy>("created_at")
  const [sortDir, setSortDir] = useState<SortDir>("desc")
  const [page, setPage] = useState(0)

  const [formOpen, setFormOpen] = useState(false)
  const [editingApp, setEditingApp] = useState<JobApplicationPublic | null>(
    null,
  )
  const [defaultStatus, setDefaultStatus] =
    useState<ApplicationStatus>("wishlist")
  const [selectedAppId, setSelectedAppId] = useState<string | null>(null)
  const [drawerOpen, setDrawerOpen] = useState(false)
  const [deletingApp, setDeletingApp] = useState<JobApplicationPublic | null>(
    null,
  )

  const queryParams = {
    q: search.trim() || undefined,
    status:
      viewMode === "table" && statusFilter !== "all" ? statusFilter : undefined,
    tag_id: tagFilter !== "all" ? tagFilter : undefined,
    date_from: dateFrom
      ? new Date(`${dateFrom}T00:00:00Z`).toISOString()
      : undefined,
    date_to: dateTo ? new Date(`${dateTo}T23:59:59Z`).toISOString() : undefined,
    sort_by: sortBy,
    sort_dir: sortDir,
    skip: viewMode === "table" ? page * PAGE_SIZE : 0,
    limit: viewMode === "table" ? PAGE_SIZE : 200,
  }

  const { data: tagsRes } = useQuery({
    queryKey: ["tags"],
    queryFn: async () => (await TagsService.readTags()).data,
  })

  const {
    data: appsRes,
    isLoading,
    isError,
    error,
    refetch,
  } = useQuery({
    queryKey: ["applications", queryParams],
    queryFn: async () =>
      (await ApplicationsService.readApplications({ query: queryParams })).data,
  })

  const moveStatusMutation = useMutation({
    mutationFn: ({
      id,
      status,
      position,
    }: {
      id: string
      status: ApplicationStatus
      position: number
    }) =>
      ApplicationsService.moveApplicationStatus({
        path: { id },
        body: { status, position },
      }),
    onMutate: async ({ id, status, position }) => {
      await queryClient.cancelQueries({ queryKey: ["applications"] })
      const prev = queryClient.getQueryData(["applications", queryParams])
      queryClient.setQueryData(
        ["applications", queryParams],
        (old: typeof appsRes) => {
          if (!old) return old
          return {
            ...old,
            data: old.data.map((a) =>
              a.id === id ? { ...a, status, position } : a,
            ),
          }
        },
      )
      return { prev }
    },
    onError: (err, _vars, ctx) => {
      if (ctx?.prev) {
        queryClient.setQueryData(["applications", queryParams], ctx.prev)
      }
      handleError.call(showErrorToast, err as Error)
    },
    onSettled: () => {
      queryClient.invalidateQueries({ queryKey: ["applications"] })
    },
  })

  const deleteMutation = useMutation({
    mutationFn: (id: string) =>
      ApplicationsService.deleteApplication({ path: { id } }),
    onSuccess: () => {
      showSuccessToast("Application deleted")
      if (deletingApp?.id === selectedAppId) {
        setDrawerOpen(false)
        setSelectedAppId(null)
      }
      setDeletingApp(null)
      queryClient.invalidateQueries({ queryKey: ["applications"] })
    },
    onError: handleError.bind(showErrorToast),
  })

  const hasActiveFilters =
    Boolean(search.trim()) ||
    statusFilter !== "all" ||
    tagFilter !== "all" ||
    Boolean(dateFrom) ||
    Boolean(dateTo)

  const clearFilters = () => {
    setSearch("")
    setStatusFilter("all")
    setTagFilter("all")
    setDateFrom("")
    setDateTo("")
    setPage(0)
  }

  const openCreate = (status: ApplicationStatus = "wishlist") => {
    setEditingApp(null)
    setDefaultStatus(status)
    setFormOpen(true)
  }

  const openEdit = (app: JobApplicationPublic) => {
    setEditingApp(app)
    setFormOpen(true)
  }

  const openDetail = (app: JobApplicationPublic) => {
    setSelectedAppId(app.id)
    setDrawerOpen(true)
  }

  const applications = appsRes?.data ?? []
  const totalCount = appsRes?.count ?? 0

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">
            Job Applications
          </h1>
          <p className="text-muted-foreground">
            Track roles from wishlist to offer across your pipeline
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="inline-flex rounded-lg border bg-muted/40 p-0.5">
            <Button
              variant={viewMode === "board" ? "secondary" : "ghost"}
              size="sm"
              onClick={() => setViewMode("board")}
            >
              <Kanban className="mr-1.5 h-4 w-4" />
              Board
            </Button>
            <Button
              variant={viewMode === "table" ? "secondary" : "ghost"}
              size="sm"
              onClick={() => {
                setPage(0)
                setViewMode("table")
              }}
            >
              <List className="mr-1.5 h-4 w-4" />
              Table
            </Button>
          </div>
          <TagManagerDialog />
          <Button onClick={() => openCreate("wishlist")}>
            <Plus className="mr-2 h-4 w-4" />
            Add Application
          </Button>
        </div>
      </div>

      <div className="grid gap-3 rounded-lg border bg-card p-3 sm:grid-cols-2 lg:grid-cols-6">
        <div className="relative lg:col-span-2">
          <Search className="absolute top-2.5 left-2.5 h-4 w-4 text-muted-foreground" />
          <Input
            placeholder="Search title, company, location..."
            value={search}
            onChange={(e) => {
              setSearch(e.target.value)
              setPage(0)
            }}
            className="pl-8"
          />
        </div>

        {viewMode === "table" && (
          <Select
            value={statusFilter}
            onValueChange={(v) => {
              setStatusFilter(v as ApplicationStatus | "all")
              setPage(0)
            }}
          >
            <SelectTrigger className="w-full">
              <SelectValue placeholder="All statuses" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All statuses</SelectItem>
              {APPLICATION_STATUSES.map((s) => (
                <SelectItem key={s.value} value={s.value}>
                  {s.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        )}

        <Select
          value={tagFilter}
          onValueChange={(v) => {
            setTagFilter(v)
            setPage(0)
          }}
        >
          <SelectTrigger className="w-full">
            <SelectValue placeholder="All tags" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All tags</SelectItem>
            {(tagsRes?.data ?? []).map((t) => (
              <SelectItem key={t.id} value={t.id}>
                {t.name}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>

        <div className="flex gap-2">
          <Input
            type="date"
            aria-label="Date from"
            value={dateFrom}
            onChange={(e) => {
              setDateFrom(e.target.value)
              setPage(0)
            }}
          />
          <Input
            type="date"
            aria-label="Date to"
            value={dateTo}
            onChange={(e) => {
              setDateTo(e.target.value)
              setPage(0)
            }}
          />
        </div>

        <div className="flex gap-2">
          <Select
            value={`${sortBy}:${sortDir}`}
            onValueChange={(v) => {
              const [field, dir] = v.split(":")
              setSortBy(field as SortBy)
              setSortDir(dir as SortDir)
            }}
          >
            <SelectTrigger className="w-full">
              <SelectValue placeholder="Sort by" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="created_at:desc">Newest first</SelectItem>
              <SelectItem value="created_at:asc">Oldest first</SelectItem>
              <SelectItem value="deadline:asc">Deadline soonest</SelectItem>
              <SelectItem value="salary_max:desc">Highest salary</SelectItem>
              <SelectItem value="title:asc">Title A–Z</SelectItem>
            </SelectContent>
          </Select>

          {hasActiveFilters && (
            <Button
              variant="ghost"
              size="icon"
              onClick={clearFilters}
              aria-label="Clear filters"
            >
              <X className="h-4 w-4" />
            </Button>
          )}
        </div>
      </div>

      {isLoading ? (
        <div className="grid gap-4 md:grid-cols-5">
          {APPLICATION_STATUSES.map((s) => (
            <Skeleton key={s.value} className="h-96 w-full rounded-xl" />
          ))}
        </div>
      ) : isError ? (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertTitle>Failed to load applications</AlertTitle>
          <AlertDescription className="flex items-center justify-between gap-4">
            <span>{(error as Error)?.message || "Unexpected error"}</span>
            <Button variant="outline" size="sm" onClick={() => refetch()}>
              Retry
            </Button>
          </AlertDescription>
        </Alert>
      ) : applications.length === 0 ? (
        <div className="flex flex-col items-center justify-center rounded-xl border border-dashed py-16 text-center">
          <div className="mb-4 rounded-full bg-muted p-4">
            <Briefcase className="h-8 w-8 text-muted-foreground" />
          </div>
          <h3 className="text-lg font-semibold">
            {hasActiveFilters
              ? "No matching applications"
              : "No job applications yet"}
          </h3>
          <p className="mt-1 max-w-sm text-sm text-muted-foreground">
            {hasActiveFilters
              ? "Try adjusting your search or filter criteria."
              : "Add your first job application to start tracking your pipeline."}
          </p>
          <div className="mt-4 flex gap-2">
            {hasActiveFilters && (
              <Button variant="outline" onClick={clearFilters}>
                Clear Filters
              </Button>
            )}
            <Button onClick={() => openCreate("wishlist")}>
              <Plus className="mr-2 h-4 w-4" />
              Add Application
            </Button>
          </div>
        </div>
      ) : viewMode === "board" ? (
        <KanbanBoard
          applications={applications}
          onSelectApplication={openDetail}
          onMoveStatus={(id, status, position) =>
            moveStatusMutation.mutate({ id, status, position })
          }
          onAddInStatus={openCreate}
        />
      ) : (
        <ApplicationsTable
          applications={applications}
          totalCount={totalCount}
          page={page}
          pageSize={PAGE_SIZE}
          onPageChange={setPage}
          onSelectApplication={openDetail}
          onEditApplication={openEdit}
          onDeleteApplication={setDeletingApp}
          onMoveStatus={(id, status, position) =>
            moveStatusMutation.mutate({ id, status, position })
          }
        />
      )}

      <ApplicationFormDialog
        open={formOpen}
        onOpenChange={setFormOpen}
        application={editingApp}
        defaultStatus={defaultStatus}
      />

      <ApplicationDetailDrawer
        applicationId={selectedAppId}
        open={drawerOpen}
        onOpenChange={setDrawerOpen}
        onEdit={(app) => {
          setEditingApp(app)
          setFormOpen(true)
        }}
        onDelete={setDeletingApp}
      />

      <Dialog
        open={Boolean(deletingApp)}
        onOpenChange={(o) => !o && setDeletingApp(null)}
      >
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Delete Application</DialogTitle>
            <DialogDescription>
              Are you sure you want to delete{" "}
              <span className="font-medium text-foreground">
                {deletingApp?.title}
              </span>{" "}
              at{" "}
              <span className="font-medium text-foreground">
                {deletingApp?.company?.name}
              </span>
              ? This also removes its status history and reminders.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button
              variant="outline"
              onClick={() => setDeletingApp(null)}
              disabled={deleteMutation.isPending}
            >
              Cancel
            </Button>
            <LoadingButton
              variant="destructive"
              loading={deleteMutation.isPending}
              onClick={() =>
                deletingApp && deleteMutation.mutate(deletingApp.id)
              }
            >
              Delete
            </LoadingButton>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}
