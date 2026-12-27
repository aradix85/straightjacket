# Straightjacket

> *Forcing AI to narrate, not decide.*

AI-powered narrative solo RPG engine. You write the action. Dice determine outcomes. AI writes the world. NPCs remember you, threats and clocks advance on their own, stories have structure.

The AI is the narrator — constrained by mechanics, handed its facts by the engine, never in control of the rules. Config-driven, provider-independent, screen reader accessible.

---

## Quick Start

```bash
git clone https://github.com/aradix85/straightjacket.git
cd straightjacket
python run.py
```

`run.py` creates a virtual environment in `venv` and installs the dependencies, unless it already runs in one. It downloads any of the Datasworn, Mythic, and Adventure Crafter files that is missing from `data/` and starts the server at **http://localhost:8081**.

Set the API key of every provider a cluster uses as an environment variable: each provider under `ai.providers` in `config.yaml` names its variable in `api_key_env`, and a provider no cluster uses needs no key. On startup the server checks that every configured model is offered by its provider and stops with a clear message if one is not.

---

## How It Works

You type what your character does. An AI classifier reads it and picks the move and stat, choosing only from the moves the engine allows in that situation. The engine rolls the dice and applies every mechanical consequence. An AI narrator writes the scene within those constraints. The AI never rolls, never decides whether an action succeeds, never moves resources, and never controls the player character. That's the straightjacket.

Not everything is engine-decided yet: `docs/divergences.md` lists what the narrator still invents where a system could decide, and the rules still carried over from EdgeTales, each with the roadmap step that takes it over.

Mechanics drawn from Ironsworn/Starforged (action rolls, momentum, bonds), Mythic GME 2e (chaos factor, scene structure, random events), the Adventure Crafter (plot structure and turning points), and Blades in the Dark (position & effect, clocks).

Under the hood these are separate layers: the setting, Mythic as the game master, the Crafters that add content to it, and the rules system, which is Ironsworn today and is kept apart so that another system can take its place. ARCHITECTURE.md describes the layers.

---

## Accessibility

Text-in, text-out, and built for screen readers from the start by a blind developer: accessibility is structural, not cosmetic. ARCHITECTURE.md describes how the interface does it.

---

## Further reading

- [ARCHITECTURE.md](ARCHITECTURE.md) — the core idea, turn pipeline, code map, state, configuration, interface
- [CONTRIBUTING.md](CONTRIBUTING.md) — workflow, project rules, code standards, testing
- [AGENTS.md](AGENTS.md) — how sessions hand work to sub-agents, what every sub-agent is given, and how a release is checked
- [docs/settings.md](docs/settings.md), [docs/gamemaster.md](docs/gamemaster.md), [docs/story.md](docs/story.md), [docs/ruleset.md](docs/ruleset.md) — the four layers: settings, rulesets, and character creation; the game master (scenes, chaos, fate, facts, generators, NPCs, clocks); the story (blueprint, revelations, chapters, succession); and the Ironsworn rules (moves, tracks, meters, impacts, legacy, assets, threats)
- [docs/ai.md](docs/ai.md) — the AI roles, model assignment, routing, caching, streaming, and failures
- [docs/divergences.md](docs/divergences.md) — deliberate departures from the source rulebooks and the design document
- [docs/sources.md](docs/sources.md) — where the rules can be read online, with [docs/classic.md](docs/classic.md), [docs/starforged.md](docs/starforged.md), and [docs/isles.md](docs/isles.md), which hold the books against the engine
- [docs/elvira.md](docs/elvira.md) — the test player Elvira
- [ORIGINS.md](ORIGINS.md) — where the project comes from, and credits
- [SECURITY.md](SECURITY.md) — API key handling, input sanitization, session model
- [CHANGELOG.md](CHANGELOG.md) — release log of the step in progress; earlier releases are in git history
- [roadmap.md](roadmap.md) — internal working doc: what gets built next, and in what order
- [CLAUDE.md](CLAUDE.md) — internal working doc: what every session of the maintainer works from, which Claude Code hands it at its start
- [AUDIT.md](AUDIT.md) — internal working doc: how the codebase is audited against its principles
- [Narrative RPG Engine design document](https://blindgamer85.itch.io/narrative-rpg-engine-accessible-solo-tabletop-with-ai-as-narrator-and-systems-u) — the theoretical concept this project puts into practice, published on itch.io and in the author's repository [narrative-rpg-engine](https://github.com/aradix85/narrative-rpg-engine)

---

## License

The engine code is AGPL-3.0.

Game data ships under its own licenses, separate from the engine code:

Datasworn rulesets in `data/`, in Datasworn's 0.1.0 format, pinned to one commit in `data/data.py`. The Ironsworn, Ironsworn: Delve, and Ironsworn: Starforged content (`classic.json`, `delve.json`, `starforged.json`) is by Shawn Tomkin, used under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) — the subset Tomkin Press has placed under the commercial-permissive license. The Sundered Isles content (`sundered_isles.json`) is by Shawn Tomkin, used under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) — non-commercial, share-alike. Source: [Datasworn](https://github.com/rsek/datasworn) by rsek. Tomkin Press licensing details: [tomkinpress.com/pages/licensing](https://tomkinpress.com/pages/licensing).

Mythic and Crafter content in `data/`. The Mythic GME 2e content (`mythic_gme_2e.json`), Adventure Crafter content (`adventure_crafter.json`), and Location Crafter content (`location_crafter.json`) are based on works by Tana Pigeon, published by Word Mill Games, and licensed for use under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). See [wordmillgames.com/license.html](https://www.wordmillgames.com/license.html) for the full terms — the license covers text only, not art or trade dress, and prohibits commercial use.

Mechanics also referenced in the engine, not redistributed as data: Blades in the Dark by John Harper (position & effect, clocks); the AIMS framework by Gnome Stew (Agenda, Instinct, Moves, Secrets). See [ORIGINS.md](ORIGINS.md) for full credits.

Note on the engine license. The AGPL-3.0 license on the engine code does not override the non-commercial clauses on `sundered_isles.json`, `mythic_gme_2e.json`, `adventure_crafter.json`, and `location_crafter.json`. Anyone redistributing this repository commercially must remove or replace those files first.
