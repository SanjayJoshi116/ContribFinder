import type { Option } from '@/components/FilterSelect'
import type {
  ActivityLabel,
  ContributionType,
  Difficulty,
  IssueLanguage,
  MatchLabel,
  Recommendation,
  RecommendationStatus,
  RepositorySize,
} from '@/api/types'
import { isActive } from '@/app/jobTransitions'
import { formatDate } from '@/lib/format'

/** A fact GitHub did not give or that was not read yet. */
export const UNAVAILABLE = 'Not available'

type SetupFact = keyof Recommendation['setup']

/** Setup facts seen at the repository root, card wording, in display order. */
export const SETUP_TEXT: Record<SetupFact, string> = {
  ci: 'CI',
  tests: 'tests',
  dev_environment: 'dev container',
  docker_compose: 'Docker Compose',
}

/** The same facts as terms on the detail page. */
export const SETUP_LABELS: Record<SetupFact, string> = {
  ci: 'CI configuration',
  tests: 'Tests',
  dev_environment: 'Dev container or Gitpod',
  docker_compose: 'Docker Compose',
}

/** "CI · tests" from the facts found; empty when none was found or they are unknown. Facts
 * not found are left out: detection only looks at the root, so absence proves nothing. */
export function setupLine(setup: Recommendation['setup']): string {
  return (Object.keys(SETUP_TEXT) as SetupFact[])
    .filter((fact) => setup[fact] === true)
    .map((fact) => SETUP_TEXT[fact])
    .join(' · ')
}

/** What users see instead of a score: a label backed by reasons. Never a percentage. */
export const MATCH_TEXT: Record<MatchLabel, string> = {
  strong: 'Strong match',
  good: 'Good match',
  partial: 'Partial match',
}

/** The repository rules because of which a project is never recommended, after "because". */
export const RULE_TEXT = {
  archived: 'it is archived',
  fork: 'it is a fork of another project',
  inactive: 'nothing was pushed to it for a long time',
  no_license: 'it has no license',
  not_code: 'it is a list or documentation, not a code project',
}

/** Observable signals, never a health verdict. */
export const ACTIVITY_TEXT: Record<ActivityLabel, string> = {
  recently_active: 'Recently active',
  moderately_active: 'Moderately active',
  low_activity: 'Low recent activity',
}

export const SIZE_TEXT: Record<RepositorySize, string> = {
  small: 'Small project',
  medium: 'Medium project',
  large: 'Large project',
  unknown: 'Size unknown',
}

/** A language's share of the code as text: a whole percentage, "under 1%" below 0.5%. */
export function shareText(share: number): string {
  return share < 0.005 ? 'under 1%' : `${Math.round(share * 100)}%`
}

const ISSUE_LANGUAGE_TEXT: Record<IssueLanguage, string> = {
  chinese: 'Chinese',
  japanese: 'Japanese',
  korean: 'Korean',
  cyrillic: 'Cyrillic script',
  arabic: 'Arabic script',
  hebrew: 'Hebrew script',
  greek: 'Greek script',
  devanagari: 'Devanagari script',
  thai: 'Thai script',
}

/** Said only when a language or script stands out: nothing found does not mean English. */
export function issueLanguageText(language: IssueLanguage): string {
  return `Many issues are written in ${ISSUE_LANGUAGE_TEXT[language]}`
}

/** An open pull request that says it closes the issue; only a sample is read, so a missing one is
 * never mentioned. */
export function openPullRequestText(updatedAt: string): string {
  return `An open pull request already mentions this issue (last change ${formatDate(updatedAt)})`
}

/** Somebody outside the project offered in a comment; whether they still work on it is unknown. */
export function offeredText(offeredAt: string): string {
  return `Somebody offered to work on this on ${formatDate(offeredAt)}`
}

/** GitHub does not show every membership, so nothing is said about other issues. */
export const OPENED_BY_PROJECT = 'Opened by the project'

