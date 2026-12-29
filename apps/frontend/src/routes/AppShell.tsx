import { Suspense, lazy } from 'react'
import { Navigate } from 'react-router'

import { isActive, isStalled } from '@/app/jobTransitions'
import { lazyLoaders } from '@/app/lazyLoaders'
import { formatDateTime } from '@/lib/format'
import { Loaded } from '@/components/Loaded'
import { Loading } from '@/components/Loading'
import { Button } from '@/components/ui/button'
import { useSignedInUser } from '@/features/auth/api'
import { SignInAgain } from '@/features/auth/SignInAgain'
import { DiscoveryCard } from '@/features/discovery/DiscoveryCard'
import { useDeveloperProfile, useInterests, useSkills } from '@/features/profile/api'
import { GoalsForm } from '@/features/profile/GoalsForm'
import { InterestList } from '@/features/profile/InterestList'
import { SkillGroups } from '@/features/profile/SkillGroups'
import { RecommendationList } from '@/features/recommendations/RecommendationList'
import {
  useContributions,
  useGitHubProfile,
  useRepositories,
  useStartSync,
  useSyncStatus,
} from '@/features/sync/api'
import { ContributionList } from '@/features/sync/ContributionList'
import { coverageText, failureMessage, needsSignIn, startErrorText } from '@/features/sync/messages'
import { usePipelineText } from '@/features/sync/pipeline'
import { RepositoryList } from '@/features/sync/RepositoryList'
import { useTabTitle } from '@/features/sync/tabTitle'
import { useRetryTime } from '@/features/sync/useRetryTime'

const LanguageChart = lazy(lazyLoaders.LanguageChart)

/** A first load that failed: never shown as an empty list (ROUTE-4). */
function LoadFailed({ what }: { what: string }) {
  return (
    <p role="alert" className="text-destructive text-sm">
      Could not load your {what}. Please refresh the page.
    </p>
  )
}

