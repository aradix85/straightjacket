# Changelog

Straightjacket — AI-powered narrative solo RPG engine. See [ORIGINS.md](ORIGINS.md) for where it comes from.

This log holds the releases of the step in progress (roadmap.md, NEXT STEP). When a step closes, its entries leave: DONE in roadmap.md keeps its summary, and git keeps every release, under the version its commit's title carries (`git log --grep <version>`, or `git log -p CHANGELOG.md` for the entries as they stood).

## Versioning

Calendar versioning: `YYYY.MM.DD.N`, where `N` is a zero-based counter for releases on the same day.

## [2026.12.28.1] — 2026-12-28

No story ends any more by the character's own hand without the player's yes, roadmap 9ad.1.

- **Before the ending.** A turn that would fulfil a Fated character's background vow stops once the Brain has read it, and the game asks. No die has fallen and nothing is told. A yes plays the turn on as it was read; a no leaves the vow as it stood, and the scene test already made holds for the player's next words, also after a reload (`NarrativeState.waiting_scene`). A correction that would turn the last turn into such an ending asks too, and a no leaves that turn as it was told.
- **Sorcerer's reroll** was made whenever the Brain read a wish for it in the player's words. Now the ritual is told as the dice fell, and the game offers the reroll where it could better the result, with the ability's own words for its price; a yes tells the turn again and makes Face Desolation. The Brain names the ability only for the vow it swears.
- **On the page** both open the dialog of the momentum burn, with the focus on no, since a yes can end the story. The error banner, which a screen reader passed over in silence, is now an alert, and its text stands before the text of a question that is put again after it; and a question the player leaves by typing on closes on the page as it does on the server. Tried in the browser on a scripted narrator, not with NVDA.
- **Elvira** answers both questions in her two modes, after a correction too. On the way: a failed correction is rolled back, an answer her player fails to give is a problem in the report instead of a silent no, her WebSocket mode goes on from the narration a burn or a reroll retold and reads it without the page's markup, and the judge hears whether the dice that count matched.
- **The checks leave the laptop to the user** (CLAUDE.md, Where the work happens): one after the other at idle priority, at their request, and pylint no longer takes every core.

Two checkers read the release with the one before it. They found, among more, the silent errors, a reroll after a correction that forgot what the correction had told the narrator, a yes given while the last turn was still finishing, and a sentence on corrections that no longer held; each is mended, the first seen on the page and the others with a test.

The rules are in `docs/gamemaster.md` (Questions to the player). Save format changed. No Elvira run: the one that closes 9ad plays with these questions, and until then only tests hold them.

Quality gate: 2154 tests, coverage 96.57%, mypy clean on 285 files, pylint and ruff clean.

## [2026.12.28.0] — 2026-12-28

One way for whatever the game asks the player about a turn, the ground for 9ad.1. A momentum burn was the only question, with a message, a dialog on the page, and a handler of its own. Now a played turn carries its question (`game/turn_types.py` → `PlayedTurn`, where the entry points gave tuples of three shapes), the session holds the one that stands, the page has one dialog that sends one answer, and the player's words, a correction, and an answer are told by the same code (`web/handlers.py` → `_tell_turn`), which each did for itself.

Three things differ in play. Every dialog on the page now points a screen reader to its text as well as its title; the burn's yes lost its exclamation mark; and after a correction for which the Director does not run, a reflection that fell due waits for the NPC's next memory, as after any other turn.

Quality gate: 2131 tests, coverage 96.5%, mypy, pylint, and ruff clean. It was checked together with the release that follows. Save format unchanged.

## [2026.12.27.5] — 2026-12-27

Two decisions of the user; documents only. In classic a character with a deadly weapon will inflict 2 harm, as the book has it, together with foes that hit by their rank (9ag.4). And this game is finished before a whole new system is added, while the engine is made as fit for one as it can be on the way: 9ah and 9ai keep their place, add no system to play, and 37 stays last. The checks of the documents pass; no code changed since the gate of 2026.12.27.2.

