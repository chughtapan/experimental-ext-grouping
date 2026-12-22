# Closed-loop evaluation

Use a versioned experiment directory. Keep requests, expected outcomes, trace IDs, scoring scripts, tool registry digest, prompt version, model, prices, model limits and randomization settings with each version. Use the same request IDs across arms.

## Labels and measurements

| Signal | How to use it |
|---|---|
| Outcome | Check the requested final state, answer and absence of unrelated changes. Run deterministic checks first. |
| Required coverage | Compare tools reachable after verified reads with acceptable successful reference paths. A different valid path is allowed. |
| Trigger miss | A necessary capability remained hidden when needed and blocked progress. Check the transcript before labeling. |
| Trigger precision | Count reads that enabled a needed action divided by successful reads. Report redundant and failed reads separately. |
| Over-disclosure | Count extra definitions made visible and their schema tokens. A useful read can still be expensive. |
| Spend | Charge the full first prompt at the fresh rate. On later requests price uncached input, cache reads, cache writes by lifetime and total output on every attempt at its model and context tier. Count reasoning once. Include failed attempts and retries when measured. Flag unknown charges and report unscored attempts separately. |
| Efficiency | Divide total spend by tasks and by successes, including failed tasks in spend. Report zero-success arms as undefined per success. |

For equivalent tool paths compare against the cheapest valid cover of each path, not a single hard-coded skill label. Inspect which tools were visible at each call. Treat an unused read as a review flag. The instructions themselves may have helped. A failed tool execution, denied permission, invalid resource verification and an incorrect model answer require different fixes.

## Example iteration

A request to count songs across playlists opens both the library and a playlist-detail skill. The library response already includes every song ID. Inspect the trace and add a near miss such as listing all saved playlists. Clarify the detail skill's description to require missing per-playlist fields. Keep tools and body identical. Check that requests for actual detail still trigger.

If the model repeatedly opens a large fallback for one commonly needed helper, return to grouping. Test overlapping the helper with a narrow workflow and moving it to the top level. Recompute the oracle on the same cases, account for added schema cost, and compare real trajectories. Avoid putting task answers or benchmark identifiers into skill text.

## Selection

Keep the incumbent as a control. Predeclare the minimum acceptable success rate, safety checks, cost objective and run budget. Repeat noisy or close cases across seeds when budget allows. Prefer paired per-family comparisons over averages dominated by one app or model. Report which successes were gained and lost. Do not tune on the final split. A failed final check is evidence for the next experiment with a fresh holdout.

For the local AppWorld example see the sibling WAGS checkout at disclosure/workflow. The simulator and this procedure also work with other harnesses that can load a plan, reset state, record calls and score task outcomes.
