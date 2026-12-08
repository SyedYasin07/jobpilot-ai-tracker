import { zodResolver } from "@hookform/resolvers/zod"
import { useMutation, useQueryClient } from "@tanstack/react-query"
import { Upload } from "lucide-react"
import { useState } from "react"
import { useForm } from "react-hook-form"
import { z } from "zod"

import { ResumesService } from "@/client"
import { Button } from "@/components/ui/button"
import { Checkbox } from "@/components/ui/checkbox"
import {
  Dialog,
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog"
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from "@/components/ui/form"
import { Input } from "@/components/ui/input"
import { LoadingButton } from "@/components/ui/loading-button"
import useCustomToast from "@/hooks/useCustomToast"
import { handleError } from "@/utils"

const MAX_BYTES = 10 * 1024 * 1024

const uploadSchema = z.object({
  title: z.string().trim().min(1, "Resume title is required").max(255),
  is_primary: z.boolean(),
})

type UploadValues = z.infer<typeof uploadSchema>

export function UploadResumeDialog() {
  const [open, setOpen] = useState(false)
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [fileError, setFileError] = useState<string | null>(null)
  const queryClient = useQueryClient()
  const { showSuccessToast, showErrorToast } = useCustomToast()

  const form = useForm<UploadValues>({
    resolver: zodResolver(uploadSchema),
    defaultValues: { title: "", is_primary: true },
  })

  const mutation = useMutation({
    mutationFn: async (values: UploadValues) => {
      if (!selectedFile) {
        throw new Error("Please select a PDF or DOCX file")
      }
      return ResumesService.uploadResume({
        body: {
          file: selectedFile,
          title: values.title,
          is_primary: values.is_primary,
        },
      })
    },
    onSuccess: () => {
      showSuccessToast("Resume uploaded and parsed")
      form.reset({ title: "", is_primary: false })
      setSelectedFile(null)
      setFileError(null)
      setOpen(false)
      queryClient.invalidateQueries({ queryKey: ["resumes"] })
    },
    onError: handleError.bind(showErrorToast),
  })

  const handleFileChange = (file: File | null) => {
    setFileError(null)
    if (!file) {
      setSelectedFile(null)
      return
    }
    const lower = file.name.toLowerCase()
    if (!lower.endsWith(".pdf") && !lower.endsWith(".docx")) {
      setFileError("Only PDF and DOCX files are supported")
      setSelectedFile(null)
      return
    }
    if (file.size > MAX_BYTES) {
      setFileError("File must be 10 MB or smaller")
      setSelectedFile(null)
      return
    }
    setSelectedFile(file)
    if (!form.getValues("title")) {
      form.setValue("title", file.name.replace(/\.(pdf|docx)$/i, ""))
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button>
          <Upload className="mr-2 h-4 w-4" />
          Upload Resume
        </Button>
      </DialogTrigger>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Upload Resume</DialogTitle>
          <DialogDescription>
            Upload a PDF or DOCX resume. Text is automatically extracted for
            searching and AI matching.
          </DialogDescription>
        </DialogHeader>

        <Form {...form}>
          <form
            onSubmit={form.handleSubmit((values) => {
              if (!selectedFile) {
                setFileError("Please select a PDF or DOCX file")
                return
              }
              mutation.mutate(values)
            })}
            className="grid gap-4 py-2"
          >
            <div className="space-y-1.5">
              <FormLabel>
                Resume File (PDF / DOCX){" "}
                <span className="text-destructive">*</span>
              </FormLabel>
              <Input
                type="file"
                accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                onChange={(e) => handleFileChange(e.target.files?.[0] ?? null)}
              />
              {fileError && (
                <p className="text-xs text-destructive">{fileError}</p>
              )}
            </div>

            <FormField
              control={form.control}
              name="title"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>
                    Title <span className="text-destructive">*</span>
                  </FormLabel>
                  <FormControl>
                    <Input
                      placeholder="e.g. Backend Engineer Resume"
                      {...field}
                    />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            <FormField
              control={form.control}
              name="is_primary"
              render={({ field }) => (
                <FormItem className="flex flex-row items-center gap-2 space-y-0">
                  <FormControl>
                    <Checkbox
                      checked={field.value}
                      onCheckedChange={(checked) =>
                        field.onChange(Boolean(checked))
                      }
                    />
                  </FormControl>
                  <FormLabel className="font-normal">
                    Set as primary resume
                  </FormLabel>
                </FormItem>
              )}
            />

            <DialogFooter>
              <DialogClose asChild>
                <Button variant="outline" disabled={mutation.isPending}>
                  Cancel
                </Button>
              </DialogClose>
              <LoadingButton type="submit" loading={mutation.isPending}>
                Upload
              </LoadingButton>
            </DialogFooter>
          </form>
        </Form>
      </DialogContent>
    </Dialog>
  )
}
