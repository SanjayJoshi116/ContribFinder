import type { UseMutationResult } from '@tanstack/react-query'
import { type ReactNode, useState } from 'react'

import { Button } from '@/components/ui/button'

interface Choosable {
  id: number
  full_name: string
  counts_for_profile: boolean
}

/** A list whose projects the user can leave out of their profile: a draft, saved as a whole. */
export function ChoiceList<T extends Choosable>({
  items,
  isChoosable = () => true,
  save,
  listName,
  chooseLabel,
  hint,
  children,
}: {
  items: readonly T[]
  isChoosable?: (item: T) => boolean
  save: UseMutationResult<unknown, Error, number[]>
  listName: string
  chooseLabel: string
  hint: string
  children: (item: T) => ReactNode
}) {
  // While choosing: the ids left out in the draft.
  const [draft, setDraft] = useState<ReadonlySet<number> | null>(null)
  const [hasChosen, setHasChosen] = useState(false)
  const own = items.filter(isChoosable)
  const changed = own.filter((item) => draft?.has(item.id) === item.counts_for_profile)

  const open = () => {
    save.reset()
    setHasChosen(true)
    setDraft(new Set(own.filter((item) => !item.counts_for_profile).map((item) => item.id)))
  }
  const toggle = (id: number) => {
    const next = new Set(draft)
    if (!next.delete(id)) next.add(id)
    setDraft(next)
  }

  return (
    <div className="space-y-3">
      {draft ? (
        <div role="group" aria-label={chooseLabel} className="space-y-2">
          <p className="text-muted-foreground text-sm">{hint}</p>
          <div className="flex flex-wrap items-center gap-2">
            <Button
              size="sm"
              disabled={changed.length === 0 || save.isPending}
              onClick={() =>
                save.mutate(
                  own.filter((item) => draft.has(item.id)).map((item) => item.id),
                  { onSuccess: () => setDraft(null) },
                )
              }
            >
              Save
            </Button>
            <Button
              variant="outline"
              size="sm"
              disabled={save.isPending}
              onClick={() => setDraft(null)}
            >
              Cancel
            </Button>
            {save.isError && (
              <span role="alert" className="text-destructive text-sm">
                Could not save your choice. Please try again.
              </span>
            )}
          </div>
        </div>
      ) : (
        own.length > 0 && (
          // Focus returns here after Save and Cancel, never on the first render.
          <Button variant="outline" size="sm" autoFocus={hasChosen} onClick={open}>
            {chooseLabel}
          </Button>
        )
      )}
      <ul className="divide-y rounded-lg border" aria-label={listName}>
        {items.map((item) => (
          <li key={item.id} className="flex gap-3 p-4">
            {draft && isChoosable(item) && (
              <input
                type="checkbox"
                className="mt-1 size-4 shrink-0"
                aria-label={`Count ${item.full_name} for my profile`}
                autoFocus={item.id === own[0]?.id}
                checked={!draft.has(item.id)}
                disabled={save.isPending}
                onChange={() => toggle(item.id)}
              />
            )}
            <div className="min-w-0 space-y-1">{children(item)}</div>
          </li>
        ))}
      </ul>
    </div>
  )
}

export function Badge({ children }: { children: string }) {
  return (
    <span className="text-muted-foreground rounded border px-1.5 py-0.5 text-xs">{children}</span>
  )
}

export const LEFT_OUT = 'left out of your profile'
