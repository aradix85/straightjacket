# Sundered Isles, Delve, and classic, held against the engine

What the texts say beyond the engine's data, for the roadmap step that needs it. Read 2026-12-27 at commit e00bec6; every claim about the engine was read in the code, not run. A fault leaves this file in the change that mends it, and a step's entry when the step closes.

**The sources** (`docs/sources.md` has their addresses): SI1 to SI4 are chapters 1 to 4 of the Sundered Isles folder of the Obsi-Forge-Apedia, and its asset cards stand beside them; IM is the classic and Delve moves with their sidebars, in iron-moves; the SF articles are the exploration articles in the Datasworn repository; DS is the engine's own Datasworn data. Page numbers are the book's as the texts print them; percentages and links there have slips, so a number that matters is checked in DS.

## A. Faults: the engine plays otherwise, and the register has no entry

Ordered by how much a player notices.

### A1. Menace fills by the threat's rank; the book fills one box a mark (classic; also SF and SI until 9v)

- **Text:** IM, Take a Hiatus, sidebar "Advancing a Threat" and "Resolving a Threat": a mark of menace fills the next free box of ten, whatever the rank. The track is full at the tenth box. The Advance a Threat table gives one mark on 1-70 and two on 71-100.
- **Second witness (read):** Roll20's Ironsworn sheet (`docs/sources.md`, Not found), whose script for vows keeps menace as ten separate boxes, and progress apart from it by rank.
- **Engine:** `ruleset/progress.py` `menace_per_mark` / `advance_menace` use `ticks_per_mark` of the threat's rank: troublesome 3 boxes, dangerous 2, formidable 1, extreme half a box, epic a quarter. `ruleset/threats.yaml` `by_origin` gives every spawned threat troublesome or dangerous.
- **Effect:** a dangerous threat is full after 5 marks, not 10; a troublesome one after 4. With 1.3 marks per advance on average (from the table) that is about 4 advances instead of about 8. A full track forces Forsake Your Vow, so vows are lost at about twice to three times the book's speed. An extreme or epic threat would hardly move, though none is spawned today.
- **Player notices:** much. It ends vows.
- **Tests that pin the wrong rule:** `tests/test_threats.py` `test_menace_per_mark_dangerous` (8), `test_menace_per_mark_epic` (1), `test_advance_menace`, `test_advance_menace_clamped`.
- **Not settled:** Delve chapter 6 itself was not read. The sidebar is the only rule text found; Datasworn's move text says only "mark menace".

### A2. A failed Fulfill Your Vow raises the threat's menace where the book clears it (classic)

- **Text:** IM, same sidebar: on a miss with a recommit the threat may stay as the antagonist, with a new goal and its menace track cleared.
- **Engine:** `game/action_resolution.py` `resolve_action_phase`: `resolve_progress_roll` recommits the vow (`ruleset/tracks.py` `recommit_track`, which touches no threat). Then `_collect_threat_events` calls `advance_menace_on_miss` for the same miss, and `resolve_full_menace` after it.
- **Effect:** the threat gains menace on the roll that should empty it. If that fills it, the vow just recommitted to is forsaken in the same turn, with the full spirit cost.
- **Player notices:** much, at the climax of a quest.
- **Fix that fits the text:** on a recommit, clear the linked threat's menace, give it a new goal (its category table is there for that), and do not advance it on that miss.

### A3. A vow forsaken early lets its threat vanish untold (classic)

- **Text:** IM, same sidebar: forsaking the vow before the tenth box means the character no longer opposes the threat, and it reaches its goal as a consequence.
- **Engine:** Endure Stress's give-up row calls `tracks.py` `forsake_vow` -> `complete_track(..., "failed")`, which sets the threat to `resolved` with a log line only. No `ThreatEvent` is made. `goal_achieved` (`ruleset/threats.yaml`) is told only for a full track without a vow (`threats.py` `resolve_full_menace`).
- **Player notices:** fairly: a known enemy silently stops existing.
- **Same path, full track:** the narrator gets `<vow_forsaken>` but not that the goal is reached, where the book says both.

### A4. A weak hit on Fulfill Your Vow defeats the threat outright (classic)

