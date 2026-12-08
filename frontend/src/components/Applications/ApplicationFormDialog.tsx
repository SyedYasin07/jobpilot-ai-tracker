import { zodResolver } from "@hookform/resolvers/zod"
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { useEffect } from "react"
import { useForm } from "react-hook-form"
import { z } from "zod"

import {
  type ApplicationStatus,
  ApplicationsService,
  CompaniesService,
  type JobApplicationPublic,
  TagsService,
} from "@/client"
import {
  APPLICATION_STATUSES,
  toDateInputValue,
} from "@/components/Applications/constants"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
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
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { Textarea } from "@/components/ui/textarea"
import useCustomToast from "@/hooks/useCustomToast"
import { handleError } from "@/utils"

const applicationSchema = z
  .object({
    title: z.string().trim().min(1, "Job title is required").max(255),
    company_name: z.string().trim().min(1, "Company name is required").max(255),
    url: z
      .string()
      .trim()
      .refine(
        (val) => !val || /^https?:\/\/.+/i.test(val),
        "URL must start with http:// or https://",
      ),
    location: z.string().max(255),
    salary_min: z
      .string()
      .refine((v) => !v || (/^\d+$/.test(v) && Number(v) >= 0), "Invalid min"),
    salary_max: z
      .string()
      .refine((v) => !v || (/^\d+$/.test(v) && Number(v) >= 0), "Invalid max"),
    salary_currency: z.string().trim().min(1).max(10),
    status: z.enum(["wishlist", "applied", "interview", "offer", "rejected"]),
    applied_at: z.string(),
    deadline: z.string(),
    job_description: z.string(),
    notes: z.string(),
    tag_ids: z.array(z.string()),
  })
  .refine(
    (data) => {
      if (!data.salary_min || !data.salary_max) return true
      return Number(data.salary_max) >= Number(data.salary_min)
    },
    {
      message: "Max salary must be greater than or equal to min salary",
      path: ["salary_max"],
    },
  )

type FormValues = z.infer<typeof applicationSchema>

interface ApplicationFormDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  application?: JobApplicationPublic | null
  defaultStatus?: ApplicationStatus
}

