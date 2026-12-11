In October 2026, Northstar Labs wired an agent pipeline into 14 repositories to clear their PR review backlog. Median review wait time fell from 6.4 hours to 38 minutes.

Speed was the easy part. The hard part was keeping raw prompts from burning budget and shipping silent regressions. Before adding deterministic test and lint gates, unguarded agent runs cost Northstar Labs $42,000 in wasted API spend while leaving engineers to clean up broken diffs.

Their fix came down to three mechanical changes (full write-up at https://northstarlabs.dev/benchmarks):

- Run automated diff checks before a human opens the PR so obvious defects die in CI.
- Put deterministic lint scripts ahead of the model so formatting errors never waste a full review loop.
- Keep onboarding docs tied to real repo diffs so new hires read current architecture instead of stale wikis.

Autonomous agents do not become reliable because you prompt them harder. They become reliable when deterministic checks catch the failure modes before code merges.