- **Text:** IM, same sidebar: only a strong hit defeats or outwits it. On a weak hit success is not unconditional: the threat shows a new side of its scheme or comes back as a new danger.
- **Engine:** `resolve_progress_roll` completes the track on either hit, and `complete_track` sets the threat to `overcome` both times. The narrator hears of the threat only at 75% menace or more (`_tell_overcome_under_pressure`), and never which kind of hit it was.
- **Player notices:** some.

### A5. Sundered Isles offers only its own 25 paths; the book's deck has 31 Starforged paths as well

- **Text:** SI1 p.11 and the asset guide p.14-15: the deck is the new assets plus a chosen set of Starforged ones. Paths: Armored, Augmented, Bannersworn, Blademaster, Bounty Hunter, Brawler, Courier, Demolitionist, Devotant, Diplomat, Empath, Fated, Firebrand, Fugitive, Gearhead, Haunted, Healer, Kinetic, Leader, Loyalist, Mercenary, Navigator, Outcast, Scavenger, Scoundrel, Seer, Shade, Slayer, Sleuth, Vestige, Veteran (31). Deeds: Bonded, Homesteader, Oathbreaker, Revenant, Survivor, Vanguard (6). No Starforged companions, modules, or vehicles; Peddler stands in for Trader, so an unlisted asset can double a role.
- **Engine:** `web/serializers.py` `_setting_options` and `ruleset/character.py` `_check_paths` take the setting's own file only. `docs/settings.md` line 15 gives as reason that each book offers its own, which this book contradicts.
- **Evidence in DS:** 37 of the 42 rows of `getting_underway/create_your_character/your_persona` name at least one Starforged path (counted: rows whose `text2` links `asset:starforged`). The truths' `your_character` texts, too.
- **Inconsistent today:** `/advance new` looks through the whole chain (`ruleset/assets.py` `asset_data`), so in play every Starforged asset can be bought, Trader and Starship included.
- **Player notices:** much, at creation: no Navigator, Fated, Healer, Scoundrel.
- DS tags 35 of these 37 as `sundered_isles.recommended` in `data/starforged.json`, all but Outcast and Vestige, which the asset guide names; only those two need yaml.

### A6. Sundered Isles' third asset: the wrong categories

- **Text:** SI2 p.96 and p.99. The ship is a choice of its own, free: a Sailing Ship (the default), a Flagship, or none. The final asset is then a support vehicle, a module (only with a Flagship), a path, or a companion; never a deed. It may be kept for later at no cost.
- **Engine:** `data/settings/sundered_isles.yaml` `starting_asset_categories`: companion, module, command_vehicle, one pick. So the Flagship uses up the free asset, a module can be taken without the ship it belongs to, and a path or a support vehicle cannot be taken.
- **Player notices:** much, at creation.
- `data/settings/starforged.yaml` has the same three categories, against its own book too (`docs/starforged.md`: A1).

### A7. The background vow's rank

- **Text:** SI2 p.91, step 5: epic. For classic the roadmap already records extreme or epic, from the SRD.
- **Engine:** `ruleset/creation.yaml` `background_vow_default_rank: extreme` for every ruleset, and the page offers all five ranks (`web/static/index.html` around line 715).
- **Effect:** a Sundered Isles background vow goes twice as fast as meant, and a player can start with a troublesome one.
- **Player notices:** some.

### A8. A classic foe's rank does not set the harm it does

- **Text:** IM Enter the Fray and Endure Harm, the same in DS: a foe inflicts 1 to 5 harm by its rank, and Endure Harm and Endure Stress lose that much, or what fits the situation.
- **Engine:** a fight costs health only through Pay the Price's row, always 1 (`ruleset/pay_the_price.yaml`). No code reads the combat track's rank for harm.
- **Register:** "Classic harm is always 1" is about the harm the character inflicts. "Pay the Price costs 1" waits for the user's answer (roadmap, Q22).
- **Player notices:** some: an epic foe wounds like a troublesome one.

### A9. Two adds of Starforged's own moves are missing (Starforged and SI)

- **Text:** SI4 and DS: Swear an Iron Vow adds +1 when sworn to a connection, +2 with a bond; Test Your Relationship adds +1 with a bond. Neither gives momentum or asks for the connection's role.
- **Engine:** `ruleset/roll_bonuses.yaml` knows one Starforged condition, aid on a move closely associated with their role, with +1 momentum on a hit. The Brain either refuses these adds or, when it allows one, gives +2 on the test where +1 is meant, and momentum on top.
- **Player notices:** little per roll; it is missed on every vow sworn to a connection. Fits beside 9ad.4 (same file).

