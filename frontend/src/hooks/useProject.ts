import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { Clip, ClipRerenderRequest } from "@/types";

export function useProject(id: number) {
  const queryClient = useQueryClient();

  const projectQuery = useQuery({
    queryKey: ["project", id],
    queryFn: () => api.getProject(id),
    enabled: !!id && !isNaN(id),
    refetchInterval: 3000,
  });

  const queueQuery = useQuery({
    queryKey: ["queue", id],
    queryFn: () => api.getProjectQueue(id),
    enabled: !!id && !isNaN(id),
    refetchInterval: (query) => {
      const data = query.state.data;
      if (data && (data.status === "pending" || data.status === "processing")) {
        return 2000;
      }
      return false;
    },
  });

  const updateClipMutation = useMutation({
    mutationFn: ({ clipId, data }: { clipId: number; data: Partial<Clip> }) => api.updateClip(clipId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["project", id] });
    },
  });

  const rerenderClipMutation = useMutation({
    mutationFn: ({ clipId, req }: { clipId: number; req: ClipRerenderRequest }) => api.rerenderClip(clipId, req),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["project", id] });
    },
  });

  const generateCopywriterMutation = useMutation({
    mutationFn: (clipId: number) => api.generateAICopywriter(clipId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["project", id] });
    },
  });

  return {
    project: projectQuery.data,
    isLoading: projectQuery.isLoading,
    isError: projectQuery.isError,
    refetch: projectQuery.refetch,
    queue: queueQuery.data,
    updateClip: updateClipMutation.mutateAsync,
    isUpdatingClip: updateClipMutation.isPending,
    rerenderClip: rerenderClipMutation.mutateAsync,
    isRerendering: rerenderClipMutation.isPending,
    generateCopywriter: generateCopywriterMutation.mutateAsync,
    isGeneratingCopy: generateCopywriterMutation.isPending,
  };
}
