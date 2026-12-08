import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { createFileRoute } from "@tanstack/react-router"
import { AlertCircle, Eye, FileText, Star, Trash2 } from "lucide-react"
import { useState } from "react"

import { ResumesService } from "@/client"
import { formatDateShort } from "@/components/Applications/constants"
import { ResumeDetailSheet } from "@/components/Resumes/ResumeDetailSheet"
import { UploadResumeDialog } from "@/components/Resumes/UploadResumeDialog"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { Skeleton } from "@/components/ui/skeleton"
import useCustomToast from "@/hooks/useCustomToast"
import { handleError } from "@/utils"

export const Route = createFileRoute("/_layout/resumes")({
  component: ResumesPage,
  head: () => ({
    meta: [{ title: "Resumes - JobPilot AI" }],
  }),
})

function ResumesPage() {
  const queryClient = useQueryClient()
  const { showSuccessToast, showErrorToast } = useCustomToast()
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [detailOpen, setDetailOpen] = useState(false)

  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: ["resumes"],
    queryFn: async () => (await ResumesService.readResumes()).data,
  })

  const setPrimaryMutation = useMutation({
    mutationFn: (id: string) =>
      ResumesService.updateResume({
        path: { id },
        body: { is_primary: true },
      }),
    onSuccess: () => {
      showSuccessToast("Primary resume updated")
      queryClient.invalidateQueries({ queryKey: ["resumes"] })
    },
    onError: handleError.bind(showErrorToast),
  })

  const deleteMutation = useMutation({
    mutationFn: (id: string) => ResumesService.deleteResume({ path: { id } }),
    onSuccess: () => {
      showSuccessToast("Resume deleted")
      queryClient.invalidateQueries({ queryKey: ["resumes"] })
    },
    onError: handleError.bind(showErrorToast),
  })

  const resumes = data?.data ?? []

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Resumes</h1>
          <p className="text-muted-foreground">
            Manage resume versions and extracted text for job applications
          </p>
        </div>
        <UploadResumeDialog />
      </div>

      {isLoading ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3].map((n) => (
            <Skeleton key={n} className="h-44 w-full rounded-xl" />
          ))}
        </div>
      ) : isError ? (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertTitle>Failed to load resumes</AlertTitle>
          <AlertDescription className="flex items-center justify-between gap-4">
            <span>{(error as Error)?.message || "Unexpected error"}</span>
            <Button variant="outline" size="sm" onClick={() => refetch()}>
              Retry
            </Button>
          </AlertDescription>
        </Alert>
      ) : resumes.length === 0 ? (
        <div className="flex flex-col items-center justify-center rounded-xl border border-dashed py-16 text-center">
          <div className="mb-4 rounded-full bg-muted p-4">
            <FileText className="h-8 w-8 text-muted-foreground" />
          </div>
          <h3 className="text-lg font-semibold">No resumes uploaded</h3>
          <p className="mt-1 max-w-sm text-sm text-muted-foreground">
            Upload a PDF or DOCX resume to keep versions organized and extract
            text automatically.
          </p>
          <div className="mt-4">
            <UploadResumeDialog />
          </div>
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {resumes.map((resume) => (
            <Card key={resume.id} className="flex flex-col justify-between">
              <CardHeader>
                <div className="flex items-start justify-between gap-2">
                  <CardTitle className="line-clamp-1 text-base">
                    {resume.title}
                  </CardTitle>
                  {resume.is_primary && (
                    <Badge>
                      <Star className="mr-1 h-3 w-3" />
                      Primary
                    </Badge>
                  )}
                </div>
                <CardDescription>
                  {resume.version_count ?? 1} version
                  {(resume.version_count ?? 1) === 1 ? "" : "s"} • Updated{" "}
                  {formatDateShort(resume.updated_at)}
                </CardDescription>
              </CardHeader>

              <CardContent className="text-xs text-muted-foreground">
                {resume.latest_version ? (
                  <div className="truncate rounded-md border bg-muted/20 px-2.5 py-1.5">
                    Latest: v{resume.latest_version.version_number} (
                    {resume.latest_version.file_name})
                  </div>
                ) : null}
              </CardContent>

              <CardFooter className="flex justify-between gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => {
                    setSelectedId(resume.id)
                    setDetailOpen(true)
                  }}
                >
                  <Eye className="mr-1.5 h-3.5 w-3.5" />
                  View / Versions
                </Button>
                <div className="flex gap-1">
                  {!resume.is_primary && (
                    <Button
                      variant="ghost"
                      size="icon-sm"
                      title="Set as primary"
                      onClick={() => setPrimaryMutation.mutate(resume.id)}
                      disabled={setPrimaryMutation.isPending}
                    >
                      <Star className="h-4 w-4" />
                    </Button>
                  )}
                  <Button
                    variant="ghost"
                    size="icon-sm"
                    title="Delete resume"
                    onClick={() => deleteMutation.mutate(resume.id)}
                    disabled={deleteMutation.isPending}
                  >
                    <Trash2 className="h-4 w-4 text-destructive" />
                  </Button>
                </div>
              </CardFooter>
            </Card>
          ))}
        </div>
      )}

      <ResumeDetailSheet
        resumeId={selectedId}
        open={detailOpen}
        onOpenChange={setDetailOpen}
      />
    </div>
  )
}