### A10. Classic Forge a Bond's reroll

- **Text:** IM and DS `move:classic/relationship/forge_a_bond`: made after a vow fulfilled to their benefit, any dice may be rerolled.
- **Engine:** nothing; the register does not say so. `dice_to_reroll` already has the rule for choosing dice.
- **Player notices:** little.

### A11. One objective per fight (Starforged and SI)

- **Text:** SI4 Enter the Fray (also DS): a fight with separate challenges or phases gets an objective with a rank for each; Take Decisive Action and Face Defeat say what holds while objectives remain.
- **Engine:** `ruleset/move_availability.yaml` offers Enter the Fray only with no combat track open; completing the one track ends the fight.
- **Player notices:** some, mostly in large fights; naval fights (C1) are built on it. No register entry; 13b.10 touches it only from the losing side.

### Not noticeable today: Delve cannot be chosen

`data/settings/delve.yaml` has `playable: false`, and classic loads only its own moves, so no player reaches Delve's site moves, Check Your Gear, failure, or rarities. Only Advance a Threat is read across. For step 26:

- **Reveal a Danger without a site** has its own table: DS `move:delve/delve/reveal_a_danger_alt` (IM prints it as the Alternate column). The engine rolls the standard table again until no card row comes (`reroll_prefixes`). The alternate table replaces that; the odds differ little (for example the last row 6% against about 11%). The register's reason for the reroll falls away.
- **Delve's Check Your Gear** needs at least 1 supply (DS says so too); `move_availability.yaml` offers it at 0.
- **Escape the Depths and Locate Your Objective**: already in the register.

### Looked at and found in order

Recommit rules (classic keeps one box, Starforged clears the lower die); experience and legacy by rank, one lower on a weak hit; the 1 experience a box after a track is cleared; momentum reset by impacts; the Endure tables; Face Death and Face Desolation; Undertake an Expedition, Set a Course, Finish an Expedition; Sundered Isles' own Pay the Price table: SI4 prints the same table as Starforged's, and DS has only one.

---

## B. Sources per roadmap step

### 9j.6 Delve's threats

- **Read:** IM, the sidebar under Take a Hiatus. It settles what happens on each result; see A1 to A4.
- **Not in it:** any experience for a threat overcome. The 2 experience at half menace has no source, and the user is asked (roadmap, Q28).
- **Introducing one:** a threat is tied to a vow when the vow is sworn: a being, faction, or situation behind the problem. The engine can only link a vow to a threat that already exists (`target_threat`). See C6.

### 9k Scene challenges

- **Read:** SI4, Scene Challenges (p.254); IM, Scene Challenge Moves.
- **Classic has them too:** IM gives the classic versions, from Ironsworn p.234-235, with the same numbers and a four-segment countdown. DS's classic file has none.
- A full clock or a full track both lead to Finish the Scene, also with the track nearly empty.
- **Tension clocks also outside it:** four segments for a typical fight, six for a complex one, one per fight (SI1 p.41); a lurking threat in a cave (SI3 p.206). 9k's clock should not be tied to the scene challenge alone.

### 10 Location and encounter generators

- **Region is missing as state:** ten SI subjects each have three tables, for Myriads, Margins, or Reaches, thirty tables in all (DS tag `region` on 27, `regional` on the three for island vitality): known and unknown waters, overland waypoints, island vitality, habitation, and neighbours, settlement size, the faction in control of a settlement or ship, weather. The region is chosen at the start (SI2 p.101).
- **For 10.6:** SI's `atlas` holds the three realms (seafaring, skyfaring, starfaring), not regions. SI's `npcs` is empty; its beasts are four oracle tables under `adventures/beasts` (sea, land, shore and river, sky).
- **Second and third columns:** `setting/loader.py` `OracleRow` keeps only `text`; `text2` and `text3` are read nowhere in `src/`. They hold what a cave threat does as its clock advances (`text2`) and when it fills (`text3`), a cave's size details, a ship's rank and crew, a faction's description, a persona's paths. Needed for 10, 14a, 25, 27, 28.
- **How often to roll:** both books say a waypoint is rolled only when it adds something, otherwise it is simply imagined (SI1 p.35; SF article on space).

