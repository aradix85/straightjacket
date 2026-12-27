# Classic Ironsworn, held against the engine

What classic's rules text says beyond the engine's data, for the roadmap step that needs it. Read whole 2026-12-27 at commit 5c51270; every claim about the engine was read in the code, not run. A fault leaves this file in the change that mends it, and a step's entry when the step closes.

**The source** (`docs/sources.md` has its address): the System Reference Document, named here by its headings. For a move's outcome Datasworn's classic file wins. Classic's faults with Delve's threats, a foe's harm, Forge a Bond's reroll, and Follow a Path stand in `docs/isles.md`: A1 to A4, A8, A10, and C9.

## A. Faults: the engine plays otherwise, and the register has no entry

### A1. A fight can only be left through End the Fight

- **Text:** Other Moves in Combat. Face Danger may be a flight, and Compel can end a fight by surrender, either side's, or a truce; End the Fight is not the only way out.
- **Engine:** only `ruleset/tracks.py` → `resolve_progress_roll` closes a combat track, succession aside. Flight, surrender, and even going elsewhere leave it open, and with it Enter the Fray and Battle off the offer, the position as it was, and an unconscious result as Face Death (`ruleset/move_handlers.py`).
- **Player notices:** much. Classic has no Face Defeat. A fix that fits: the Brain names the fight's track on Face Danger or Compel, and a hit closes it.

### A2. End the Fight is always on offer

- **Text:** End the Fight, and Datasworn's trigger: only after a strong hit on the move before it.
- **Engine:** `ruleset/move_availability.yaml` asks only for an open fight, so it can be rolled right after a miss.
- **Player notices:** much, in every fight. Once every move sets who has initiative (A3), being in control is exactly this rule.

### A3. Every move sets who has initiative

- **Text:** Initiative. Unless a move says otherwise a strong hit takes or keeps it and a weak hit or a miss loses it, for a move that is no combat move as well, and for a suffer move. Secure an Advantage in a fight is made with initiative only; Face Danger with or without.
- **Engine:** only the combat moves' own effects set the position; both adventure moves are always on offer.
- **Player notices:** much. Classic endures after every loss, so a strong hit on Endure Harm takes initiative back in most lost exchanges. The main move's position is set first, the suffer move's after it, and Face Death sets none.

### A4. One foe a fight

- **Text:** Enter the Fray and Foes: each foe has a rank and a track, and when one falls the fight goes on with the rest. A pack of troublesome or dangerous foes is one track, a rank higher for 3 to 5, two for 6 to 10, and split beyond that; foes of formidable rank or more never form one.
- **Engine:** Enter the Fray only without an open fight.
- **Player notices:** some.

### A5. The second vow at the start

- **Text:** Vows, Iron Vows, and the creation summary: beside the background vow, extreme or epic, a vow for the incident that starts the story, sworn with a real roll. No rank is given for it.
- **Engine:** `ruleset/character.py` swears the background vow only.
- **Player notices:** much, in every new game.

### A6. Background bonds

- **Text:** Bonds and Relationships, and the creation summary: up to three bonds at the start, with people or communities, a tick each, without a roll.
- **Engine:** neither creation's data nor the page has them, so no bond aids a roll until one is forged in play.

### A7. A bond with a community

- **Text:** Bonds; Forge a Bond; Sojourn. A bond is with a person or a community, and Sojourn, Draw the Circle, and Undertake a Journey add for a community's bond only.
- **Engine:** `ruleset/move_effects.py` needs an NPC to seal a bond with, `ai/brain.py` fails the turn when Forge a Bond or Test Your Bond names none, and `ruleset/roll_bonuses.yaml` lets a person's bond count everywhere.
- **Player notices:** much for who bonds with a village; there is no place to come home to.

### A8. A sealed bond can be forged again

- **Text:** a tick on the bonds track stands for one bond.
- **Engine:** Forge a Bond stays on offer for a bonded NPC, and each hit marks a tick and gives +1 spirit again.
- **Not settled:** whether a cleared bond loses its tick. The text does not say, and the engine keeps it.

### A9. Healing someone else heals the character (every ruleset)

- **Text:** Heal: an NPC who is no companion has no health track; the move is made, and its result told.
- **Engine:** `ruleset/move_handlers.py` → `apply_recovery_handler` raises the character's own health and clears their wounded, whoever was healed. The Brain's answer already tells which: the target NPC, and wits for another's wounds.
- **Player notices:** some.

### A10. Resupply pays for what it cannot give

- **Text:** a weak hit gives up to +2 supply for -1 momentum each, and nothing while unprepared, which only Sojourn mends.
- **Engine:** always +2 for -2: at supply 4 or 5 it pays for what does not fit, and unprepared it pays for nothing, while the move stays on offer.

### A11. An action without risk has no way without dice (every ruleset)

