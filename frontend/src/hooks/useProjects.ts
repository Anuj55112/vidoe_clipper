import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";

export function useProjects() {
  const queryClient = useQueryClient();

  const query = useQuery({
    queryKey: ["projects"],
    queryFn: () => api.getProjects(),
    refetchInterval: 3000, // Background refresh
  });

  const createMutation = useMutation({
    mutationFn: (data: { name: string; source_type: string; source_path_or_url: string; campaign_id?: number | null }) =>
      api.createProject(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["projects"] });
    },
  });

  const uploadMutation = useMutation({
    mutationFn: ({ name, file }: { name: string; file: File }) => api.uploadVideo(name, file),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["projects"] });
    },
  });

  const generateMutation = useMutation({
    mutationFn: ({ id, campaign_id }: { id: number; campaign_id?: number | null }) =>
      api.generateProjectClips(id, campaign_id),
    onSuccess: (_, { id }) => {
      queryClient.invalidateQueries({ queryKey: ["projects"] });
      queryClient.invalidateQueries({ queryKey: ["project", id] });
      queryClient.invalidateQueries({ queryKey: ["queue", id] });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id: number) => api.deleteProject(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["projects"] });
    },
  });

  return {
    ...query,
    createProject: createMutation.mutateAsync,
    isCreating: createMutation.isPending,
    uploadVideo: uploadMutation.mutateAsync,
    isUploading: uploadMutation.isPending,
    generateClips: generateMutation.mutateAsync,
    isGenerating: generateMutation.isPending,
    deleteProject: deleteMutation.mutateAsync,
    isDeleting: deleteMutation.isPending,
  };
}
