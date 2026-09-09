# CourseInsights Git-history incident/remediation record

**Detected:** 9 September 2026  
**Status:** Branch histories rewritten; GitHub pull refs/cache purge and incident closure pending
**Business owner:** Neha Shivhare  
**Repository:** private GitHub repository `chhaviiiii/CPP`

## Finding

Deleted Qualtrics CSVs and generated instructor reports remain retrievable from
historical Git objects. Deleting them from the current working tree did not
remove the old blobs.

A path-only inventory found 31 historical sensitive paths: 8 CSV paths and
23 PDF paths. This record intentionally does not reproduce filenames or file
contents.

Before the rewrite, the GitHub API reported:

- one repository collaborator (`chhaviiiii`);
- no GitHub forks;
- four remote branches after Dependabot opened two update branches; and
- no tags.

Local/offline clones, platform caches, backups, and previously downloaded copies
cannot be ruled out from repository metadata alone.

## Rewrite performed

On 9 September 2026, after explicit repository-owner authorization:

1. `git-filter-repo` 2.47.0 removed `data/`, `results/`,
   `analysis_pdf_reports/`, and `test_data.csv` from every local branch.
2. Rewritten `main`, `flyio-new-files`, and both Dependabot branches were
   atomically force-pushed using explicit force-with-lease values.
3. Local repacking removed the old commit objects; the old `main` commit is no
   longer available in the local object database.
4. GitHub branch APIs show only rewritten branch tips and no forks.
5. The approved PIA PDF under `pia/` was preserved.
6. The obsolete merged `flyio-new-files` branch was deleted.
7. `main` branch protection now blocks force pushes/deletion and requires the
   two security jobs, a linear-history pull request, one approval, and resolved
   conversations.

GitHub's read-only `refs/pull/*` still advertise historical commits for closed
or merged pull requests 1–21 and 23. GitHub rejected an attempted API deletion
with `refs/pull/* is read-only`, and the old commit remains accessible through
the GitHub commit API. Therefore a fresh `--mirror` clone still receives the
affected objects through those pull refs even though no branch contains them.
GitHub Support must remove the pull refs/cached objects before eradication can
be considered complete.

## Immediate actions

1. Notify Neha Shivhare and the appropriate UBC Privacy Matters/Cybersecurity
   contact before destroying evidence or rewriting history.
2. Record who had repository access during the affected period and ask each
   person whether another clone, archive, or backup exists.
3. Do not attach the CSV/PDF contents to tickets, email, or chat.
4. Preserve only the minimum path/commit/object identifiers required by the
   incident lead.
5. Decide whether notification or other privacy-breach handling is required.

## Remaining eradication procedure

1. Ask GitHub Support to remove the affected read-only pull refs and purge
   cached commits/trees/blobs.
2. Require every collaborator to delete the old clone and make a fresh clone;
   ordinary `git pull` is not sufficient after a history rewrite.
3. Repeat fresh-mirror verification after GitHub confirms the purge.
4. Remove any controlled pre-rewrite mirror when the incident lead authorizes
   destruction.

## Verification evidence

After eradication, retain command output showing:

- no affected path is returned by `git log --all -- <approved path list>`;
- no affected object is reachable from any branch or tag;
- GitHub exposes only the rewritten branches;
- GitHub reports no forks and the approved collaborator list;
- a fresh clone does not contain affected paths/objects; and
- old clones/backups were deleted or formally accounted for.

## Approval

**Incident/privacy lead:** ______________________________  
**History rewrite approved:** Yes / No  
**Approved scope/date:** ______________________________  
**Eradication performed by:** ______________________________  
**Verification reviewed by:** ______________________________  
**Closure date:** ______________________________
