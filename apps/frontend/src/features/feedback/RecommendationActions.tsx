import { useMutationState } from '@tanstack/react-query'
import { Bookmark, BookmarkCheck, EyeOff } from 'lucide-react'
import { type ReactNode, useEffect, useEffectEvent, useState } from 'react'

import type { KeywordSearchResult, Recommendation } from '@/api/types'
import { Button } from '@/components/ui/button'

import {
  type DismissVariables,
  dismissMutationKey,
  useDismiss,
  useDismissReason,
  useDismissResult,
  useRestore,
  useSave,
  useSaveResult,
  useUnsave,
} from './api'
import { DISMISS_REASON_TEXT, DISMISS_REASONS, FAILED_TEXT } from './messages'
import { usePageVisit } from './visit'

/** Inline text for a failed action, next to its control. */
export function Failed({ children }: { children: ReactNode }) {
  return (
    <span role="status" className="text-destructive text-xs">
      {children}
    </span>
  )
}

export interface DismissedProject {
  repositoryId: number
  name: string
}

/** The look of Save; the request is the caller's. */
function SaveToggle({
  saved,
  pending,
  failed,
  onToggle,
}: {
  saved: boolean
  pending: boolean
  failed: 'save' | 'unsave' | null
  onToggle: () => void
}) {
  return (
    <>
      <Button
        variant="outline"
        size="sm"
        aria-pressed={saved}
        // One request at a time: overlapping save and unsave of one card have no order.
        disabled={pending}
        onClick={onToggle}
      >
        {saved ? <BookmarkCheck aria-hidden="true" /> : <Bookmark aria-hidden="true" />}
        {saved ? 'Saved' : 'Save'}
      </Button>
      {failed && <Failed>{FAILED_TEXT[failed]}</Failed>}
    </>
  )
}

export function SaveButton({ recommendation }: { recommendation: Recommendation }) {
  const save = useSave()
  const unsave = useUnsave()
  const { saved } = recommendation
  return (
    <SaveToggle
      saved={saved}
      pending={save.isPending || unsave.isPending}
      failed={save.isError ? 'save' : unsave.isError ? 'unsave' : null}
      onToggle={() => {
        save.reset()
        unsave.reset()
        ;(saved ? unsave : save).mutate({
          id: recommendation.id,
          repositoryId: recommendation.repository_id,
        })
      }}
    />
  )
}

/** Save and Dismiss for a search result. */
export function ResultActions({
  result,
  onDismissed,
}: {
  result: KeywordSearchResult
  onDismissed: (project: DismissedProject) => void
}) {
  const save = useSaveResult()
  const dismiss = useDismissResult()
  const { repository_id: repositoryId, saved } = result
  const pending = save.isPending || dismiss.isPending
  return (
    <>
      <SaveToggle
        saved={saved}
        pending={pending}
        failed={save.isError ? (save.variables.saved ? 'save' : 'unsave') : null}
        onToggle={() => save.mutate({ repositoryId, saved: !saved })}
      />
      <DismissControl
        pending={pending}
        failed={dismiss.isError}
        // mutateAsync: the card is gone by the time the dismissal is done.
        onDismiss={() =>
          void dismiss
            .mutateAsync(repositoryId)
            .then(() => onDismissed({ repositoryId, name: result.repository.full_name }))
            .catch(() => undefined)
        }
      />
    </>
  )
}