### 10.7 Perils and opportunities

- **Read:** SI3 p.121, 128-129, 149, 162-163, 201, 206, 215; SF articles on derelicts, vaults, themes, planets.
- **Peril:** on a cost in travel, such as a miss on Undertake an Expedition. **Opportunity:** at Explore a Waypoint's opportunity, and on a strong hit **with a match** on Undertake an Expedition.
- The matched strong hit on an expedition stands in the oracles' text; the move does not mention it.
- They come instead of, or on top of, the waypoint roll; the book leaves that open.
- **Themes combine** with any other location (SF article on themes): a haunted derelict, a sacred vault.

### 10b Campaign launch

- **Read:** SI2 whole. DS has the tables under `getting_underway` (backstory, persona, ship history, crew, chart details, each with its cursed version). `sundered_isles.yaml` still says `backstory: ""` and `has_backstory_oracle: false`.
- **Order (p.68):** realm, truths, factions, character, command, chart, scene. A quick start is character and command only (p.67).
- **Command (p.96):** the Sailing Ship is the default start; the Flagship and no ship are options.
- **Chart (p.101-107):** a region; 4, 3, or 2 islands by region; one settlement on a shore; one to three notable places, each with an open question; one local connection; a name for the waters.
- **The connection is free (p.106):** it counts as a strong hit on Make a Connection, with a role and a rank. It is the easiest gain: an NPC with a bond track from the first turn.
- **Inciting incident (p.108-109):** a vow of its own beside the background vow, troublesome or dangerous. Suggested rolls: Action and Theme for a patron's task, Seafaring Peril, Character Goals, Treasure Location.
- **For Q11:** Sundered Isles has an inciting incident but no table of its own for it, but four suggested ones, and the truths' quest starters.

### 13b Delve's failure track, Take a Hiatus, others

- **Read:** IM, Failure Moves and Threat Moves.
- **For 13b.8:** a miss marks one tick, but a miss on a progress move marks **two**.
- Learn From Your Failures, from 6 boxes: 3, 2, or 1 experience, and the track is cleared each time. A strong hit adds a choice (drop an asset for 2 experience per ability, a vow with rerolls, or +3 momentum). A miss sets out on an ill-fated path.
- Optional beside it: assets at 5 and 3 experience, for slower growth.
- Take a Hiatus: conditions cleared, health, spirit, supply, and companions to full, momentum to its reset; then **every** active threat advances. With A1 mended this is a real price; at today's speed it is close to forbidding.
- Turn the Tide: once per fight; +1 and +1 momentum on a hit; no hit pays the price.

### 18.5 An asset's own state

- **Read:** DS assets, SI asset cards, SI1 p.17-19, 26-27.
- **The Flagship has two meters:** integrity 5 (boxes battered and cursed) and `supply` labelled hold, 5, with a box `unequipped` that counts as an impact.
- **The Sailing Ship is not in DS.** From its card: integrity 5, 4, or 3 for heavy, medium, light; hold 5 as the main ship; no battered or cursed; no modules; discarded when lost or made a Flagship.
- Other rollable asset meters: Crew Commander's command, Fleet Commander's power (4 of 4, with a wrecked box that is no impact).

### 19 Companions and vehicles

- **Read:** SI4 Withstand Damage, Repair, Overcome Destruction; IM Companion Endure Harm.
- **Three kinds of vehicle** at 0 integrity on a miss: command (battered, cursed, break or lose a module, or the table), support (battered or the table), incidental (**the table only**). The engine's `withstand_damage` params give every vehicle battered and cursed; the default SI ship is incidental.
- **Repair points:** facility 7/5, at anchor 4/2, underway 3/1, under fire 2/0. One's own repairs may trade hold supply for up to 3 more. Today a hit on Repair does nothing, and it is always offered, with or without a vehicle.
- **A companion's death differs:** Starforged and SI: a miss with a match at 0 health. Classic: a miss with a 1 on the action die at 0 health, and 1 experience per marked ability.

### 25 Expeditions and waypoints

