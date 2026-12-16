---
title: Mac release checks
---
# Mac release checks

Arnie supports macOS ARM64 on Apple silicon. The coordinator runs the following commands locally in a clean clone of the reviewed branch. No GitHub runner is registered on the Mac. Public pull requests use separate, read-only GitHub-hosted macOS jobs. Do not check out arbitrary pull requests on the release machine.

1. Review the full diff including tests and build scripts. Fetch tags, verify ancestry and push the reviewed branch. Record its full commit ID.
2. Run `python3 -B tools/macos.py verify FULL_SHA`. The command builds a clean copy, runs verification, sanitizers, regression replay and paired benchmarks. It publishes four commit statuses and saves the commit-specific performance report under build/.
3. Review any timing flags. If every check passes and the base is unchanged, fast-forward main to that commit. Never force a push.
4. From the same checkout, run `python3 -B tools/macos.py publish FULL_SHA` for a new release. It checks the latest status in each required context, the maintainer identity, the remote main commit and benchmark evidence. It refuses to move existing tags. Documentation-only changes do not need a release.
5. Verify the tag, release notes, performance attachment and Pages deployment. The separate release lab exercises the published source.

A failed check stops the release. Retry verification from the same reviewed commit after resolving a transient environment issue. These checks are enforced by the coordinator and publishing command, not a GitHub branch protection rule.