## [2026.12.27.4] — 2026-12-27

The whole roadmap read for its logic, its completeness, and the user's aim that other RPGs can run on the engine, at the user's question; documents only.

- **Order:** a chapter's structure (32b) now comes before the Adventure Crafter's rules that build on it; which events start a danger, and what is left of Delve's threats, stand together in 9v; the files 9ad makes grow are split first (9ae.1 and 9ae.2); an NPC's goal runs on the book's own campaign clock (12), and what fate has it do is one step (13). Steps that waited without saying so say it, and the road stands in nine stages.
- **Another system:** Mythic and the Crafters know no ruleset, but 25 files above them do. The proof of the split came last, in step 37; now a scan keeps that number from growing (9ah), and a made-up ruleset plays a turn before the world is built on it (9ai).
- **Classic against its book,** which had been done for the other two only (`docs/classic.md`): a fight can be left one way only and holds one foe, a second vow and background bonds are missing at the start, a bond with a community cannot be made, healing another heals the character, and an action without risk still takes dice. All have their place in 9ad, 9af, and 9ag.
- **Complete:** every move of the Datasworn files and every part of Mythic's and the Crafters' data is built, planned, or in the register, by a script laid beside the roadmap; 9ah.2 makes it a scan. Aid Your Ally got its entry in the register instead of a step.
- **New questions:** Q30 to Q33, and Q15 with what was found on cyberpunk games.

Fresh readers did the work of finding: one read the roadmap whole, one classic's rules, and a third the reordered roadmap, where it found waits that were not declared and two of classic's small faults without a step, all worked in. The checks of the documents pass; no code changed since the gate of 2026.12.27.2.

## [2026.12.27.3] — 2026-12-27

Six questions answered by the user, each as the session advised; documents only. They stand in roadmap.md, Decisions: who still bears the mark of an earlier return from the brink may return again, four lasting choices stay the engine's, Elvira has a budget of $5 a step, a deed bars an asset until it has happened, a character starts with the vows the books give, and a foe hits by their rank. Steps 9ad, 9af, 9ag, 18.4, and 11d no longer wait for an answer. The checks of the documents pass; no code changed since the gate of 2026.12.27.2.

## [2026.12.27.2] — 2026-12-27

The books' rules found online, read against the engine, and brought into the roadmap; documents only. The user wanted nothing skipped for want of a book, and nothing has to be: the Starforged and Sundered Isles books, Delve's sidebars, the Adventure Crafter's texts, and Mythic's procedures stand online under their licences (`docs/sources.md`).

- **Two readers held both books' rules against the engine.** What they found, with pages, is in `docs/starforged.md` and `docs/isles.md`: the faults, what decides each roadmap step, and what no step named. The session checked the weightiest in the text and the code.
- **Faults to the front:** Delve's menace fills two to three times too fast and ends vows that should stand (9ad.11); a character's start gives other assets and another vow than the books (the new step 9af); and fights lack control by every move, several objectives, flight, and a foe's own harm (the new step 9ag).
- **The tables hold:** all 49 meaning tables, 186 plot points, and 80 character descriptors agree with independent copies but for one name. The character identity Spy turned out to be the engine's own, put where the book prints a dash, and has its entry in the register.
- **New in the plan:** what a plot point means, brought to the front at the user's wish (9ad.13), fights at sea (28b), the region a character is in (10.0), and the start of a campaign in substeps (10b). Scene challenges (9k) now come before the threats that use their clock (9v).
- **The user's answers** of the day are in Decisions: who chooses at the brink, how fast an NPC trusts, and the assets right after 9w. Four new questions came from the reading and the check (Q26 to Q29).

Two fresh readers checked the result, one laying the old roadmap beside the new, one the source files beside the roadmap, the texts, and the code. No step was lost; they found addresses that had gone, contradictions between steps, findings without a place, and one ending decided without asking, all worked in. The quality gate is green: 2130 tests, coverage 96.52%, mypy, pylint, and ruff clean.

## [2026.12.27.1] — 2026-12-27

