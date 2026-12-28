# Straightjacket — Roadmap

Internal working doc: what gets built next, and in what order. The rules every change keeps and the checks before a commit are in CONTRIBUTING.md, the audit method in AUDIT.md; this document adds only the order of work and the decisions later steps rely on. What concerns the sessions with the user is in CLAUDE.md.

## How the roadmap works

The steps are the order of work: NEXT STEP first, then the others in their order, DONE at the bottom. Nothing is worked on outside a step; a new finding becomes a substep of an existing step or a new step in the same commit. A step takes one or more sessions of one or two releases each (CLAUDE.md, Sessions with the user): read the code, build, test, and delete what the step made obsolete. When reality diverges from the plan, the roadmap changes in the same commit; it never claims what the code contradicts.

The roadmap stays short. A later step is a sketch: its aim, its substeps where they are known, the decisions taken with the user, and the facts a session could not find again in the code, the data, the CHANGELOG, or `docs/`. Its definition of done and reference patterns are written when it becomes NEXT STEP. What CONTRIBUTING.md, AUDIT.md, `docs/`, or the CHANGELOG already says is pointed to, not repeated.

**What a step says about itself.** A step or substep that needs more than the code opens with it:

- **Source:** where its rule stands. Every step that touches a rule first reads its entry in `docs/sources.md`, `docs/classic.md`, `docs/starforged.md`, or `docs/isles.md`, which hold the books against the engine, step by step; a line here names only what else it needs.
- **Waits for:** a question to the user (Questions for the user below) or another step. A session builds nothing that waits: it goes on with the next substep that does not, and says so. A step of which only waiting substeps are left keeps its heading and those substeps in the list, the next one becomes NEXT STEP, and what waited is built as soon as its answer or step is there.

