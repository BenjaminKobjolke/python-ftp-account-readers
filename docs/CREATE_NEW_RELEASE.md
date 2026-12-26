# Creating a New Release

```bat
tools\release_create.bat --dry-run   :: preview only, changes nothing
tools\release_create.bat             :: full release
tools\release_create.bat --internal  :: test build: INTERNAL commit, no release notes
```

Start from a clean working tree: the release commit includes every uncommitted change
(`git add -A`).

A release is identified by its version `<major>.<minor>.<patch>`. `pyproject.toml`
`[project] version` holds the **last shipped** version and each release bumps its last segment
(`0.1.0` -> `0.1.1`). For a new minor or major line, set for example `0.2.0` by hand after a
release; the next release then ships `0.2.1`. Tags are the plain version (`0.1.1`). Only the first
release, `v0.1.0`, has a `v` prefix.

## What the command does

`tools\release_create.bat` runs `release-tool create` with `tools\release_create.ini`:

1. Computes the next version. If its tag already exists, it asks whether to skip to the next one.
2. Lets Codex write `release_notes\<version>\en.json` when it is missing.
3. Bumps the version with `tools\version_increment.bat`. No other script bumps it.
4. Runs `tools\build_release.bat`: tests, code checks, then the wheel in `dist\`. This also sets the
   tag in the README install command to the new version. If a step fails, the README, the version
   and `uv.lock` are restored.
5. Asks **"Commit, tag and push?"**. Answering no leaves the bumped version and README uncommitted;
   discard them, because the README then names a tag that does not exist.
6. Asks **"Create GitHub Release?"** and uploads the wheel with the release notes as text.

If only step 6 failed, run the command printed in the error message. It publishes the existing
wheel without a new build or version.

## Release notes

Write only `en.json`, in English; there are no translations. The text goes into `notes`:

```json
{
  "version": "0.1.1",
  "date": "YYYY-MM-DD",
  "title": "Short headline",
  "notes": ["First user-facing change", "Second user-facing change"]
}
```

The library has no user interface, so the notes are shown only on GitHub.

## Setup on a new computer

- Copy `tools\config_example.bat` to `tools\config.bat` (gitignored) and set `RELEASE_TOOL_DIR`.
- Run `gh auth login` once.
- `codex` must be on `PATH` when release notes should be written automatically.

For a Tickets Watcher command run, set up Git and GitHub CLI authentication on the watcher's
computer first. The app shows the release confirmations. Git and GitHub authentication prompts
are disabled during the run, so missing credentials can cause a Git or GitHub step to fail.
The two config batch files only set a variable for the calling batch process. Run the release
launcher from Tickets Watcher to use that configuration.
