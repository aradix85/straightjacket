# Starforged's book, held against the engine

What the rulebook says beyond the moves, oracles, and assets the engine's data holds, for the roadmap step that needs it. Read 2026-12-27 at commit e00bec6, chapters 1 to 4 whole; every claim about the engine was read in the code, not run. A fault leaves this file in the change that mends it, and a step's entry when the step closes.

**The sources** (`docs/sources.md` has their addresses): V is the Starforged folder of the Obsi-Forge-Apedia, DF the dataforged folder of the Datasworn repository. Page numbers are the book's. For a move's outcome Datasworn wins: V rewrites the move cards, and only its full descriptions are the book's own prose. DF's rules summary is partly an older text. Build a rule in the project's own words and copy no prose, since V's licence is share-alike.

## A. Faults: the engine plays otherwise and `docs/divergences.md` has no entry

Ordered by what a player notices.

### A1. Starting assets are wrong, and the starship is missing
- Book (V/Chapter2/Character/SF_CH2_Choose Your Assets, p. 104, 105, 110; Board Your Starship, p. 108; _Create Your Character, p. 102): two paths, plus ONE of module, support vehicle, companion, or a third path; the STARSHIP comes on top of these, free, with its first ability, integrity 5. Deeds cannot be chosen at creation.
- Engine: `data/settings/starforged.yaml` lines 56-59 offers companion, module, command_vehicle. So the starship costs the player their one free asset, support vehicles (7) and a third path cannot be chosen, and nobody who picks something else has a ship at all, while modules are add-ons of that ship. `has_ship_creation: false` for Starforged.
- `ruleset/character.py` lines 81-83 already turns a path among the assets into a path, so offering `path` is yaml only.
- Notice: every new character, at once. Fix: categories module, support_vehicle, companion, path; the starship given by the engine (its integrity waits for 18.5/19, holding the asset does not).
- `docs/settings.md` line 28 says "one more asset", which then holds.
- Sundered Isles' yaml has the same three categories, against its own book too (`docs/isles.md`: A6).

### A2. The background vow is epic, not extreme
- Book (V/Chapter2/Character/SF_CH2_Background Vow, no page printed there, by its place p. 107; summary p. 102; Progress Tracks p. 41): always epic, one tick per milestone, never rolled at creation. It is meant as a lifelong aim that may hardly move.
- Engine: `ruleset/creation.yaml` `background_vow_default_rank: extreme` for every ruleset, and the form offers all five ranks (`web/static/index.html` line 714, `ruleset/tracks.py` line 140). Classic allows extreme or epic, so the value belongs per ruleset.
- Notice: moderate, and with a catch. An epic vow alone gives a new game almost no progress, because the book adds a FIRST vow at the start, troublesome or dangerous, sworn with a real roll (p. 132, 133; B, step 10b). Today the background vow is the only vow a game starts with. Changing the rank without the first vow makes the start feel stuck, so do them together or say so.

