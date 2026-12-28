# Straightjacket — Sessions

What every session of the maintainer works from: Claude Code hands it this file at its start. The order of work is in roadmap.md, the rules every change keeps and the checks before a commit in CONTRIBUTING.md, and the audit method in AUDIT.md.

Claude Code hands this file to a sub-agent too. A sub-agent is no session: it works by AGENTS.md, and edits, stages, and commits nothing.

## Always

Every substep and every session ends with both of these before its commit:

- **Read the whole diff back** against CONTRIBUTING.md (Workflow, step 4) and fix what it finds.
- **Move what is finished to DONE.** A finished step, substep, or session leaves its list in roadmap.md and goes under DONE at the bottom there, cut to its essence, only what a later session may still need, into its step's line while the step stays open. This is the user's standing way of working, so that what belongs together stands together: the open work above, the finished work below. Every session also reads DONE for what can be shorter and cuts it.

## Sessions with the user

**One session, one or two releases.** A session starts in a fresh conversation and does one or two releases. A long conversation fills the model's context with every file, diff, and test run it reads, and the app then summarizes its beginning, which loses detail. What the next session needs is in the roadmap, the CHANGELOG, and `docs/`.

**Where the work happens.**

- The session works in the project's folder on the user's laptop, the clone of `aradix85/straightjacket` on GitHub, runs the quality gate there, commits each finished release to main, and pushes it.
- The gate's tools are in `.venv`, which `uv sync` fills (CONTRIBUTING.md, Testing), not in the `venv` that `run.py` makes to play the game.
- **The checks leave the laptop to the user** (their request, 2026-12-28, after a session ran the tests in six parts beside mypy and pylint and slowed the laptop down badly). They run in the background, one after the other and never side by side, at idle priority: in PowerShell `(Get-Process -Id $PID).PriorityClass = 'Idle'` first, which every program started from that shell takes over. While a change is being built, only the tests it touches run; the whole gate runs once when the release is done, and once more after what the check found. This holds for sub-agents too.
- **No test server for the page** unless the user asks for one (their remark, 2026-12-28): a change to the page is checked by reading it and by the tests of what the server sends.
- The user does not edit the folder, so a change a session finds there at its start, or a main that is not level with origin's, was left by an earlier session or is being made by another one at work (seen 2026-12-22): find out what it is before anything else, and never reset or force.
- The API keys live in the laptop's Windows user environment (`ANTHROPIC_API_KEY` for the game and Elvira), but not in the environment of Claude Code's shells (measured 2026-12-22): set them for the process that needs them.

**What a session reads.** Claude Code hands it this file and, through the import at its end, AGENTS.md. It reads these itself: roadmap.md, CONTRIBUTING.md, ARCHITECTURE.md, and the CHANGELOG, which holds the releases of the step in progress. It also reads the md files of the area NEXT STEP touches:

- the ruleset's rules (moves, tracks, meters, impacts, legacy, assets, threats): `docs/ruleset.md`;
- the game master (scenes, chaos, random events, fate, facts, generators, NPCs, clocks): `docs/gamemaster.md`;
- the story (blueprint, revelations, chapters, succession): `docs/story.md`;
- any rule of those three: `docs/divergences.md` beside it, and what its book says: `docs/sources.md`, with `docs/classic.md`, `docs/starforged.md`, or `docs/isles.md` (Sundered Isles and Delve), read by the step's heading;
- the AI calls, prompts, and configuration: `docs/ai.md`;
- an Elvira run: `docs/elvira.md`;
- settings, rulesets, and character creation: `docs/settings.md`;
- an audit: AUDIT.md;
- the server and the player's input: SECURITY.md.

README.md and ORIGINS.md are background. For anything else a sub-agent reports what bears on the step. Then the session continues with NEXT STEP.

**What a session asks before it builds** (the user's choice, 2026-12-27: the work goes on without them, but fills in little by itself). Three kinds of decision are the user's, however clear the source is, and are asked before the code, never reported after it. They stand in roadmap.md (Questions for the user), each with the session's advice and the substeps that wait for it:

- what ends a story, a character, or a chapter, or changes a character for good;
- what takes a choice from the player that the rules or the game give them;
- a rule that decides the fiction and has no source, or a source that can be read in two ways that play differently, or that cannot be read at all.

Light choices stay the engine's, as `docs/divergences.md` has them (Choices the engine makes for the player): momentum, supply, which of two small benefits. So do the numbers inside a rule the user chose. Both go in the register, and need no question.

**The design document** is not in the repository; README.md links it, and the user's repository `aradix85/narrative-rpg-engine` holds it as a pdf (version 2.4), which `pdftotext` reads. It is theory, and the engine is its practice, which may depart from it (the user's words).

**Sources before prompts.** The user wants as much as possible to come from the source material: where a rulebook table can settle what the narrator still invents, that is the fix to reach for, ahead of new prompt wording, which on Sonnet stayed within the noise (9f).

**Elvira runs.**

- Elvira runs on the real models again since 9i, the user's choice now that the work builds rather than tidies, but only when a run makes a real difference to the work, and never more runs or turns than that needs: tokens and credit are not to be wasted. A measurement of the engine as it was, when the decision does not hang on it, is no such run. The runs that releases without them left open are not caught up.
- The Elvira sessions a step needs are part of the work, and a session plays them without asking within the step's budget (roadmap.md, Decisions, A budget for Elvira). Estimate what a round will cost from the last run's report before starting it, and ask first when it goes past the budget; the API spend limit is set in the Claude Console (Settings, Billing).

**Sub-agents.** A session that hands work to a sub-agent does it by AGENTS.md, which says what a session hands off and keeps, what a task carries, and how a release is checked (the user's choice). The line below imports that file, so that Claude Code hands it over with this one.

@AGENTS.md
