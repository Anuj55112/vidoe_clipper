export * from "./useProjects";
export * from "./useProject";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";

export function useCampaigns() {
  const queryClient = useQueryClient();

  const query = useQuery({
    queryKey: ["campaigns"],
    queryFn: () => api.getCampaigns(),
  });

  const uploadMutation = useMutation({
    mutationFn: ({ name, file }: { name: string; file: File }) => api.uploadCampaignBrief(name, file),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["campaigns"] });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id: number) => api.deleteCampaign(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["campaigns"] });
    },
  });

  return {
    ...query,
    uploadBrief: uploadMutation.mutateAsync,
    isUploading: uploadMutation.isPending,
    deleteCampaign: deleteMutation.mutateAsync,
    isDeleting: deleteMutation.isPending,
  };
}

const EMPTY_SETTINGS: Record<string, string> = {};

export function useSettings() {
  const queryClient = useQueryClient();

  const query = useQuery({
    queryKey: ["settings"],
    queryFn: async () => {
      const list = await api.getSettings();
      const dict: Record<string, string> = {};
      list.forEach((s) => {
        dict[s.key] = s.value;
      });
      return dict;
    },
  });

  const updateMutation = useMutation({
    mutationFn: (settings: Record<string, string>) => api.bulkUpdateSettings(settings),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["settings"] });
    },
  });

  return {
    settings: query.data || EMPTY_SETTINGS,
    isLoading: query.isLoading,
    isError: query.isError,
    saveSettings: updateMutation.mutateAsync,
    isSaving: updateMutation.isPending,
  };
}

export function useChannels() {
  const queryClient = useQueryClient();

  const query = useQuery({
    queryKey: ["channels"],
    queryFn: () => api.getChannels(),
  });

  const createMutation = useMutation({
    mutationFn: (data: { platform: string; name: string; credentials_json: string }) => api.createChannel(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["channels"] });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id: number) => api.deleteChannel(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["channels"] });
    },
  });

  return {
    channels: query.data || [],
    isLoading: query.isLoading,
    createChannel: createMutation.mutateAsync,
    isCreating: createMutation.isPending,
    deleteChannel: deleteMutation.mutateAsync,
    isDeleting: deleteMutation.isPending,
  };
}

export function usePublishJobs() {
  const queryClient = useQueryClient();

  const query = useQuery({
    queryKey: ["publishJobs"],
    queryFn: () => api.getPublishJobs(),
    refetchInterval: 4000,
  });

  const createMutation = useMutation({
    mutationFn: (data: { clip_id: number; channel_id: number; scheduled_time?: string | null }) => api.createPublishJob(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["publishJobs"] });
    },
  });

  const publishNowMutation = useMutation({
    mutationFn: (id: number) => api.publishNow(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["publishJobs"] });
    },
  });

  const rescheduleMutation = useMutation({
    mutationFn: ({ id, scheduled_time }: { id: number; scheduled_time: string }) => api.rescheduleJob(id, scheduled_time),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["publishJobs"] });
    },
  });

  const cancelMutation = useMutation({
    mutationFn: (id: number) => api.cancelJob(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["publishJobs"] });
    },
  });

  const syncAnalyticsMutation = useMutation({
    mutationFn: (id: number) => api.syncAnalytics(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["publishJobs"] });
    },
  });

  return {
    jobs: query.data || [],
    isLoading: query.isLoading,
    createJob: createMutation.mutateAsync,
    publishNow: publishNowMutation.mutateAsync,
    isPublishingNow: publishNowMutation.isPending,
    rescheduleJob: rescheduleMutation.mutateAsync,
    isRescheduling: rescheduleMutation.isPending,
    cancelJob: cancelMutation.mutateAsync,
    isCancelling: cancelMutation.isPending,
    syncAnalytics: syncAnalyticsMutation.mutateAsync,
    isSyncing: syncAnalyticsMutation.isPending,
  };
}

export function useHealth() {
  return useQuery({
    queryKey: ["health"],
    queryFn: () => api.getHealth(),
    refetchInterval: 5000,
  });
}
