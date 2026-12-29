import { type MouseEvent, type ReactNode, useEffect, useRef } from 'react'

import type { CatalogEntry } from '@/api/types'
import { Button } from '@/components/ui/button'
import { Failed } from '@/features/feedback/RecommendationActions'

import { type EntryKind, useHideEntry } from './hiding'

export interface Hiding {
  /** For the opened entry. */
  button: (entry: CatalogEntry) => ReactNode
  /** Next to the entry: one that comes back after a failure is closed. */
  failure: (entry: CatalogEntry) => ReactNode
}

/** A section's entries, each of which can be hidden, and below them the hidden ones. */
export function HideableEntries({
  kind,
  hidden,
  children,
}: {
  kind: EntryKind
  hidden: readonly CatalogEntry[]
  children: (hiding: Hiding) => ReactNode
}) {
  // Here and not in the entry, which leaves the page while its request runs.
  const { mutate, isBusy, isError, variables } = useHideEntry()
  const container = useRef<HTMLDivElement>(null)
  const neighbour = useRef<HTMLElement | null>(null)
  const clicked = useRef(false)

  useEffect(() => {
    // Only after a click here. Not `isPending`: a fast answer can end the request in this render.
    if (!clicked.current) return
    clicked.current = false
    // The entry that had the focus is gone: go on at the one next to it.
    if (document.activeElement !== document.body) return
    const target = neighbour.current?.isConnected ? neighbour.current : container.current
    target?.focus({ preventScroll: true })
  }, [hidden])

  const change = (event: MouseEvent, entry: CatalogEntry, hide: boolean) => {
    const item = event.currentTarget.closest('li')
    const next = item?.nextElementSibling ?? item?.previousElementSibling
    neighbour.current = next?.querySelector('summary') ?? null
    clicked.current = true
    mutate({ kind, entry, hide })
  }
  const failure = (entry: CatalogEntry, hide: boolean) =>
    isError &&
    variables.entry.slug === entry.slug &&
    variables.hide === hide && (
      <Failed>
        {hide ? `Couldn't hide ${entry.name}.` : `Couldn't show ${entry.name} again.`}
      </Failed>
    )

  return (
    <div
      ref={container}
      tabIndex={-1}
      role="group"
      aria-labelledby={`${kind}-heading`}
      className="space-y-5 outline-none"
    >
      {children({
        button: (entry) => (
          <Button
            variant="outline"
            size="sm"
            aria-label={`Hide ${entry.name} from your profile`}
            disabled={isBusy}
            onClick={(event) => change(event, entry, true)}
          >
            Hide from your profile
          </Button>
        ),
        failure: (entry) => failure(entry, true),
      })}
      {hidden.length > 0 && (
        <div className="space-y-1">
          <h3 id={`hidden-${kind}`} className="text-muted-foreground text-sm font-medium">
            Hidden {kind}
          </h3>
          <p className="text-muted-foreground text-xs">
            Not used for your searches and recommendations.
          </p>
          <ul className="space-y-1" aria-labelledby={`hidden-${kind}`}>
            {hidden.map((entry) => (
              <li key={entry.slug} className="flex flex-wrap items-center gap-2 text-sm">
                <span>{entry.name}</span>
                <Button
                  variant="outline"
                  size="sm"
                  aria-label={`Show ${entry.name} again`}
                  disabled={isBusy}
                  onClick={(event) => change(event, entry, false)}
                >
                  Show again
                </Button>
                {failure(entry, false)}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}
