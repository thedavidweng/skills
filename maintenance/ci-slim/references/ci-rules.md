# CI rules

Ordered by typical savings. Each rule names the waste it removes.

## Run each thing once

- **One unit run.** Run the suite with coverage in the quality job and upload from there. A separate coverage job runs the same tests again and repeats setup.
- **No repeat on merge.** If PR checks passed on the merged code, a push to main does not need browser tests again. Keep quality (fast) on push; run E2E and other slow suites on `pull_request` only. If you allow merges of stale branches, require branches to be up to date or use a merge queue (GitHub offers one only to organizations) instead of re-running on main.
- **Do not rebuild for E2E.** If the quality job builds, reuse the artifact or let the E2E job be the only build. Check that the E2E web server command does not rebuild on top of a previous build step.

- **Skip a push only for the same files.** A merged pull request proves nothing about the merged tree when the branch was behind. Compare the tree of the pull request head with the pushed tree.

## Two lanes

- The fast lane runs on every pull request: lint, unit tests, one platform. The full lane runs once a day on the default branch, on demand, and on a pull request that changes packaging, dependencies or platform files: other platforms, installers, sanitizers, containers, compiled-language CodeQL.
- The full lane must report. Without an issue or an alert, a scheduled job can fail for weeks before somebody looks.
- Skip the scheduled run when the last one passed on the same commit.
- Give scheduled runs their own concurrency group. In a group with pushes to the same branch, a push cancels them.
- `thedavidweng/.github` has ready-made actions for this (`changes`, `full-run-report`, `go-cache`). Copy `templates/ci-lanes.yml` there.

## Cache test results

- Go caches results per package, also with `-race` and `-coverprofile`. `-count=1` turns that off. `setup-go` keys its cache on `go.sum`, so the results in it go stale: save a new cache on every default-branch run, and only restore on pull requests.
- Nix does not help here. Its store paths hash the source files, so a comment edit rebuilds everything that depends on them.

## Run in parallel

- Remove `needs:` edges that exist only for ordering (E2E waiting for quality). A failure in either fails the aggregate check anyway.
- One self-hosted runner runs jobs serially. Parallel jobs only help with more than one runner; otherwise merge small jobs into one to pay setup once.

## Skip coarsely

- Use one path filter: "anything outside docs and CI config changed". Per-area spec selection (filter files, decision scripts, override labels) costs more maintenance than the minutes it saves once the slow suite is small.
- Workflow-only changes run the workflow linter, not the test suite.
- Comment-only changes run nothing. Compare syntax trees (`difft --ignore-comments --check-only --exit-code`), and treat compiler directives, cgo preambles, doctests and expected-output comments as code.
- A gate that reads documentation or comments must not depend on this filter.
- Drafts run nothing.

## One required check

- An aggregate `CI` job with `if: always()` and `needs:` on every job fails unless each result is `success` or `skipped`. Branch protection requires only that job (plus workflow lint), so skipped jobs never block merges and job renames do not break protection.
- A job that `if:` skips satisfies its required check, so a failed change filter must run the jobs, not skip them: `if: ${{ !cancelled() && needs.changes.outputs.code != 'false' }}`.
- A skipped matrix job reports its name without the matrix values. A required check such as `test (ubuntu-latest)` then never arrives. Split that platform into its own job.
- Before renaming a job, check `gh api repos/<owner>/<repo>/branches/<branch>/protection` for the required context names.

## Setup cost

- Measure the setup step. A multi-hundred-MB dependency cache downloaded in every job is often the largest fixed cost; fewer jobs is the fix, not a better cache key.
- Pin tool versions so caches hit.
- Self-hosted runner labels must be listed in `.github/actionlint.yaml`, or workflow lint fails after a runner migration.

## Flaky and slow tests

- `retries: 1` on CI hides flakes and doubles the time of every real failure. Fix or delete the flaky test.
- Long per-test timeouts (2-4 minutes) usually mark a test that waits on hydration or network idle. Wait for a specific element or response instead.

## Report

Before/after wall-clock for a PR run and a push-to-main run, the jobs removed, the tests deleted or moved with one reason each, and anything parked with its re-enable condition.
