import { useQuery } from '@tanstack/react-query'

import { ApiError, apiFetch } from '@/api/client'
import type { DeveloperProfile, InterestPage, SkillPage } from '@/api/types'

// Under ['profile'], so delete-data removes them; the `profile` data version refetches them
// (src/app/dataVersions.ts).
export const developerProfileKey = ['profile', 'developer'] as const
export const skillsKey = ['profile', 'skills'] as const
export const interestsKey = ['profile', 'interests'] as const

/** The analyzed profile. A 404 `not_analyzed` means it is still being prepared. */
export function useDeveloperProfile(enabled = true) {
  return useQuery<DeveloperProfile, ApiError>({
    queryKey: developerProfileKey,
    queryFn: ({ signal }) => apiFetch<DeveloperProfile>('/profile', { signal }),
    enabled,
  })
}

/** All detected skills with evidence (a profile has far fewer than one page of 200). */
export function useSkills(enabled = true) {
  return useQuery<SkillPage, ApiError>({
    queryKey: skillsKey,
    queryFn: ({ signal }) => apiFetch<SkillPage>('/profile/skills?page_size=200', { signal }),
    enabled,
  })
}

export function useInterests(enabled = true) {
  return useQuery<InterestPage, ApiError>({
    queryKey: interestsKey,
    queryFn: ({ signal }) => apiFetch<InterestPage>('/profile/interests?page_size=200', { signal }),
    enabled,
  })
}
