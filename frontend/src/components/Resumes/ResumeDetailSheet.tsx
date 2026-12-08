import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { Download, FileText, Star, Upload } from "lucide-react"
import { useState } from "react"

import { ResumesService } from "@/client"
import { client } from "@/client/client.gen"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { LoadingButton } from "@/components/ui/loading-button"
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

interface ResumeDetailSheetProps {
  resumeId: string | null
  open: boolean
  onOpenChange: (open: boolean) => void
}

export function ResumeDetailSheet({
  resumeId,
  open,
  onOpenChange,
}: ResumeDetailSheetProps) {
  const queryClient = useQueryClient()
  const { showSuccessToast, showErrorToast } = useCustomToast()
  const [newVersionFile, setNewVersionFile] = useState<File | null>(null)
  const [selectedVersionId, setSelectedVersionId] = useState<string | null>(
    null,
  )

  const { data: detail, isLoading } = useQuery({
    queryKey: ["resume", resumeId],
    queryFn: async () =>
      (
        await ResumesService.readResume({
          path: { id: resumeId as string },
        })
      ).data,
    enabled: open && Boolean(resumeId),
  })

  const uploadVersionMutation = useMutation({
    mutationFn: (file: File) =>
      ResumesService.uploadResumeVersion({
        path: { id: resumeId as string },
        body: { file },
      }),
    onSuccess: () => {
      showSuccessToast("New resume version uploaded")
      setNewVersionFile(null)
      queryClient.invalidateQueries({ queryKey: ["resume", resumeId] })
      queryClient.invalidateQueries({ queryKey: ["resumes"] })
    },
    onError: handleError.bind(showErrorToast),
  })

  const handleDownload = async (versionId: string, fileName: string) => {
    try {
      const response = await client.get<Blob>({
        url: `/api/v1/resumes/${resumeId}/versions/${versionId}/download`,
        responseType: "blob",
        security: [{ scheme: "bearer", type: "http" }],
      })
      const blob = response.data as Blob
      const url = URL.createObjectURL(blob)
      const a = document.createElement("a")
      a.href = url
      a.download = fileName
      a.click()
      URL.revokeObjectURL(url)
    } catch (err) {
      handleError.call(showErrorToast, err as Error)
    }
  }

  const versions = detail?.versions ?? []
  const activeVersion =
    versions.find((v) => v.id === selectedVersionId) ?? versions[0]

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent side="right" className="w-full overflow-y-auto sm:max-w-xl">
        {isLoading || !detail ? (
          <div className="space-y-4 p-4">
            <Skeleton className="h-7 w-2/3" />
            <Skeleton className="h-40 w-full" />
          </div>
        ) : (
          <>
            <SheetHeader>
              <div className="flex items-center gap-2 pr-6">
                <SheetTitle>{detail.title}</SheetTitle>
                {detail.is_primary && (
                  <Badge>
                    <Star className="mr-1 h-3 w-3" />
                    Primary
                  </Badge>
                )}
              </div>
              <SheetDescription>
                {versions.length} version{versions.length === 1 ? "" : "s"}
              </SheetDescription>
            </SheetHeader>

            <div className="space-y-6 px-4 pb-8">
              <div className="rounded-lg border bg-muted/20 p-3">
                <p className="mb-2 text-xs font-medium">Upload New Version</p>
                <div className="flex gap-2">
                  <Input
                    type="file"
                    accept=".pdf,.docx"
                    onChange={(e) =>
                      setNewVersionFile(e.target.files?.[0] ?? null)
                    }
                  />
                  <LoadingButton
                    size="sm"
                    disabled={!newVersionFile}
                    loading={uploadVersionMutation.isPending}
                    onClick={() =>
                      newVersionFile &&
                      uploadVersionMutation.mutate(newVersionFile)
                    }
                  >
                    <Upload className="mr-1.5 h-3.5 w-3.5" />
                    Upload
                  </LoadingButton>
                </div>
              </div>

              <div>
                <h4 className="mb-2 text-sm font-semibold">Versions</h4>
                <div className="space-y-2">
                  {versions.map((v) => {
                    const isSelected = activeVersion?.id === v.id
                    return (
                      <div
                        key={v.id}
                        className={`flex items-center justify-between rounded-md border px-3 py-2 text-xs ${
                          isSelected ? "border-primary bg-primary/5" : ""
                        }`}
                      >
                        <button
                          type="button"
                          onClick={() => setSelectedVersionId(v.id)}
                          className="flex items-center gap-2 text-left"
                        >
                          <FileText className="h-4 w-4 text-muted-foreground" />
                          <div>
                            <div className="font-medium">
                              v{v.version_number} — {v.file_name}
                            </div>
                            <div className="text-muted-foreground">
                              {(v.file_size_bytes / 1024).toFixed(1)} KB •{" "}
                              {new Date(v.created_at).toLocaleString()}
                            </div>
                          </div>
                        </button>
                        <Button
                          variant="ghost"
                          size="icon-sm"
                          onClick={() => handleDownload(v.id, v.file_name)}
                          aria-label={`Download ${v.file_name}`}
                        >
                          <Download className="h-4 w-4" />
                        </Button>
                      </div>
                    )
                  })}
                </div>
              </div>

              {activeVersion && (
                <div>
                  <h4 className="mb-2 text-sm font-semibold">
                    Extracted Text (v{activeVersion.version_number})
                  </h4>
                  <pre className="max-h-80 overflow-y-auto whitespace-pre-wrap rounded-md border bg-muted/20 p-3 font-sans text-xs leading-relaxed text-muted-foreground">
                    {activeVersion.extracted_text ||
                      "No extractable text found in this document."}
                  </pre>
                </div>
              )}
            </div>
          </>
        )}
      </SheetContent>
    </Sheet>
  )
}