export function AppShell() {
  const me = useSignedInUser()
  const status = useSyncStatus()
  const synced = !!status.data?.last_synced_at
  const profile = useGitHubProfile(synced)
  const repositories = useRepositories(synced)
  const contributions = useContributions(synced)
  const developer = useDeveloperProfile(synced)
  // From the data, not the last fetch: a failed refetch keeps the shown profile (ROUTE-3).
  const skills = useSkills(!!developer.data)
  const interests = useInterests(!!developer.data)
  const start = useStartSync()
  // The discovery card and recommendation list (which poll the stages) need the profile. Not
  // while it loads: the cards would mount right after and refetch on mount a second time.
  const stage = usePipelineText(!developer.isPending && !developer.data)
  useRetryTime(status.data?.job) // a failed sync's advice
  useTabTitle()

  if (status.isPending) return <Loading />
  // Only without data: a failed poll keeps the page (ROUTE-2).
  if (!status.data) {
    return <p role="alert">Could not load your profile. Please refresh the page.</p>
  }
  if (!synced) return <Navigate to="/onboarding" replace />

  const job = status.data.job
  // A stalled sync does not block a new one: starting replaces it (worker_lost).
  const syncing = isActive(job) && !isStalled(job)
  const lastFailure = job && job.status === 'FAILED' ? failureMessage(job) : null
  // Until a later sync, which analyzes too.
  const { analysis } = status.data
  const analysisFailed =
    analysis?.status === 'FAILED' &&
    Date.parse(analysis.created_at) > Date.parse(status.data.last_synced_at!)
  const gaps = coverageText(status.data.coverage)
  const signIn = lastFailure?.needsSignIn || (start.isError && needsSignIn(start.error.code))
  const name = profile.data?.name || me.display_name || me.github_username || 'there'

  return (
    <>
      <section className="space-y-2">
        <h1 className="text-2xl font-semibold">Welcome, {name}</h1>
        {profile.data?.bio && <p className="text-muted-foreground">{profile.data.bio}</p>}
        <div className="flex flex-wrap items-center gap-3 text-sm">
          <span className="text-muted-foreground">
            Last synced {formatDateTime(status.data.last_synced_at!)}
          </span>
          <Button
            variant="outline"
            size="sm"
            disabled={syncing || start.isPending}
            onClick={() => start.mutate()}
          >
            Refresh
          </Button>
          {stage && (
            <span role="status" className="text-muted-foreground">
              {stage}
            </span>
          )}
        </div>
        {gaps && <p className="text-muted-foreground text-sm">{gaps}</p>}
        {start.isError && (
          <p role="status" className="text-muted-foreground text-sm">
            {startErrorText(start.error, start.submittedAt)}
          </p>
        )}
        {lastFailure && (
          <p role="alert" className="text-destructive text-sm">
            Last refresh failed: {lastFailure.text}
          </p>
        )}
        {analysisFailed && (
          <p role="alert" className="text-destructive text-sm">
            Your profile could not be updated. Press Refresh to try again.
          </p>
        )}
        {signIn && <SignInAgain />}
      </section>

      {developer.isPending ? (
        <p className="text-muted-foreground text-sm">Loading your profile…</p>
      ) : !developer.data ? (
        <p role="status" className="text-muted-foreground text-sm">
          {developer.error?.code === 'not_analyzed'
            ? 'Your developer profile is being prepared from your synced data. It will appear here once the next sync finishes.'
            : 'Could not load your developer profile. Please refresh the page.'}
        </p>
      ) : (
        <>
          <section className="space-y-2" aria-labelledby="summary-heading">
            <h2 id="summary-heading" className="font-medium">
              Summary
            </h2>
            <p>{developer.data.summary}</p>
            <p className="text-muted-foreground text-xs">
              Built from your public GitHub data. Skill bars show how much evidence we found, not
              how good you are.
            </p>
          </section>

          <DiscoveryCard />

          <RecommendationList />

          <section className="space-y-3" aria-labelledby="skills-heading">
            <h2 id="skills-heading" className="font-medium">
              Skills
            </h2>
            <Loaded query={skills} failed={<LoadFailed what="skills" />}>
              {(data) => (
                <SkillGroups
                  skills={data.results}
                  languages={developer.data.languages}
                  hidden={developer.data.hidden_skills}
                />
              )}
            </Loaded>
          </section>

          <GoalsForm goals={developer.data.learning_goals} />

          <section className="space-y-3" aria-labelledby="interests-heading">
            <h2 id="interests-heading" className="font-medium">
              Interests
            </h2>
            <Loaded query={interests} failed={<LoadFailed what="interests" />}>
              {(data) => (
                <InterestList interests={data.results} hidden={developer.data.hidden_interests} />
              )}
            </Loaded>
          </section>

          <section className="space-y-3" aria-labelledby="languages-heading">
            <h2 id="languages-heading" className="font-medium">
              Languages
            </h2>
            <Suspense fallback={<Loading />}>
              <LanguageChart languages={developer.data.languages} />
            </Suspense>
          </section>
        </>
      )}

      <section className="space-y-3">
        <h2 className="font-medium">
          Repositories{' '}
          {repositories.data && (
            <span className="text-muted-foreground font-normal">({repositories.data.count})</span>
          )}
        </h2>
        <Loaded query={repositories} failed={<LoadFailed what="repositories" />}>
          {(data) => <RepositoryList repositories={data.results} />}
        </Loaded>
      </section>

      {/* Without contributions there is no section, so nothing is shown while it loads. */}
      {(contributions.data ? contributions.data.count > 0 : contributions.isError) && (
        <section className="space-y-3" aria-labelledby="contributions-heading">
          <h2 id="contributions-heading" className="font-medium">
            Projects you contributed to{' '}
            {contributions.data && (
              <span className="text-muted-foreground font-normal">
                ({contributions.data.count})
              </span>
            )}
          </h2>
          <Loaded query={contributions} failed={<LoadFailed what="contributed projects" />}>
            {(data) => <ContributionList projects={data.results} />}
          </Loaded>
        </section>
      )}
    </>
  )
}
