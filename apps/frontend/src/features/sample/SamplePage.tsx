import { Link } from 'react-router'

import type { ActivityLabel, MatchLabel } from '@/api/types'
import { SignInButton } from '@/features/auth/SignInButton'
import { ACTIVITY_TEXT } from '@/features/recommendations/messages'
import { MatchBadge, MatchSummary } from '@/features/recommendations/RecommendationCard'

// Written by `npm run manage -- export_sample`, never by hand.
import sample from './sample.json'

type SampleMatch = (typeof sample.matches)[number]

function SampleCard({ match }: { match: SampleMatch }) {
  const headingId = `sample-${match.name}`
  return (
    <article aria-labelledby={headingId} className="space-y-3 rounded-md border p-4">
      <header className="flex flex-wrap items-start justify-between gap-2">
        <h3 id={headingId} className="font-medium break-words">
          {match.name}
        </h3>
        <MatchBadge label={match.match_label as MatchLabel} />
      </header>
      <MatchSummary repository={match} technologies={match.technologies} reasons={match.reasons} />
      {match.activity_label && (
        <p className="text-muted-foreground text-xs">
          {ACTIVITY_TEXT[match.activity_label as ActivityLabel]}
        </p>
      )}
    </article>
  )
}

/** Public: what the matches look like, with a made-up developer. No links and no actions on the
 * projects, because they do not exist. */
export function SamplePage() {
  return (
    <main className="mx-auto max-w-3xl space-y-8 px-4 py-10 sm:px-6">
      <Link to="/" className="text-muted-foreground text-sm hover:underline">
        ← ContribFinder
      </Link>
      <header className="space-y-2">
        <h1 className="text-2xl font-semibold">Sample: matches for a made-up developer</h1>
        <p className="text-muted-foreground">
          This developer does not exist. After you sign in, ContribFinder builds your own profile
          from your public GitHub data and matches real projects to it in the same way.
        </p>
      </header>

      <section className="space-y-3" aria-labelledby="sample-developer-heading">
        <h2 id="sample-developer-heading" className="font-medium">
          The developer
        </h2>
        <p className="text-sm">{sample.developer.description}</p>
        <ul className="flex flex-wrap gap-1.5" aria-label="Skills">
          {sample.developer.skills.map((skill) => (
            <li key={skill} className="bg-secondary rounded border px-1.5 py-0.5 text-xs">
              {skill}
            </li>
          ))}
        </ul>
      </section>

      <section className="space-y-3" aria-labelledby="sample-matches-heading">
        <h2 id="sample-matches-heading" className="font-medium">
          Their matches
        </h2>
        <p className="text-muted-foreground text-sm">
          The projects are made up too. The labels and reasons come from the same code that ranks
          real projects.
        </p>
        {sample.matches.map((match) => (
          <SampleCard key={match.name} match={match} />
        ))}
      </section>

      <SignInButton next={null} />
    </main>
  )
}
