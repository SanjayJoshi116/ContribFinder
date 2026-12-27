## MODIFIED Requirements

### Requirement: Dependency evidence
The system SHALL record dependency evidence for each catalog skill that a dependency of an owned non-fork repository maps to, naming the repository, the manifest with its path in the repository, and the dependency. The supported manifests are requirements.txt, pyproject.toml, package.json, go.mod, Cargo.toml, pom.xml, build.gradle and build.gradle.kts, at the root or in folders below it (`github-data-sync` "Dependency manifest ingestion"). A skill SHALL get at most one dependency evidence record per repository, from the manifest closest to the root. Dependencies that are commented out SHALL provide no evidence. A requirements.txt line naming a package by direct reference (`name @ URL`) SHALL count as that package. A manifest value of an unexpected type (for example a string where a list of dependencies is expected) SHALL provide no dependencies rather than being misread. A manifest that cannot be parsed SHALL be skipped without failing analysis.

#### Scenario: Python dependency
- **WHEN** an owned repository's pyproject.toml depends on `djangorestframework` and `celery`
- **THEN** Django REST Framework and Celery each have dependency evidence naming that repository and pyproject.toml

#### Scenario: Unparseable manifest
- **WHEN** a repository's package.json is not valid JSON
- **THEN** that manifest provides no evidence and analysis completes

#### Scenario: Commented-out dependency
- **WHEN** a pom.xml has a Spring Boot dependency only inside `<!-- … -->`, or a build.gradle has it only on a `//` line
- **THEN** Spring Boot gets no dependency evidence from that manifest

#### Scenario: Direct reference
- **WHEN** a requirements.txt contains `django @ https://example.com/django.whl`
- **THEN** Django has dependency evidence from that line

#### Scenario: Wrong value type
- **WHEN** a pyproject.toml declares `optional-dependencies = { dev = "pytest" }`
- **THEN** that group provides no dependencies (no single-letter names are stored)

#### Scenario: Manifest below the root
- **WHEN** an owned repository's only manifest is `apps/backend/pyproject.toml`, which depends on `django`
- **THEN** Django has dependency evidence naming that repository and `apps/backend/pyproject.toml`
