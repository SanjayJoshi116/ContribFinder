import { memo, useRef, useState } from 'react'
import { flushSync } from 'react-dom'

import type { CatalogEntry } from '@/api/types'
import { Button } from '@/components/ui/button'

import { CATEGORY_LABELS, CATEGORY_ORDER } from './evidence'
import { MAX_GOALS, useSaveGoals, useSkillCatalog } from './goals'

const slugsOf = (goals: readonly CatalogEntry[]) => goals.map((goal) => goal.slug).join()

/** Skills the user wants to learn: a draft, saved as a whole.
 * memo: as SkillGroups. */
export const GoalsForm = memo(function GoalsForm({ goals }: { goals: readonly CatalogEntry[] }) {
  const catalog = useSkillCatalog()
  const save = useSaveGoals()
  const [draft, setDraft] = useState<readonly CatalogEntry[] | null>(null)
  const [choice, setChoice] = useState('')
  const select = useRef<HTMLSelectElement>(null)
  const heading = useRef<HTMLHeadingElement>(null)
  const shown = draft ?? goals
  const changed = slugsOf(shown) !== slugsOf(goals)
  const full = shown.length >= MAX_GOALS

  // The button that was pressed goes away or is disabled, so the focus moves on.
  const change = (next: readonly CatalogEntry[]) => {
    save.reset()
    flushSync(() => {
      setDraft(next)
      setChoice('')
    })
    ;(select.current ?? heading.current)?.focus()
  }
  const add = () => {
    const skill = catalog.data?.find(({ slug }) => slug === choice)
    if (skill) change([...shown, { slug: skill.slug, name: skill.name }])
  }

  return (
    <section className="space-y-3" aria-labelledby="goals-heading">
      <h2 id="goals-heading" ref={heading} tabIndex={-1} className="font-medium outline-none">
        Want to learn
      </h2>
      <p className="text-muted-foreground text-sm">
        We also look for projects that use these technologies. They are never shown as skills you
        have.
      </p>
      {shown.length > 0 && (
        <ul className="flex flex-wrap gap-2" aria-labelledby="goals-heading">
          {shown.map((goal) => (
            <li
              key={goal.slug}
              className="flex items-center gap-2 rounded-md border py-1 pr-1 pl-3"
            >
              <span className="text-sm">{goal.name}</span>
              <Button
                variant="ghost"
                size="sm"
                aria-label={`Remove ${goal.name}`}
                disabled={save.isPending}
                onClick={() => change(shown.filter(({ slug }) => slug !== goal.slug))}
              >
                Remove
              </Button>
            </li>
          ))}
        </ul>
      )}
      {full ? (
        <p className="text-muted-foreground text-sm">
          You can name up to {MAX_GOALS} technologies. Remove one to add another.
        </p>
      ) : catalog.data ? (
        <div className="flex flex-wrap items-end gap-2">
          <label className="flex flex-col gap-1 text-xs">
            Technology
            <select
              ref={select}
              className="bg-background h-8 rounded-md border px-2 text-sm"
              value={choice}
              disabled={save.isPending}
              onChange={(event) => setChoice(event.target.value)}
            >
              <option value="">Choose…</option>
              {CATEGORY_ORDER.map((category) => (
                <optgroup key={category} label={CATEGORY_LABELS[category]}>
                  {catalog.data
                    .filter(
                      (skill) =>
                        skill.category === category &&
                        !shown.some(({ slug }) => slug === skill.slug),
                    )
                    .map((skill) => (
                      <option key={skill.slug} value={skill.slug}>
                        {skill.name}
                      </option>
                    ))}
                </optgroup>
              ))}
            </select>
          </label>
          <Button variant="outline" size="sm" disabled={!choice || save.isPending} onClick={add}>
            Add
          </Button>
        </div>
      ) : (
        catalog.isError && (
          <p role="alert" className="text-destructive text-sm">
            Could not load the technologies. Please refresh the page.
          </p>
        )
      )}
      <div className="flex flex-wrap items-center gap-3">
        {changed && (
          <Button
            size="sm"
            disabled={save.isPending}
            onClick={() =>
              save.mutate(shown, {
                onSuccess: () => {
                  setDraft(null)
                  heading.current?.focus()
                },
              })
            }
          >
            Save
          </Button>
        )}
        {save.isError && (
          <span role="alert" className="text-destructive text-sm">
            Could not save. Please try again.
          </span>
        )}
        {save.isSuccess && !changed && (
          <span role="status" className="text-muted-foreground text-sm">
            Saved. We are looking for new projects.
          </span>
        )}
      </div>
    </section>
  )
})
