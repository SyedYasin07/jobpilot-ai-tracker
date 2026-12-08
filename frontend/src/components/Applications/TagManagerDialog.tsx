import { zodResolver } from "@hookform/resolvers/zod"
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { Plus, Tags, Trash2 } from "lucide-react"
import { useState } from "react"
import { useForm } from "react-hook-form"
import { z } from "zod"

import { TagsService } from "@/client"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogDescription,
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

const PRESET_COLORS = [
  "#6366f1",
  "#3b82f6",
  "#10b981",
  "#f59e0b",
  "#ef4444",
  "#ec4899",
  "#8b5cf6",
]

const tagSchema = z.object({
  name: z.string().trim().min(1, "Tag name is required").max(64),
  color: z.string().min(4).max(32),
})

type TagFormValues = z.infer<typeof tagSchema>

export function TagManagerDialog() {
  const [open, setOpen] = useState(false)
  const queryClient = useQueryClient()
  const { showSuccessToast, showErrorToast } = useCustomToast()

  const { data: tagsRes } = useQuery({
    queryKey: ["tags"],
    queryFn: async () => (await TagsService.readTags()).data,
    enabled: open,
  })

  const form = useForm<TagFormValues>({
    resolver: zodResolver(tagSchema),
    defaultValues: { name: "", color: PRESET_COLORS[0] },
  })

  const createMutation = useMutation({
    mutationFn: (values: TagFormValues) =>
      TagsService.createTag({ body: values }),
    onSuccess: () => {
      showSuccessToast("Tag created")
      form.reset({ name: "", color: PRESET_COLORS[0] })
      queryClient.invalidateQueries({ queryKey: ["tags"] })
    },
    onError: handleError.bind(showErrorToast),
  })

  const deleteMutation = useMutation({
    mutationFn: (id: string) => TagsService.deleteTag({ path: { id } }),
    onSuccess: () => {
      showSuccessToast("Tag deleted")
      queryClient.invalidateQueries({ queryKey: ["tags"] })
      queryClient.invalidateQueries({ queryKey: ["applications"] })
    },
    onError: handleError.bind(showErrorToast),
  })

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button variant="outline" size="sm">
          <Tags className="mr-2 h-4 w-4" />
          Manage Tags
        </Button>
      </DialogTrigger>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Manage Tags</DialogTitle>
          <DialogDescription>
            Create labels to categorize and filter your job applications.
          </DialogDescription>
        </DialogHeader>

        <Form {...form}>
          <form
            onSubmit={form.handleSubmit((v) => createMutation.mutate(v))}
            className="flex flex-col gap-3"
          >
            <div className="flex gap-2">
              <FormField
                control={form.control}
                name="name"
                render={({ field }) => (
                  <FormItem className="flex-1">
                    <FormLabel className="sr-only">Tag Name</FormLabel>
                    <FormControl>
                      <Input
                        placeholder="e.g. Remote, Urgent, Tier-1"
                        {...field}
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
              <LoadingButton type="submit" loading={createMutation.isPending}>
                <Plus className="mr-1 h-4 w-4" />
                Add
              </LoadingButton>
            </div>
            <FormField
              control={form.control}
              name="color"
              render={({ field }) => (
                <FormItem>
                  <FormLabel className="text-xs text-muted-foreground">
                    Color
                  </FormLabel>
                  <div className="flex items-center gap-2">
                    {PRESET_COLORS.map((hex) => (
                      <button
                        key={hex}
                        type="button"
                        onClick={() => field.onChange(hex)}
                        className={`h-6 w-6 rounded-full border-2 transition-transform ${
                          field.value === hex
                            ? "scale-110 border-foreground"
                            : "border-transparent"
                        }`}
                        style={{ backgroundColor: hex }}
                        aria-label={`Select color ${hex}`}
                      />
                    ))}
                  </div>
                </FormItem>
              )}
            />
          </form>
        </Form>

        <div className="mt-2 max-h-56 space-y-2 overflow-y-auto">
          {(tagsRes?.data ?? []).length === 0 ? (
            <p className="py-4 text-center text-sm text-muted-foreground">
              No tags created yet.
            </p>
          ) : (
            tagsRes?.data.map((tag) => (
              <div
                key={tag.id}
                className="flex items-center justify-between rounded-md border px-3 py-2"
              >
                <Badge
                  variant="outline"
                  style={{
                    borderColor: tag.color,
                    color: tag.color,
                  }}
                >
                  {tag.name}
                </Badge>
                <Button
                  variant="ghost"
                  size="icon-sm"
                  onClick={() => deleteMutation.mutate(tag.id)}
                  disabled={deleteMutation.isPending}
                  aria-label={`Delete tag ${tag.name}`}
                >
                  <Trash2 className="h-4 w-4 text-destructive" />
                </Button>
              </div>
            ))
          )}
        </div>
      </DialogContent>
    </Dialog>
  )
}