- **Read:** SI1 p.32-35; SI3 p.120-121, 148; SF article Navigating the Forge.
- **Which move:** a short safe trip has none; a known route with risk is one Set a Course; an unknown one is an expedition with a rank. Crossing the Bounds between two regions is always one Set a Course, between two expeditions.
- **Waypoint tables:** at sea two sets, known and unknown waters, each by region; on land one by region. Rows lead to a ship, weather, details, wreck, ruin, island, or interlude.
- A waypoint need not be a place: it can be an event, a meeting, or a quiet scene. That fits the roadmap's scene boundaries.

### 26 Delve's sites and rarities

- **Read:** IM, Delve Moves and Rarity Moves; DS.
- **Discover a Site:** theme, domain, rank; returning to a known site clears as many boxes as the lower challenge die.
- **Find an Opportunity** also gives +1 momentum, or a move at once with +1 and +1 momentum on a hit. After a strong hit the opportunity may be chosen instead of rolled.
- **Locate Your Objective:** a miss clears all but one box and raises the rank, if one goes on.
- **Gain a Rarity** costs experience and ties the object to one asset (path, combat talent, or ritual). Cost: 3 (IM), or per rarity 3, 4, or 5 (DS `xp_cost`, after Delve p.175). DS does not have the move, only Wield a Rarity.
- **Wield a Rarity:** a d6 in place of the action die: 6 is a strong hit and +1 momentum; 5 on a hit gives +1 momentum; 1 on a miss turns the rarity against you.
- **Delve must become reachable** (`playable: false` today): a setting of its own, or part of classic, as its threats already are. The books make it an expansion of classic, so the second fits (roadmap, Q26).

### 27 Sites for Starforged and Sundered Isles

- **Read:** SF articles on derelicts, vaults, themes; SI3 p.201 (wrecks), 206-207 (caves), 215 (ruins).
- **These are expeditions, not Delve's sites.** Neither book has site moves: an area is a waypoint on an expedition with a rank. So 27 builds on step 25's expedition, not on 26's site model.
- **Derelict:** zones with areas; New Zone leads through an access to the next; feature rolls sparingly.
- **Vault:** exterior, interior, sanctum. The sanctum begins at the Interior Feature row that says so, or at 6 filled boxes. Its purpose is revealed at Finish an Expedition.
- **SI cave:** its scale table gives the rank; a lurking-threat tension clock grows on failure or delay; its heart is rolled at the end; after that one Set a Course leads out.
- **SI ruin:** a small one is one Explore a Waypoint. In a larger one the first progress reveals a mystery, each later waypoint may give a cipher (a clue), and before finishing the player **proposes a solution**, which the progress roll confirms or not. That is a strong fit for a text game.
- **SI wreck:** no expedition; one Explore a Waypoint, Gather Information, or Resupply.

### 28 Sundered Isles specifics: the cursed die

- **Read:** SI3 p.114-115; SI2 p.92-93, 98; DS tags.
- **When:** beside the oracle dice, only on tables with a cursed version, and only when an uncanny answer is wanted. A place set as mundane gets none.
- **On a 10:** the **same oracle roll** is read on the cursed table; no new roll. Four tables work otherwise: crew, weapon, ship mission, and settlement focus keep their result and add an aspect.
- **Optional:** yes. A world without the supernatural leaves it out, which the truths (Magic, Horrors, Beasts) can settle. The odds may be raised to 9-10 or 8-10, or by more or smaller dice.
- **May also go with** yes/no questions and Action and Theme, as a dreadful twist.
- **The tags:** DS has `curse_behavior` and `cursed_version_of`, and `cursed_by` on the ordinary table (65). Of the 37 cursed tables tagged, 35 say `replace_result` and 2 `add_result` (crew, weapon). DS marks ship mission and settlement focus as replacing, where the book adds. Three tags point at themselves or are missing: `cave/inland_cave/feature_cursed`, `ship/first_look_cursed`, `ship/details_cursed`; read `cursed_by` instead. Faction type has its own rule and no tag: make it one of the Cursed, or add a cursed aspect.

### 28 The ship

- See A6, 18.5, and 19. `has_ship_creation` is a choice of three, and its default is a ship that is no asset.
- Ship history, size, first look, symbol, details, cargo, and name are rolled (SI2 p.97-98).
- Overcome Destruction: the ship, its modules, and docked vehicles go; a progress roll on the bonds track sets the cost; 1 experience per ability lost, at least 3, only for a new ship and its parts.

