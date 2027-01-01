# Notes for working on this repository

- This makes the page of Android apps at `/downloads/android`, and a mirror of F-Droid with the same apps (README.md says how it fits together). The plan is in #2, and how
  phones could bring updates to a server is in togetherings-org/faya-spot-app#13. Keep them up to date as work here starts
  and finishes.
- **It must work on any server,** not only a Faya Spot: no name or address of a server in the page or the settings, and
  nothing that needs Faya Spot's files. faya-spot installs our releases with a step of its recipe.
- **No list or signing key of our own** (the owner's decision). F-Droid's list and the apps stay unchanged.
- **The list and the apps go together,** in one release. The build carries exactly the versions that F-Droid offers as
  newest, and every file that its signed list needs.
- **Plain HTTP:** the servers have no HTTPS. Never send browsers to `https://` on the server itself.
- Programs for Linux are in offline-linux-packages, and the Downloads page that links to both is in offline-downloads. Each
  works without the others. Android and iPhone things never share a page.
- Tests: README.md, "Building it".
- Words people see: plain words, sentence case, active voice, and the Oxford comma in English lists. Never add a language
  without asking the owner.
- **New issues** get the labels in togetherings-org/plans' README: `planned` or `idea`, `from-owner` or `from-claude`,
  and a kind when one fits (`bug`, `accessibility`, `translation`, `documentation`, `help wanted`).
- Every change: add to the CHANGELOG. The version (`VERSION`) changes only in the first pull request after a release is
  published. Later pull requests add to that version's section (a plain `## X.Y.Z` heading).
- Changes reach `main` through pull requests whose **Checks passed** job is green. The owner merges, and publishes releases
  (tag `vX.Y.Z`). The Release workflow then attaches the files. Never push to `main`.
