import re
from dataclasses import dataclass

from straightjacket.engine.engine_loader import eng
from straightjacket.engine.format_utils import describe_by_threshold
from straightjacket.engine.game import BurnOffer, EndingQuestion, Question
from straightjacket.engine.gamemaster.config import gm
from straightjacket.engine.gamemaster.questions import answers
from straightjacket.engine.models import GameState
from straightjacket.engine.ruleset.abilities import ends_the_story, marks_on
from straightjacket.engine.ruleset.assets import marked_impacts
from straightjacket.engine.ruleset.bond import bonded_tracks, get_npc_bond
from straightjacket.engine.ruleset.config import rules
from straightjacket.engine.ruleset.datasworn import load_ruleset
from straightjacket.engine.ruleset.impacts import impact_label
from straightjacket.engine.ruleset.legacy import may_raise_a_stat
from straightjacket.engine.ruleset.progress import filled_boxes, menace_boxes, ranks
from straightjacket.engine.ruleset.stats import stat_descriptions
from straightjacket.engine.ruleset.threats import active_threats
from straightjacket.engine.ruleset.tracks import active_tracks
from straightjacket.engine.setting.loader import TruthOption
from straightjacket.engine.setting.packages import SettingPackage, list_packages, load_package
from straightjacket.engine.story_state import get_current_act
from straightjacket.i18n import t


def _status_resources_line(game: GameState) -> str:
    defaults = eng().ai_text.narrator_defaults
    meters = game.resources.meters
    return t(
        "status.resources",
        name=game.player_name,
        location=game.world.current_location or defaults["unknown_location"],
        time=t(f"time.{game.world.time_of_day}"),
        **{
            meter: describe_by_threshold(meters[meter], levels)
            for meter, levels in eng().status_descriptions.meters.items()
        },
    )


def _status_impact_lines(game: GameState) -> list[str]:
    marked = marked_impacts(game)
    return [t("status.impacts", impacts=", ".join(impact_label(game, k) for k in marked))] if marked else []


def _status_track_lines(game: GameState) -> list[str]:
    track_desc = eng().status_descriptions.track
    return [
        t("status.tracks", name=tr.name, progress=describe_by_threshold(filled_boxes(tr), track_desc))
        for tr in active_tracks(game)
    ]


def _status_npc_lines(game: GameState) -> list[str]:
    bond_desc = eng().status_descriptions.bond
    lines: list[str] = []
    for n in game.npcs:
        disp_label = t(f"disposition.{n.disposition}")
        bond = describe_by_threshold(get_npc_bond(game, n.id), bond_desc)
        if n.status == "deceased":
            lines.append(t("status.npc_deceased", name=n.name))
        elif n.status == "background":
            lines.append(t("status.npc_background", name=n.name, disposition=disp_label, bond=bond))
        elif n.status == "active":
            lines.append(t("status.npc", name=n.name, disposition=disp_label, bond=bond))
    return lines


