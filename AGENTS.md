# Repository instructions

In the Kodowanko workspace, also read `E:/source/AGENTS.md`. Use [TODO.md](TODO.md) for current work, [AUDIT.md](AUDIT.md) for evidence and [ROADMAP.md](ROADMAP.md) for the original integration and rollout plan.

## Branches and commits

- `origin` is the McKeyPL fork and `upstream` is baatochan's original repository. This is the publication checkout. Check the working tree, tracking ref and intended destination before starting. Preserve unrelated local changes. Follow the authorized branch and release scope for routine fork work.
- For an upstream import, start on a local branch from `beta` in a separate worktree. Merge `upstream/master` there to retain its ancestry. Review `upstream/develop` changes individually. `upstream/reddit` is an unfinished handler.
- Make small, coherent local commits with English subjects. For an upstream import, squash the verified result onto a separate branch from the current `origin/beta`, re-run checks and confirm that `git rev-list --count origin/beta..HEAD` is one. Record the upstream SHA in the final commit or PR description.
- Ordinary pushes and PRs to `beta` and `master` run tests. Version tags start test-first release jobs with independent platform builds. Verify GitHub Actions results, published packages and GHCR access separately. Create a version tag only as part of an authorized release.

## Integration guardrails

- Keep service-specific behavior in `handlers/` and common routing, thread handling and delivery in the shared `HandlerRegistry`, `PostData`, `PostOrchestrator` and `PostDataSender` pipeline.
- Preserve the fork's Mastodon/Misskey support and thread replies (`e448aa4`, `67e3522`, `6cbb72a`), Streamable (`4c36601`), Bluesky (`90ba022`), and YouTube size, duration and missing-uploader handling (`a4d42f3`, `99d3028`). Preserve literal domain dots in the site regexes (`0481a15` in the fork and `df96c80` upstream).
- When changing outbound requests, validate the scheme and destination for user URLs, service-provided media and each permitted redirect. Use the shared validated transport where applicable and set finite network timeouts. Ensure Selenium and temporary files are cleaned up on failure. Cover the changed behavior with offline regression tests.
- Telegram mode defaults to `public`. For `local`, `run_bot.py` starts the bundled `telegram-bot-api --local` before starting the bot. Keep transport selection and upload limits in the shared Telegram layer. Keep upload, download and duration limits distinct. Follow the roadmap for native packages and platform checks.
- Preserve the site routing precedence: installation-level handler enablement, chat-specific override or default list, and the separate user/chat allowlists. Apply routing to Booru shortcuts too. Unsupported-link replies are DM-only. Keep handler names stable for existing config files.
- Keep `--check` side-effect-free. Validate configuration with the same rules the running bot uses, before starting client sessions.
- In local mode, validate actual downloaded bytes and final file size even when estimates are skipped. Keep `max_duration_minutes = 0` as unlimited duration. If Telegram delivery is uncertain, preserve the source and avoid blind retries that could duplicate a post.

## Local setup and configuration

- Install Python packages in a repository-local `.venv` from `requirements.txt`. Check the branch's CI and launcher settings for the configured Python version and check compatibility with the installed yt-dlp. Change the baseline together across CI, Docker, native launchers and docs. Include existing venvs in the migration plan.
- The Windows installer script can attempt to install FFmpeg and modify the user PATH. Use the direct venv install when FFmpeg is already available. Media processing requires standalone FFmpeg on PATH in addition to the Python wrapper. The optional 9GAG Selenium mode needs Firefox and a working WebDriver.
- Use `python run_bot.py --data-dir <runtime-dir>` for both modes. Document new settings in tracked `config.default.txt` and preserve compatibility with existing configs. Keep real `config.txt`, credentials, sessions, logs and downloaded media out of commits, diagnostics and build artifacts.
- Keep the Docker build context allowlist and release package rules intact. Supply configuration at runtime. Build from the native Linux release when the container needs local API mode.
- Preserve the Windows launcher's pip recovery and startup checks for yt-dlp, EJS and Deno. When replacing Deno, verify the upstream checksum and keep the existing usable binary if the update fails.

## Verification

- Run the venv interpreter's `-m pip check`, compile the changed Python files, and run `-m unittest discover -s tests -v`. For integration regressions use sanitized fixtures, mocks or a loopback API fixture.
- For live checks use a separate test bot and separate runtime directory. Include a video above 50 MB, a media album and a Windows release rollback when verifying local deployments.
- Treat the existing deployment as production. Restart, reconfiguration, Telegram `logOut` and migration require authorization. Report offline and live verification separately.
- On `V:`, keep runtime data and `config.txt` outside release directories. Keep the prior launchers when switching builds. Check the active process build and config before reporting that the update is running.
