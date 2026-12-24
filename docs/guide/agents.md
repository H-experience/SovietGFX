# Working with several agents (how we lost time, so you don't)

- **Never use Claude Code's `EnterWorktree` while agents run:** it pins their shells. Make worktrees with
  `git worktree add ../X-area -b area master`: one per area, with its own jobs module and its own model files. Copy an agent's `qa/` pictures
  out before removing its worktree, or the proof is gone.
- **Hand out ids first.** Give each branch its own block of extra-grf ids and its own jobs module. Two branches both used 94000–94007, and one had to be
  renumbered after the fact.
- **Agree on shared code.** One branch owns a helper at a time. When another branch needs it, merge first ([traps.md](traps.md#shared-sprites-and-shared-code)).
- **Test scripts lie.** One "all airports" test had built no airport: every command had failed, and its pictures showed bare grass. A flicker test
  blocked its own trains. Log every failed command, and look at the picture: is the thing in it?
- **Reports lie too, in good faith.** "A few pixels", "all types", "nothing else changed" were each wrong once. Ask for the number and the picture, and
  let the reviewer measure again.
- **Estimates:** an agent doing one area took about 1-2.5 hours. For a full re-render plan hours (not measured recently).
- **Players find what sheets can't.** Go through [the bugs that only show in a running game](traps.md#bugs-that-only-show-in-a-running-game)
  and [the release checklist](release.md#checklist) in a real game before every release.
- **After merging branches,** write the generated lists again: `python3 tools/sgfx/palettize.py --pnml`, then `python3 tools/sgfx/climate_pnml.py`. Conflicts in
  `soviet.pnml` are expected; regenerate the file rather than resolving them. Then look for [duplicate ids](traps.md#shared-sprites-and-shared-code),
  and after ground branches [compare the repaint](ground.md#checks-after-a-repaint).
- **Blender:** `blend.sh` runs one at a time per worktree. Several worktrees share one GPU.