/** How many occasional contributors had a pull request merged. A cut-off sample gives a minimum. */
export function occasionalContributorsText(
  people: number | null | undefined,
  cutOff: boolean | undefined,
): string {
  if (people === null || people === undefined) return UNAVAILABLE
  if (people === 0) return cutOff ? 'None seen' : 'None'
  const text = people === 1 ? '1 person' : `${people} people`
  return cutOff ? `At least ${text}` : text
}

/** Issue analysis is an estimate: "unknown" means the evidence was not enough, not an error. */
export const NOT_ENOUGH_EVIDENCE = 'Not enough evidence'

export const DIFFICULTY_TEXT: Record<Difficulty, string> = {
  beginner: 'Beginner',
  intermediate: 'Intermediate',
  advanced: 'Advanced',
  unknown: NOT_ENOUGH_EVIDENCE,
}

/** An issue's estimated difficulty in words; "unknown" is a lack of evidence, not an error. */
export function difficultyText(difficulty: Difficulty): string {
  return difficulty === 'unknown'
    ? DIFFICULTY_TEXT.unknown
    : `${DIFFICULTY_TEXT[difficulty]} (estimated)`
}

export const CONTRIBUTION_TYPE_TEXT: Record<ContributionType, string> = {
  code: 'Code',
  documentation: 'Documentation',
  testing: 'Testing',
  bug_fix: 'Bug fix',
  feature: 'Feature',
  devops: 'DevOps',
  design: 'Design',
  unknown: NOT_ENOUGH_EVIDENCE,
}

// SRS-2 §55 filter lists, as catalog language names and skill slugs.
export const LANGUAGE_OPTIONS: Option[] = [
  { value: 'python', label: 'Python' },
  { value: 'javascript', label: 'JavaScript' },
  { value: 'typescript', label: 'TypeScript' },
  { value: 'go', label: 'Go' },
  { value: 'rust', label: 'Rust' },
  { value: 'java', label: 'Java' },
  { value: 'c++', label: 'C++' },
]
export const FRAMEWORK_OPTIONS: Option[] = [
  { value: 'django', label: 'Django' },
  { value: 'react', label: 'React' },
  { value: 'nextjs', label: 'Next.js' },
  { value: 'fastapi', label: 'FastAPI' },
  { value: 'vue', label: 'Vue' },
  { value: 'spring', label: 'Spring' },
]
export const ACTIVITY_OPTIONS: Option[] = Object.entries(ACTIVITY_TEXT).map(([value, label]) => ({
  value,
  label,
}))
// Every size the backend filters on, "unknown" included.
export const SIZE_OPTIONS: Option[] = Object.entries(SIZE_TEXT).map(([value, label]) => ({
  value,
  label,
}))
export const MATCH_OPTIONS: Option[] = Object.entries(MATCH_TEXT).map(([value, label]) => ({
  value,
  label,
}))
// Recommendations with at least one relevant issue of that kind.
export const DIFFICULTY_OPTIONS: Option[] = [
  { value: 'beginner', label: 'Beginner issues' },
  { value: 'intermediate', label: 'Intermediate issues' },
  { value: 'advanced', label: 'Advanced issues' },
  { value: 'unknown', label: 'Issues not yet estimated' },
]
export const CONTRIBUTION_TYPE_OPTIONS: Option[] = Object.entries(CONTRIBUTION_TYPE_TEXT)
  .filter(([value]) => value !== 'unknown')
  .map(([value, label]) => ({ value, label }))

/** Why the list is empty, or null when there is nothing to explain. */
export function emptyReason(
  status: RecommendationStatus | undefined,
  filtered: boolean,
  searched: boolean,
): string {
  if (searched) {
    return 'No recommended project matches. The search covers only your recommendations.'
  }
  if (filtered) return 'No recommendations match these filters.'
  if (!status || (!status.job && !status.last_generated_at)) {
    return 'Recommendations appear here once project discovery has finished.'
  }
  if (status.job?.status === 'FAILED') {
    return 'Preparing recommendations stopped unexpectedly. Refresh your profile to try again.'
  }
  return 'No suitable projects yet. They appear as more candidate projects are analyzed.'
}

export function isGenerating(status: RecommendationStatus | undefined): boolean {
  return isActive(status?.job)
}
