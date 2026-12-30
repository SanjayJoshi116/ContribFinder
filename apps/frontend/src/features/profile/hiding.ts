import { useIsMutating, useMutation, useQueryClient } from '@tanstack/react-query'

import { ApiError, apiFetch } from '@/api/client'
import type { CatalogEntry, DeveloperProfile, HiddenEntries } from '@/api/types'
import { patchQuery } from '@/app/patchQuery'
import { syncStatusKey } from '@/features/sync/api'

import { developerProfileKey, useDeveloperProfile, useSkills } from './api'

export type EntryKind = 'skills' | 'interests'

interface HiddenChange {
  kind: EntryKind
  entry: CatalogEntry
  hide: boolean
}

const hideMutationKey = ['profile-hide'] as const
const slugs = (entries: readonly CatalogEntry[]) => entries.map((entry) => entry.slug)

/** Without the hidden ones: stored rows still hold a newly hidden entry until the analysis
 * ends. */
export const withoutHidden = <T>(
  items: readonly T[],
  hidden: readonly CatalogEntry[],
  entryOf: (item: T) => { slug: string },
) => items.filter((item) => !hidden.some(({ slug }) => slug === entryOf(item).slug))

/** The developer's skills without the hidden ones, for lists that offer them as a choice. */
export function useShownSkills() {
  const skills = useSkills()
  const profile = useDeveloperProfile()
  return withoutHidden(
    skills.data?.results ?? [],
    profile.data?.hidden_skills ?? [],
    ({ skill }) => skill,
  )
}

/** Hides one skill or interest, or shows it again: at once on the page, then in the background
 * for the searches and recommendations. */
export function useHideEntry() {
  const queryClient = useQueryClient()
  const apply = ({ kind, entry, hide }: HiddenChange) =>
    patchQuery<DeveloperProfile>(queryClient, developerProfileKey, (profile) => {
      const field = `hidden_${kind}` as const
      const others = profile[field].filter(({ slug }) => slug !== entry.slug)
      const hidden = hide ? [...others, entry] : others
      return { ...profile, [field]: hidden.sort((a, b) => a.name.localeCompare(b.name)) }
    })
  const mutation = useMutation<HiddenEntries, ApiError, HiddenChange, boolean>({
    mutationKey: hideMutationKey,
    // The complete set, with the change `onMutate` made.
    mutationFn: () => {
      const profile = queryClient.getQueryData<DeveloperProfile>(developerProfileKey)
      return apiFetch<HiddenEntries>('/profile/hidden', {
        method: 'PUT',
        json: {
          skills: slugs(profile?.hidden_skills ?? []),
          interests: slugs(profile?.hidden_interests ?? []),
        },
      })
    },
    onMutate: apply,
    onSuccess: async (_data, change, interruptedBefore) => {
      const interrupted = await apply(change)
      if (interrupted || interruptedBefore) {
        void queryClient.invalidateQueries({ queryKey: developerProfileKey })
      }
      // The save started an analysis: the status follows it to its end.
      void queryClient.invalidateQueries({ queryKey: syncStatusKey })
    },
    onError: async (_error, change) => {
      await apply({ ...change, hide: !change.hide })
      void queryClient.invalidateQueries({ queryKey: developerProfileKey })
    },
  })
  // Each request sends the complete set, so the page makes one at a time.
  return { ...mutation, isBusy: useIsMutating({ mutationKey: hideMutationKey }) > 0 }
}