### A3. A fight's position is not touched by the other moves, and two moves are offered that a fight excludes
- Book (V/Chapter3/Moves/Combat/_SF_CH3_Combat Moves, p. 184): a move that is no combat move also sets the position in a fight, unless its text says otherwise: strong hit in control, weak hit or miss in a bad spot. Endure Harm (p. 201), Endure Stress (p. 203), and Withstand Damage (p. 207) say it outright for their strong hit.
- Engine: only the combat moves' own `position` effects set it (`ruleset/move_outcomes.yaml`; `ruleset/make_move.py` line 161). Compel, Heal, Check Your Gear, Gather Information, and the endure moves leave it; follow-up moves could not set it, since `ruleset/move_outcome.py` `_make_follow_up` hands on only consequences.
- Book (V cards of Face Danger p. 147 and Secure an Advantage p. 148, prose of React Under Fire p. 191 and Gain Ground p. 190): in a fight React Under Fire is used "instead of" Face Danger, and Gain Ground is the combat version of Secure an Advantage.
- Engine: `ruleset/move_availability.yaml` offers `adventure/face_danger` and `adventure/secure_an_advantage` always. From a bad spot the player can Secure an Advantage for +2 momentum with no change of position, or Face Danger and stay in control on a miss.
- Notice: in every fight that is not pure blows. Fix is small: a default position rule for a move without a `position` effect while a combat track is open, and `no_active_track: combat` on the two moves, both for Starforged and Sundered Isles only (the yaml's rules are shared with classic, so availability needs a per-ruleset entry).

### A4. No momentum burn on a move the engine makes itself, Face Death included
- Book (V/Chapter1/SF_CH1_Momentum, p. 36): after any action roll the player may burn. Datasworn has `allow_momentum_burn: true` on Face Death, Face Desolation, Endure Harm, Endure Stress, Swear an Iron Vow, and Test Your Relationship.
- Engine: `game/turn.py` line 358 `_offer_momentum_burn` looks at the turn's own roll only; `_make_follow_up` and `_chain_move` roll and resolve at once. The register's "A chained move is rolled at once" speaks of the roll, not of the lost burn.
- Notice: seldom, but it can end the character: with +8 momentum a missed Face Death on 7 and 3 would be a strong hit. It belongs to 9ad.2, which lets a turn stop at Face Death anyway.

### A5. A second weak hit on Face Death or Face Desolation
- Book (V/Chapter1/SF_CH1_Impacts, Marking Impacts, p. 53): an impact offered in place of a harsher outcome cannot be taken when it is already marked. The weak hit's way back means marking doomed (or tormented). So a character who is still doomed has only the noble sacrifice left.
- Engine: `ruleset/move_handlers.py` `_return_with_a_vow` (line 150) starts a second bound vow and skips the mark silently. Completing either vow then clears the one impact.
- Notice: rare, decisive. It is a reading of a general rule, not a line in the move. Settled: the user lets them return (`docs/divergences.md`), so what is left is that one vow fulfilled clears the impact while the other still binds. The classic book was not checked for the same rule.

### A6. A cleared legacy track counts as nothing
- Book (Earn Experience p. 224; Legacy Tracks p. 46; also in Datasworn's text of Earn Experience): once a legacy track has been filled and cleared, a progress roll against it is resolved as if at 10.
- Engine: `ruleset/succession.py` `run_inheritance_rolls` rolls with `filled_boxes(track)`; `ProgressTrack.completions` is read only for the experience rate (`ruleset/legacy.py` line 75). A character who finished a track and stands at 1 box again rolls Continue a Legacy with 1. Abilities that roll a legacy track (Vanguard's Establish Haven on discoveries) and Overcome Destruction (bonds) will need the same.
- Notice: only after a long campaign, then at its end. Fix in one place: a function "progress score of a legacy track".

### A7. The adds the moves themselves give for a connection
- Book/Datasworn: Swear an Iron Vow adds +1 when sworn to a connection, +2 with a bond (p. 156); Test Your Relationship adds +1 with a bond (p. 165). They are the move's own, not aid: no role needed, no momentum on a hit.
- Engine: `ruleset/bonuses.py` `roll_bonuses` offers a connection only as aid "on a move closely associated with their role" (`ruleset/roll_bonuses.yaml`). The Brain either leaves the add out or takes the aid, which then also gives +1 momentum.
- `ProgressTrack.vowed_to` is set from the bond among the bonus ids (`tracks.py` line 104), so a Starforged vow sworn to an unbonded connection is not known as made to them, which Develop Your Relationship's first two triggers need.
- Notice: moderate, at each vow for a connection. Belongs in 9ad.4, same file.

### A8. A connection has no role
- Book (Make a Connection p. 163; Create a Local Connection p. 124): on a hit the connection gets a role and a rank, and the aid counts only for moves close to that role. A second role is the other choice of Forge a Bond.
- Engine: `models_base.py` `ProgressTrack` and `models_npc.py` `NpcData` hold no role; the bonus line names only the person, so the Brain judges "their role" without being told it. The register mentions only the untracked SECOND role.
- Notice: moderate, through odd aids. A role table exists (`oracle_rollable:starforged/character/role`).

### A9. One objective per fight
- Book (p. 183, 188, 194, 196): a fight has one or more objectives, each with a name, a rank, and a track of its own; Take Decisive Action settles one, and the fight goes on with the rest (strong hit in control, weak hit bad spot). A rank of formidable is the default (p. 186), lowered with good position or helpers, raised when outmatched.
- Engine: Enter the Fray only without an open combat track (`no_active_track: combat`), one track is the fight (`docs/ruleset.md`, Fights), and nothing tells the Brain the default rank. Not in the register and named by no step.
- Notice: moderate. At least a register entry; 13b.10 (Face Defeat) presupposes it.

### A10. A delay costs nothing
- Book (p. 233): a delay or momentary setback is Lose Momentum. Row 89-95 of Pay the Price is that delay.
- Engine: `ruleset/pay_the_price.yaml` `suffer_rows` acts on harmed, stressed, and wasted resources, and leaves 89-95 to the telling; the register's entry "Pay the Price costs 1" lists only health, spirit, and supply. Rows 63-68 (your vehicle suffers damage) become Withstand Damage with step 19.
- Notice: small, 7 of 100 prices. One line of yaml ("You are delayed" -> `momentum -1`), or -2 by A11.

### A11. The register's reason for "costs 1" leaves out the book's default
- Not a missing entry but an incomplete one. The register says the rules leave the size to the player. The book gives a default: when in doubt, serious, so 2 (p. 199, 201, 203, 204, 205, 207), and in a fight the foe's rank sets it: troublesome 1, dangerous and formidable 2, extreme and epic 3 (V/Chapter4/SF_CH4_NPC Components, p. 256).
- Against it: p. 33 and p. 245 (solo play) advise starting small and letting costs grow with repeated failure.
- The rank rule is an engine rule waiting to be used: the open combat track's rank is known. The user takes it, for fights only (9ag.4).

### A12. The obstacle after a missed vow does not hold back a milestone
- Book (Swear an Iron Vow, p. 156): overcoming the obstacle of a miss is not itself a milestone.
- Engine: `obstacle` only tells the narrator; the Brain may at once offer Reach a Milestone for beating it.
- Notice: small. A line in the Brain's hint would do, if the vow keeps a mark for it.

### A13. Repair is on offer and does nothing
- `ruleset/move_availability.yaml` offers `recover/repair` always; its strong and weak hit are empty lists in `ruleset/move_outcomes.yaml`, its miss pays the price. The register does not name it. "Repair any other device" (3 points, or 2 with a flaw) is the one use that needs no vehicle, but no points are counted.
- Notice: a move that can only cost, until step 19. Withdraw it (`never`) until then, or an entry.

### A14. Sojourn and Set a Course without their condition
- Sojourn (p. 209) is made in a community and once per stay; Set a Course (p. 180) only along a known route. The engine offers both always. Harmless until 9t.2 gives Sojourn its two full recover moves; then a player could Sojourn every turn. Put the limit in 9t.2 and 25.

### Checked and right (so nobody checks again)
- Harm, stress: loss first, remainder to momentum, roll only at 0 (the register has the never-resist choice); the higher of meter and stat; shake it off barred by the impact; miss -1 or -2 momentum; the three choices at 0.
- Impacts: -1 max momentum each, reset 2/1/0, marked once, an asset that counts as one counts in both; burdens clear only by completing the vow (`complete_track` clears on "completed", not "failed").
- Momentum: -6 to 10, start 2, action die cancelled only on an exact match below 0, bonus momentum taken after the burn's reset, no burn on a progress roll.
- Tracks: 12/8/4/2/1 ticks a mark, full boxes only, no adds on a progress roll and "next move" bonus kept over it; recommit clears the lower die and raises the rank.
- Combat moves: Strike 2 marks, Clash 2 and 1, Gain Ground, React Under Fire, Take Decisive Action with its downgrade and match exception, Battle.
- Legacy rewards 1/2/4/8/12 ticks, 2 experience a box and 1 after clearing; costs 3 and 2; develop with a bond +1 to +5, 2 ticks, rank up on a match.
- Forge a Bond's aid of +2 with the +1 momentum kept: right.
- Matches: twist on a strong hit, worse on a miss; a yes/no question's match means an extreme answer (p. 62, 231). A match on any OTHER oracle table means nothing (p. 61); nothing in the engine contradicts that for Starforged.
- Stats 3, 2, 2, 1, 1; meters 5.
- "Test Your Relationship shifts the disposition": the book has nothing of it (9t.2 asks). It is the engine's own, as the register says for Make a Connection.

---

## B. Per step: the file and the facts that decide it

### 9ad
- 9ad.4: "add +1" of each aiding connection stacks; take A7 along (Swear an Iron Vow +1/+2, Test Your Relationship +1).
- 9ad.2: at Face Death the choice is between a noble sacrifice and an extreme vow with doomed, also for who is doomed already (A5). By the book the player at 0 chooses among the passing impact, the lasting one, AND the table, also when both impacts are free; the user leaves that to the engine.

### 9k Scene challenges. READ: V/Chapter3/Moves/Scene/_SF_CH3_Scene Moves, SF_CH3_Begin/Finish the Scene (p. 239-241); Datasworn `scene_challenge/*`
1. Rank troublesome (clear advantage), dangerous (ready, and the one when unsure), formidable (unprepared); clock always 4 segments.
2. While it runs EVERY action is the scene's Face Danger or Secure an Advantage, also one that would trigger another move (a debate is no Compel). So the offer must drop the rest, not add two moves.
3. A full clock forces Finish the Scene, a full track too, and the story may bring it earlier; Finish is a progress roll on the scene's track. The full clock's effect IS the finish, so a keyed scene at full, which every other clock has, would tell it twice.
4. No +1 momentum on the scene's Face Danger; its weak hit marks progress and fills one; misses fill one (two on a match) and pay the price as well. `ruleset/move_outcomes.yaml` has all of this right.
5. Mass battle (p. 241): a fight may be entered inside the scene; won, it marks progress on the scene, lost, it fills a segment. Needs Enter the Fray to stay on offer in that case. Could be a substep or a register entry.

### 9t.2 READ: V/Chapter3/Moves/Recover/SF_CH3_Sojourn (p. 209), Resupply (p. 212), Connection/SF_CH3_Test Your Relationship (p. 165)
- Sojourn: strong hit two of Heal, Hearten, Repair, Resupply, weak hit one, each as an automatic strong hit, the same one twice allowed; Hearten +1 more here. So a wounded character is cleared and healed 2, where today the gain is dropped. Repair at a settlement counts as "at a facility": 5 points.
- Sojourn's miss has a second way: accept the community's demand (or swear a vow for it) and it counts as a strong hit (roadmap, Q23).
- Once per stay (A14).
- Resupply: the weak hit gives the full gain after a cost, complication, or demand; no fixed momentum.
- Test Your Relationship's miss (Q17): lose the connection and Pay the Price, or a vow of formidable or higher; until it is done that connection gives NO benefit; refused or failed, the connection is gone for good. No disposition shift anywhere.
- A test that cannot be made now waits until they next meet; Forsake Your Vow's "a connection loses faith" does the same. The engine's `vowed_to` and `make_due_bond_test` already do this for classic (`bond_test.starforged: null` in `ruleset/suffer.yaml`).

### 9t.3 READ: V/Chapter3/Moves/Legacy/SF_CH3_Continue a Legacy (p. 226, 227)
- One roll per track; any option at or below the result; no option twice. A cleared track rolls as 10 (A6).
- See it through: an unfinished quest, automatic strong hit, up to half its progress, rounded down. Share a connection keeps progress and bond. Accept an inheritance: the command vehicle and one module or support vehicle with their abilities.
- `ruleset/succession.py` `apply_npc_carryover` rebuilds each kept track through `new_track`, so a bonded connection comes back active with full boxes: the bond is lost. Whatever 9t.3 keeps should keep the status.

### 9v Campaign clocks. READ: V/Chapter3/SF_CH3_Clocks, SF_CH3_Clocks_Campaign, SF_CH3_Clocks_Tension (p. 234-238); DF/codex/clocks/*.md agrees
Facts:
1. Size 4, 6, 8, or 10; as many segments as sessions or chapters it should last, give or take two.
2. Advanced when a session begins, not by the character's misses: not in doubt, fill 1 (events speeding it, 2); in doubt, ask the oracle, "likely" (75) by default, almost certain (90), 50/50, at the lowest unlikely (25). The player's own aid or interference shifts the odds by a row. Yes fills 1, yes with a match 2; no fills nothing, and no with a match turns something against the clock. Also checked mid-session when much time passes or events push it.
3. Full: the event happens in the setting, and may prompt a new quest. It does NOT make anyone forsake a vow. Segments are never erased; a clock that no longer matters is removed.
4. Two rivals each have a clock; the first to fill wins, and both go.
5. A clock may be good, bad, or neutral, and the character need not know of it.
What this means for the engine:
- `advance_menace_on_miss` and `resolve_full_menace` (forsake the vow) have no ground in Starforged. What answers a miss there is the TENSION clock (4 or 6 imminent, 8 or 10 long term): when the price is paid or a complication comes, a segment may be filled IN PLACE OF the cost, two on a miss with a match; full, the danger strikes and "may even force you to abandon" a vow, fight, or expedition. It never moves by itself.
- So a danger in the story is a campaign clock (offstage) or a tension clock (at hand); which of the two a plot point or event starts is the step's real decision.
- "Session" needs a meaning. The book lets a chapter stand for it (p. 141), but a chapter here is about twenty scenes, so with 6 segments a clock would last six chapters. Its other trigger, much time passing (Sojourn, Set a Course, an expedition's segment, `time_progression_map.yaml`), suits the engine better. The user is asked (roadmap, Q24).
- Engine odds: `fate` uses Mythic's chart; the book's 10/25/50/75/90 table stands in the move Ask the Oracle's text.

### 9u
- 9u.5 / Q8: the book's Ask the Oracle lets an obvious answer simply stand (p. 229, "draw a conclusion"), which backs "without a roll where nothing hangs on it".
- 9u.6: Endure Harm's prose gives what a loss of 1, 2, or 3 looks like (p. 201), Endure Stress likewise (p. 203), as a source for the sentences.

### 10 Locations and encounters. READ: V/Chapter1/SF_CH1_Navigating the Forge (p. 68-71), V/Chapter5/SF_CH5_Using Oracles (p. 291-294), DF/articles/5 - Oracles/*, V/Chapter3/Moves/Exploration/SF_CH3_Explore a Waypoint (p. 175)
1. Peel the onion (p. 293): at first sight roll only what one perceives; the rest when it is explored. A settlement at a distance has name, location, population, authority, projects; first look (1-2) and trouble come on arrival (p. 117, 122). The engine rolls six at once, trouble included, on arrival.
2. Region decides many tables (Terminus, Outlands, Expanse). The engine has no region. 10.1's "location properties" needs it as its first input, set at the campaign's start.
3. A peril is mostly a new threat or obstacle to be played, only sometimes an immediate cost (p. 175). An opportunity also fits a strong hit with a match on an expedition (DF exploring_derelicts, themed_locations). This confirms 10.7.
4. Oracle rows may be shifted one up or down, or rerolled, when they do not fit (p. 292), the same for Pay the Price (p. 232). The engine takes every row as rolled. A row that cannot apply (a vehicle without one) may be rerolled by the book.
5. Known routes: B, step 25.

### 10b Launch. READ: V/Chapter2 whole: Truths/SF_CH2_Choose Your Truths, Sector/* (p. 114-127), StartAdventure/* (p. 128-134), Character/*
Order: truths, character, starting sector, inciting incident, first vow. What each holds:
1. The starting sector: region; settlements 4/3/2 and passages 3/2/1 (Terminus/Outlands/Expanse); per settlement name, location, population, authority, projects; one of them in detail (first look 1-2, trouble); a sector trouble (`launching_your_campaign/starting_sector/trouble`, today used for threats); a sector name.
2. The local connection: made with an automatic strong hit, rank troublesome or dangerous, a role, first look 1-2, goal, revealed aspect 1-2, a home among the settlements.
3. The FIRST VOW: after the inciting incident, troublesome or dangerous, meant for a session or two, with a real Swear an Iron Vow roll (+1 when sworn to the local connection). This is what the engine lacks most (A2).
4. The incident (p. 129): personal, does not go away by itself, has a ticking clock, small enough. So a tension clock named after the INCIDENT, not after the background vow; "imminent" is 4 or 6 segments. The scene may open in the middle of it or with a prologue (p. 131).
5. Starship: history table once, quirks once or twice, a name (p. 108, 109).
6. The background table gives 20 professions with their two paths (`launching_your_campaign/character/paths`): a fitting help at creation, where the player now picks from bare names.
For Q11: the book lets the player pick or roll, which fits "three rolled, one chosen".

### 11, 11b NPCs. READ: V/Chapter4/SF_CH4_Forging NPCs, SF_CH4_NPC Components, SF_CH4_Joining Forces with NPCs (p. 253-257); V/Chapter5/SF_CH5_Using Oracles (p. 293)
1. First meeting: first look (1-2) and initial disposition, nothing more. Name, role, and goal come through talk; revealed aspects only with long acquaintance or when they become a connection. So role, goal, and revealed aspect belong to the promotion (11.2), which makes the tiers the book's own.
2. Initial disposition has twelve results, not the engine's five: Helpful 1-6, Friendly 7-14, Cooperative 15-22, Curious 23-30, Indifferent 31-40, Suspicious 41-50, Wanting 51-60, Desperate 61-70, Demanding 71-78, Unfriendly 79-86, Threatening 87-94, Hostile 95-100. A mapping is needed, in yaml, and the rolled word itself is worth giving the narrator.
3. An NPC's one number is a rank: it weighs the person, sets the harm a foe does (A11), a connection's rank, and an objective's rank.
4. A helper NPC gives no bonus and makes no move; they lower a fight's rank by one or are a milestone. Only connections and companions add.
5. 11b.3: the book has no rule for a death off stage. Nearest: Begin a Session's vignettes (someone important in danger, p. 141) and a full campaign clock. That supports Q10's advice.
6. An NPC who joins for good becomes the SIDEKICK or a companion asset (p. 254), so "present for good" is bought.

### 12 NPC goal clocks. READ: the campaign clock file
- The book's clock for what others are up to is the campaign clock: size 4-10, odds likely, shifted by the player's interference. Nothing in it ticks on bond or health. "health below N" can only mean the player's: an NPC has no health meter (Heal, V card p. 210; p. 256, rank is their one attribute). Triggers from bond and health are the engine's own and need the register.

### 13, 13b. READ: Datasworn, with V/Chapter3/Moves/Combat/SF_CH3_Face Defeat (p. 196), Suffer/SF_CH3_Lose Momentum (p. 199), Connection/SF_CH3_Develop a Relationship (p. 164), Quest/SF_CH3_Forsake Your Vow (p. 160)
- 13b.10 and 9ag.3: Face Defeat is first of all the player's own choice (flee, surrender, drop the aim), without a roll: clear the objective, Pay the Price, and with other objectives left a bad spot. Today a player cannot run from a fight except by rolling Take Decisive Action. It belongs in Group A, `offered_without_roll`, `active_track: combat`; a foe's or event's taking of the objective is the trigger's case.
- 13b.9: at -6 the rest goes to another suffer move, or off a track: 3 boxes, 2 boxes, 1 box, 2 ticks, 1 tick by rank (troublesome to epic), the reverse of a mark.
- 13b.7: seven triggers, among them swearing a vow in their service, finishing a quest for them, giving something of worth, standing with them. The engine knows the first two itself once a vow knows whom it serves (A7). No limit on how often.
- 13b.1: Starforged offers six costs, one or more: stress, a connection's test at the next meeting, discarding an asset, someone else pays, an enemy gains, a lost name.
- Reading "session moves are not moves" (Permanent): Begin a Session gives +1 momentum with a vignette from its table of ten, End a Session +1 momentum for naming what to focus on next, Take a Break +1 on the next move after a progress move. The table could open a chapter and stands in Datasworn. See C6.

### 13c. READ: V/Chapter5/Miscellaneous/SF_CH5_Combat Action (p. 383), V/Chapter3/Moves/Combat/_SF_CH3_Combat Moves (p. 183-186), V/Chapter4/SF_CH4_NPC Components
- 13c.1: roll the foe's action above all while the player is in a bad spot; in control the player acts and the foe reacts. For a foe of the book its own tactics come first (`npcs` in `data/starforged.json`: rank as a number 1-5, features, drives, tactics, variants, quest starter), the table when unsure.
- 13c.2 names classic only. Starforged has no rank table but a rule: formidable by default in a fight, dangerous for a scene challenge when unsure, a typical quest dangerous (p. 39), an extreme or epic one rare; a step down with good position or helpers, a step up when outmatched. The Brain is told only "the rank that matches how hard the fiction makes it" (`prompts/brain.yaml` line 19).
- 13c.4: strong hit with a match a twist or chance, miss with a match a worse turn, matched tens the direst (p. 34). The book calls matches an opportunity, never a must.
- 13c.5: a fight need not kill; Take Decisive Action settles the OBJECTIVE. So the foe dies only when the objective was their death.

### 14a, 14b, 15 Factions. READ: V/Chapter5/Factions/_SF_CH5_Factions and the four files beside it; the campaign clock file; Datasworn `faction/*`
- 14a: what the tables give is type (dominion with leadership, guild, fringe group), influence, projects, relationships between factions, quirks, rumors, and a name from a template. Name and type are enough at first; quirks and projects next, influence and relationships as more factions come. The step's "goal, tenets" has projects as its source for the goal; tenets have none.
- Keep to a few factions.
- 14b: Starforged and Sundered Isles have their own faction clock (9v's facts): 4 to 10 segments by duration, "likely", no 1-3 ticks by tier; a faction's PROJECT is the clock. By the decision "Each ruleset by its own books" Blades serves classic and Delve only.
- Rival clocks (p. 237) are the mechanism for two factions at odds: a clock each, odds by relative strength, the first full wins, both removed.
- `pacing.autonomous_clock_tick_chance` 0.2 at every scene's end is far from the book: checked once a session at 75 percent.
- 15: a clock may run without the character knowing (p. 235), so `/factions` shows only what is known.

### 19 Companions and vehicles. READ: V/Chapter1/SF_CH1_Impacts (p. 51, 53), SF_CH1_Vehicles (p. 65), SF_CH1_Assets (p. 55-57); Suffer/SF_CH3_Withstand Damage (p. 206, 207), Companion Takes a Hit (p. 204); Recover/SF_CH3_Repair (p. 214, 215)
Page 51 says outright that until battered is repaired the vehicle's integrity cannot be raised (DF/codex/rules_summary/impacts.md repeats it). So Repair spends 2 points on battered FIRST, and only then 1 point per integrity, within the same move.
1. Battered and cursed count as impacts only while the character is aboard that vehicle; ashore they touch neither max momentum nor reset. So the state must know whether the character is aboard. Cursed is permanent and only a command vehicle's.
2. At 0 integrity on a miss: command vehicle battered, cursed, a module broken, a broken module destroyed, or the table; support vehicle battered or the table; incidental vehicle the table only.
3. Companion: out of action at 0 health on a miss until aided; dead only on a miss WITH A MATCH at 0. The weak hit's exchange works only above 0 health (the yaml's `recover_from_zero: true` on `suffer/companion_takes_a_hit` says otherwise: fix with the step).
4. Heal for a living companion (+heart when obtained), Repair for a mechanical one (1 point per health).
5. Repair points: facility 5/3, field 3/1, under fire 2/0; up to 3 more for supply, one for one; another device 3 points, or 2 with a lasting flaw.
6. Incidental vehicles (borrowed ones, and a replacement ship until paid for with experience) are named by no step. Their integrity by size is NOT SETTLED: V says 5/4/3, DF 4/3/2.
7. Starship 5; support vehicles 3 to 6 and companions 2 to 5 stand in the data.

### 18.4, 20 Assets. READ: V/Chapter1/SF_CH1_Assets (p. 54-59)
- What an asset asks (roadmap.md, Decisions): a DEED's "Once you ..." bars taking it, at creation always, later until it has happened. A path's "If you wield ..." does not bar taking it: the asset then works only for an action that uses that thing. So it goes into the bonus's condition, not into creation.
- Second and third ability in any order (18.4 has it).
- No ability on a progress move unless it names one.
- `/advance new` takes a deed today without a check (register, "Most abilities").

### 22 (and 21, 23)
- No table for emotional requests. What the book gives: the demand of Compel's weak hit, the request of Forge a Bond's weak hit, the counter of Test Your Relationship's miss, Sojourn's miss, and the goal table. A promise made in Compel and broken brings Test Your Relationship for a connection (p. 151). 21's list (promise broken, debt, sacrifice) maps on Develop's triggers and the test.

### 25 Expeditions. READ: V/Chapter3/Moves/Exploration/* (p. 168-181), V/Chapter1/SF_CH1_Navigating the Forge
1. Each Undertake roll is one segment and ends at a waypoint on a hit. Weak hit: ONE choice of a cost (-2 once, or -1 twice) or a peril at the waypoint; the register has the fixed cost.
2. Set a Course only along a known route: a passage of the sector, a way travelled before, bought charts. A finished expedition makes that route known. The engine offers it always and keeps no routes.
3. Explore a Waypoint for a remarkable place only; or a nested expedition with its own track.
4. A vow and its expedition keep separate tracks; finishing the expedition is usually a milestone; such a vow ranks one or two below the expedition (p. 181).
5. Not a move when the character is only a passenger, or the way is safe.
6. The stat used and the result frame what is met at a waypoint (p. 172): strong hit unseen, weak hit at risk, miss already upon you. Good for 10.2's encounters.

### 27 Sites. READ: DF/articles/5 - Oracles/10 - Derelicts, 11 - Precursor Vaults, 12 - Location Themes (book p. 350, 307, 371)
- Derelict: zones; an area is a waypoint; "New Zone via Access" changes zone; feature sparingly.
- Vault: exterior, interior, sanctum; the sanctum begins on the row "Transition into the Sanctum" OR at six filled boxes of the expedition; purpose rolled when the expedition is finished.
- Themes pair with any place.
- All sites run on the expedition moves, so 27 waits for 25, not only for 26's model.

### 28
- Overcome Destruction (p. 220, 221): progress roll on the bonds legacy track (as 10 when cleared). Strong hit free; weak hit indebted and an extreme vow; miss the same with a vow against one's nature, or forcing another vow forsaken, or for an enemy. Then 1 experience per marked ability lost, at least 3, only for vehicles. Refuse, and nothing is given. Starforged needs it as much as Sundered Isles, so it stands in step 19.

### 32b, Q12
- READ: V/Chapter3/Moves/Session/SF_CH3_Begin a Session, End a Session.md (p. 141, 145). Without sessions, a new chapter starts after a cliffhanger or when a story thread, an expedition, or a quest is resolved. No number of scenes. It agrees with the Adventure Crafter's rule and Q12's advice.

---

## C. What no step named on 2026-12-27, and a player of Starforged would miss

1. **The start of a campaign**: starting sector with region, settlements, and passages; the first connection; the first vow with its roll (B, 10b). Largest gap; 10b should grow into substeps.
2. **A starship from the first scene** (A1), with its history, quirks, and name (B, 10b).
3. **More than one objective in a fight, and running away** (A9, 13b.10).
4. **Known routes and passages**, which split travel into Set a Course and expeditions (B, 25).
5. **A foe's rank decides its harm**, and "serious" as the default (A11).
6. **What a session's start and end give**: the vignette table, +1 momentum, the campaign clocks' check. The register calls the session moves a table's housekeeping, Permanent; three of them have an effect in play. A chapter's start could take the vignette and the clocks.
7. **Roles for connections** (A8).
8. **The burn on Face Death** (A4).
9. **Incidental vehicles** (B, 19.6).
10. **Region** as a value of the world (B, 10.2).
11. Smaller, guidance rather than rule: no second Compel without new leverage (p. 31), and Compel only with some leverage at all, else ask whether they would consider it (p. 150); costs that start light and grow with failure (p. 33, 245); a narrative cost instead of a number (p. 233); the spacer kit everybody has, so no Check Your Gear for a medkit or a suit (p. 112).

## Not settled
- Incidental vehicles' integrity (5/4/3 or 4/3/2).
- Whether Sundered Isles' own book repeats A3's position rule; it plays Starforged's rules by default (roadmap.md, Decisions). A1 and A2 hold there too, by `docs/isles.md`: A6 and A7.
- A5 is a reading of a general rule.
- A3's bar on Face Danger and Secure an Advantage stands in V's cards; the prose of the combat moves says "instead of" and "combat-focused version", which supports it.
- Whether classic has the like of A3 and A5: not read.
- Nothing was run; A4 and A5 were traced in the code only.