### 28 Realms

- Three (SI2 p.69-75): seafaring is the default and the only one the tables and assets are written for. Sky and stars re-read the same tables; the starfaring one uses Starforged's sector creation. The engine's vocabulary is seafaring. Whether the two come in is the user's (roadmap, Q25).

### 14a and 14b Factions

- **Read:** SI1 p.48-55; SI2 p.88-89, 101.
- **At the start** three or four, each with a relation to at least one other (a table of ten).
- **Influence grid** per area: dominant 1-30, established 31-45 and 46-60, subsisting 61-70, 71-80, 81-90, diminished 91-94 and 95-98, obscure 99-100. One d100 answers who holds a ship or settlement; a setback lowers a faction one rank, a gain raises it. A ready rule for 14a that the engine can roll.
- **Ready factions** in DS: `adventures/factions` (societies, organizations, empires, the cursed), ten each.
- **For 14b:** a faction's project runs on Starforged's campaign clocks (`docs/starforged.md`: 9v), not on Blades.

### 29 Crew

- **Read:** SI1 p.22-25; DS `crew_commander`, `cohort`, `fleet_commander`.
- The crew has no mechanics of its own (p.22). A miss on the reward roll also gives 2 command, with a threat to the crew; the second ability raises the maximum to 6.
- **Leading the crew** is an ordinary move with the character's own stats.
- **Cohort:** a specialist is a connection aboard; only one specialist's aid counts per roll; one may be put out of action instead of another cost.
- **Pirate Captain** belongs with them (rewards for a prize).

---

## C. What no step named on 2026-12-27, and a player of these books would miss

1. **Naval encounters (SI1 p.36-45).** Sighting, approach, engagement, boarding. Approach is one move or a scene challenge. Engagement and boarding each start with Enter the Fray and an objective, formidable as a baseline. A tension clock stands for the enemy's aim. Needs A11 and a tension clock outside scene challenges (9k). Fights at sea are the heart of this setting (28b).
2. **Two supplies (SI1 p.26-27).** The ship's hold and what one carries, each 0 to 5, each with its own unprepared; lost with the ship. SI's Resupply has a way to gear up from the hold (DS: `asset_control` supply), which `ai/brain.py` `_ways` silently drops, since it lists only stats and condition meters. Fits 18.5 and 19.
3. **Wealth (SI1 p.28-31), optional.** A treasury of items worth 1 to 5, upkeep by the size of the ship, paid at a Sojourn, a discontented crew when unpaid. It gives a pirate game its drive.
4. **Regions and the chart (SI1 p.8, 34; SI2 p.101-107).** Which of the three seas one is in decides which of thirty tables is rolled (B, 10 Location and encounter generators) and when the Bounds are crossed.
5. **Weather (SI3 p.130-131).** By region, with foul and cursed weather, and a die for how long it lasts. The engine keeps time of day but no weather.
6. **A threat named with the vow (IM, sidebar "Introducing a Threat").** The player says who stands behind the problem. Today threats come only from random events and plot points, so the background vow has no enemy unless one happens to appear.
7. **Interludes (SI1 p.46-47).** A quiet scene at a waypoint with low stakes; DS has the table. In SI 15% of the rows of every sea waypoint table lead to one (counted in DS). It could answer 14c's breather after intense scenes.
8. **The Rule of 3 (SI1 p.15), optional.** At most three assets and +3 from assets on a roll. The engine stacks without a limit, which grows with steps 18 to 20.
9. **Classic's bonus moves (IM).** Follow a Path, one roll for a known road, as Set a Course is; and scene challenges for classic (9k).
10. **The two moons (SI1 p.7).** Colour the challenge dice as Cinder or Wraith. Small; a single line for the narrator could carry it.

---

## Open: not settled here

- Delve chapter 6 itself, for A1 and the experience in 9j.6. A1 rests on the sidebar and one independent sheet.
- Whether the Alternate column of Reveal a Danger is Delve's own print; DS carries it as a move of Delve.
- How often the Brain wrongly gives the role-bound aid on a vow sworn to a connection (A9): only a run would show.