**Faults come first** (the user's choice, 2026-12-27). A fault found in the game as it runs, which needs no later step's design, goes to the front as a substep of NEXT STEP, not to the later step whose area it touches. Once NEXT STEP's planned substeps are done it takes no more: a fault found then opens a fault step of its own, which comes next, so that a step always closes.

**When the user plays.** After steps 9ad, 9af, 9ag, 20, 9u, 10b, 13c, 16, 24, 28b, and 29 the game has something new to hear, so the session that closes one tells the user in a few sentences what to try. The work goes on meanwhile; what they find becomes a substep, a fault at the front.

**Closing a step.** The checks of CONTRIBUTING.md pass; the step moves to DONE, cut to what a later session needs, and its entries leave the CHANGELOG (CONTRIBUTING.md, Workflow step 6); the next step becomes NEXT STEP with substeps, a definition of done, and reference patterns; and a decision later steps rely on goes under Decisions. The step's area is read against the source rulebooks and, where it touches the architecture, the design document; a departure goes to `docs/divergences.md`.

## Questions for the user

The one list of what only the user decides (CLAUDE.md, What a session asks before it builds). A question goes here the moment a step meets it, with what the session advises, and the substeps that wait for it name it. A session puts to the user, at its start and at most five at a time, the questions NEXT STEP and the step after it wait for and those the order of the steps hangs on. An answer goes to Decisions and the question leaves; its number is not used again.

**To ask now:** nothing. Steps 9ad, 9ah, 9af, and 9ag wait for no answer; Q29, for step 18, is the first that comes near.

**To ask when their step comes near:**

- **Q6 — A theme per tone** (9j.3). The Adventure Crafter lets the kind of story pick which of its five themes comes first. Advice, beside the book's own translation (`theme_translation` in `data/adventure_crafter.json`): dark_gritty and slow_burn_horror tension; pulp action; grounded_drama and melancholic personal; tragicomic and cozy social; fairy_tale mystery; epic_heroic and serious_balanced none, so rolled.
- **Q7 — Who picks a successor's inheritance** (9t.3). Continue a Legacy offers a choice per legacy track. Advice: the player, since a new character is being made then and no scene waits.
- **Q8 — What the player declares about the world** (9u.5). As sketched, fate can answer "there is a well" with no. Advice: yes, at good odds, and without a roll where nothing hangs on it.
- **Q9 — What the AI Director keeps** (11.0). Advice: only wording, such as the agenda of an NPC who becomes important, and no more say in what happens next or what an NPC does, which the systems of steps 12 to 14 take over, each part leaving only with what replaces it; its tool goes; and it runs when an NPC becomes important, not every three scenes.
- **Q10 — An NPC who dies off screen** (11b.3). Advice: only by a cause the player could have seen coming, a full threat or goal clock, never by one random event.
- **Q11 — The opening** (10b). An incident starts the story: Starforged has a table for it, Sundered Isles four tables it suggests, and classic the quest starters of its truths, regions, and foes; the player picks or rolls. Advice: roll three and let the player choose at creation; the rest of the start the engine rolls.
- **Q12 — How a chapter ends** (32b). The Adventure Crafter ends an adventure when its main plotline is resolved, and Starforged's book starts a new chapter after a cliffhanger or a resolved thread; neither counts scenes. Advice: follow it, and ask the player before the chapter closes.
- **Q14 — A tool for setting authors** (36). Nobody but the maintainer's sessions makes settings. Advice: drop the step.
- **Q15 — The ruleset that is not Ironsworn** (37): which system, and with which setting. The user has none in mind, thinks of Cyberpunk, and wants to see which games have a book for solo play (2026-12-27). Read online that day: Cyberpunk RED has one, Single Player Mode (2025), but its publisher lets an app hold no more than a summary of its material, and only for free (https://rtalsoriangames.com/homebrew-content-policy/). Cities Without Number, cyberpunk too, gives the text of its rules away under CC0 (https://www.drivethrurpg.com/en/product/452790/cities-without-number-system-reference-document), and Mythic and the Crafters are its solo book. Advice: that one. Asked when all the steps before 37 are done (Decisions, Other systems later).
- **Q17 — A connection that fails the test** (9t.2). On a miss, Starforged's Test Your Relationship lets the player lose the connection or swear a vow to prove their loyalty. Advice: ask the player.
- **Q18 — What becomes of the player's wishes** (9u.4). Advice: they go on Mythic's list of threads, so that they come up by chance and more often the longer they matter, not at a set moment.
- **Q19 — When something crosses the player's path** (10.2). Advice: on arriving somewhere new and on a miss while travelling, at odds that rise with danger, never twice in a row.
- **Q20 — Which setting's assets come first** (20). Advice: the one the user plays. Sundered Isles plays 31 of Starforged's paths and six of its deeds too (9af.2), so choosing it brings 20.6 and 20.7 along.
- **Q23 — A failed Sojourn** (9t.2). On a miss the community asks something, and accepting makes it a strong hit. Advice: ask the player.
- **Q24 — When the world's clocks move** (9v.1, 9v.2, 12, 14b). By the book once a session, or when much time passes; the engine knows no sessions. Advice: when much time passes in the story, such as a Sojourn or a journey.
- **Q25 — What Sundered Isles leaves open** (28, 28b). The cursed die, wealth with the ship's upkeep, and two realms beside the sea, the sky and the stars, which read the same tables in another light. Advice: the die yes, wealth later if the user misses it, the realms not, with an entry in the register.
- **Q26 — How Delve is played** (13b.5, 26). It cannot be chosen today, so nobody reaches its moves; only its threats play, in classic. Advice: as part of classic, whose expansion it is, not as a setting of its own.
- **Q28 — What a beaten threat teaches** (9v.3). A vow fulfilled against a threat at half its menace or more gives 2 experience, in every setting and from no source. By two reviews Delve gives 1, on a strong hit, when the menace is at least the vow's progress; the rule itself was not found. Advice: take that, for Delve's threats only.
- **Q29 — How much assets may add to one roll** (18.2b). Sundered Isles offers the Rule of 3 to who wants it: at most three assets, and +3 from them, on one roll. The engine adds without a limit, which weighs more with every ability steps 18 to 20 bring. Advice: take it in Sundered Isles, whose rule it is.
- **Q30 — Which danger is which clock** (9v.2). Starforged's book has two: one that runs off stage and that no miss fills, and one at hand that fills when things go wrong. Advice: a danger the character faces now, in the scene or on a journey, is the second; every other the first, until the character meets it.
- **Q31 — A peril of the place** (10.7). The book leaves open whether a place's own peril comes instead of the usual price or on top of it. Advice: instead.
- **Q32 — How wild the story gets** (32). Mythic has calmer variants of its chaos rule. Advice: the player picks at creation, with the usual rule preset.

## Reference patterns

- New AI-call wrapper: `ai/brain.py` → `call_brain` for a call the turn cannot do without, `ai/blueprint_voicing.py` → `call_blueprint_voicing` for one that degrades.
- Director tool: `tools/builtins.py` → `query_game_state` (`docs/ai.md`, Tool calling and prompt injection).
- Strict nested domain lookup: `gamemaster/stance_gate.py` → `resolve_npc_stance`.
- New yaml-backed config section: a field on its layer's settings class (`GameMasterSettings` in `gamemaster/config.py`, `RulesetSettings` in `ruleset/config.py`, `CrafterSettings` in `crafters/config.py`, or `EngineSettings` in `engine_config.py` for `engine/`), with its dataclass in `gamemaster/config_types.py`, `ruleset/config_types.py`, or `engine_config_dataclasses.py` (required fields, no defaults); `serialization.py` → `build_strict` binds it by its annotations.
- New template text: `prompts/*.yaml` for AI-facing text, with narrator-facing blocks in `prompts/blocks.yaml`; the engine's own texts the AI reads in `engine/` (the consequence labels in `engine/ai_text.yaml`, the sentences the narrator is told in `engine/consequence_templates.yaml`, the flags of a meter at zero in `engine/narrator_status_descriptions.yaml`); `strings/*.yaml` for user-facing text; the layer's own yaml folder (`gamemaster/`, `crafters/`, `ruleset/`) for a rule's values; `engine/*.yaml` for engine-internal values that are no rule.
- Subpackage with a public API through its `__init__.py`: `engine/correction/`.
- Large container split: `gamemaster/config.py` beside `gamemaster/config_types.py`.
- No post-hoc validators of AI output: "No narration validator" in `docs/divergences.md`.
- A move the engine makes without a roll: `quest/reach_a_milestone` in `offered_without_roll` (`ruleset/move_availability.yaml`), its `no_roll` effects in `ruleset/move_outcomes.yaml`, made by `ruleset/make_move.py` → `make_move_without_roll` (`docs/ruleset.md`, Moves without a roll).

## Decisions referenced by later steps

**Bound to the rules (9h).** The user wants the game bound to the engine and its rules as tightly as it can be: what the rules, the source data, or the story already know is read and acted on or told. A field without a reader is first a missing reader (AUDIT.md, principle 5). Every step that brings source data into play first reads what Datasworn carries for its mechanic (roll instructions, named results, texts) and builds on that rather than on rules of its own. Data the engine holds and does not yet read is named in the step it belongs to, or in 13b when no step names it.

**Four layers (9n).** The user's choices. Mythic is the game master over whatever system is played, the Crafter books add content to it, and the ruleset and the setting are separate layers, even while every shipped setting runs on an Ironsworn ruleset, with as little as possible fixed in Python. How the layers depend on each other and read their yaml is in ARCHITECTURE.md (The four layers).

- **Where a step builds.** A step that adds the rules of a system (9af, 9ag, 9t.2 to 9t.4, 9k, 9v.2, 9v.3, 13b, 18 to 20, 25, 26, 28 to 29) builds them in the ruleset; one that adds world content (10, 10b, 27) in the setting; one that extends Mythic or a Crafter (32b, 9j, 9t.1, 30 to 35, the Location Crafter of step 10) in its own layer; and what holds under any system, such as NPCs, factions, and the clocks of 9v.1 (11 to 13, 14a to 16, 21 to 24), in the game master's.
- **The game master's questions.** Where the game master needs to know something of the system, the system's own rules leave it first, and what remains it asks in its own coarse words, which each ruleset answers from its yaml (`docs/gamemaster.md`, Questions to the ruleset). A value the turn already hands along stays a parameter.
- **Threats belong to the ruleset** (Delve's menace, ranks, and Forsake Your Vow): the game master and the crafters ask for a new danger in their own words, and each ruleset decides what it becomes, which keeps the most room for other systems.

**Endings are the player's (2026-12-27).** The user's choices. Before something ends a character's story or puts it at stake at the character's own hand, the game asks the player: at Fated's fulfilled background vow, in classic as in Starforged, and before Sorcerer's reroll that leads to Face Desolation. A no to the first leaves the vow unfulfilled and the character plays on. What the dice of Face Death and Face Desolation decide stays theirs. On their weak hit the player chooses between dying in a noble sacrifice and returning bound to a vow, and where stress makes the character give up a vow, the player names which. Someone who still bears the mark of an earlier return (doomed, in classic cursed, or tormented) may return again with a second vow, where a strict reading of Starforged's rule on impacts leaves only the sacrifice, so that the choice stays theirs.

**Four lasting choices stay the engine's (2026-12-27).** The user's choice. At health or spirit 0 a miss marks the passing condition before the lasting one, and rolls the move's table only when both are marked; a bond forged in Starforged makes the connection help more and never gives them a second role; classic's Test Your Bond on a weak hit keeps the bond and tells the proof they ask; and Fated always takes its rescue from death, as a redeemed Oathbreaker always gives up the asset for the stat.

**The vow a character starts with (2026-12-27).** The user's choice, by the books: the background vow is epic, a lifelong aim that hardly moves, and in classic extreme or epic as the player picks. A second, smaller vow starts the story, sworn with a roll after the incident that sets it off, since the epic one alone would make a new game feel stuck. The answer named Starforged and Sundered Isles; classic's text, read after it, says the same (`docs/classic.md`: A5), so it holds there too.

**A foe hits by their rank (2026-12-27).** The user's choice, by the books, knowing that fights become harder: 1 to 5 in classic, and 1, 2, 2, 3, 3 in Starforged and Sundered Isles, from troublesome to epic. Outside a fight a price stays 1, as Starforged advises who plays alone to start light. In classic the character hits by the book as well, the user's choice in place of the 1 harm chosen in October: 2 harm with a deadly weapon, such as a sword, an axe, a spear, or a bow, and 1 without, the Brain saying which the character fights with.

**What an asset asks before it is taken (2026-12-27).** The user's choice, in every setting as Starforged's book has it. A deed in play ("Once you Forsake Your Vow...") bars the asset until it has happened, at creation always, but for classic's assets that ask for a bond, which a bond marked at the start meets, as its text says (`docs/classic.md`: 18.4). A thing the character has ("If you wield a bow...") does not bar it, and becomes a condition of the ability's clause (18.2b). The companions' line of flavour asks nothing.

**A budget for Elvira (2026-12-27).** The user's choice: $5 a step, within which a session plays runs without asking, still only where a run makes a real difference (CLAUDE.md, Elvira runs). A turn costs about 16 cents on Opus 5.6 (`docs/ai.md`), a run of 15 turns about $2.40. What a run cost stands in its CHANGELOG entry, and more than the budget is asked first.

**NPCs trust slowly (2026-12-27).** The user's choice: what opens an NPC's agenda and instinct comes about halfway the scale of closeness, their secrets near the bond.

**Every asset works soon (2026-12-27).** The user's choice: steps 19 and 20 come right after 9w.

**No book needed (2026-12-27).** The user wants nothing skipped for want of a book, and the books' rules turned out to be lawfully online (`docs/sources.md`).

**When a generator fires (9d).**

- A place is generated when the Brain moves the character to a place that is neither a generated place nor in the location history: the Brain names the place's kind from the engine's list, and the engine rolls it.
- An NPC's name is rolled when the metadata extraction registers a new NPC.
- Altered and interrupt scenes get no generator, since Mythic's random events serve them.
- Facts go through `generate_fact`, which returns a `ResolvedFact` from Mythic's fate, and entity categories through `generate_entity`, which returns a `GeneratedEntity` from the role tables its setting names, both behind the registry in `gamemaster/generation.yaml`. Later categories (encounters, waypoints, sites, NPC tiers) follow both choices.

**Each spawn source names its own entities** from what it naturally has, as threats and clocks do (`docs/ruleset.md`, Threats; `docs/gamemaster.md`, Clocks).

**Track-type composition (Option C).** Domain objects that own a progress track (expeditions, sites, thread tracks: steps 25, 26, 31) hold a `progress: ProgressTrack` field plus their own. Rejected: inheriting from ProgressTrack, which would push domain concerns onto a primitive used everywhere, and a registry with a `kind` discriminator, which adds a lookup at every callsite.

**Categorisation follows implementation.** `available_moves` keeps `no_roll` and `special_track` moves from the Brain unless `offered_without_roll` names them, so `test_every_implemented_move_has_real_category` checks implemented moves only; a move that joins that list gets its category, availability, and outcomes in the same commit (9k, 13b).

**Tone (9h).** The player picks a tone at character creation, preset to the setting's `default_tone`; it is the narrator's tone authority. Since 9i it no longer picks a chapter's structure.

**Other systems later (9i, 2026-12-27).** The user sees the project as a system to be built, on which other RPGs can run too, with Mythic and the Crafters staying as the layer above, so that the engine and not the AI decides whatever system is played. What a step builds above the ruleset speaks the game master's words (an action's outcome, not Ironsworn's hit and miss). This game is finished first: no whole new system is added before every other step is done, but the engine is made as fit for one as it can be on the way (the user's choice, 2026-12-27). So 9ah keeps what is bound to Ironsworn from growing, 9ai moves it behind questions before the world and its people are built on the turn, with a made-up ruleset that lives in the tests alone, and 37, the last step, brings a real one.

**Each ruleset by its own books (9j).** The user's choice: the systems stay apart, so that another one can take a ruleset's place later, and a ruleset's rules come from its own books and their expansions, not from another ruleset's. Threats with a menace track are Delve's, an expansion of classic, so classic advances them by Delve's Advance a Threat; Starforged and Sundered Isles, whose books keep their dangers on campaign clocks, play threats by step 9v. A rule a ruleset lacks, such as a connection's aid (`connection_aid`) or a forsaken vow's cost (`cost_by_rank`), is set per ruleset in its yaml.

**Revelations and Kishōtenketsu (9i).** The user's choices. Kishōtenketsu came from EdgeTales, where an AI wrote the whole blueprint, and skipped the Adventure Crafter; it is gone, so every chapter's plan comes from the Adventure Crafter, flexible and unpredictable as the user wants it. Each act has one revelation from its own turning point, which lands when its keyed scene fires, at the latest at its act's end, on a turn that does not fail, a dialog included (`docs/story.md`, Revelations).

**From EdgeTales to the sources (9r).** The user's choice: the engine moves as far as it can from what came with EdgeTales to its own systems and the sources. AUDIT.md's principle 6 holds the rule: every rule that decides the fiction has an origin, and one from EdgeTales without a source leaves only in the step that replaces it or routes its work to a system the engine already has, unless it never worked.

**Sources bought when a step needs them.** A Word Mill book or Mythic Magazine issue is bought only for a gap the setting's Datasworn data, Mythic 2e, and the Adventure Crafter leave, when a step needs it. A session reads the candidates' product pages and free previews itself and asks the user only where a gap is left; a compilation is chosen when several needed issues fall in it and it costs less than buying them apart. A candidate that fills no gap leaves the list. The Creature Crafter is left out, since it adjusts stat blocks Ironsworn's foes do not have. Candidates, by title in Robin's subject index of Mythic Magazine (linked from Word Mill's Mythic Magazine page), not yet read:

- 9j: #5 Combining Mythic With The Adventure Crafter, #57 Evolve Adventure Settings With The Adventure Crafter, #64 Adventure Crafting Mythic.
- 10: #2 Randomized Location Crafting, #16 Location Crafting Random Cities, #36 Location Based Adventures, #61 The City Crafter, where the Location Crafter and the setting's tables leave a gap.
- 11 and 11d: #8 Generating Compelling Backstories, #41 The Villain Crafter, #63 Rivals, and #45 One-Page Character Crafter only where the Adventure Crafter's character tables fall short.
- 12 and 13: #39 NPC Evolving Motivation Rules, #9 Generating NPC Behavior With Fate Questions, #1 Behavior Checks Simplified, #12 RPG Social Skills With Mythic's Behavior Check, #58 Creating Dialogue With NPCs.
- 14a to 16: #49 The Society Crafter, #63 The Campaign Crafter.
- 14c: #30 Dealing With Solo Adventure Pacing, #32 Dealing With Time Pressure.
- 21 to 24: #24 When Characters Distrust Each Other, #14 Emotional Quest Adventures.
- 25 and 31: #25 Handling Long Journeys In Solo Play, #53 Discovery Prompts.
- 27: #3 Random Dungeon Crawl Generation, only where a site's own tables leave a gap.
- 29: #32 "Gather A Crew" Mythic Adventures, #54 Simplify Playing Parties Solo.
- 32: #34 Fluid Scene Structure, #10 Starting, And Ending, Scenes, against the register entry "Chaos factor per turn".
- 32b: the 9j candidates #5 Combining Mythic With The Adventure Crafter and #64 Adventure Crafting Mythic, where Mythic 2e and the Adventure Crafter leave open when an adventure ends.
- 33 and 34: #18 Specialized Meaning Tables, #22 MORE Specialized Meaning Tables!, #40 Meaning Table Collections, beyond the 45 tables of Mythic 2e.
- 35: #56 Detail Check Revisited, #61 Degrees of Fate.

---

## NEXT STEP — 9ad: Faults in the game as it runs

Faults the planning of 2026-12-27 found in later steps, or in the releases of that week, that need no later design. Each was seen in the code. Nine to eleven releases, in the order the substeps stand here, whatever their numbers; an Elvira run closes the step, since 9ad.3, 9ad.6, 9ad.7, 9ad.13, and 9ad.15 change what an AI is told.

**9ad.11** Delve's threats by Delve's text (`docs/isles.md`: A1 to A4), which classic plays now and Starforged until 9v; it comes this early because it ends vows that should stand. A mark of menace fills one box of ten, whatever the threat's rank; the engine fills by rank, so a dangerous threat forces its vow forsaken in half the time and a troublesome one sooner still. Fulfilled with a miss and taken up again, the vow keeps its threat with a new goal and an empty track, and that miss does not advance it. The goal is rolled on the table of the threat's category, so a threat a random event starts gets its category from Delve's Category table, where today it is `emergent` (`ruleset/threats.yaml`) and has no table. Forsaken before the track is full, the threat reaches its goal, and the narrator is told. And only a strong hit defeats it: on a weak hit it stays, as a danger no vow faces, with a new goal and an empty track, and the narrator is told that it shows a new side or comes back.

**9ae.1 and 9ae.2** come here from the audit step 9ae: `web/handlers.py`, 650 lines and the longest file, and `game/turn.py` with `prompt_shared.py` are split by concern (AUDIT.md, principle 1) before 9ad.2 makes the first two grow, since the user wants the refactor first and then the fix. Each is a release of its own: no behaviour changes, and the tests stay as they are but for their imports.

**9ad.2** In two releases: the pause in the middle of a turn with the burn the engine withholds, then the two choices with the mark. The other choices the user takes back: at the brink the noble sacrifice or the vow, extreme or in classic also formidable, and which vow is given up. Each is a choice among two answers or more, where the burn's is a yes or a no; a reload, a reconnect, a correction, new input, and Elvira treat it as the questions there are (ARCHITECTURE.md, Questions about a turn). With it comes the burn the engine withholds (`docs/starforged.md`: A4): after a roll it makes itself, Face Death included, the player may burn momentum as after any other. Someone who still bears the mark of an earlier return keeps both choices, and the mark then stays until every vow bound to it is fulfilled; today the first one clears it (`ruleset/tracks.py` → `complete_track`). Face Death and the giving up come in the middle of a turn, as follow-up moves, also on a turn without a roll, so the turn has to be able to stop there and go on after the answer, which the questions there are do not need: they stand before the first die or after the telling (`docs/gamemaster.md`, Questions to the player). The register's reason for fixed choices, that a menu breaks the text-only flow, then holds for the light ones only, as it says already.

**9ad.3** An NPC's description loses what was known. The metadata extraction is asked for newly established facts, and `gamemaster/npc/processing.py` → `_apply_description_updates` puts them in the place of the whole description (found in 9ac). The Director's reflection does the same with a text its prompt holds to 100 characters (`director.py`, updated_description). Both add to what the description held and neither replaces it, without growing past what the prompts can carry.

**9ad.4** In two releases: the adds, then the role. Several connections aid one roll in Starforged and Sundered Isles. **Source:** the Starforged playkit (`docs/sources.md`), which stacks every add on an action. `ruleset/bonuses.py` → `chosen_bonuses` lets one connection aid whatever the ruleset, which is right for classic only, whose moves add +1 "if you share a bond"; the Brain's prompt says the same. With it come the adds Starforged's own moves give for a connection, which ask for no role and give no momentum: Swear an Iron Vow +1, or +2 with a bond, and Test Your Relationship +1 with a bond (`docs/starforged.md`: A7); a vow sworn to a connection without a bond is then known as made to them too (`vowed_to`). And the connection gets its role, which the aid depends on and nothing keeps (A8): the one the story already shows, named by the Brain, and otherwise one from the setting's role table. In classic the Brain is told which moves add for a bond, which Datasworn says and the engine can read (`docs/classic.md`: A12). An add that stands in the place of a bond's, classic Storyweaver 2's +2 "instead of +1", no longer stacks.

**9ad.5** The Adventure Crafter's five themes are ranked once each. **Source:** its preview. `crafters/adventure_crafter.py` → `assign_themes` rolls each of the five anew, so a chapter can have one theme three times and miss another. It then rolls on the JSON's random themes rather than the copy in `theme_die_table` (AUDIT.md, Open). In the same data the plot point Innocent becomes Innocence, in `data/adventure_crafter.json` and in the user's repository `aradix85/wordmill-data`, from which `data/data.py` downloads that file.

**9ad.13** What a plot point means, brought forward since the user wants it (2026-12-27). The Adventure Crafter explains each of its 186 plot points, its character traits, and its Meta results in a few sentences, and the engine holds only their names, so the voicing and the narrator guess. The texts join the same two copies of the data (`docs/sources.md`, Online), under Word Mill's licence, and reach the AI with the plot point; the Meta results' texts wait there for 9j.7, the traits' for 11.1.

**9ad.6** The Director does not get all it asked for. `director.py` → `call_director` cuts the tool's answer at `truncations.prompt_xxlong`, 2000 characters, in the middle of its JSON, so in a game of two NPCs the second, with its id, never reached it (found in 9ac). Every NPC due for a reflection reaches it whole, until 11.0 decides on the tool.

**9ad.7** The opening extraction's system prompt asks for "the named NPCs", its request for every character the player meets, so an unnamed smith or mechanic is registered or not by which line a model follows (found in 9ac). Both ask for every character the player meets, named or not.

**9ad.8** The bands of closeness (Decisions, NPCs trust slowly) fit its scale of 0 to 10: `gamemaster/stance_bond_buckets.yaml`, the bond points and thresholds of `gamemaster/information_gate.yaml`, the thresholds of `gamemaster/position_resolver.yaml` and `gamemaster/effect_resolver.yaml`, which count 3 as high, and `description_dedup.bond_multiplier`, which weighs closeness three times when an NPC retires; all were set for EdgeTales' bond of 0 to 4. The gate's points for scenes known and for questions answered are set with them, since four scenes known now open an agenda without any closeness. With them, a gate no longer falls when consolidation takes an NPC's oldest memory, since scenes known count from it.

**9ad.9** A name the engine rolled stays. A rename the extraction reports by id renames even an NPC whose name was rolled (`gamemaster/npc/processing.py` → `process_npc_renames`), and a full name sharing a word with the narrator's first label, which every rolled NPC keeps as an alias, replaces it. Neither does any more: the reported name becomes an alias, and only the player's own `##` correction renames such an NPC.

**9ad.10** What an NPC thinks of the player stays theirs until they would show it. The information gate filters only the target, so an activated NPC's reflections reach the narrator at any gate (found in 9r).

**9ad.12** Small ones, each a line or two (`docs/starforged.md`: A6, A10, A12, A13; `docs/isles.md`: A10; `docs/classic.md`: A8 to A10, A12):

- Pay the Price's delay costs momentum, in classic by a row of its own words;
- Repair leaves the offer until step 19, since it can only cost;
- a legacy track once filled and cleared rolls as 10;
- overcoming the obstacle of a missed vow is no milestone, and in classic the vow gets no progress before it;
- classic's Forge a Bond rerolls any dice after a vow fulfilled to their benefit, and leaves the offer for who is bonded already, where each hit now marks another tick;
- Heal on someone else is told and no longer heals the character, in every ruleset;
- classic's Resupply takes -1 momentum for each supply that fits, and nothing while unprepared, when it leaves the offer;
- classic's Compel to learn something goes on to Gather Information with +1;
- a Move Toward event starts no progress clock any more: nothing ticks it, its name matches no track, and its keyed scene at full would hold back what its fill does (`gamemaster/clocks.py` → `resolve_clock_fill`), so `ruleset/tracks.py` → `complete_track_of_clock` never acts. The event is told, as Mythic has it.

**9ad.15** An action without risk needs no dice, in every ruleset (`docs/classic.md`: A11). `prompts/brain.yaml` makes everything but conversation a move with a stat, so walking through a door can cost a price. The Brain gets a way to say that nothing is at stake, and such a turn plays as one without a roll. The step's Elvira run shows whether it is used too much, since a player who never rolls has no game.

### Definition of Done

- Each fault has a test through the real path that fails without its fix, and the register and `docs/` say what now holds.
- No story ends, and none is put at stake by the character's own hand, without the player's yes; what the dice of Face Death and Face Desolation decide stays theirs.
- The user is told what to try (When the user plays).

### Reference patterns

- A question to the player: its dataclass in `game/turn_types.py`, asked in `game/turn.py` (`_play_turn` before the first die, `_offer_after` after the roll), its yes in `game/turn_offers.py` → `take_up`, its message in `web/serializers.py` → `question_message`, its dialog in `web/static/index.html` → `ask`, and Elvira's answer in `runner.py` and `ws_runner.py`.
- An effect of an ability: a clause in `ruleset/asset_abilities.yaml` (`docs/ruleset.md`, Assets).
- A rule set per ruleset: `connection_aid` in `ruleset/roll_bonuses.yaml`.
- Tests through the real path: `tests/test_vow_abilities.py`, `tests/_creation.py` → `create_game`.

---

## Next steps

Sketches, in the order of work. Step 18 is worked out already. The road in stages, so that each step has its place in the whole:

1. **What plays wrong today,** and a start and fights by the books: 9ad, 9ah, 9af, 9ag.
2. **Every asset in play:** 18, 9w, 19, 20.
3. **Story, moves, dangers, and the telling by their sources:** 32b, 9j, 9t, 9u, 9k, 9v.
4. **The ground for what follows:** 9m, 9ae, 9ai, the last making the engine fit for another system without adding one.
5. **Places, the start of a campaign, and people:** 10 to 13c.
6. **Factions and relationships:** 14a to 24.
7. **Journeys, sites, and the sea:** 25 to 29.
8. **Mythic's remaining tools:** 30 to 35.
9. **Another system,** once all of the above is done: 36 and 37.

Steps 11b, 11c, 11d, and 14c take ideas from EdgeTales: reimplement them, do not port code, and credit EdgeTales in the CHANGELOG entry that lands each.

**The Director's tools.** The Director has one tool, `query_game_state`; whether it keeps one at all is decided in 11.0, and a step that wants another decides whether it becomes a new tool or part of that one. A new tool works through the Director's two calls as they stand: the first offers the tools, the second gets their results as text.

- A round in which the model reads its results and calls again needs what was removed: the Anthropic adapter's `tool_use` and `tool_result` blocks and a place for the schema instruction when the last message is not the user's (`ai/provider_anthropic.py` and `ai/api_client.py` before commit 0514fd6), the id of each tool call (`ai/provider_base.py` → `ToolCall`), and a `Message` that holds more than text.
- A tool with parameters needs the schema built from its type hints and the check of the model's arguments (`tools/registry.py` and `tools/handler.py` before release 2026.10.18.8).

### 9ah — Nothing more grows onto Ironsworn

The game master and the crafters know no ruleset, which the import scan keeps (ARCHITECTURE.md). What lies above the layers does: 25 files of `ai/`, `correction/`, `game/`, `tools/`, `web/`, and the prompts import `ruleset` directly (counted 2026-12-27), and yaml outside `ruleset/` speaks of momentum, vows, spirit, and supply. Every later step would add to it unseen. Two scans, in one or two releases, no behaviour changed:

- **9ah.1** What is bound: a project-rule scan names each place above the layers that imports `ruleset`, and each yaml file outside it that speaks a word only Ironsworn knows, in a list that may shrink and not grow, as the orphan-symbol carve-outs are kept (`tests/_rules_orphans.py`); a file that is split may divide its entry over the parts, as 9ae does. A later step that needs the ruleset there asks it through a question instead.
- **9ah.2** What is covered: a scan holds that every move of the Datasworn files and every part of Mythic's and the Crafters' data is read by the code or stands by name in this roadmap or the register, so that nothing drops out unseen. Laid by hand on 2026-12-27 it found every part in its place.

Definition of done: a new import of `ruleset` above the layers and a move struck from the roadmap each fail a scan, shown by trying both.

### 9af — A character by the books

Who a player can be at the start is not what the books give, in every new game. **Source:** `docs/starforged.md` (A1, A2), `docs/isles.md` (A5 to A7), and `docs/classic.md` (A5 to A7).

- **9af.1** Starforged: two paths, the starship free, and one more asset: a module, a support vehicle, a companion, or a third path. Today the ship costs that one pick, and who picks otherwise has none.
- **9af.2** Sundered Isles: a ship free, by choice a Sailing Ship, which Datasworn lacks and its card gives, a Flagship, or none; then a support vehicle, a path, a companion, or with a Flagship a module. Its paths are its own 25 and the 31 of Starforged the book's guide names, with six of its deeds for later; Datasworn tags them (`sundered_isles.recommended` in `data/starforged.json`), all but Outcast and Vestige. `/advance new` then offers that deck too, instead of every Starforged asset. The choice of ship is what `creation_flow.has_ship_creation` announces and nothing reads yet; a Sailing Ship is no asset, so it is a fact of the start until step 19 gives vehicles a state.
- **9af.3** The background vow's rank by its ruleset (Decisions, The vow a character starts with), and the first vow, sworn with a real roll: troublesome or dangerous in Starforged and Sundered Isles, and in classic, which names no rank, the same. The incident it answers comes from the tables of 10b; until that step the player words it.
- **9af.4** Classic's background bonds: up to three at the start, a tick each, without a roll.
- **9af.5** A bond with a community, in classic: kept on its place, forged, tested, and marked at the start as a person's is, and the only kind that Sojourn, Draw the Circle, and Undertake a Journey add for. Today Forge a Bond without an NPC fails the turn.

Definition of done: every asset and rank creation offers is one the book offers, each setting's creation is played in a test, and `docs/settings.md`, which says each book offers only its own paths, says what holds.

### 9ag — Fights by the books

**Source:** `docs/starforged.md` (A3, A9, A11, 13b), `docs/isles.md` (A8, A11), and `docs/classic.md` (A1 to A4, 9ag). In every ruleset, each by its own text.

- **9ag.1** Every move sets who is in control: one that is no combat move, a suffer move too, takes the character in control on a strong hit and into a bad spot otherwise, unless its text says more. In Starforged and Sundered Isles React Under Fire and Gain Ground then stand in for Face Danger and Secure an Advantage, which leave the offer in a fight; in classic Face Danger stays, and Secure an Advantage and End the Fight are offered in control only.
- **9ag.2** A fight has more than one track: in Starforged and Sundered Isles one for each objective, in classic one for each foe or pack of foes, each with its name and rank; settling one goes on with the rest. Starforged's rank is formidable when nothing says otherwise, a step lower with good position or helpers, a step higher outmatched, which the Brain is told; a classic foe's rank is the foe's own.
- **9ag.3** A character can run, surrender, or let an aim go. Starforged and Sundered Isles have Face Defeat, without a roll, which clears the objective and pays the price; in classic a hit on Face Danger as a flight, or on Compel for surrender or a truce, ends the fight. Today a fight can only be left by one roll, and one walked away from stays open.
- **9ag.4** A foe's harm by their rank (Decisions, A foe hits by their rank; register "Pay the Price costs 1"), and in classic the character's own by their weapon (register "Classic harm is always 1", which leaves). Both in one release, since either alone tips every fight.

Definition of done: a fight with two tracks, one won and one fled, plays through the real path in a test for Starforged and for classic, and an Elvira run plays a fight.

### 18 — Asset mechanics beyond adds

Every character starts with paths and assets, and most of their abilities give only their add, so the rest is lost from the first turn. The abilities bound to a vow work since 18.1 (DONE). The step comes before 9w.1 to 9w.4 (the user's order). It builds on the clauses of `ruleset/asset_abilities.yaml` and the Brain's `bonus_ids` (`ruleset/abilities.py`, `ruleset/bonuses.py`; `docs/ruleset.md`, Assets).

**What Datasworn carries** (read 2026-10-24):

- Delve has no assets (`assets` is empty). Classic has 78 assets with 234 abilities, Starforged 87 with 261, Sundered Isles 60 with 180; every asset has three abilities. Ability 0 is enabled by default, except on 14 assets with none enabled: the ten classic companions (cave lion, giant spider, hawk, horse, hound, kindred, mammoth, owl, raven, young wyvern), classic's paths Battle-Scarred, Blade-Bound, and Shadow-Kin, and Sundered Isles' longboat.
- **Structural:** an ability's `enhance_moves` lists the moves it enhances (`enhances`, move ids, or null) with its trigger conditions, whose condition is prose (`text`). A condition's `method` is an automatic outcome where it names `strong_hit`, `weak_hit`, or `miss` (thirteen abilities, among them both Fated paths, Animal Kin, and Leader), and otherwise how its `roll_options` are picked (`player_choice`, `highest`). `roll_options` are other things to roll with (a stat, a condition meter, an asset's meter or option), not bonuses. `enhance_asset` changes the asset itself (six abilities). An ability's `moves` are asset moves of its own (classic 23, Starforged 12, Sundered Isles 14). An asset's `controls` are its meters and boxes (a companion's health with out of action, a starship's integrity with battered and cursed, classic's strength, wealth, and ritual meters); its `options` are fields the player fills in (a companion's name, a devotant's stat); Oathbreaker has `count_as_impact`.
- **Text only:** the add itself, every reroll (classic 28 abilities, Starforged 61, Sundered Isles 39), and every effect on a result ("take +2 momentum", "on a strong hit, mark progress"). These the engine encodes per ability from its text, as it encodes the moves' outcomes in `ruleset/move_outcomes.yaml`.
- **Upgrades:** Datasworn's Advance moves (`move:classic/quest/advance`, `move:starforged/legacy/advance`) give the cost but not which ability an upgrade enables; classic's companions say "If they don't have a starting ability, choose one". The books leave both to the player.

**The user's choices** (2026-10-24): the vow abilities come first; the engine decides rerolls, by a fixed rule, but for one that puts the story at stake, which the game offers (9ad); the player chooses which ability an upgrade enables and the starting ability where Datasworn enables none.

**18.2** The pipeline for every ability, in three substeps. Step 20 then fills the yaml per category of assets without Python.

- **18.2a** The inventory, in a file of its own under docs/ that goes when step 20 closes: every one of the 675 abilities sorted by what it does and when (sub-agents read, one per category), so that the clause words still missing are known before one is built. The outcome is that list of words, each with the abilities that need it, and the abilities no clause can hold, each with what the engine does instead; both go into step 20's substeps.
- **18.2b** The clause words the inventory names. An ability's add comes from its clause, with the moves it holds for, and the Brain is offered only the abilities whose `enhances` holds a move on offer, and gets nothing from one it names for another move. An add on top of another source's: Bonded 0 gives +1 more where a move adds for a shared bond. The rolls the engine makes itself, a chained move and Sojourn's second roll, pass the abilities as a follow-up move does. A clause hands on only its consequences and follow-up moves (`ruleset/abilities.py`), so an effect that marks progress or gives a reward by rank needs the outcome's other fields handed on too. A limit on what assets add to one roll waits for Q29.
- **18.2c** The proof: Starforged's seven deeds (21 abilities) play whole. An ability without a clause keeps its add from its text (`ruleset/bonuses.py`) until its category's turn in step 20, and that path goes with the last category.

**18.3** Rerolls beyond 18.1's rule (`ruleset/rolls.py` → `dice_to_reroll`): those with a price or a condition of their own, such as Tech's, which rerolls all dice on a weak hit, and Trader's, which rerolls an action die below the character's supply. A clause with an effect under `rerolled` is offered to the player today (`ruleset/abilities.py` → `reroll_at_a_price`), and the dialog's text (`ui.reroll_text`) says that its price can end the story, which holds for Sorcerer's alone: a milder price needs either the engine's rule or a text of its own, and one on a move that a bad spot turns down (`downgrade_in_position`) has to count that after the reroll too.

**18.4** Upgrades and starting abilities, chosen by the player (the user's choice): `/advance upgrade <asset> <ability>`, and character creation asks the starting ability of an asset with none enabled. What an asset asks for before it is taken is checked too (Decisions, What an asset asks before it is taken): its requirement in Datasworn (`requirement`, prose such as "Once you Forsake Your Vow..." on Oathbreaker, "If you wield a bow..." on Archer), and the epic background vow classic's Fated speaks of, which creation, where classic's player picks extreme or epic (9af.3), does not tell. Creation shows only the names of paths and assets, so it tells what a chosen one does too: Fated's vow, fulfilled, ends the character's story, which the player now hears first in `/tracks`. The register entry "Most abilities of an asset give only their add" loses its "in order".

**18.5** An asset's own state on the game state: its meters and boxes (`controls`; a companion's and a vehicle's with step 19), its options, and what `enhance_asset` changes.

Definition of done:

- An ability's effects come from yaml through one pipeline, so step 20 adds assets without Python; each effect is tested through the real path with real Datasworn ids as character creation stores them.
- Rerolls, upgrades, and starting abilities follow the user's choices; the register entry "Most abilities of an asset give only their add" leaves, or keeps only what step 20 still adds.
- An Elvira run where the narrator is told something new, within the budget (Decisions).

Reference patterns:

- An ability's effects: a clause in `ruleset/asset_abilities.yaml`, applied by `ruleset/abilities.py` → `clauses_met`, `dice_by_abilities`, `apply_roll_effects`.
- An add the Brain picks: `ruleset/bonuses.py` → `roll_bonuses`, `adds_of`.
- Effects from yaml: `ruleset/move_effects.py` → `parse_effects`, `apply_effects`.
- A vow the Brain links: `target_threat`, `ruleset/tracks.py` → `start_track`, `ruleset/threats.py` → `vow_against`.
- A move without a roll: `ruleset/make_move.py` → `make_move_without_roll`.
- A legacy track a rule marks: `ruleset/legacy.py` → `mark_legacy`.
- Tests through the real path: `tests/test_vow_abilities.py`, which creates its characters with their assets and plays turns.

### 9w — Elvira tests what the engine does

At the user's request, Elvira is to test during a run everything the engine does that a run can show; two hit-lists read her against the codebase (2026-10-23). A run in WebSocket mode records no coverage, and much a run reaches leaves no trace. The user put 9w before what remains of 9j; the order is step 18, then 9w.1 to 9w.4, then 19 and 20.

**9w.1** Faults in Elvira herself.

- The injected turn drops every warning, real ones too; a failed save only prints, so the load-back blames serialization; failed corrections and burns count as covered, and failed judgments are no problems; the game's and the judge's calls skip the retry wrapper; `--ws --matrix` plays direct mode.
- Her code breaks the rules the scans read only in `src/`: silent fallbacks, broad excepts beyond AI calls, dataclass defaults, domain lists copied into `invariants.py`, checks that cannot fail, dead code (a doubled report line, the `load_existing` path), the stale `[MoveOutcome]` prefix, and code the two runners copy from each other. The scans extend to `tests/elvira`.
- Her check for NPCs that change place unseen (`tests/elvira/elvira_bot/quality_checks.py`) counts an NPC as named only by a part of its name, not by the engine's `named_in` of 9s, so an NPC the narration names by a whole alias is reported as moved without being shown.

**9w.2** What a run sees.

- A count of each move played against the moves on offer; the scene type, position, and effect in the report.
- The engine's log prefixes she misses (scene, random event, NPC, complication, clock fill, succession, epilogue, roll, correction, blueprint voicing, parser), with targets for Face Death, the dying clock, a death that ends the game, an act transition, a keyed scene, a random event, a threat spawned or achieving its goal, legacy marks, the epilogue, and NPC renames, merges, and lore figures; the correction's kind and operations.
- Invariants on threats, impacts, legacy and experience, keyed scenes, the blueprint, the time of day, the dying clock, the caps on open clocks, the dead staying dead, and no escaped entity such as `&amp;` in what the extractions write (an NPC's name or description, the location, the scene context), since they read the narration escaped.
- The narrator's prompt held against the turn (its result, consequences, revelation, and the player's words escaped); the leak check on openings, the epilogue, and the recap; every engine tag of the prompt before the judge, who says whether each came across; and the prompt cache's reads in her meter.

**9w.3** What a run reaches.

- Scenarios for Starforged's connections and threats, recovery with marked impacts, a threat no vow faces, a death through Face Death, `/advance` with experience, a successor after a retirement and after despair, a longer second chapter, corrections made from the state (a rename, a place, a time, a merge, a split), hostile player text against the escaping, wishes and content lines, a forced match; and failures injected after several kinds of turn.
- The Brain has no hint for classic Forge a Bond (`brain_trigger_hints` in `engine/ai_text.yaml`), which the `bond` scenario's first run will show.
- Found in the `vow_fulfilment` runs after 9w.R: the scenario reached no milestone. Elvira's background vow is an oracle pair such as "Overwhelm Bond" (`tests/elvira/elvira_bot/creation.py` → `_roll_vow`), to which her player cannot tie a deed, so the Brain read her claims of completed steps as world shaping, Compel, or dialog, and with one directive she declared the vow fulfilled at once. The scenario needs a vow with a goal she can make headway on, named in the scenario or rolled from the setting's quest starters, and directives that name it; whether the Brain's hint for Reach a Milestone needs more is read after that run.

**9w.4** WebSocket mode plays the real handlers: coverage, the judge, and the checks of direct mode, shared rather than copied; the handlers' rollback under an injected failure; loading, the save list, deleting a player, `/advance`, retiring, succession, story completion, a dismissed epilogue, and a reconnect; the probes after later states.

Definition of done:

- Elvira's own faults are gone, and the project-rule scans read `tests/elvira` too.
- Every mechanic the substeps above name that a run can reach is counted, checked, or judged, and a scenario prepares what a random run seldom reaches; what the engine cannot reach yet is named with its step.
- WebSocket mode records coverage and runs the checks of direct mode through shared code.
- Elvira runs only where they make a real difference, within the budget (Decisions).

Reference patterns:

- A scenario: `tests/elvira/elvira_bot/scenarios.py` → `prepare_scenario`, its config in `tests/elvira/elvira_config.yaml`.
- A coverage target from the log: `tests/elvira/elvira_bot/coverage.py` → `EVENT_COUNTS`.
- What the narrator was told, read from its prompt: `tests/elvira/elvira_bot/judge.py` → `consequences_in`.

### 19 — Companion and vehicle assets

Companion health and vehicle condition tracks, with Withstand Damage as a suffer move.

- Companion Takes a Hit and Withstand Damage roll with the asset's meter, which `ruleset/roll_sources.py` → `roll_source_without_stat` then reads beside condition meters and connection ranks.
- An `/assets` command; companions and vehicles in `<character_state>`.
- Withstand Damage at 0 integrity rolls its own table, which the move carries (Sundered Isles' inside its own move).
- Repair returns to the offer (9ad.12). A battered vehicle's integrity cannot rise until Repair has cleared battered, for two of its points; only then does a point give +1. Datasworn's `prevents_recovery` leaves that empty, since integrity is an asset's meter (found in 9n.2h), so the engine states it itself. Battered and cursed count as impacts only aboard that vehicle, so the state knows whether the character is.
- Three kinds of vehicle at 0 integrity, the ways a companion is lost, which differ between classic and Starforged, and borrowed vehicles stand in `docs/starforged.md` and `docs/isles.md` (19). Sundered Isles has two supplies, the hold's and the carried, and its Resupply gears up from the hold, which the Brain never sees (`ai/brain.py` → `_ways` lists stats and condition meters only).
- Classic's companion is in danger on a 1 on the action die while its ability helps, and its Companion Endure Harm has no exchange on a weak hit, which `ruleset/move_outcomes.yaml` gives it (`docs/classic.md`: 19, 20).
- Overcome Destruction, a roll on the bonds legacy track for what a lost ship leaves behind, serves Starforged as much as Sundered Isles (`docs/starforged.md`: 28).

### 20 — Asset rollout per setting

Every ability plays through the step 18 pipeline, one substep per category of assets, each a session of one or two releases that starts from 18.2a's inventory. Delve has no assets of its own. **Waits for:** Q20, for which setting goes first. The add read from an ability's text goes with whichever category comes last.

- **20.1** Classic combat talents (14 assets, 42 abilities), with encumbered, which Ironclad marks and nothing does today, a heavy load neither (`docs/classic.md`: A12).
- **20.2** Classic paths, the first half (37 assets, 111 abilities in the two halves).
- **20.3** Classic paths, the second half.
- **20.4** Classic rituals (17, 51), with their own moves and the mystic-backlash oracle, which is for a match and for special moments; a ritual without a miss of its own pays the price.
- **20.5** Classic companions (10, 30), after step 19.
- **20.6** Starforged paths, the first half (46, 138 in the two).
- **20.7** Starforged paths, the second half.
- **20.8** Starforged companions, command vehicle, and support vehicles (19, 57), after step 19.
- **20.9** Starforged modules (15, 45), after step 19.
- **20.10** Sundered Isles paths (25, 75), Crew Commander's own rules in step 29.
- **20.11** Sundered Isles modules (16, 48), after step 19.
- **20.12** Sundered Isles companions, deeds, Cohort and Fleet Commander among them, and vehicles (19, 57), after step 19.

### 32b — A chapter's structure from Mythic and the Adventure Crafter

**Waits for:** Q12. It comes before 9j, whose substeps on themes, plotlines, and Meta results build on when a turning point is rolled: today all of a chapter's are rolled at its opening, one an act (`crafters/blueprint.py`; `docs/story.md`), so nothing that changes as the chapter goes on can count.

A chapter's three acts of about twenty scenes (`engine/creativity_seeds.yaml` → `scene_range_default`, `blueprint.act_phases` in `crafters/adventure_crafter.yaml`), with one turning point rolled for each at chapter start, came from EdgeTales, not from a source. **Source:** `docs/sources.md` (The Adventure Crafter) and `docs/starforged.md` (32b): an adventure is over when all its plotlines, or the main one, are resolved, and no number of turning points is fixed; when a turning point is rolled is read there and in the worked example first. The chapter then follows it, its revelations (9i) staying bound to its turning points, and a departure the reading finds goes to the register. A new chapter can open with Begin a Session's vignette and its +1 momentum, which the register sets aside as table management. Read beside the register entry "Chaos factor per turn" and step 32.

Found in 9i's Elvira run: both revelations landed at their act's end, since their keyed scenes were bond thresholds (6 and 7), which classic then reached only through a bond, which nothing sealed yet. Fifteen of the 33 plot points of `keyed_scene_mapping` wait for a bond, at thresholds the engine chose, not the book (register "Keyed scenes are the engine's").

Found in 9r, all from EdgeTales without a source:

- the act progress shares (`story_state.act_early_share`, `act_mid_share`) and the "nearing conclusion" signal;
- the completion at the latest `story_state.completion_overrun_scenes` past the last act, which only a blueprint of one act can reach;
- the aftermath act after a dismissed epilogue, three possible endings, and the story-ending blocks of `prompts/blocks.yaml`;
- the act mood and the story arc the blueprint voicing writes (conflict, antagonist, theme, act titles, goals, moods, and triggers, the last shown to the Director but ending no act);
- the entity a keyed scene binds when it fires (`KeyedScene.bound_entity_id`, read by nothing, since the fired scene leaves the list);
- the Director's run at the climax;
- the chapter opening's time skip with a new threat that has no ThreatData and one or two new NPCs (`task_chapter_opening`).

The epilogue's source is Write Your Epilogue (13b.4), so the aftermath act and the three endings stay until then.

### 9j — Rules conformance: the Adventure Crafter

Each substep starts by reading its rule in the book (the Datasworn texts, Delve, the Adventure Crafter) and builds what the reading settles; where the engine already follows the book, the CHANGELOG says so and nothing changes. Ability effects other than adds belong to step 18; outcomes where the player would choose a cost are a recorded divergence.

Classic's part is done but for its threats, which are 9v.3; the texts for the rest are found (`docs/sources.md`).

**9j.3** **Waits for:** Q6, 9ad.5, and 32b. The Adventure Crafter's theme translation lets the adventure's tone pick a theme for the blueprint. Since 9i every chapter's blueprint comes from the Adventure Crafter, so the tone (`story.tones` in `gamemaster/story.yaml`) reaches each one. The tone then takes the first rank and the dice the other four.

**9j.7** **Waits for:** 32b. The Adventure Crafter's Meta plot points take effect. A Meta result is now a hit that does nothing, and `crafters/meta_plot_points.py` → `dispatch_meta`, its seven handlers, and the Characters List template (`crafters/adventure_crafter.py` → `lookup_characters_template`) have no production caller (an orphan-symbol carve-out in `tests/_rules_orphans.py` until this step). Each handler follows its text in `docs/sources.md` (The Adventure Crafter). Character Returns without an exited character needs a name from the npc generator; the handlers take the turning point's random generator; and one that needs the active plotline takes it where `roll_turning_point` holds it. The register entry "Meta plot points have no effect" leaves.

**9j.12** **Waits for:** 32b. The Adventure Crafter's procedure as the book gives it:

- the plotline list's lines, one more each time a plotline is invoked, up to three, so that New Plotline's odds fall as the chapter goes on, and Choose Most Logical, which takes the entry that fits best and also stands for an empty or struck line;
- the consolidation of a full list in Mythic and the Adventure Crafter, which the engine starts at 25 entries rather than lines (`gamemaster/random_events.yaml` → `consolidation_threshold`).

The register entry "The engine chooses the Adventure Crafter's plotline" leaves, or becomes Permanent where the book leaves the choice to the player.

Definition of done:

- Each substep follows its source as the reading settles it, and the CHANGELOG entry names what each reading found.
- The register entries the substeps name leave `docs/divergences.md`; one stays only where the book leaves the player a choice the engine fixes, then as a Permanent entry with its reason.
- `dispatch_meta` and the Characters List template leave the orphan-symbol carve-out with 9j.7.
- Each rule is tested through the real path, and the quality gate is green. An Elvira run only where a substep changes what the narrator is told, within the budget (Decisions).

Reference patterns:

- A special track a move marks: `ruleset/legacy.py` → `mark_legacy`.
- A table a move rolls: `ruleset/move_effects.py` → `roll_move_table`, with the rows `move_table_rows` in `ruleset/move_outcomes.yaml` names.
- A weak hit's complication: the `complication` effect of Gather Information and Compel in `ruleset/move_outcomes.yaml`.
- A test through the real path: `tests/_creation.py` → `create_game`, and a turn with `TurnProvider` and `force_result`.

### 9t — Rules conformance: Mythic and Starforged

As in 9j, each substep starts by reading its rule and builds what the reading settles; all were found in 9r, which read the books. Datasworn holds the full text of every move 9t.2 to 9t.4 name.

**9t.1** Mythic: an adventure starts at chaos 5, so the background vow's words stop moving a new game's start (`ruleset/creation.yaml` → `chaos_vow_modifiers`, `game/game_start.py` → `_compute_chaos_start`, a rule of the engine's own). A New NPC event brings a new character, named by the setting's generator, instead of rolling the Characters List (register "A New NPC event draws a known character" leaves).

**9t.2** **Waits for:** Q17 and Q23, for the two choices. Sojourn is made once a stay and in a community, in classic as well. Starforged's recover moves: Resupply's weak hit costs no momentum but meets a cost or complication first (`recover/resupply` in `ruleset/move_outcomes.yaml`); Sojourn makes two recover moves, one on a weak hit, as automatic strong hits instead of its fixed gains; Test Your Relationship's miss loses the connection or, as Q17 may have it, asks a vow; and its strong hit's disposition shift, which came from EdgeTales and stands nowhere in the book, goes (register "Make a Connection shifts the NPC's disposition"). Classic's bond test that waits too long clears the bond, after a term in yaml, where the engine waits for ever (`docs/classic.md`: A12).

**9t.3** **Waits for:** Q7. Continue a Legacy: each legacy track's roll gives one of the options the move offers, instead of a share of its boxes, and what the successor keeps of the world follows from them (register "A successor inherits by engine rule" leaves). A connection shared so keeps its progress and its bond, where `ruleset/succession.py` → `apply_npc_carryover` starts every kept track anew and so loses the bond. Step 13b's Group C names the move. The predecessor's record keeps their pronouns, concept, background vow, and setting, which nothing reads (`models_story.py` → `PredecessorRecord`): the successor's opening and the narrator could tell of them.

**9t.4** A move whose text names its time takes it, such as classic Make Camp's several hours (register "A move's own time is not read").

**9t.5** The books' advice that stands in no move's text (`docs/starforged.md`: C11; `docs/classic.md`: 9t.2, 9t.5), told to the Brain and the narrator where it holds: Compel needs some leverage, and a second try a new one; a price can be one of the story instead of a number; and nobody checks their gear for what every spacer carries.

### 9u — What the narrator still decides

Rules of the narrator's prompt that came from EdgeTales and decide something in the fiction (9r). Each leaves only with what the engine puts in its place, in the same substep (Decisions, From EdgeTales to the sources), since rewording the narrator on Sonnet stayed within the noise (9f). One pair of Elvira runs, before the first substep and after the last, measures the whole step, which is what the budget holds (Decisions).

**9u.1** Emotional carry-through: earlier emotional beats stay in the character's body and perception, a feeling the narrator picks for the player character, against PLAYER AGENCY, INNER LIFE. What the engine holds takes its place: the meters and impacts of `<character_state>`, which the narrator shows in body and perception, and what a beat left behind in the state.

**9u.2** The narrator's time rule (time moves forward, minutes to hours) gives way to the engine's `<time>`, which the narrator follows (register "Time of day is the engine's").

**9u.3** The flags, each giving way to what the engine already sends:

- the final scene's "character falls", which also stands on a despair ending and on Fated's sacrifice, gives way to the move's own outcome text, which already reaches the narrator;
- the crisis flag at health or spirit 0 (`ruleset/meters.yaml` → `crisis_at_zero`), from EdgeTales and with no source, and the meters' zero flags WOUNDED, BROKEN, and DEPLETED give way to the Datasworn impacts and the strain the ruleset answers.

The meter level texts of `engine/narrator_status_descriptions.yaml` are read with them.

**9u.4** **Waits for:** Q18. The player's wishes appear at most one a scene and never in the opening, as the narrator picks; the engine schedules them instead, as threads on Mythic's list or as keyed scenes.

**9u.5** **Waits for:** Q8. What the player declares about the world: the `world_shaping` move, an EdgeTales move rolled with wits, heart, or shadow, with +1 momentum on a strong hit and no Datasworn move behind it (`ruleset/engine_moves.yaml`), and the Brain's `world_addition`. A declared fact is settled by Mythic's fate, as the facts of 9a are.

**9u.6** The consequence sentences tell only what the engine decided: `health_heavy` tells of a broken bone or bleeding that no meter or impact tracks (`engine/consequence_templates.yaml`).

**9u.7** Genre physics (nothing outside the genre exists, objects never act) is read against the setting's truths, which can allow what it forbids, such as classic's mysticism and Starforged's precursor vaults.

### 9k — Scene challenges

The scene challenge of Starforged and Sundered Isles is configured but unreachable:

- Begin the Scene has no roll and `offered_without_roll` does not name it, so `ruleset/move_availability.py` → `available_moves` keeps it from the Brain and its `track_creating_moves` entry never fires;
- without the track, `ruleset/move_availability.yaml` never offers the scene-challenge Face Danger, Secure an Advantage, or Finish the Scene;
- the `fill_clock` effect of their misses and of Face Danger's weak hit lands in `OutcomeResult.clock_fills`, read by nothing;
- no tension clock exists.

**9k.1** Begin the Scene becomes a move the engine makes without a roll, as Reach a Milestone is (`docs/ruleset.md`, Moves without a roll): it joins `offered_without_roll` with its category, availability, and `no_roll` outcome in the same commit. The Brain names the objective as the track's name and picks the rank the move gives: troublesome with a clear advantage, dangerous when ready to act, formidable when unprepared or outmatched.

**9k.2** What the move does in its turn without a roll: the track and a four-segment tension clock linked to it, told to the narrator as consequences. The clock spawns a keyed scene at half, as a threat clock does, but none at full (9k.3).

**9k.3** `fill_clock` fills the active tension clock, as `ruleset/move_outcomes.yaml` has it from Datasworn: one segment on Face Danger's weak hit and on a miss of Face Danger or Secure an Advantage, two on a miss with a match. When the clock or the track is full, or events lead to the scene's conclusion, the scene concludes, whatever the track holds: Finish the Scene is made (`move:starforged/scene_challenge/finish_the_scene`), and that is all a full clock does.

**9k.4** While the scene runs every action is one of its two moves, so the others leave the offer, all but Enter the Fray: in a mass battle a fight inside the scene marks progress on it when won and fills a segment when lost. And the tension clock stands on its own, since Pay the Price may fill one outside a scene challenge too (`docs/starforged.md`: 9k). Classic gets the scene challenge as well, built from its text, since Datasworn's classic file has none (`docs/isles.md`: 9k).

**9k.5** A test plays a scene challenge from Begin the Scene to Finish the Scene through the real path and checks that misses fill the tension clock; an Elvira scenario starts one.

### 9v — Threats and clocks by their own sources

It follows 9k, which builds the tension clock. Factions' clocks are 14b.

**9v.1** **Waits for:** Q24, for the ticking. What starts a danger, and what ticks a clock, in every ruleset (found in 9r). The two kinds of clock 9v.2 names are built here, in the game master's layer, since NPCs (12) and factions (14b) use them under every ruleset; which dangers of a ruleset run on them is the ruleset's. What starts a danger is read against Mythic, which resolves a random event at once, and the Adventure Crafter: which random events and plot points start a threat or a clock at all, and how many may be open (`threats.max_open_emergent`, `clocks.max_open_emergent`), so the register entry "Random events and plot points start dangers and clocks" leaves or becomes Permanent with its reason. With it:

- every world-owned threat clock but a complication ticks with the chance `pacing.autonomous_clock_tick_chance` at each scene's end, from EdgeTales, where the design document asks for every N scenes or for triggers, and Blades for downtime;
- a miss or a weak hit ticks the first threat clock in the list, from EdgeTales, not the clock the consequence concerns (register "Position and effect are computed by the engine");
- every clock random events and plot points start has six segments (`clocks.default_segments`), where Blades sizes a clock by how complex its danger is.

**9v.2** **Waits for:** Q24 and Q30. Starforged's and Sundered Isles' own dangers. Starforged has no menace track. Its book, by guidelines Datasworn's files do not carry (`docs/starforged.md`: 9v), keeps a danger off stage on a campaign clock and one at hand on a tension clock:

- a campaign clock has 4 to 10 segments, a roll that is likely unless the character's deeds shift its odds advances it, and no miss does; full, its event comes about, and nobody forsakes a vow for it;
- a tension clock may fill on a miss in the place of the miss's cost; full, the danger strikes, which can make the character give up a vow, a fight, or a journey.

The threats the engine starts and advances there by Delve's rules (`ruleset/threats.py`, register entry "Starforged and Sundered Isles play Delve's threats") give way to these two. Sundered Isles follows Starforged unless its book says otherwise (Decisions, Each ruleset by its own books).

**9v.3** What remains of Delve's threats, for classic (9j.6 until 2026-12-27). **Waits for:** Q28, for the experience only.

- A random event aims at a threat half the time, which has no source: it goes, unless 9v.1's reading gives it a ground.
- A vow fulfilled against a threat at half its menace or more gives 2 experience in every setting (`ruleset/legacy.yaml` → `threat_overcome_bonus`, `threat_overcome_threshold`), which has no source.
- The player can name the threat behind a vow when swearing it, as Delve introduces one, so that a quest has its enemy from the start.

The register entry "Threats meet their end by engine rule" leaves.

### 9m — Measuring the other prompts

The measuring setup of 9f, outside the repository, is gone (the user removed it), so 9m builds its own. A set of captured calls per prompt, with a judge that checks each answer against its input, comes before any change to the extraction prompts (`narrator_metadata`, `opening_setup_extractor`), `blueprint_voicing`, or `recap`, but for the faults of 9ad and what 32b and 9j change in what the voicing gets. Its cost goes past a step's budget (9ac's round took $69), so it is estimated and asked first. Step 9ac's capture, replay, and blind packets are its first form (`docs/elvira.md`, Comparing models).

Found in 9ac's judging:

- The judges' scores for the opening extraction turned on one contradiction in its two prompts alone, which 9ad.7 settles, as 9ad.3 does the lost descriptions; measure after both.
- The narrator put an NPC within reach that a fact settled as an exceptional no, in the source run and in 3 of 12 answers to the same request.

### 9ae — The modules, audited to the end

The audit of principle 1 (AUDIT.md: one concern, one module) covered the four layers and stopped; AUDIT.md lists what is open. It comes before 9ai, which moves what it has split, and step 10, which makes the turn and the prompts grow. Refactoring only: no behaviour changes, and the tests stay as they are but for their imports. Its first two substeps, 9ae.1 and 9ae.2, stand in 9ad.

- **9ae.3** The rest of `game/`, and `correction/`.
- **9ae.4** `ai/` and the other files directly under `engine/`.
- **9ae.5** The rest of `web/`, the top level, and `gamemaster/config_types.py`, which has passed 400 lines since; `ruleset/move_effects.py` stays whole, since a split would import in a circle (AUDIT.md). `tools/` waits for 11.0, which may remove it.

### 9ai — Fit for another system

What is bound to Ironsworn above the layers goes behind questions a ruleset answers, before the world and its people are built on the turn (Decisions, Other systems later). It adds no system to play: the ruleset of 9ai.3 is a test's tool, as the mock provider is. It starts from the list of 9ah.1, and the game plays as before.

- **9ai.1** The seam: what the turn, the prompts, the page, and creation ask a ruleset, in words no system owns, as the game master asks already (`gamemaster/questions.py` → `RulesetAnswers`): which actions a situation offers and how one is resolved, what may be asked of the player after a roll, what a hit or a miss brings, the character as a prompt and as the status page show them, what creation asks, and what a correction may touch.
- **9ai.2** What is bound to Ironsworn moves behind it, one area a release: the turn and its scene end; the Brain's and the narrator's prompts; the page, its commands, and creation; chapters and succession.
- **9ai.3** A ruleset of a few rules, made up for the tests, with other dice, a single meter, no momentum, and no vows, plays an opening, a turn that succeeds, one that fails, a random event of Mythic's, and a chapter's end on the mock provider, and stays in the suite.

Definition of done: the made-up ruleset plays without a line changed outside its own package and yaml, and what is left on 9ah.1's list has its reason there.

### 10 — Location and encounter generators

**10.0** What the tables ask for first: the region the character is in (Terminus, Outlands, or Expanse; Myriads, Margins, or Reaches), chosen or rolled at creation, which picks among 72 tables and which the state does not know; and the second and third column of a Datasworn table, which `setting/loader.py` → `OracleRow` drops and steps 14a, 25, 27, and 28 need too.

**10.1** The location and settlement categories weighted by location properties and the world state as it stands, each naming its game-state inputs as a fact type does in `gamemaster/fact_resolution.yaml`; what factions weigh in, such as no prosperous trading post in a region at war, 14a adds. A generated place takes its name from the setting's name tables (Starforged and Sundered Isles settlement names, classic's quick settlement names) where the player has not named it; the register entry "Places are rolled without the world state, and their names are narrated" leaves.

**10.2** **Waits for:** Q19. An encounter category in `gamemaster/generation.yaml`, weighted by location properties, active threats, and chaos (a new yaml file, gamemaster/encounter_weights.yaml); oracle for structure, AI for description; its output reaches the Brain as structured data, which steps 12 and 25 build on.

- Of the two code paths that follow a link from one oracle row to another table (`setting/cascade.py` → `roll_oracle_cascade`, `setting/oracle_rolls.py` → `roll_oracle`), the category settles on one.
- The narrator's rule that an NPC seen elsewhere is absent until shown arriving lets the narrator bring one in (9r); an arrival becomes the encounter generator's, or a random event's.

**10.3** `<generated>` tags replace unstructured invention, at a net prompt cost near zero.

**10.6** The setting's own tables feed the generators: classic's atlas regions for locations, and Sundered Isles' beasts, which are oracle tables; the Datasworn NPC entries, Starforged creatures and starships, and Delve monstrosities for encounters.

**10.7** **Waits for:** Q31. Perils and opportunities of the place. Starforged's location themes, derelicts, vaults, planets, and space, and Sundered Isles' overland, caves, ruins, and shipwrecks have peril and opportunity tables, which Starforged's Pay the Price names among its suggestions (`oracle_rollable:*/**/peril`); Sundered Isles' seafaring has a pair as well.

- At a generated place a miss takes its worsening from the peril table, and a result whose move text offers an opportunity takes it from the opportunity table, each told as a consequence. The moves say how the two meet: Starforged's Explore a Waypoint finds an opportunity on a strong hit, a peril on a weak hit, and pays the price on a miss, which may ask the oracle for a hardship, so a peril is one way to pay the price there. An opportunity also comes on a strong hit with a match on Undertake an Expedition.
- Classic keeps Pay the Price; Delve's Reveal a Danger comes with step 26.
- A place keeps the choices its rolls made, not only their text, so a path such as `location_theme/{theme}/peril` resolves on a later turn.

**10.8** The Location Crafter (`data/location_crafter.json` holds its procedure, Special table, texts, and example regions, the last as a measure for the list templates). **Decided with the user:** it runs only where the ruleset has no procedure of its own (Delve's sites, Starforged's derelicts and vaults, and the expeditions of 25 to 27 keep theirs), and the engine builds the lists without an AI call. In four substeps:

- **10.8a The procedure** on fixed lists: a scene's roll with its progress points, one element per category, each Special effect, Complete, and uniques. Random rolls Mythic 2e's `meaning_tables` (the book's Complex Question tables are their first-edition form, not copied), its Simple Question goes to fate, and its I Dunno rule is a divergence, since the narrator tells every element. Where the book leaves striking a unique to judgement, a unique NPC stays on the list while it is alive and in play, and a unique location goes once shown.
- **10.8b The lists.** A list template per region kind beside each setting's generators, whose positions name a kind or a setting table (Starforged's derelict zone areas, a shared table whose columns have no roll range for some rows, which the loader leaves out; Sundered Isles' settlement details and region landmarks; classic's place tables), with what the game knows of the place (NPCs last seen there, its threats and facts) as unique elements. The region's size sets how far down Complete sits, from the setting's table where one exists (Sundered Isles' settlement size, Starforged's settlement population) and from the template otherwise.
- **10.8c Regions in play.** A generated location or settlement is a region; `generation.place_categories` gains an area, a part of the current place the Brain names, and a move to a new area rolls a Crafter scene instead of the setting's generator, told as structured context (10.3). The region keeps its lists, progress points, shown areas, and their connections on its PlaceRecord.
- **10.8d Meeting places.** At a scene's end an NPC met or named in one of the region's areas joins its encounter list, and a move to a named area the lists hold asks fate whether it is there, taking it on a yes without a progress point.

The step's tests come with the substep each belongs to, among them fixed-seed Crafter scenes with progress points, each Special effect, Complete, and uniques, and a missing table path raising KeyError.

### 10b — Campaign launch from the setting's oracles

**Waits for:** Q11.

In substeps, each with its tables in Datasworn (`docs/starforged.md` and `docs/isles.md`: 10b). Classic has no chart, no first connection, and no table of incidents: its incident comes from the quest starters of its truths, regions, and foes, which nothing reads today, and its people from the background bonds of 9af.4 (`docs/classic.md`: 10b), so 10b.3 is its part.

- **10b.1** The starting sector or chart: its region, settlements or islands with what is known of each, and the passages between them.
- **10b.2** The first connection, made with an automatic strong hit: an NPC with a role, a rank, and a home, from the first turn.
- **10b.3** The incident and the first vow it leads to (9af.3), with a tension clock of its own in the place of the one named after the background vow; in classic, which has no such clock, the threat behind the vow (9v.3).
- **10b.4** The history, quirks, look, and name of the ship creation gives (9af), and the character's background, whose table also gives two fitting paths, a help at creation.

The opening scene and the character's start come from the setting's launch tables instead of the narrator's invention: Starforged's inciting incident and background assets, and Sundered Isles' getting-underway tables. The quest starters Datasworn carries with each truth option are candidates for the opening threads.

Found in 9r: today the narrator invents the opening from a task of the fork period (one thing out of place, one NPC present and a second glimpsed, `task_opening` in `prompts/tasks.yaml`), which starts in the morning and gets a threat clock named after the background vow at 1 of 6 (`gamemaster/opening.yaml`, from EdgeTales' opening extraction). The launch tables replace these, the clock with what they give the opening's danger.

### 11 — NPC generation with tiers

**11.0** **Waits for:** Q9. Does the Director keep its tool, and what else does it keep?

- **Its tool.** It takes no parameters, returns the same view whatever the model asks, and was called on every Director run, so by `docs/ai.md`'s own axis it could be prompt data, saving the first of the Director's two calls (about a quarter of its cost) and the tool registry. The design document makes tool calling central (`docs/divergences.md`, Tool calling per data type). The question is whether the Director must choose the data for 11.2, or the engine already knows the promoted NPC and hands it its threads and memories; the user is no longer sure tool calling adds much. If the tool stays, two things it hands over carry nothing yet: a thread's id, which no field of the Director's answer can name, and a clock's owner, `world` and none for every clock until step 12.
- **What it decides** (widened by 9r). The Director, from EdgeTales, also decides what happens next (`narrator_guidance`, which the narrator follows), what an NPC should do or feel (`npc_guidance`), and how an NPC sees the player (reflections, with its agenda, instinct, arc, and description), all of which the design document leaves to systems (register "An AI Director steers the story and the NPCs").
- **When it runs.** Which of these stay with an AI, when the Director runs (every three scenes and on EdgeTales' list of triggers), and when a reflection falls due, which EdgeTales' importance scores time (`emotions/importance.yaml`, `npc.reflection_threshold`; only 18 of their 168 words can be reached by the labels the engine writes), is decided here with the user.

**11.1** Tier 1 (throwaway): demeanor, name, and disposition rolled without an AI call from the setting's character oracles (Starforged first look and initial disposition; classic descriptor) and the Adventure Crafter's character tables (`crafters/character_traits.py` → `roll_character_traits`, which then leaves the orphan-symbol carve-out). By the book a first meeting shows no more than that; the disposition has twelve results, more than the engine's own list, so yaml maps them (`docs/starforged.md`: 11).

- The tables join the npc category's oracle paths beside the name tables, and the narrator receives the values as structured context.
- They also replace what EdgeTales gave a new NPC: the default disposition and a first memory by disposition (`npc.default_new_npc_disposition`, `disposition_to_seed_emotion`), with Starforged's initial disposition where the setting has one. The opening extraction's agendas, instincts, and secrets go to 11.2.

**11.2** Tier 2 (recurring): what comes with acquaintance, rolled from the same oracles (Starforged role, goal, and revealed aspect; classic role and goal), full AIMS, and with 12.1 a goal clock; the Director writes only the AIMS, from the tier-1 base and the active threads, with always-relevant context (location, faction state once step 14 lands) injected.

**11.3** Promotion trigger in a new yaml file, gamemaster/npc_promotion.yaml, default three interactions in five scenes, counted from the NPC's memories; a tier field on NpcData as a config-key string, not a Python enum.

The tests, each in the substep it belongs to: tier-1 NPCs spawn deterministically from fixed-seed rolls, AIMS generation fires only on promotion, missing oracle paths raise KeyError.

### 11b — NPC exits and retirement

**11b.1** NPCs who walk out of a scene can be pulled back next scene by the activation bonus without reason. The engine counts an NPC as in a scene only when the narration names it or it is the target (`gamemaster/npc/matching.py` → `present_in_narration`), so a passing mention of someone absent still counts.

- The extractor reports the ids of the NPCs who left (like `deceased_npcs`); `NpcData` gets an absent-until-scene value (the save format breaks); activation scores the NPC zero while absent unless the player names them or the Brain targets them; a chapter start clears it.
- Tests for exit, suppression, the player-name override, and the chapter reset.

**11b.2** An active NPC with an empty connection track and no new memory for N scenes (yaml) moves to background, but not in the scene they reappear. Found in 9r, from EdgeTales: retirement above `npc.max_active` (12) weighs closeness by a factor 9ad.8 sets anew; and the chapter boundary moves an NPC with no bond, at most one memory, and no agenda to background, and keeps five memories of every NPC (`gamemaster/chapter.yaml`).

**11b.3** **Waits for:** Q10. An NPC who dies off screen. The engine records a death only when the narration shows it and the NPC was in the scene (`ai/metadata.py` → `process_deceased_npcs_with_presence_check`), so a death the narration tells as news leaves the NPC alive in the state. EdgeTales' vote for such deaths, from the NPCs' memories, could never fire and went in 9r with the user's consent. An off-screen death comes from an engine source instead, not from the AI: a random event aimed at the NPC, a threat or a campaign clock that achieves its goal (9ad.11, 9v.2), or a plot point; step 12 adds the NPC's own goal clock. The narrator is told it as a consequence, and an NPC the state holds alive stays alive in the telling (register "The narration decides who dies").

### 11c — NPC-to-NPC memories in the prompt

`MemoryEntry.about_npc` records what NPCs remember of each other, but the narrator never sees it, and no caller passes the present NPCs to `gamemaster/npc/memory.py` → `retrieve_memories`, so `npc.about_npc_relevance_boost` never applies. The engine picks `about_npc` memories between present NPCs (one per pair, most recent first, cap in yaml) into a block in `prompts/blocks.yaml`, and passes `present_npc_ids`, the one parameter left under "No parameters for tests", kept for this step. A stepping stone for step 24.

### 11d — Narrator direction on NPC backstory

NPCs draw on their description, agenda, arc, and earlier scenes, and keep an unestablished past vague rather than invent family or history; phrased as direction, not prohibition, and measured with Elvira before and after within the budget (Decisions).

### 12 — NPC goal clocks

**Waits for:** 9v.1, and so Q24. Builds on its campaign clock, Starforged's own tool for what others are up to, on step 11, and on `check_npc_agency` (`pacing.npc_agency_interval`). No clock has an NPC owner today, so its agency tick and the owner rename in `gamemaster/npc/lifecycle.py` → `merge_npc_identity` never run; the goal clock makes `owner_id` an NPC id rather than a name. A state correction retells the session log's clock events that are not `autonomous`, so an agency tick, which the turn's narration does not tell as a clock event, is marked like the scene-end ticks.

**12.1** `goal_clock: ClockData | None` on NpcData: a campaign clock under every ruleset, sized by how long the goal should take, that moves when the world's clocks do (Q24), its odds shifted by what the character did for or against it and by the bond. The triggers first sketched, a low bond, low health, and a count of scenes, have no source (`docs/starforged.md`: 12), and an NPC has no health meter. Classic has no rule for what others are up to, so there the clock is the game master's own, with an entry in the register.

**12.4** The engine sets a goal clock on promotion (11.3). Either `gamemaster/clock_keyed_scenes.yaml` gains a `goal` type (small priority, full fill only) and the callsite calls `spawn_keyed_scenes_for_clock`, or goal clocks are exempt because their fill is the `<npc_action>`; decided at implementation and recorded in the CHANGELOG.

### 13 — What an NPC does, by fate

**Waits for:** 12.1, the goal clocks.

**13.1** Fate plus expected behavior derived from AIMS and stance (`mythic_gme_2e.json` → `npc_behavior`): the engine derives the expected behavior, asks a fate question, and interprets the answer, with a move list with cooldown as refinement. It is asked when an NPC's goal clock fills, after the scene-end bookkeeping, for at most one NPC a scene (config).

**13.2** The answer reaches the narrator as an `<npc_action>` tag (12.3 until 2026-12-27), prompt-injected since it is always relevant when present, bounded, and needs no AI selection.

Found in 9r:

- The stance matrix and the information gate are the engine's own since 0.39.0 and stay as engine rules (register "The narrator gets less than the full relational context"). Their closeness bands are set anew in 9ad.8.
- The narrator's rule of an NPC's full emotional range and the Director's `npc_guidance`, both from EdgeTales, are what fate and expected behaviour replace.

Found in 9i's Elvira run: a revelation told in a dialog drew a fact of the NPC's own beside it (a ring), past her fact budget; once, so only watched.

### 13b — Unimplemented Datasworn mechanics

Datasworn data the engine holds but does not act on comes here when no other step names it. The Datasworn moves of the shipped settings that are neither formal moves in `ruleset/move_outcomes.yaml` nor covered elsewhere (expeditions, sites, and Sundered Isles in 25, 26, and 28; asset abilities in 18 to 20) are wired by "Datasworn mechanic naming" in `docs/ruleset.md`: a player choice with a structured outcome becomes a formal move, a consequence that fires on a condition an engine trigger.

**Group A**, formal moves in `ruleset/move_outcomes.yaml` and `ruleset/move_categories.yaml`, reusing the handler patterns:

- **13b.1** Forsake Your Vow as the player's choice (`quest/forsake_your_vow`, today only an engine trigger);
- **13b.2** `combat/turn_the_tide`, which has no roll of its own: an add the Brain names for another move, made as if in control, and a mark that it was used in this fight (`docs/classic.md`: 13b);
- **13b.4** `relationship/write_your_epilogue` (with the retire flow), made only when every vow is fulfilled or forsaken; retiring itself stays free at any time, as it is today, then without that move;
- **13b.5** **Waits for:** Q26. Delve's moves come within reach, as its answer has it: today classic loads only its own and Delve is `playable: false`. The first is `threat/take_a_hiatus`, whose text advances every active threat; `failure/learn_from_your_failures` goes with 13b.8;
- **13b.6** the progress marks `legacy/advance`, `legacy/earn_experience`, `quest/advance`: classic's adds nothing to `/advance`, which already spends experience, and Starforged's two are read against it first;
- **13b.7** Develop Your Relationship without a bond as the player's own move, made without a roll (`docs/ruleset.md`, Moves without a roll; today only Test Your Relationship's follow-up, its `without_bond` effects in `ruleset/move_outcomes.yaml`), with the divergence "Develop Your Relationship without a bond comes only from Test Your Relationship" leaving.

**Group B**, engine triggers at their callsites, each with a tag for the narrator (`<failure_marked>`, `<setback>`, `<defeat_faced>`) and its config (failure-track length, setback redirect) in the relevant yaml:

- **13b.8** **Waits for:** 13b.5. A miss marks Delve's failure track once, a miss on a progress move twice (`failure/mark_your_failure`, at the miss in `game/action_resolution.py`, beside `advance_menace_on_miss`); Delve's failure track, which Datasworn marks optional, joins the campaign's legacy tracks here, the user's choice; Learn From Your Failures then spends it from 6 boxes;
- **13b.9** momentum at its minimum (`suffer/face_a_setback`, at the momentum clamp of `ruleset/meters.py` → `adjust_momentum`): the rest goes to other meters or undoes progress on a track, in classic by its own measure (`docs/classic.md`: 13b);
- **13b.10** an objective a foe or an event takes from the character in a fight (`combat/face_defeat`), whose own giving up is 9ag.3.

`advance_menace_on_miss`, `pay_the_price`, and Out of Supply, Starforged's Sacrifice Resources, already follow this pattern. A move that creates a clock whose type has keyed scenes calls `spawn_keyed_scenes_for_clock`.

**Group C**, elsewhere or deliberately not wired: `legacy/continue_a_legacy` (succession, its options in 9t.3), `fate/ask_the_oracle` (the game master's own), `scene_challenge/begin_the_scene` (9k), `threshold/overcome_destruction` (19), the five session moves (a divergence), and both Aid Your Ally, which are about another player's character (13b.3 until 2026-12-27; a divergence).

**13b.11 Duels.** Draw the Circle's boasts are modelled, but the duel opens no combat track, so the foe's initiative after a miss or the boast Grant first strike is narrated; wiring the duel into the combat track and position belongs here: it stands in the place of Enter the Fray, with the character in control unless a miss or that boast says otherwise.

Tests: each formal move through the move-outcome pipeline, each trigger under its exact condition, and `advance_menace_on_miss` as regression.

### 13c — Foe actions and plot twists from oracles

- **13c.1** What a foe does in a fight comes from the foe's own tactics in Datasworn's NPC entries where it has one, and otherwise from the setting's combat-action oracle (classic turning point combat action, Starforged and Sundered Isles misc combat action, Delve combat event), instead of the narrator; above all while the foe is in control.
- **13c.2** A new track's rank in classic: a foe's is its own, as its NPC entry has it, and for the rest the books' usual ranks serve the Brain (`docs/classic.md`: 13c); the challenge-rank oracle is for who wants chance.
- **13c.3** Classic's major plot twist joins the turning-point sources.
- Each result reaches the narrator as a structured tag.
- **13c.4** The match hints, an escalation, twist, or boon the narrator invents on a match (`result_match_hint_*` in `prompts/blocks.yaml`, from EdgeTales), take classic's major plot twist and Mythic's plot-twist table (9r). Classic's table is mostly bad news, so it serves a miss and matched tens, not a strong hit's match.
- **13c.5** Whether a foe dies, flees, or yields at a fight's end follows what the character was after and the outcome of the move that ends it, where the narration decides it now (register "The narration decides who dies").

### 14a — Faction data model

FactionData with name, goal, tenets, members, and its standing toward the other factions, which the design document places in a setting's static layer; `faction_id` on NpcData and the factions in `GameState`. The save format breaks. Sundered Isles' grid of who holds what is a ready rule for their influence (`docs/isles.md`: 14a and 14b). Factions then weigh in on the places of 10.1.

### 14b — Scheme clocks and chapter-spanning factions

**Waits for:** 9v.1, and so Q24. Its campaign clocks are how a faction's project runs in Starforged and Sundered Isles, two rivals with a clock each. Classic's book has no factions, so there Blades in the Dark's faction clocks serve (`docs/sources.md`, Online).

A scheme clock per faction that ticks on its own and queues a faction event when full (`gamemaster/clock_keyed_scenes.yaml` already covers `scheme`); no code makes a scheme clock yet. Factions carry over chapters, in the chapter's record, at its close, and at the next opening (`game/chapters.py`); faction archetypes come from the setting's Datasworn oracles through its generators (`docs/settings.md`; classic Ironsworn has none).

### 14c — Clock and threat pressure in narrative direction

The narrator learns about a clock only when it fills, while the design document names clock states and threat levels as sources of narrative intensity. A pressure tier from the fullest clock and the highest menace feeds the existing intensity derivation, with no numbers or names in the prompt; measured with Elvira before and after within the budget (Decisions).

Found in 9r (register "Narrative direction reads the meters and the outcome"):

- Intensity reads health and spirit, tempo the outcome, the player's relation is always caused, and the narrative position comes from EdgeTales' pacing hint (a breather after three intense scenes, action after two calm ones, `gamemaster/pacing.yaml`), never as climax. Mythic's chaos factor and scene type could give tempo and position, and the chapter's structure as 32b leaves it the climax.
- The Director's rule to work a half-full clock into its guidance becomes the engine's pressure tier.

### 15 — Faction prompts and status

Faction context for activated NPCs, a `<faction_event>` tag when a scheme clock fills, and a `/factions` status command in narrative form.

### 16 — Faction reputation and NPC loyalty

Player reputation per faction, whose extremes override personal bond in the stance resolver, and NPC loyalty derived from faction bond against player bond through connection tracks.

### 21 — Relationship event detection

The metadata extraction reports relationship events per NPC (a promise broken, betrayal, sacrifice, a debt owed or repaid, loyalty shown), kept on NpcData for steps 22 and 23.

### 22 — Emotional requests

The engine generates an NPC's request to the player from disposition, bond, and recent events, one per NPC, and the narrator receives it as `<emotional_request>`.

### 23 — Refusals, concessions, relationship effects

The Brain classifies the player's answer to a request; refusals and concessions move bond through the connection track and the stance matrix.

### 24 — NPC-NPC triangles involving the player

Requests and triangles between NPCs, limited to those that involve the player; emotional dynamics between factions stay out of scope (`docs/divergences.md`), since factions act through schemes (steps 14 to 16).

### 25 — Expedition moves and waypoints

An expedition object (Option C) and its moves (Undertake an Expedition, Explore a Waypoint, Make a Discovery, Confront Chaos, Finish, Set a Course), with waypoints as a generator category and as scene boundaries.

- Set a Course is made only along a known route: a passage of the chart (10b.1), a way travelled before, or one on a map the character bought. The state keeps the routes, and a finished expedition adds one; today the engine offers the move always (`docs/starforged.md`: A14).
- Classic's Follow a Path, one roll for a known road, is its counterpart (`docs/isles.md`: C9), and classic's journey reaches the same waypoints: one on every hit, something unexpected on a match, a perilous event on a miss (`docs/classic.md`: 25).

### 26 — Site exploration data model and Delve

**Waits for:** Q26. **Source:** `docs/isles.md` (26), Gain a Rarity, Reveal a Danger's own table for a danger without a site, and the 1 supply Delve's Check Your Gear needs among it.

One site model (Option C) for Delve's sites, with Delve's 8 themes and 12 domains, its denizen matrix, its site moves, its 20 prepared sites, its tables of features, traps, and a site's nature and name, and its 62 rarities with Wield a Rarity. Discover a Site starts the site's track, which today no move can, so Delve the Depths and Locate Your Objective are never offered.

- Delve the Depths reads its move's tables (`Move.tables`): a strong hit marks progress and finds an opportunity on Find an Opportunity's table; a weak hit rolls the table of the stat it used, whose rows mark progress, find an opportunity, or reveal a danger; a miss reveals a danger.
- Reveal a Danger then reads the site's theme and domain cards, Escape the Depths' weak hit takes its costs, and a miss on Locate Your Objective lets the player go on, so the register entry "Delve's site moves play without a site" leaves.

### 27 — Sites for Starforged and Sundered Isles

**Waits for:** step 25. **Source:** `docs/isles.md` (27). Neither book has site moves: a derelict, a vault, a cave, or a ruin is an expedition with a rank whose waypoints are its areas. Starforged's derelicts, precursor vaults, and location themes, and Sundered Isles' exploration, as configurations of step 25's expedition without Python; Starforged's anomaly-effect oracle comes with the vaults.

### 28 — Sundered Isles specifics

**Waits for:** Q25, for the cursed die and the realms. The ship is done by then (9af.2, 10b.4, 19, 20.11, 20.12).

- The cursed die, a d10 of its own rolled with the oracle dice where a table has a cursed version: on a 10 the same roll is read on that version, but the crew, weapon, ship mission, and settlement focus tables add to their result instead, two of which Datasworn tags wrongly (`docs/isles.md`: 28). Starforged's `cursed` impact is a separate mechanic, and the companion Chattering Skull adds the die to a move.
- The setting's oracle tables no earlier step has read, the treasures, and the misc tables of magnitude and local seas among them.
- The realms of sky and stars, or their entry in the register; and the two moons, which colour the challenge dice and could be a line to the narrator (`docs/isles.md`: C10).

### 28b — Fights at sea

The heart of Sundered Isles, in no step until 2026-12-27 (`docs/isles.md`: C1): sighting, approach, engagement, and boarding, the last two each a fight with an objective, and a tension clock for the enemy's aim. **Waits for:** 9ag, 9k, and 19, and for its wealth Q25. With it come the setting's weather, its interludes, a quiet scene at sea that also serves 14c's breather, and wealth if the user wants it.

### 29 — Crew mechanics

The crew is an asset, not a system of its own: the path Crew Commander, whole in Datasworn (`asset:sundered_isles/path/crew_commander`), with the deeds Cohort and Fleet Commander beside it (20.12). Its command meter starts at 2 of 4:

- after a roll of a move that leads the crew or that they aid, the player may spend 1 command to better the result by one step, and may pay the price with 1 command: both are a question to the player (`docs/gamemaster.md`, Questions to the player);
- at 0 the asset counts as an impact;
- a reward or respite rolls +heart and restores 4 or 2, and on a miss 2 with a threat to the crew; the second ability raises the maximum to 6.

### 30 — Player vs PC knowledge

Mythic's four strategies for what the player knows against what the character knows (`mythic_gme_2e.json` → `player_vs_pc_knowledge`), with a knowledge status on random events and NPC secrets. An NPC's secret now comes out at the narrator's pace, never directly and over three or more scenes (`secrets_label` in `prompts/blocks.yaml`, the fork period's rule); like a revelation (9i), it could land by engine rule (9r).

### 31 — Thread progress tracks and discovery checks

Mythic's thread progress track (Option C) with its phases and Flashpoints, discovery checks through the fate system, and a keyed-scene trigger for a thread's phase.

- Found in 9n.2e: every thread on Mythic's list is a vow today (only `ruleset/tracks.py` adds threads), so the chapter record's other open threads and the threads a successor keeps (`ruleset/succession.py` → `threads_for_successor`) stay empty until a step adds threads of the story's own: the player's wishes (9u.4), the opening (10b), or here.
- Found in 9r: the thread of the highest weight reaches every action and dialog prompt as `<active_thread>`, with no rule that reads it; and the keyed scenes a threat or scheme clock gets at half are the nearest the engine comes to the Flashpoints.

### 32 — Chaos factor variants

**Waits for:** Q32. Mythic's chaos variants, each with its own fate chart, and the prepared-adventure event focus while a blueprint is active, since a blueprint is a prepared adventure.

### 33 — Themed element tables

`gamemaster/random_events.py` → `roll_meaning_table` reads only actions and descriptions; the 45 themed tables in `mythic_gme_2e.json` → `meaning_tables.elements` join random events by context, six high-use tables first. They also take the place of the creativity seeds, thirty words from EdgeTales' fallback list that the opening and chapter tasks get (`engine/creativity_seeds.yaml`), with the names, locations, and characters tables (9r). And the one unexplained background detail each scene, which the narrator's prompt asks it to invent, comes from the tables of sounds, smells, and objects (9u's kind of rule, found in 9r).

### 34 — Remaining themed tables

The other 39 themed tables, config only.

### 35 — Detail check chains

Follow-up fate questions whose odds start from the answer before, at most three, built on fact resolution so that the chain lands in `WorldState.facts`.

### 36 — Setting authoring tooling

**Waits for:** Q14.

A command that checks a new setting package (its yaml against the Datasworn file, every oracle path it names, its inheritance) and reports what a generator category still lacks, as the design document suggests for setting authors.

### 37 — A ruleset that is not Ironsworn

The user's aim (Decisions, Other systems later): a system that is no Ironsworn plays under the same game master, the Adventure Crafter, and the Location Crafter (10.8). A ruleset package of its own beside the shared layers (`docs/settings.md`, Adding a new ruleset) answers the game master's questions (`gamemaster/questions.py` → `RulesetAnswers`) and those of 9ai.1, which a made-up ruleset has proven by then; what the real one still finds bound to Ironsworn moves behind them. **Waits for:** Q15.

---

## DONE

Finished work in its shortest form; git holds the details, in the commits whose titles carry their versions.

- **Before 9a.** The four Datasworn settings, Mythic GME 2e, the Adventure Crafter's blueprint, Blades clocks, narration streamed by sentence, strict saves and config, and Elvira.
- **9a — Fact resolution** through Mythic's fate chart (`docs/gamemaster.md`, Facts).
- **9b — Chapters as Mythic adventures:** resources and clocks carry over, chaos restarts at 5, and a finished game continues only through succession.
- **9c — Soft misses** (`docs/gamemaster.md`, What a miss withholds).
- **9d — Generators** (`docs/gamemaster.md`, Generators).
- **9e — NPC identity** holds across extraction, renames, and chapters.
- **9f — Prompt tuning,** with every role on Sonnet 5.5 at effort medium then, and Elvira on Haiku 5.5 (baseline 6.41 ± 0.14); rewording the narrator stayed within the noise, so the remaining faults are for the engine.
- **9g — Tests through the real creation path** (`create_game` in `tests/_creation.py`).
- **9l — Complications as clocks** (`docs/gamemaster.md`, Complication clocks).
- **9j, so far:** the words of Mythic's and the Adventure Crafter's tables hold but for one, which 9ad.5 mends (9j.4, `docs/sources.md`); classic's rules read against the books and built as they settle it (9j.1, 9j.2, 9j.5, 9j.8 to 9j.11, and part of 9j.6, whose rest is 9v.3), which `docs/ruleset.md` describes. Its Elvira run reached no bond, threat advance, or follow-up move, so only their tests hold those.
- **9h — Principle audits** of principles 2 to 5 (AUDIT.md, Status). The Brain keeps its hand-written hints, which chose moves better than the book's triggers (30 of 30 against 29 of 30).
- **9n — Four layers** (ARCHITECTURE.md, The four layers; `docs/gamemaster.md`, Questions to the ruleset).
- **9o — No dataclass defaults and prompt markup from yaml,** with the player's words escaped (SECURITY.md).
- **9p — Test audit:** every test goes through a public function, the real creation path, or a turn (CONTRIBUTING.md, Testing).
- **9i — Revelations settled by the engine** (`docs/story.md`, Revelations); Kishōtenketsu is gone.
- **9q — Elvira's scenarios** (`docs/elvira.md`, Scenarios), tested on the mock provider. On the real models `near_death` and `miss` reached their aims (2026-11-25) and `vow_fulfilment` did not (9w.3); `succession`, `momentum_burn`, `clock`, `bond`, `forsaken_bond`, and `threat_advance` have no run in `tests/elvira/runs`.
- **9s — NPCs named by whole names** (`docs/gamemaster.md`, Memory and activation).
- **9r — Where each rule comes from:** every rule that decides the fiction was read against EdgeTales, the design document, and the books; what lacked a source went to its step and the register, and AUDIT.md's principle 6 keeps it so.
- **9w, so far:** Reach a Milestone is made without a roll (`docs/ruleset.md`, Moves without a roll), and the `vow_fulfilment` scenario plays a vow to its end on the mock provider (9w.R); the four suspected faults of 9w.0 are fixed.
- **9x — The documents, shorter and by layer** (CLAUDE.md, Sessions with the user).
- **18, so far:** the vow abilities (18.1): Fated, Oathbreaker, Lore Hunter, and Sorcerer 2 take effect in play through clauses in yaml, with the engine's rerolls, an asset that counts as an impact, a vow an asset marks, and a stat the player raises (`docs/ruleset.md`, Assets); and the Brain names every bonus an action meets. Only tests hold them; no Elvira run has played one.
- **9y — The strictest linters and type checkers,** at the user's request: mypy strict with every optional check but `disallow_any_expr`, ruff with every rule, and pylint beside them at their default limits, over `src/`, the tests, and Elvira (CONTRIBUTING.md, Code standards); `disallow_any_expr`, pyright, and pylint's optional extensions stay off, the user's choice (2026-11-10). One strict reader checks every value from yaml, JSON, a save, the AI's answers, and the page's messages where it enters typed code (ARCHITECTURE.md, Typed binding), an AI call's request is built in its SDK's own types (`docs/ai.md`, Provider adapters), and the tests and Elvira read their data the same way (CONTRIBUTING.md, Testing).
- **9z — Sessions in Claude Code on the laptop:** the sessions work by CLAUDE.md, which imports AGENTS.md and took the roadmap's session rules (CLAUDE.md, Sessions with the user). The gate, which Windows judges differently from Linux in places, is clean on both.
- **9ab — A keyed scene follows its NPC:** a random event's scene keyed on an NPC who was absorbed into another, or who left at a succession, stopped every later scene test; it now goes over or leaves with the NPC (`docs/gamemaster.md`, Keyed scenes). Threats never leave the game, so their scenes cannot outlive them.
- **9ad, so far:** the game asks the player before a turn that ends the character's story by their own hand, and offers Sorcerer's reroll instead of making it (9ad.1; `docs/gamemaster.md`, Questions to the player).
- **9ac — Models compared blind,** at the user's request, on Elvira's 108 captured game requests ($69; `docs/elvira.md`, Comparing models); what it found and the models chosen since are in `docs/ai.md`, Model assignment.
