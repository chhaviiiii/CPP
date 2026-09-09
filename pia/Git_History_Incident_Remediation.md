# CourseInsights Git-history incident/remediation record

**Detected:** 9 September 2026  
**Status:** Potential privacy incident; destructive eradication not yet authorized  
**Business owner:** Neha Shivhare  
**Repository:** private GitHub repository `chhaviiiii/CPP`

## Finding

Deleted Qualtrics CSVs and generated instructor reports remain retrievable from
historical Git objects. Deleting them from the current working tree did not
remove the old blobs.

A path-only inventory found 31 historical sensitive paths: 8 CSV paths and
23 PDF paths. This record intentionally does not reproduce filenames or file
contents.

At the time of review, the GitHub API reported:

- one repository collaborator (`chhaviiiii`);
- no GitHub forks;
- two remote branches (`main` and `flyio-new-files`); and
- no tags.

Local/offline clones, platform caches, backups, and previously downloaded copies
cannot be ruled out from repository metadata alone.

## Immediate actions

1. Notify Neha Shivhare and the appropriate UBC Privacy Matters/Cybersecurity
   contact before destroying evidence or rewriting history.
2. Record who had repository access during the affected period and ask each
   person whether another clone, archive, or backup exists.
3. Do not attach the CSV/PDF contents to tickets, email, or chat.
4. Preserve only the minimum path/commit/object identifiers required by the
   incident lead.
5. Decide whether notification or other privacy-breach handling is required.

## Approved eradication procedure

Run only after the incident lead approves a coordinated history rewrite:

1. Create a controlled mirror backup available only to the incident lead if
   preservation is required.
2. Use `git filter-repo` with an approved path list to remove the affected
   CSV/PDF objects from every branch and tag.
3. Review the rewritten object/path inventory before publishing it.
4. Force-push every rewritten branch/tag during an announced maintenance
   window.
5. Delete obsolete branches such as `flyio-new-files` if no longer required.
6. Ask GitHub Support to purge cached views/objects where necessary.
7. Require every collaborator to delete the old clone and make a fresh clone;
   ordinary `git pull` is not sufficient after a history rewrite.
8. Remove any controlled pre-rewrite mirror when the incident lead authorizes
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
