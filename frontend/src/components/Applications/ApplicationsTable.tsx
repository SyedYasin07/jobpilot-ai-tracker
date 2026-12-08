import { ExternalLink, Eye, Pencil, Trash2 } from "lucide-react"

import type { ApplicationStatus, JobApplicationPublic } from "@/client"
import {
  APPLICATION_STATUSES,
  formatDateShort,
  formatSalaryRange,
  STATUS_META,
} from "@/components/Applications/constants"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"

interface ApplicationsTableProps {
  applications: JobApplicationPublic[]
  totalCount: number
  page: number
  pageSize: number
  onPageChange: (page: number) => void
  onSelectApplication: (app: JobApplicationPublic) => void
  onEditApplication: (app: JobApplicationPublic) => void
  onDeleteApplication: (app: JobApplicationPublic) => void
  onMoveStatus: (
    applicationId: string,
    newStatus: ApplicationStatus,
    position: number,
  ) => void
}

export function ApplicationsTable({
  applications,
  totalCount,
  page,
  pageSize,
  onPageChange,
  onSelectApplication,
  onEditApplication,
  onDeleteApplication,
  onMoveStatus,
}: ApplicationsTableProps) {
  const totalPages = Math.max(1, Math.ceil(totalCount / pageSize))

  return (
    <div className="rounded-lg border bg-card">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Role & Company</TableHead>
            <TableHead>Status</TableHead>
            <TableHead className="hidden md:table-cell">Location</TableHead>
            <TableHead className="hidden lg:table-cell">Salary</TableHead>
            <TableHead className="hidden xl:table-cell">Tags</TableHead>
            <TableHead className="hidden sm:table-cell">Deadline</TableHead>
            <TableHead className="text-right">Actions</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {applications.map((app) => {
            const status = app.status ?? "wishlist"
            const statusMeta = STATUS_META[status]
            const salary = formatSalaryRange(
              app.salary_min,
              app.salary_max,
              app.salary_currency,
            )

            return (
              <TableRow key={app.id}>
                <TableCell>
                  <div className="flex flex-col">
                    <button
                      type="button"
                      onClick={() => onSelectApplication(app)}
                      className="text-left font-medium hover:text-primary hover:underline"
                    >
                      {app.title}
                    </button>
                    <span className="text-xs text-muted-foreground">
                      {app.company?.name ?? "Unknown Company"}
                    </span>
                  </div>
                </TableCell>
                <TableCell>
                  <Select
                    value={status}
                    onValueChange={(value) =>
                      onMoveStatus(
                        app.id,
                        value as ApplicationStatus,
                        app.position ?? 0,
                      )
                    }
                  >
                    <SelectTrigger
                      size="sm"
                      className={`h-7 w-[122px] border text-xs font-medium ${statusMeta.badgeClass}`}
                    >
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
                </TableCell>
                <TableCell className="hidden text-sm text-muted-foreground md:table-cell">
                  {app.location || "—"}
                </TableCell>
                <TableCell className="hidden text-sm lg:table-cell">
                  {salary || "—"}
                </TableCell>
                <TableCell className="hidden xl:table-cell">
                  <div className="flex flex-wrap gap-1">
                    {(app.tags ?? []).map((tag) => (
                      <Badge
                        key={tag.id}
                        variant="outline"
                        className="text-[10px]"
                        style={{ borderColor: tag.color, color: tag.color }}
                      >
                        {tag.name}
                      </Badge>
                    ))}
                  </div>
                </TableCell>
                <TableCell className="hidden text-sm text-muted-foreground sm:table-cell">
                  {formatDateShort(app.deadline)}
                </TableCell>
                <TableCell className="text-right">
                  <div className="flex justify-end gap-1">
                    {app.url && (
                      <Button variant="ghost" size="icon-sm" asChild>
                        <a
                          href={app.url}
                          target="_blank"
                          rel="noreferrer"
                          aria-label="Open job posting"
                        >
                          <ExternalLink className="h-4 w-4" />
                        </a>
                      </Button>
                    )}
                    <Button
                      variant="ghost"
                      size="icon-sm"
                      onClick={() => onSelectApplication(app)}
                      aria-label="View details"
                    >
                      <Eye className="h-4 w-4" />
                    </Button>
                    <Button
                      variant="ghost"
                      size="icon-sm"
                      onClick={() => onEditApplication(app)}
                      aria-label="Edit application"
                    >
                      <Pencil className="h-4 w-4" />
                    </Button>
                    <Button
                      variant="ghost"
                      size="icon-sm"
                      onClick={() => onDeleteApplication(app)}
                      aria-label="Delete application"
                    >
                      <Trash2 className="h-4 w-4 text-destructive" />
                    </Button>
                  </div>
                </TableCell>
              </TableRow>
            )
          })}
        </TableBody>
      </Table>

      {totalCount > pageSize && (
        <div className="flex items-center justify-between border-t px-4 py-3 text-sm">
          <span className="text-muted-foreground">
            Page {page + 1} of {totalPages} ({totalCount} total)
          </span>
          <div className="flex gap-2">
            <Button
              variant="outline"
              size="sm"
              disabled={page === 0}
              onClick={() => onPageChange(page - 1)}
            >
              Previous
            </Button>
            <Button
              variant="outline"
              size="sm"
              disabled={page + 1 >= totalPages}
              onClick={() => onPageChange(page + 1)}
            >
              Next
            </Button>
          </div>
        </div>
      )}
    </div>
  )
}