def _status_clock_lines(game: GameState) -> list[str]:
    lines: list[str] = []
    clock_desc = eng().status_descriptions.clock
    for c in game.world.clocks:
        if c.fired:
            lines.append(t("status.clock_fired", name=c.name))
            continue
        urgency = describe_by_threshold(100 * c.filled // c.segments, clock_desc)
        lines.append(t("status.clock", name=c.name, urgency=urgency))
    return lines


def _status_story_arc_lines(game: GameState) -> list[str]:
    if game.narrative.story_blueprint is None:
        return []
    act = get_current_act(game)
    return [
        t(
            "status.act",
            title=act.title,
            phase=t(f"story.{act.phase}"),
            progress=eng().status_descriptions.act_progress[act.progress],
        )
    ]


def _status_xp_and_legacy_lines(game: GameState) -> list[str]:
    lines: list[str] = []
    camp = game.campaign
    if camp.xp_available > 0 or camp.xp_spent > 0:
        lines.append(t("status.xp", xp=describe_by_threshold(camp.xp_available, eng().status_descriptions.xp)))
    if may_raise_a_stat(game):
        lines.append(t("advance.stat_earned"))
    if any(filled_boxes(track) > 0 for track in camp.legacy.values()):
        legacy_desc = eng().status_descriptions.legacy
        items = [
            t("status.legacy_item", name=track.name, progress=describe_by_threshold(filled_boxes(track), legacy_desc))
            for track in camp.legacy.values()
        ]
        lines.append(t("status.legacy", tracks="; ".join(items)))
    return lines


def build_narrative_status(game: GameState) -> str:
    lines: list[str] = [_status_resources_line(game)]
    lines.extend(_status_impact_lines(game))
    lines.extend(_status_track_lines(game))
    lines.extend(_status_npc_lines(game))
    lines.extend(_status_clock_lines(game))
    lines.extend(_status_story_arc_lines(game))
    lines.extend(_status_xp_and_legacy_lines(game))
    return "\n".join(lines)


def build_tracks_status(game: GameState) -> str:
    active = active_tracks(game)
    bonded = bonded_tracks(game)
    if not active and not bonded:
        return t("status.no_tracks")

    lines = [t("status.track_bonded", name=tr.name) for tr in bonded]
    track_desc_map = eng().status_descriptions.track
    cp = game.world.combat_position
    position = eng().status_descriptions.combat_position[cp] if cp else ""
    for tr in active:
        progress = describe_by_threshold(filled_boxes(tr), track_desc_map)
        lines.append(t(f"status.track_{tr.track_type}", name=tr.name, progress=progress, position=position))
        if marks := marks_on(game, tr):
            lines.append(t("status.track_marks", name=tr.name, assets=", ".join(marks)))
        if ends_the_story(game, tr):
            lines.append(t("status.track_ends_story", name=tr.name))

    return "\n".join(lines)


def build_threats_status(game: GameState) -> str:
    active = active_threats(game)
    if not active:
        return t("status.no_threats")

    lines = []
    menace_desc = eng().status_descriptions.menace
    for th in active:
        urgency = describe_by_threshold(menace_boxes(th), menace_desc)
        lines.append(t("status.threat", name=th.name, urgency=urgency))

    return "\n".join(lines)


@dataclass(frozen=True)
class PathChoice:
    id: str
    title: str


@dataclass(frozen=True)
class AssetChoice:
    id: str
    title: str
    category: str


@dataclass(frozen=True)
class TruthChoice:
    id: str
    name: str
    options: list[TruthOption]


@dataclass(frozen=True)
class SettingOptions:
    id: str
    title: str
    description: str
    paths: list[PathChoice]
    max_paths: int
    truths: list[TruthChoice]
    name_tables: dict[str, list[str]]
    backstory_prompts: list[str]
    starting_assets: list[AssetChoice]
    max_starting_assets: int
    default_tone: str
    stats: list[str]


@dataclass(frozen=True)
class StatConstraints:
    target_sum: int
    min: int
    max: int


@dataclass(frozen=True)
class CreationDefaults:
    background_vow_default_rank: str
    pronoun_options: list[str]
    vow_ranks: list[str]


@dataclass(frozen=True)
class ToneChoice:
    id: str
    label: str


@dataclass(frozen=True)
class CreationOptions:
    settings: list[SettingOptions]
    stat_constraints: StatConstraints
    creation_defaults: CreationDefaults
    tones: list[ToneChoice]


@dataclass(frozen=True)
class SuccessionSummary:
    title: str
    headline: str
    history: str
    inheritance: list[str]


def _truth_choices(pkg: SettingPackage) -> list[TruthChoice]:
    trunc = eng().truncations
    return [
        TruthChoice(
            id=truth_id,
            name=truth.name,
            options=[
                TruthOption(
                    summary=option.summary[: trunc.prompt_medium],
                    description=option.description[: trunc.prompt_medium],
                )
                for option in truth.options
            ],
        )
        for truth_id, truth in pkg.data.truths().items()
    ]


def _setting_options(pkg_id: str, pkg: SettingPackage) -> SettingOptions:
    ruleset = load_ruleset(pkg_id)
    own = ruleset.setting_file
    flow = pkg.creation_flow
    return SettingOptions(
        id=pkg_id,
        title=pkg.title,
        description=pkg.description,
        paths=[PathChoice(id=asset.id.rsplit("/", 1)[-1], title=asset.name) for asset in own.assets_of("path")],
        max_paths=rules().creation.max_paths[ruleset.id],
        truths=_truth_choices(pkg) if flow.has_truths else [],
        name_tables={
            table_id: [row.text for row in table.rows]
            for table_id, table in pkg.name_tables(gm().naming.category).items()
        }
        if flow.has_name_tables
        else {},
        backstory_prompts=[row.text for row in pkg.oracle_table(pkg.oracle_paths.backstory).rows]
        if flow.has_backstory_oracle
        else [],
        starting_assets=[
            AssetChoice(id=asset.id.rsplit("/", 1)[-1], title=asset.name, category=own.assets[cat].name)
            for cat in flow.starting_asset_categories
            for asset in own.assets_of(cat)
        ],
        max_starting_assets=rules().creation.max_starting_assets[ruleset.id],
        default_tone=pkg.default_tone,
        stats=list(stat_descriptions(pkg_id)),
    )


def build_creation_options() -> CreationOptions:
    settings = [_setting_options(pkg_id, pkg) for pkg_id in list_packages() if (pkg := load_package(pkg_id)).playable]

    stat_array = rules().stats.creation_array
    return CreationOptions(
        settings=settings,
        stat_constraints=StatConstraints(target_sum=sum(stat_array), min=min(stat_array), max=max(stat_array)),
        creation_defaults=CreationDefaults(
            background_vow_default_rank=rules().creation.background_vow_default_rank,
            pronoun_options=rules().creation.pronoun_options,
            vow_ranks=ranks(),
        ),
        tones=[ToneChoice(id=tone, label=t(f"tone.{tone}")) for tone in gm().story.tones],
    )


def question_message(question: Question) -> dict[str, object]:
    if isinstance(question, EndingQuestion):
        return {"type": "ending_question", "vow": question.vow}
    current = question.turn.roll.result
    if isinstance(question, BurnOffer):
        return {"type": "burn_offer", "current": current, "upgrade": question.new_result, "cost": question.cost}
    return {"type": "reroll_offer", "current": current, "asset": question.reroll.asset, "terms": question.reroll.terms}


def build_succession_summary(game: GameState) -> SuccessionSummary:
    record = game.campaign.predecessors[-1]
    end_reason = record.end_reason
    title_key = f"succession.title_{end_reason}"
    headline_key = f"succession.headline_{end_reason}"

    inheritance = [
        t(
            f"succession.legacy_{answers().outcome(roll.result)}",
            track=t(f"succession.legacy_track_{roll.track_name}"),
        )
        for roll in record.inheritance_rolls
    ]

    return SuccessionSummary(
        title=t(title_key),
        headline=t(headline_key, predecessor=record.player_name),
        history=t(
            "succession.predecessor_history",
            name=record.player_name,
            chapters=record.chapters_played,
            scenes=record.scenes_played,
        ),
        inheritance=inheritance,
    )


_DIALOG_QUOTES = re.compile(
    r"(\u201c)([^\u201c\u201d\n]{1,600}?)(\u201d)"
    r'|(")([^"\n]{1,600}?)(")'
    r"|(\u2018)([^\u2018\u2019\n]{1,600}?)(\u2019)"
)


def highlight_dialog(text: str) -> str:
    def _wrap(match: re.Match[str]) -> str:
        groups = match.groups()
        start = next(i for i in (0, 3, 6) if groups[i] is not None)
        open_q, content, close_q = groups[start], groups[start + 1], groups[start + 2]
        inner = content.strip()
        if not inner:
            return open_q + content + close_q
        return f'{open_q}<span class="dialog">{inner}</span>{close_q}'

    return _DIALOG_QUOTES.sub(_wrap, text)