export function DismissButton({
  recommendation,
  onDismissed,
}: {
  recommendation: Recommendation
  onDismissed: (project: DismissedProject) => void
}) {
  const dismiss = useDismiss()
  const visit = usePageVisit()
  // A failed dismissal brings the card back as a new component, so the error is read from the
  // latest dismissal of this recommendation in the mutation cache, not from `dismiss`. Only
  // from this page visit: a failed mutation stays cached, and its text must not follow the
  // recommendation to its detail page or to a later visit of the list.
  const statuses = useMutationState({
    filters: {
      mutationKey: dismissMutationKey,
      predicate: (m) => {
        const variables = m.state.variables as DismissVariables | undefined
        return variables?.id === recommendation.id && (variables.visit ?? '') === visit
      },
    },
    select: (m) => m.state.status,
  })
  // The card holding these buttons is removed optimistically, and mutate()'s per-call
  // callbacks are skipped once the component unmounts; the mutateAsync promise still settles.
  const run = () =>
    dismiss
      .mutateAsync({ id: recommendation.id, visit })
      .then(() =>
        onDismissed({
          repositoryId: recommendation.repository_id,
          name: recommendation.repository.full_name,
        }),
      )
      .catch(() => {
        // useDismiss rolls the card back on error.
      })
  return (
    <DismissControl
      pending={dismiss.isPending}
      failed={statuses.at(-1) === 'error'}
      onDismiss={() => void run()}
    />
  )
}

/** The look of Dismiss; the request is the caller's. */
function DismissControl({
  pending,
  failed,
  onDismiss,
}: {
  pending: boolean
  failed: boolean
  onDismiss: () => void
}) {
  return (
    <span className="inline-flex items-center">
      <Button variant="ghost" size="sm" disabled={pending} onClick={onDismiss}>
        <EyeOff aria-hidden="true" />
        Dismiss
      </Button>
      {failed && <Failed>{FAILED_TEXT.dismiss}</Failed>}
    </span>
  )
}

export const UNDO_TIMEOUT_MS = 10_000
const undoDeadline = () => Date.now() + UNDO_TIMEOUT_MS

/** "Hidden … Undo" notice shown for a few seconds after a dismissal; it also asks why, which is
 * optional and can be answered later on the saved page. Keyed by the project, so each dismissal
 * starts with fresh state. A request in flight keeps it open; a failed one keeps it 10 s from the
 * failure, so its result is always seen. */
export function DismissUndo({
  project,
  onClose,
}: {
  project: DismissedProject
  onClose: () => void
}) {
  const restore = useRestore()
  const explain = useDismissReason()
  const pending = restore.isPending || explain.isPending
  const onError = () => setDeadline(undoDeadline())
  // The window runs from the dismissal (this mount): a new onClose (the list re-renders on
  // every filter or page change) must not restart it.
  const [deadline, setDeadline] = useState(undoDeadline)
  const close = useEffectEvent(onClose)
  useEffect(() => {
    if (pending) return
    const timer = setTimeout(() => close(), Math.max(0, deadline - Date.now()))
    return () => clearTimeout(timer)
  }, [deadline, pending])

  return (
    <div role="status" className="flex flex-wrap items-center gap-3 rounded-md border p-3 text-sm">
      <span>Hidden {project.name}. It won&apos;t be recommended again unless you restore it.</span>
      <Button
        variant="outline"
        size="sm"
        disabled={pending}
        onClick={() => restore.mutate(project.repositoryId, { onSuccess: onClose, onError })}
      >
        Undo
      </Button>
      {restore.isError && <Failed>{FAILED_TEXT.undo}</Failed>}
      <div
        role="group"
        aria-label="Why did you hide it? (optional)"
        className="flex basis-full flex-wrap items-center gap-1"
      >
        <span aria-hidden="true">Why? (optional)</span>
        {DISMISS_REASONS.map((reason) => (
          <Button
            key={reason}
            variant="ghost"
            size="sm"
            className="aria-pressed:bg-secondary"
            aria-pressed={!explain.isError && explain.variables?.reason === reason}
            disabled={pending}
            onClick={() =>
              explain.mutate({ repositoryId: project.repositoryId, reason }, { onError })
            }
          >
            {DISMISS_REASON_TEXT[reason]}
          </Button>
        ))}
        {explain.isError && <Failed>{FAILED_TEXT.reason}</Failed>}
      </div>
    </div>
  )
}
