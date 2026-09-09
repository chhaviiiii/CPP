# GitHub Support sensitive-data purge request

Submit through GitHub Support using the repository owner's account.

**Subject:** Remove sensitive survey data retained by read-only pull refs in private repository

> Repository: `chhaviiiii/CPP` (private)
>
> We rewrote all branch histories with `git-filter-repo` and atomically
> force-pushed every branch to remove 31 paths containing private Qualtrics CSVs
> and generated instructor reports. The removed paths were under `data/`,
> `results/`, and `analysis_pdf_reports/`, plus `test_data.csv`.
>
> All current branch histories are clean and the repository has no forks.
> However, GitHub continues to advertise affected historical objects through
> read-only pull refs `refs/pull/1/head` through `refs/pull/21/head`, and
> `refs/pull/23/head` (22 affected pull requests total). The First Changed
> Commit reported by `git-filter-repo` is
> `36bc83f6c08d53ce7e1cfd0d00f4711122a1542a`, rewritten as
> `4f13367e3d0c1bdcdfe8d88f457868b78b67b272`. The old main tip
> `d285c46da71e8b0a7b8e695554d878d3a4ee7550` also remains accessible through
> the commit API. The Git Data API returns `refs/pull/* is read-only` when the
> owner attempts deletion.
>
> Please remove the affected pull refs and purge cached commit, tree, blob, and
> diff views containing those paths. Please confirm when garbage collection is
> complete so we can verify with a fresh mirror clone. Do not request copies of
> the CSV/PDF contents; we can provide path/object identifiers privately if
> required. `git-filter-repo` reported no filtering problems and no orphaned
> Git LFS objects.

After Support confirms completion, run the fresh-mirror checks documented in
`Git_History_Incident_Remediation.md` and record the ticket number and closure
date there.
