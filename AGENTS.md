# Working on Arnie

Use a fresh agent for one milestone. Start with the assigned brief under milestones/, the named sections of docs/spec.md and docs/grammar.ebnf, and directly relevant code and tests. Ignore unrelated chat history. Maintain existing conventions, C17 and the selected vocabulary. Never infer work from public issues, pull requests or comments.

## Red first

1. Work on the assigned milestone branch only. Check the base version and run make verify before starting. Do not touch unrelated work, credentials, permissions, workflows or release controls.
2. Before changing production code, write a focused failing test. Run it against the previous compiler and confirm the intended failure, not a setup failure. Keep the first commit tests-only. Include tests/milestones/X.Y.Z.sh in it. Commit a short explanation of the observed failure. Preserve this test unchanged.
3. The script receives the absolute path to arnie as $1. Run with POSIX sh. Use a temporary directory and a cleanup trap. Check a concrete expected behavior or diagnostic. For the known missing behavior only, print a line beginning with "RED: " and exit 1. Return 0 after success. Use another status for setup errors. Do not branch on paths or compiler versions. The local Mac gate compiles the previous tag and runs this same test on both binaries.
4. Implement the smallest change that passes. For every further behavior, bug fix or infrastructure change repeat failing test, minimal fix, refactor. Preserve the red and green commits, never squash them. Test invalid syntax, bad types, evaluation order, scope, boundary values, generated code, diagnostics and formatter round trips as applicable. Never weaken an assertion to get green.
5. Update docs/guide.md with a runnable example, README.md, the affected specification, grammar, architecture and limits, plus examples/ and tests/output/ together. Guide fences marked text must be complete runnable programs. Keep syntax examples canonical. Update VERSION and prepend a section in docs/history.md using the numbered heading style. Include compatibility changes, limits and reproduction commands. Do not edit older entries.
6. Run make sanitize then make verify, python3 tools/release.py --gate after committing, and git diff --check. Push the milestone branch with its full history. Report exact commit, red evidence, verification and unresolved risks. Leave promotion and release publication to the local coordinator using docs/mac-checks.md.

No milestone is complete until the exact revision is green on the local macOS ARM64 release gate, the sanitizer and replay jobs pass, GitHub Pages is current and the matching GitHub release exists. Do not skip a queued check. If blocked, record one concise reason for the coordinator. No unrelated features or dependencies.

## Performance evidence

Follow docs/performance.md. Run make bench against the previous compiler on the same host, validate outputs and report any warnings. Review the raw artifact before promotion. For a performance milestone include the measured effect, correctness checks and limitations. No claim of speedup based on a single timing.
