import {
  closestCorners,
  DndContext,
  type DragEndEvent,
  DragOverlay,
  type DragStartEvent,
  KeyboardSensor,
  PointerSensor,
  useDraggable,
  useDroppable,
  useSensor,
  useSensors,
} from "@dnd-kit/core"
import { CSS } from "@dnd-kit/utilities"
import { Building2, Calendar, GripVertical, MapPin, Plus } from "lucide-react"
import { useState } from "react"

import type { ApplicationStatus, JobApplicationPublic } from "@/client"
import {
  APPLICATION_STATUSES,
  formatDateShort,
  formatSalaryRange,
} from "@/components/Applications/constants"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"

interface KanbanBoardProps {
  applications: JobApplicationPublic[]
  onSelectApplication: (app: JobApplicationPublic) => void
  onMoveStatus: (
    applicationId: string,
    newStatus: ApplicationStatus,
    position: number,
  ) => void
  onAddInStatus: (status: ApplicationStatus) => void
}

function ApplicationCardView({
  app,
  onClick,
  isOverlay = false,
}: {
  app: JobApplicationPublic
  onClick?: () => void
  isOverlay?: boolean
}) {
  const salary = formatSalaryRange(
    app.salary_min,
    app.salary_max,
    app.salary_currency,
  )

  return (
    <button
      type="button"
      onClick={onClick}
      className={`group w-full rounded-lg border bg-card p-3 text-left text-card-foreground shadow-xs transition-all hover:border-primary/50 hover:shadow-sm ${
        isOverlay
          ? "rotate-1 shadow-lg ring-2 ring-primary/40"
          : "cursor-pointer"
      }`}
    >
      <div className="flex items-start justify-between gap-2">
        <h4 className="line-clamp-2 text-sm font-semibold leading-snug">
          {app.title}
        </h4>
        <GripVertical className="mt-0.5 h-4 w-4 shrink-0 text-muted-foreground/50 group-hover:text-muted-foreground" />
      </div>

      <div className="mt-1.5 flex items-center gap-1.5 text-xs text-muted-foreground">
        <Building2 className="h-3.5 w-3.5 shrink-0" />
        <span className="truncate">{app.company?.name ?? "Unknown"}</span>
      </div>

      {app.location && (
        <div className="mt-1 flex items-center gap-1.5 text-xs text-muted-foreground">
          <MapPin className="h-3.5 w-3.5 shrink-0" />
          <span className="truncate">{app.location}</span>
        </div>
      )}

      {salary && (
        <div className="mt-2 text-xs font-medium text-foreground/90">
          {salary}
        </div>
      )}

      {(app.tags ?? []).length > 0 && (
        <div className="mt-2 flex flex-wrap gap-1">
          {app.tags?.slice(0, 3).map((tag) => (
            <Badge
              key={tag.id}
              variant="outline"
              className="px-1.5 py-0 text-[10px]"
              style={{ borderColor: tag.color, color: tag.color }}
            >
              {tag.name}
            </Badge>
          ))}
        </div>
      )}

      {app.deadline && (
        <div className="mt-2 flex items-center gap-1 text-[11px] text-amber-600 dark:text-amber-400">
          <Calendar className="h-3 w-3" />
          <span>Due {formatDateShort(app.deadline)}</span>
        </div>
      )}
    </button>
  )
}

function DraggableApplicationCard({
  app,
  onSelect,
}: {
  app: JobApplicationPublic
  onSelect: (app: JobApplicationPublic) => void
}) {
  const { attributes, listeners, setNodeRef, transform, isDragging } =
    useDraggable({
      id: app.id,
      data: { status: app.status },
    })

  const style = transform
    ? { transform: CSS.Translate.toString(transform) }
    : undefined

  return (
    <div
      ref={setNodeRef}
      style={style}
      {...listeners}
      {...attributes}
      className={isDragging ? "opacity-30" : undefined}
    >
      <ApplicationCardView app={app} onClick={() => onSelect(app)} />
    </div>
  )
}

