import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { ApiError, apiFetch } from '@/api/client'
import type { CatalogEntry, CatalogSkill, DeveloperProfile, LearningGoals } from '@/api/types'
import { patchQuery } from '@/app/patchQuery'

import { developerProfileKey } from './api'

export const MAX_GOALS = 3

/** Every skill a user can name. A fixed list, so it is fetched once per visit. */
export function useSkillCatalog() {
  return useQuery<CatalogSkill[], ApiError>({
    queryKey: ['skill-catalog'],
    queryFn: ({ signal }) => apiFetch<CatalogSkill[]>('/skills', { signal }),
    staleTime: Infinity,
  })
}

/** Replaces the skills the user wants to learn. */
export function useSaveGoals() {
  const queryClient = useQueryClient()
  return useMutation<LearningGoals, ApiError, readonly CatalogEntry[]>({
    mutationFn: (goals) =>
      apiFetch<LearningGoals>('/profile/goals', {
        method: 'PUT',
        json: { skills: goals.map((goal) => goal.slug) },
      }),
    onSuccess: async (_data, goals) => {
      const interrupted = await patchQuery<DeveloperProfile>(
        queryClient,
        developerProfileKey,
        (profile) => ({ ...profile, learning_goals: [...goals] }),
      )
      if (interrupted) void queryClient.invalidateQueries({ queryKey: developerProfileKey })
      // The save started a discovery (or a generation): their statuses follow it.
      void queryClient.invalidateQueries({ queryKey: ['jobs'] })
    },
  })
}