The roadmap made fit for sessions that work on their own, at the user's request; documents only.

- **What the user decides** stands in one list, Questions for the user, each with the session's advice and what waits for it, and CLAUDE.md says which decisions a session asks before it builds: an ending, a choice taken from the player, a rule without a clear source.
- **Where a rule is read** names, for the whole roadmap, what the data files hold, what is lawfully online with its address, and the little that only a book holds, so that a step waits for a book only where it must. Several steps sent to a book turned out to be answered by Datasworn, the crew of Sundered Isles among them.
- **Faults come first:** the new step 9ad gathers those that stood in later steps, and what the search and the user added: several connections may aid one roll in Starforged, the Adventure Crafter's themes may not repeat, and the game asks before it ends a character's story (Decisions).
- **Smaller steps:** 18.2 in three, the asset rollout of step 20 in twelve by category, the Location Crafter in four, and the unimplemented moves of 13b and 13c numbered. The rest of the audit of principle 1, which stood only in AUDIT.md, is step 9ae.

Two checkers read it: one laid the old and the new text side by side, one read it as a new session would. What they found is mended, among it five missing questions, three conditions that had fallen out, and two faults the code holds in more places than the step said. Steps before and after: 43 and 45; no substep is gone but the two that only said to write tests, which now go with what they test.

## [2026.12.27.0] — 2026-12-27

The vow abilities, roadmap 18.1: the paths Fated, Oathbreaker, and Lore Hunter and Sorcerer's third ability do in play what their Datasworn text says, where only an add ever took effect. Their effects stand in yaml under each ability's Datasworn id, in the vocabulary of the move outcomes, and one module applies them to the turn's move, a follow-up move, a milestone, a filled box, and a forsaken vow (`docs/ruleset.md`, Assets).

- **Fated** brings the character back from Face Death and Face Desolation while the background vow is unfulfilled (in classic an epic one, as its text has it), then counts as an impact until the next milestone on that vow. The vow's milestones and boxes give classic's momentum and experience and Starforged's quest legacy. Fulfilled, with a reroll in classic and by an automatic strong hit in Starforged, it is a final sacrifice that ends the character's story, a new `end_reason`, and a successor takes over.
- **Oathbreaker** counts as an impact while it is held. One vow to redeem oneself takes its mark, which the Brain names and `/tracks` shows; fulfilled, it takes the asset away and earns a raise of one stat, which the player takes with `/advance stat <stat>`. Forsaken, Starforged's asset goes and its impact stays.
- **Lore Hunter and Sorcerer** mark the vows sworn for knowledge or a ritual and reroll their oath. Sorcerer rerolls the ritual's end only when the player's words call on the powers, and then faces desolation.
- **Rerolls** follow one rule, the user's choice that the engine decides them: a die is rerolled where a new throw is likelier to better the result, and never where it could cost a hit. A correction of the turn goes back to the dice first thrown and makes the reroll again with the dice it gave, or without it when the corrected input no longer calls on the ability.
- **The player hears it coming.** `/tracks` says which vow an asset marks and which one ends the character's story when it is fulfilled, and the Brain sees both.

Also fixed: an Elvira scenario that adds a threat lost it, and its test failed now and then, when the game already held as many emergent threats as it may (roadmap 9w.1); a successor's connection track was built field by field beside `new_track`; `/status` told experience in a broken sentence; and `/advance` knew an asset only by its key, and now by its name in any spelling.

Two checkers read the release, and a third its corrections. They found, among more, a corrected turn that kept Sorcerer's reroll without its price, a turn that went on after the story had ended, a raise announced twice, and a redeemed Oathbreaker whom the narrator still called one; each is fixed and has its test. The character's concept is now read from the paths held (`GameState.character_concept` is gone). Save format changed. No Elvira run yet: the one that closes step 18 plays these abilities too, and until then only tests hold them.

Quality gate: 2130 tests, coverage 96.51%, mypy clean on 283 files, pylint and ruff clean.