function KanbanColumn({
  status,
  label,
  accentClass,
  items,
  onSelectApplication,
  onAddInStatus,
}: {
  status: ApplicationStatus
  label: string
  accentClass: string
  items: JobApplicationPublic[]
  onSelectApplication: (app: JobApplicationPublic) => void
  onAddInStatus: (status: ApplicationStatus) => void
}) {
  const { setNodeRef, isOver } = useDroppable({
    id: `column:${status}`,
    data: { status },
  })

  return (
    <div
      ref={setNodeRef}
      data-testid={`kanban-column-${status}`}
      className={`flex min-h-[420px] min-w-[260px] flex-1 flex-col rounded-xl border border-t-4 bg-muted/30 p-3 transition-colors ${accentClass} ${
        isOver ? "bg-primary/5 ring-2 ring-primary/30" : ""
      }`}
    >
      <div className="mb-3 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <h3 className="text-sm font-semibold">{label}</h3>
          <Badge variant="secondary" className="px-1.5 py-0 text-xs">
            {items.length}
          </Badge>
        </div>
        <Button
          variant="ghost"
          size="icon-sm"
          onClick={() => onAddInStatus(status)}
          aria-label={`Add application to ${label}`}
        >
          <Plus className="h-4 w-4" />
        </Button>
      </div>

      <div className="flex flex-1 flex-col gap-2.5">
        {items.length === 0 ? (
          <div className="flex flex-1 items-center justify-center rounded-lg border border-dashed p-4 text-center text-xs text-muted-foreground">
            Drop an application here
          </div>
        ) : (
          items.map((app) => (
            <DraggableApplicationCard
              key={app.id}
              app={app}
              onSelect={onSelectApplication}
            />
          ))
        )}
      </div>
    </div>
  )
}

export function KanbanBoard({
  applications,
  onSelectApplication,
  onMoveStatus,
  onAddInStatus,
}: KanbanBoardProps) {
  const [activeId, setActiveId] = useState<string | null>(null)

  const sensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 6 } }),
    useSensor(KeyboardSensor),
  )

  const activeApp = activeId
    ? (applications.find((a) => a.id === activeId) ?? null)
    : null

  const handleDragStart = (event: DragStartEvent) => {
    setActiveId(String(event.active.id))
  }

  const handleDragEnd = (event: DragEndEvent) => {
    setActiveId(null)
    const { active, over } = event
    if (!over) return

    const draggedApp = applications.find((a) => a.id === String(active.id))
    if (!draggedApp) return

    const overId = String(over.id)
    let targetStatus: ApplicationStatus | undefined
    if (overId.startsWith("column:")) {
      targetStatus = overId.replace("column:", "") as ApplicationStatus
    } else {
      const overApp = applications.find((a) => a.id === overId)
      targetStatus = overApp?.status
    }

    if (!targetStatus || targetStatus === draggedApp.status) return
    const targetCount = applications.filter(
      (a) => a.status === targetStatus,
    ).length
    onMoveStatus(draggedApp.id, targetStatus, targetCount)
  }

  return (
    <DndContext
      sensors={sensors}
      collisionDetection={closestCorners}
      onDragStart={handleDragStart}
      onDragEnd={handleDragEnd}
    >
      <div className="flex gap-4 overflow-x-auto pb-4">
        {APPLICATION_STATUSES.map((col) => (
          <KanbanColumn
            key={col.value}
            status={col.value}
            label={col.label}
            accentClass={col.columnAccent}
            items={applications.filter((a) => a.status === col.value)}
            onSelectApplication={onSelectApplication}
            onAddInStatus={onAddInStatus}
          />
        ))}
      </div>

      <DragOverlay>
        {activeApp ? <ApplicationCardView app={activeApp} isOverlay /> : null}
      </DragOverlay>
    </DndContext>
  )
}