- **Text:** a move is made when something is at stake. A mundane trip, a passenger's trip, a tool in the pack, or a request that is all but granted needs none.
- **Engine:** `prompts/brain.yaml` makes everything but pure conversation a move with a stat, so walking through a door can cost a price.
- **Player notices:** much, if the Brain obeys; how often it does only a run can show.

### A12. Smaller

- **Compel to learn something** goes on to Gather Information with +1 on a hit; the engine gives the momentum only.
- **Which moves add for a bond** the Brain is not told: by Datasworn Gather Information, Compel with heart, Sojourn, Draw the Circle, Swear an Iron Vow, and a journey's first roll. The engine can read it.
- **A delay** in Pay the Price (51 to 59, "a delay or puts you at a disadvantage") costs nothing, as in Starforged; the text has -1 for a minor and -2 for a major one.
- **A missed vow** gets no progress at all until its obstacle is overcome.
- **Encumbered** is marked by nothing.
- **A bond test that waits too long** clears the bond; the engine waits for ever.
- **After any roll the engine makes itself** the player may burn momentum, also on the vow sworn at death's door, where a miss is death, and on Sojourn's second roll.

### What classic does not share with Starforged

An impact already marked bars a return from the brink in Starforged only. Connections, and Face Defeat, classic does not have.

## B. What the text settles, step by step

### 9ag

- With a sword, an axe, a spear, or a bow a character inflicts 2 harm, and 3 on Strike's strong hit; the engine always 1, and 2 (register, "Classic harm is always 1"). Once foes hit by their rank, the character would hit at half to two thirds and be hit in full, so the user has both follow the text.
- Stress goes by the foe's rank as harm does. The default outside a fight is 2 when in doubt, as in Starforged.

### 9k

The document holds no scene challenge; classic's version rests on iron-moves alone.

### 9t.2, 9t.5

Sojourn is made in a community, once a visit. Compel's advice is classic's too: no move without leverage, but the question whether they would consider it, and no second try without a new approach.

### 10b

Classic has no starting map and no table of incidents. Datasworn gives a quest starter with each of the 33 truth options and with regions and foes, which nothing reads: enough for three to choose from.

### 13b

- **Turn the Tide** has no roll of its own. It lends +1, and +1 momentum on a hit, to another move, made as if with initiative while the foe has it, once a fight, and a miss pays a severe price on top. So it is an add the Brain names and a mark on the fight, not an entry with three outcomes.
- **Aid Your Ally** is about another player's character. Helpers make no moves and give no bonus, so in a solo game it never comes up.
- **Write Your Epilogue** is made only when every vow is fulfilled or forsaken; today a character retires with vows open (`web/handlers.py` → `handle_retire`). Hope and fear are named first, and the roll is on the bonds.
- **Forsake Your Vow** costs by rank, which the engine's trigger already does. **Advance** adds nothing to `/advance`.
- **Face a Setback** takes any mix of health, spirit, and supply, or undoes one mark of progress a point on a vow, journey, or fight that fits; with all three at 0 only progress is left.
- **A duel** stands in the place of Enter the Fray, with the foe's rank; the character starts with initiative unless a miss or the boast says otherwise, the winner makes a lawful demand, and Bare yourself raises the foe's harm by 1.

### 13c

- What a foe does is rolled above all while the foe has initiative, and the foe's own tactics come first.
- The rank oracle is for who wants chance. A foe's rank is the foe's own, as classic's NPC entries carry it: common 1, capable 2, exceptional 3, overwhelming 4, legendary 5, packs up and helpers a step down. Journeys are mostly troublesome or dangerous, other challenges dangerous or formidable.
- The major plot twist is mostly bad news, for a match at a crucial moment, matched tens above all; a strong hit's match is a twist or a chance, not that table. A match on a table means nothing.
- Flight and surrender end a fight too, by the situation and what the character wants; To the death rules them out.

### 18.4

The three starting assets are of any kind. A bond marked at the start meets Banner-Sworn's requirement at creation, the text says, and by the same words Masked's and Blade-Bound's; those that ask for a vow fulfilled or forsaken, or a debility, stay barred.

### 19, 20

- A 1 on the action die while a companion's ability helps puts the companion at the centre of whatever goes wrong.
- `ruleset/move_outcomes.yaml` gives classic's Companion Endure Harm the exchange on a weak hit that only Starforged has; nothing reaches it before step 19.
- A ritual without a miss of its own takes Face Danger's, so Pay the Price; the backlash table is for a match and for special moments.

### 25

Classic's journey needs the same waypoints: every hit reaches one, a landscape, a settlement, or a point of interest; a match brings something unexpected, and a miss a perilous event and no progress.

## C. What no step named on 2026-12-27, and a classic player would miss

Leaving a fight, several foes, the second vow, background bonds, bonds with communities, actions without dice, and the companion's risk on a 1. All stand in A and B with their steps. One piece of advice beside them: after the same move three times over, something changes.
