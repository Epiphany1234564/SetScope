# Maintenance plan · 维护计划

This is a proposed cadence for the first release cycle. It records intended work, not historical activity or a support guarantee.

| When | Work | Evidence to keep |
|---|---|---|
| First week | Reproduce installation from a clean ZIP. Invite a small number of environment artists to try the demo with permission. | Exact build, OS, steps, failures and public issue links when consented |
| Weekly | Triage new issues by reproduction, false positive, compatibility or feature. Respond to contributors. | Issue decisions, minimal fixtures, linked PRs and reviews |
| Every change | Run offline checks. Repeat UE tests for capture changes. Check both report languages. | CI URL, engine log excerpt with private fields removed, test matrix |
| Monthly | Review open blockers and acknowledged limitations. Recheck upstream APIs. Release only when useful changes are ready. | Changelog, tag, source commit, checksums, regressions and migration notes |
| After trusted trials | Consider reasons for explicit exceptions with expiry, loaded-cell fingerprints and large-level UI improvements. | User examples, design discussion and before/after measurements |

## Release checklist

- Confirm the version in `setscope/__init__.py`, update the changelog and keep any unsupported claims out of release notes.
- Test offline fixtures from a fresh archive. Run the browser smoke test, commandlet and full-editor sample. Install the packaged [plugin](plugin.md) in a clean project and check both actor selection and asset readback. Record exactly which combinations passed.
- Examine `git diff --cached` and the exported file list. Exclude project snapshots, proprietary assets, generated config credentials, account details and local paths. Only synthetic or sample-derived data belongs here.
- Tag the tested commit using `vMAJOR.MINOR.PATCH`. Mark early builds as GitHub prereleases. Attach the plugin ZIP, a source ZIP, sample report and SHA-256 checksums. Re-download and validate them. Never move a released tag to hide a mistake.
- For a regression, document the affected versions and the last known working build. Supply a narrow repair and add a test. For a security report use [the security policy](../SECURITY.md).

## Trial questions

Can the artist identify the component that caused T01? Can they explain why the cylinder warning worsens while total geometry falls? Can they distinguish a warning from measured frame time? Ask which action they actually took. Record unresolved confusion alongside positive findings.

每周整理反馈和版本兼容性问题。以真实复现、回归用例、合并记录和发布说明记录维护过程。先让试用者解释一条提示并定位到组件，再询问是否采取了行动。未经同意不公开团队信息。下载、Star、试用和持续采用分别记录。
