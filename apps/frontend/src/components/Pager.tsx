import { Button } from '@/components/ui/button'

/** Previous and next page of a list; nothing when it has one page. `disabled` while the shown
 * page is not the requested one yet. */
export function Pager({
  label,
  page,
  links,
  disabled,
  onPage,
}: {
  label: string
  page: number
  links: { previous?: string | null; next?: string | null }
  disabled: boolean
  onPage: (page: number) => void
}) {
  if (!links.previous && !links.next) return null
  return (
    <nav className="flex items-center gap-3" aria-label={label}>
      <Button
        variant="outline"
        size="sm"
        disabled={disabled || !links.previous}
        onClick={() => onPage(page - 1)}
      >
        Previous
      </Button>
      <span className="text-muted-foreground text-xs">Page {page}</span>
      <Button
        variant="outline"
        size="sm"
        disabled={disabled || !links.next}
        onClick={() => onPage(page + 1)}
      >
        Next
      </Button>
    </nav>
  )
}
