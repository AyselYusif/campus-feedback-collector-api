# Collaboration and Process Evidence
Campus Feedback Collector API | Aysel Yusifova | Group M666i5

## Assessment constraint
The assessment specifies two members. The student requested the work as a single-person project in the preceding assessment workflow; no second member is identified. The README lists the actual identified student only. Partner contribution, peer review and actual hosted pull requests cannot be claimed. Confirm instructor permission for individual submission, or add a genuine teammate and obtain actual reviews before final submission.

## Git and PR workflow
Main is the initial setup only. Development is deliberately staged on real feature branches, with a final release tag on the completed content. Every subsequent change is prepared outside main. GitHub pull requests and merge events must happen on the remote repository; a local branch is not itself a pull request. Do not squash or rebase merge this stacked history; use Create a merge commit.

| PR order | Head branch | Base | Review focus |
|---|---|---|---|
| 1 | feature/api | main | API contract, input model, roles, queries, baseline tests |
| 2 | feature/reliability | main, after PR 1 | Rate limiter, body-size cap, log safety and resilience tests |
| 3 | feature/delivery | main, after PR 2 | OpenAPI drift check, CI, Docker, docs, evidence, release |

Use the pull request template in .github/pull_request_template.md; use real check results and actual reviewer names only. Review evidence is pending, not fabricated. After each PR merge, wait for Actions. After all successful merges, push tag v1.0.0. Set repository Settings > Branches > protection rule for main, require pull requests and CI checks; require at least one approving review only if a real reviewer is available. Do not bypass an instructor group requirement.

## Self-review and AI disclosure
Draft review verified endpoint ownership, per-user and admin access, validation, SQLite placeholders, response/error uniformity, rate limiting, no literal demo secrets, docs/runtime contract, dependency audit, local test and smoke results. AI-assisted source, docs, and incremental Git commits were generated and executed in this workspace. Git author metadata explicitly identifies AI-assisted draft; no independent student work, second-member contribution, peer approval, or GitHub checks are represented as completed.

## Evidence checklist
- Available: local Git commits, feature branches, annotated semantic version tag, actual local linter/tests/coverage/audit, OpenAPI equality, benchmark and HTTP smoke evidence.
- Pending remotely: real pull request pages and review comments, CI Actions results and Docker build/smoke (Docker daemon unavailable locally), main branch protection.
- Student must independently run and understand the service, verify AI permitted by instructor, obtain group-size approval, complete remote merge/review steps and submit the repository link.