## [2026.12.26.3] — 2026-12-26

Several bonuses on one roll, the ground step 18 builds on: the Brain names in `bonus_ids` every bonus whose condition the action meets, where `bonus_id` held one, and their adds stack. The classic rules text gives an action roll any adds its move and assets offer ("one or more bonuses called adds"; the Ironsworn SRD, read 2026-12-26), so one bonus a roll was a limit of the engine's own. One asset still gives a roll one add, its highest, since an ability may replace another of the same asset, and one connection aids it, as classic adds +1 "if you share a bond"; whether Starforged lets several connections aid one roll needs its book.

Found on the way and fixed:

- The momentum a bonus gives on a hit was taken as soon as the dice fell, so a miss turned into a hit by burning momentum never brought it, and the narrator was not told. It now comes with the move's outcome, as a consequence like any other.
- A move's fixed legacy ticks, such as Forge a Bond's, shared the outcome's one legacy field with the reward by rank, so a move that gives both would have lost one. They are marked at once (`OutcomeResult.legacy_fixed_ticks` is gone).
- A successor who chose the same path or asset as the character before them inherited its upgrades; `GameState.asset_abilities` now starts empty with a succession.
- A held asset the setting does not know stops with an error wherever the engine reads the assets held (`ruleset/assets.py` → `held_assets`); the bonuses passed over it in silence. Every asset a creation offers in the four settings is known (225, tried).

The checker found that the first version stacked replaced adds and several bonds, and gave a progress roll a bonus's momentum; the rules above came from it. Save format changed: the turn's snapshot holds the Brain's answer. No Elvira run: the change to the Brain's prompt is read in the run that closes step 18.

Quality gate: 2078 tests, coverage 96.37%, mypy clean on 281 files, pylint and ruff clean.

## [2026.12.26.2] — 2026-12-26

Elvira typed and both checks that ban `Any` on, roadmap 9y.3h, which closes step 9y: mypy runs with `disallow_any_explicit` and ruff with `any-type`, over `src/`, the tests, and Elvira, from the pre-commit hook and the quality gate alike (CONTRIBUTING.md, Code standards). Step 18 is NEXT STEP; DONE keeps 9y's summary, and its releases leave this log.

- **Her config** is read by the engine's strict reader into dataclasses (`tests/elvira/elvira_bot/config.py`), so a key she does not know, one she lacks, or a value of another type stops her start, and a scenario names only the keys it needs, the rest read as unset, as a setting's yaml does. The command line, the scenarios, and the model comparison change it by replacing fields, and her WebSocket mode takes its port as an argument, where the config carried it as a key of its own.
- **Her records** are dataclasses: the judge's verdict, read from the judge's JSON with each value's type checked, the token use, the Director's guidance, the scenario's aims, the succession, the corrections, the summaries, and the coverage. Her report reads as before.
- **What the server sends her** is read field by field with its type checked; her client takes its socket as a small protocol, which her test's double meets.
- What the typing found and removed: creation read five keys her config has never held (paths, truths, assets, a vow's rank and subject), and `TurnRecord.has_issues` had no reader. In WebSocket mode a turn, a correction, an epilogue, or a chapter start that ended without its narration counted as an empty success; it is now an error, the first of roadmap 9w.1's faults. Her personas and prompts are checked as text where they are read, and the token totals are counted beside her meter (`tokens.py` → `aggregate_token_stats`), where the report and the console summary both count them.

Measured: mypy's `disallow_any_explicit` and ruff's `any-type` find nothing, where mypy found 557 when step 9y began and ruff 103 this morning. Quality gate: 2073 tests, coverage 96.38%, mypy clean on 281 files with both checks, on Windows and with `--platform linux`, pylint clean, ruff clean on every rule outside the ignores. Only Elvira, the tests, and documents change, so the session read the whole diff back itself. Elvira's dataclass defaults and the other faults of roadmap 9w.1 stay for that step. Save format unchanged. No Elvira run: what she plays and sends is as it was, which her smoke tests play in both modes on the mock provider.