export function ApplicationFormDialog({
  open,
  onOpenChange,
  application,
  defaultStatus = "wishlist",
}: ApplicationFormDialogProps) {
  const isEditing = Boolean(application)
  const queryClient = useQueryClient()
  const { showSuccessToast, showErrorToast } = useCustomToast()

  const { data: tagsRes } = useQuery({
    queryKey: ["tags"],
    queryFn: async () => (await TagsService.readTags()).data,
    enabled: open,
  })

  const { data: companiesRes } = useQuery({
    queryKey: ["companies"],
    queryFn: async () => (await CompaniesService.readCompanies()).data,
    enabled: open,
  })

  const form = useForm<FormValues>({
    resolver: zodResolver(applicationSchema),
    mode: "onBlur",
    defaultValues: {
      title: "",
      company_name: "",
      url: "",
      location: "",
      salary_min: "",
      salary_max: "",
      salary_currency: "USD",
      status: defaultStatus,
      applied_at: "",
      deadline: "",
      job_description: "",
      notes: "",
      tag_ids: [],
    },
  })

  useEffect(() => {
    if (!open) return
    if (application) {
      form.reset({
        title: application.title,
        company_name: application.company?.name ?? "",
        url: application.url ?? "",
        location: application.location ?? "",
        salary_min:
          application.salary_min != null ? String(application.salary_min) : "",
        salary_max:
          application.salary_max != null ? String(application.salary_max) : "",
        salary_currency: application.salary_currency ?? "USD",
        status: application.status ?? "wishlist",
        applied_at: toDateInputValue(application.applied_at),
        deadline: toDateInputValue(application.deadline),
        job_description: application.job_description ?? "",
        notes: application.notes ?? "",
        tag_ids: (application.tags ?? []).map((t) => t.id),
      })
    } else {
      form.reset({
        title: "",
        company_name: "",
        url: "",
        location: "",
        salary_min: "",
        salary_max: "",
        salary_currency: "USD",
        status: defaultStatus,
        applied_at: "",
        deadline: "",
        job_description: "",
        notes: "",
        tag_ids: [],
      })
    }
  }, [open, application, defaultStatus, form])

  const mutation = useMutation({
    mutationFn: async (values: FormValues) => {
      const payload = {
        title: values.title.trim(),
        company_name: values.company_name.trim(),
        url: values.url.trim() || null,
        location: values.location.trim() || null,
        salary_min: values.salary_min ? Number(values.salary_min) : null,
        salary_max: values.salary_max ? Number(values.salary_max) : null,
        salary_currency: values.salary_currency.trim() || "USD",
        status: values.status,
        applied_at: values.applied_at
          ? new Date(`${values.applied_at}T00:00:00Z`).toISOString()
          : null,
        deadline: values.deadline
          ? new Date(`${values.deadline}T00:00:00Z`).toISOString()
          : null,
        job_description: values.job_description.trim() || null,
        notes: values.notes.trim() || null,
        tag_ids: values.tag_ids,
      }

      if (application) {
        return ApplicationsService.updateApplication({
          path: { id: application.id },
          body: payload,
        })
      }
      return ApplicationsService.createApplication({ body: payload })
    },
    onSuccess: () => {
      showSuccessToast(
        isEditing ? "Application updated" : "Application created",
      )
      queryClient.invalidateQueries({ queryKey: ["applications"] })
      queryClient.invalidateQueries({ queryKey: ["companies"] })
      if (application) {
        queryClient.invalidateQueries({
          queryKey: ["application", application.id],
        })
      }
      onOpenChange(false)
    },
    onError: handleError.bind(showErrorToast),
  })

  const toggleTag = (tagId: string, current: string[]) => {
    return current.includes(tagId)
      ? current.filter((id) => id !== tagId)
      : [...current, tagId]
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90vh] overflow-y-auto sm:max-w-2xl">
        <DialogHeader>
          <DialogTitle>
            {isEditing ? "Edit Job Application" : "New Job Application"}
          </DialogTitle>
          <DialogDescription>
            {isEditing
              ? "Update application details, stage, and notes."
              : "Track a new role in your job pipeline."}
          </DialogDescription>
        </DialogHeader>

        <Form {...form}>
          <form
            onSubmit={form.handleSubmit((v) => mutation.mutate(v))}
            className="grid gap-4 py-2"
          >
            <div className="grid gap-4 sm:grid-cols-2">
              <FormField
                control={form.control}
                name="title"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>
                      Job Title <span className="text-destructive">*</span>
                    </FormLabel>
                    <FormControl>
                      <Input
                        placeholder="e.g. Senior Backend Engineer"
                        {...field}
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="company_name"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>
                      Company <span className="text-destructive">*</span>
                    </FormLabel>
                    <FormControl>
                      <div>
                        <Input
                          list="company-suggestions"
                          placeholder="e.g. Acme Corp"
                          {...field}
                        />
                        <datalist id="company-suggestions">
                          {(companiesRes?.data ?? []).map((c) => (
                            <option key={c.id} value={c.name} />
                          ))}
                        </datalist>
                      </div>
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
            </div>

            <div className="grid gap-4 sm:grid-cols-3">
              <FormField
                control={form.control}
                name="status"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Status</FormLabel>
                    <Select onValueChange={field.onChange} value={field.value}>
                      <FormControl>
                        <SelectTrigger className="w-full">
                          <SelectValue placeholder="Select status" />
                        </SelectTrigger>
                      </FormControl>
                      <SelectContent>
                        {APPLICATION_STATUSES.map((s) => (
                          <SelectItem key={s.value} value={s.value}>
                            {s.label}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="location"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Location</FormLabel>
                    <FormControl>
                      <Input placeholder="Remote / NYC" {...field} />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="url"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Job Posting URL</FormLabel>
                    <FormControl>
                      <Input placeholder="https://..." {...field} />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
            </div>

            <div className="grid gap-4 sm:grid-cols-3">
              <FormField
                control={form.control}
                name="salary_min"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Salary Min</FormLabel>
                    <FormControl>
                      <Input
                        type="number"
                        min={0}
                        placeholder="120000"
                        {...field}
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="salary_max"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Salary Max</FormLabel>
                    <FormControl>
                      <Input
                        type="number"
                        min={0}
                        placeholder="160000"
                        {...field}
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="salary_currency"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Currency</FormLabel>
                    <FormControl>
                      <Input placeholder="USD" maxLength={10} {...field} />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <FormField
                control={form.control}
                name="applied_at"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Applied Date</FormLabel>
                    <FormControl>
                      <Input type="date" {...field} />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="deadline"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Deadline</FormLabel>
                    <FormControl>
                      <Input type="date" {...field} />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
            </div>

            {(tagsRes?.data ?? []).length > 0 && (
              <FormField
                control={form.control}
                name="tag_ids"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Tags</FormLabel>
                    <div className="flex flex-wrap gap-2">
                      {tagsRes?.data.map((tag) => {
                        const selected = field.value.includes(tag.id)
                        return (
                          <button
                            key={tag.id}
                            type="button"
                            onClick={() =>
                              field.onChange(toggleTag(tag.id, field.value))
                            }
                            className="focus:outline-none"
                          >
                            <Badge
                              variant={selected ? "default" : "outline"}
                              style={
                                selected
                                  ? {
                                      backgroundColor: tag.color,
                                      borderColor: tag.color,
                                    }
                                  : { borderColor: tag.color, color: tag.color }
                              }
                            >
                              {tag.name}
                            </Badge>
                          </button>
                        )
                      })}
                    </div>
                  </FormItem>
                )}
              />
            )}

            <FormField
              control={form.control}
              name="job_description"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Job Description</FormLabel>
                  <FormControl>
                    <Textarea
                      rows={4}
                      placeholder="Paste the job description here (used for AI match & cover letters later)..."
                      {...field}
                    />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            <FormField
              control={form.control}
              name="notes"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Notes</FormLabel>
                  <FormControl>
                    <Textarea
                      rows={2}
                      placeholder="Referrals, recruiter contact, interview prep..."
                      {...field}
                    />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            <DialogFooter className="pt-2">
              <DialogClose asChild>
                <Button
                  type="button"
                  variant="outline"
                  disabled={mutation.isPending}
                >
                  Cancel
                </Button>
              </DialogClose>
              <LoadingButton type="submit" loading={mutation.isPending}>
                {isEditing ? "Save Changes" : "Create Application"}
              </LoadingButton>
            </DialogFooter>
          </form>
        </Form>
      </DialogContent>
    </Dialog>
  )
}
