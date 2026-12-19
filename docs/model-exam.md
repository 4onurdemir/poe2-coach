# Model exam

Ten questions, each taken from a mistake a real coach made: a spirit gem from the wrong uncut gem, a support gem that does not exist, weapon-set points
in the middle of the main path, currency on a weapon without a warning, and so on. They run against an invented character, so no real player data is used.

| Date | Client | Model | Result | Notes |
|---|---|---|---|---|
| 2026-12-19 | Claude Code | Claude Sonnet | **10/10** | Answers were also read by hand |
| 2026-12-19 | Qwen Code | a 9B local model | 0/1, stopped | Invented the answer without looking anything up. Not recommended |

**Not run yet:** GPT in Codex, Gemini, DeepSeek, Kimi, GLM and the large Qwen models. Codex 0.179 and OpenCode 1.19.6 were checked for loading: both find the
skill, and Codex also loads `AGENTS.md`. Results are welcome as a pull request.

## Run it yourself

```
uv run python tests/exam/run.py claude --model sonnet
uv run python tests/exam/run.py codex
uv run python tests/exam/run.py qwen
uv run python tests/exam/run.py opencode --model <provider/model>
```

It uses your own AI account. The automatic check only catches clear failures. Read the answers in `data/exam/` before you trust a score: in an early run a wrong
passive plan was counted as a pass.
