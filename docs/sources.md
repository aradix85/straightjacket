# Where the rules are read

Nearly every rule the roadmap needs can be read without the books, which the user prefers not to download again; what was not found stands at the end. A session reads the engine's own data first, then the texts below, and writes in its own words. Never a scan or a private upload of a book, whatever a search turns up.

## In the repository

- **Datasworn** (`data/`): every move, ability, oracle, truth, and rule table of the four settings.
- **Mythic 2e** (`data/mythic_gme_2e.json`): the fate chart and check, event focus, meaning tables, scene test, chaos variants, NPC behaviour and statistics, thread progress track, and discovery checks.
- **The Adventure Crafter** (`data/adventure_crafter.json`): the plot points by theme, character and list tables, and turning point rules, but not what a plot point or trait means (below). This file and Mythic's come from the user's repository `aradix85/wordmill-data`, made from the books the user bought; `data/data.py` downloads them there, so a repair goes into both.
- **The Location Crafter** (`data/location_crafter.json`): the whole procedure.

The tables of Mythic and the Adventure Crafter were held word for word against independent copies on 2026-12-27, a wrong word planted as a control: all 49 meaning tables and all 186 plot points with their ranges agree but for one name, Innocent, which is Innocence. So do all 80 character descriptors, and 64 of the 68 character identities; the copy lacks the rows at 49, 66, 83, and 99, so Outsider, Crafter, and Law Enforcement have no second witness, and Spy is the engine's own (`docs/divergences.md`).

## Online

Found and read 2026-12-27; an address with a commit was read at that commit.

- **Starforged and Sundered Isles, both books whole:** https://github.com/bezurn004/Obsi-Forge-Apedia (15fd92886b3d), folders Starforged and "Sundered Ilses". The rules' text is CC BY-NC-SA, the collection CC BY-SA. What they settle is in `docs/starforged.md` and `docs/isles.md`.
- **Starforged's rules summary, clocks, and exploration articles:** https://github.com/rsek/datasworn (0e995ed485d7), folder src/extras/dataforged. It is the source repository of the engine's own Datasworn data, whose published files leave these texts out.
- **Starforged's playkit,** the moves and a rules summary, CC BY: https://dokk.org/library/ironsworn_starforged_playkit_2023. Several adds on one action stack.
- **Sundered Isles' own page,** for the cursed die: https://tomkinpress.com/pages/sundered-isles.
- **Classic and Delve moves with the books' sidebars:** https://github.com/SergioSJS/iron-moves (1a5ee229e77a), file content/ironsworn_moves, CC BY-NC-SA.
- **Classic's rules text,** CC BY: https://tedtschopp.github.io/Ironsworn-SRD/Ironsworn%20SRD.html. A background vow is extreme or epic; a roll takes one or more adds.
- **Mythic 2e's procedures:** https://github.com/xiaoniuniu89/mythic_gm (86612b35c85b), folder kb.
- **The Adventure Crafter:** its free preview, https://d1vzi28wh99zvq.cloudfront.net/pdf_previews/261479-sample.pdf, its worked example, https://www.wordmillgames.com/assets/adventurecrafterexample.pdf, and the text of every plot point, trait, and Meta result in https://github.com/jon-heard/obsidian-inline-scripts-library (793ab6ea78a9), file adventurecrafter.sfile; https://github.com/DMXMax/mge holds the Meta results too, word for word the same.
- **Blades in the Dark:** https://bladesinthedark.com/progress-clocks and the pages beside it on downtime and effect. A danger takes 4 segments when complex, 6 when more so, 8 when daunting; clocks can be linked or race each other; and a faction's clock ticks 1 to 3, or 5, between scores, by a fortune roll on its tier.
- **Word Mill's licence:** https://www.wordmillgames.com/license.html. The text is CC BY-NC 4.0, credited, for free tools; art and trade dress are not.

## Mythic 2e

- An adventure starts at chaos 5.
- **New NPC:** a new character enters the adventure, plays a part in the scene, and is likely added to the Characters List when the scene is over. The list is not rolled; a fate question or the character meaning tables say who it is.
- **The lists:** 25 lines each. A thread or character that mattered in a scene gets another line, up to three; one that no longer matters goes. A full list is copied onto a new one, each element once, one that had three lines twice; lesser characters may share one line as a group.
- **There is no New Thread event,** because the threads are the player's to choose: Mythic offers, and the player decides what becomes a goal.

## The Adventure Crafter

- **Themes** are ranked from first to fifth, chosen or rolled with a d10 each, and none twice: a repeat takes the next one free down the table. A horror story may put tension first. The theme die's 10 is the fourth theme the first time, the fifth the next, and so on in turn.
- **Turning Points** have no fixed number. A None is left blank, unless it would leave fewer than two plot points, and is then rolled again.
- **Plotlines:** each time one is invoked it takes another line, up to three. A new one cannot conclude in the Turning Point that brings it: the Conclusion becomes a None. Choose Most Logical takes the entry that fits best, also for an empty or struck line.
- **The end:** an adventure is over when all its plotlines, or the main one, are resolved, or when the players stop.
- **Meta plot points.** Each may or may not show in the Turning Point. A roll of New Character counts as Choose Most Logical wherever one is picked.
  - Character Exits The Adventure: a character who is no player character is struck from the list altogether; none there, roll another Meta result.
  - Character Returns: one who was removed comes back with one line; none, a new character enters; several, the most logical one.
  - Character Steps Up: one more line, even past three. Character Upgrade: two more.
  - Character Steps Down: one line fewer, even the last one, but never a player character's last: such a roll counts as Choose Most Logical, and with nobody it can fall on, roll another Meta result. Character Downgrade: two fewer, on the same terms.
  - Plotline Combo: the Turning Point is about one more plotline, rolled on the list; the same one again counts as Choose Most Logical, and none left makes a new one. A Conclusion goes to the plotline that fits best, a second one to another. Several combos may stack.

## Not found

- **Delve's chapter 6,** its guidance on threats. The sidebars in iron-moves carry the rules but not the experience for a threat overcome, which two reviews give, one of them seen only in a search's summary (https://castelviator.wordpress.com/2023/08/31/ironsworn-delve-rpg-a-review-eng/ and https://drivethrurpg.com/en/product/302260/ironsworn-delve; roadmap, Q28). That menace fills one box a mark has a second witness in the Ironsworn sheet of Roll20 (its repository roll20-character-sheets, folder Ironsworn).
- **When an adventure of Mythic ends.** The Adventure Crafter says it for its own.
- **Whether classic keeps an impact already marked from being taken again,** as Starforged does (roadmap, Q27).
