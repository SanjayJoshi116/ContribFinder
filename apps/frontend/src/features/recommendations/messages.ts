import type {
  ActivityLabel,
  ContributionType,
  Difficulty,
  MatchLabel,
  Recommendation,
  RecommendationStatus,
  RepositorySize,
} from '@/api/types'
import { isActive } from '@/app/jobTransitions'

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

export interface Option {
  value: string
  label: string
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
