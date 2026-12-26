from dataclasses import fields, replace

import pytest

from straightjacket.engine.game.game_start import take_up_character, validate_creation
from straightjacket.engine.gamemaster.config import gm
from straightjacket.engine.gamemaster.engine_memories import derive_memory_emotion
from straightjacket.engine.models import GameState
from straightjacket.engine.prompt_blocks import truths_block
from straightjacket.engine.ruleset.assets import concept
from straightjacket.engine.ruleset.character import CreationData, make_character
from straightjacket.engine.ruleset.config import rules
from straightjacket.engine.ruleset.datasworn import load_ruleset
from straightjacket.engine.ruleset.stats import stat_descriptions, validate_stats
from straightjacket.engine.ruleset.tracks import swear_background_vow
from straightjacket.engine.serialization import serialize
from straightjacket.engine.setting.loader import TruthOption
from straightjacket.engine.setting.packages import load_package
from straightjacket.web.serializers import SettingOptions, StatConstraints, build_creation_options
from tests._creation import create_game
from tests._helpers import known_asset, make_game_state


@pytest.mark.parametrize(
    ("stats", "error_match"),
    [
        ({"edge": 3, "heart": 2, "iron": 2, "shadow": 1, "wits": 2}, "must take"),
        ({"edge": 4, "heart": 2, "iron": 2, "shadow": 1, "wits": 0}, "must take"),
        ({"edge": 3, "heart": 3, "iron": 1, "shadow": 1, "wits": 1}, "must take"),
        ({"edge": 3, "heart": 2, "iron": 1, "shadow": 1}, "must be edge"),
        ({"edge": 3, "heart": 2, "iron": 2, "shadow": 1, "wits": 1, "luck": 0}, "must be edge"),
    ],
)
def test_validate_stats_rejects_invalid(stats: dict[str, int], error_match: str) -> None:
    with pytest.raises(ValueError, match=error_match):
        validate_stats(stats, "starforged")


@pytest.mark.parametrize("setting_id", ["classic", "delve", "starforged", "sundered_isles"])
def test_every_setting_takes_its_stats_from_its_datasworn_rules(setting_id: str) -> None:
    assert list(stat_descriptions(setting_id)) == ["edge", "heart", "iron", "shadow", "wits"]
    validate_stats({"edge": 3, "heart": 2, "iron": 2, "shadow": 1, "wits": 1}, setting_id)


def test_an_expansion_takes_the_stats_of_its_ruleset() -> None:
    assert stat_descriptions("delve") == stat_descriptions("classic")
    assert stat_descriptions("sundered_isles") == stat_descriptions("starforged")
    assert stat_descriptions("classic")["edge"] != stat_descriptions("starforged")["edge"]


@pytest.mark.parametrize(
    ("vow", "expected"),
    [
        ("I must survive the siege at all costs", 7),
        ("I will find my lost sister", 6),
        ("I want to explore the uncharted regions", 4),
        ("I seek redemption", 5),
    ],
)
def test_a_new_game_starts_its_chaos_factor_from_the_vow(vow: str, expected: int) -> None:
    game = create_game(
        "starforged", location="Drift Station", npcs=[], stats=(3, 2, 2, 1, 1), player_name="Kael", background_vow=vow
    )
    assert game.world.chaos_factor == expected


def test_swear_background_vow() -> None:
    game = make_game_state(player_name="Test")
    swear_background_vow(game, "Find my sister", "extreme")
    assert len(game.progress_tracks) == 1
    assert game.progress_tracks[0].rank == "extreme"
    assert game.progress_tracks[0].name == "Find my sister"
    assert len(game.narrative.threads) == 1
    assert game.narrative.threads[0].linked_track_id == "vow_background"
    assert game.narrative.threads[0].weight == 2


def test_swear_background_vow_custom_rank() -> None:
    game = make_game_state(player_name="Test")
    swear_background_vow(game, "Minor task", "troublesome")
    assert game.progress_tracks[0].rank == "troublesome"


def test_a_background_vow_without_a_rank_takes_the_default_rank() -> None:
    game = make_game_state(player_name="Test")
    swear_background_vow(game, "Quest", "")
    assert game.progress_tracks[0].rank == rules().creation.background_vow_default_rank


@pytest.mark.parametrize(
    ("setting", "expected_flags"),
    [
        (
            "starforged",
            {"has_truths": True, "has_backstory_oracle": True, "has_name_tables": True, "has_ship_creation": False},
        ),
        ("classic", {"has_truths": True, "has_backstory_oracle": False}),
        ("sundered_isles", {"has_ship_creation": True}),
    ],
)
def test_setting_creation_flow(setting: str, expected_flags: dict[str, bool]) -> None:
    pkg = load_package(setting)
    flow = pkg.creation_flow
    for flag, expected in expected_flags.items():
        assert getattr(flow, flag) is expected


def _starforged_options() -> SettingOptions:
    return next(s for s in build_creation_options().settings if s.id == "starforged")


def test_build_creation_options_has_stat_constraints() -> None:
    opts = build_creation_options()
    assert opts.stat_constraints == StatConstraints(target_sum=9, min=1, max=3)
    assert all(s.stats == ["edge", "heart", "iron", "shadow", "wits"] for s in opts.settings)


def test_build_creation_options_has_creation_defaults() -> None:
    cd = build_creation_options().creation_defaults
    assert cd.pronoun_options == ["he/him", "she/her", "they/them"]
    assert cd.background_vow_default_rank == "extreme"
    assert "epic" in cd.vow_ranks


def test_build_creation_options_settings_have_truths() -> None:
    sf = _starforged_options()
    assert sf.truths
    assert sf.truths[0].options


def test_build_creation_options_settings_have_backstory() -> None:
    assert _starforged_options().backstory_prompts


def test_build_creation_options_settings_have_name_tables() -> None:
    sf = _starforged_options()
    assert list(sf.name_tables)[:2] == ["given_name", "family_name"]
    assert sf.name_tables["given_name"]


def test_every_setting_offers_a_known_tone_as_its_default() -> None:
    opts = build_creation_options()
    assert [tone.id for tone in opts.tones] == gm().story.tones
    assert all(tone.label != f"tone.{tone.id}" for tone in opts.tones)
    assert {s.id: s.default_tone for s in opts.settings} == {
        "classic": "dark_gritty",
        "starforged": "epic_heroic",
        "sundered_isles": "pulp",
    }


def test_build_creation_options_settings_have_starting_assets() -> None:
    opts = build_creation_options()
    cats = {s.id: {a.category for a in s.starting_assets} for s in opts.settings}
    assert cats["starforged"] == {"Companion Assets", "Module Assets", "Command Vehicle Assets"}
    assert cats["classic"] == {"Path Assets", "Companion Assets", "Combat Talent Assets", "Ritual Assets"}


def test_classic_takes_three_assets_of_any_kind_and_starforged_two_paths_and_one_more() -> None:
    opts = build_creation_options()
    assert {s.id: (s.max_paths, s.max_starting_assets) for s in opts.settings} == {
        "classic": (0, 3),
        "starforged": (2, 1),
        "sundered_isles": (2, 1),
    }


def test_build_creation_options_classic_no_backstory() -> None:
    classic = next(s for s in build_creation_options().settings if s.id == "classic")
    assert not classic.backstory_prompts


def test_build_creation_options_sends_what_the_creation_form_reads() -> None:
    sf = serialize(_starforged_options())
    assert set(sf) == {
        "id",
        "title",
        "description",
        "paths",
        "max_paths",
        "truths",
        "name_tables",
        "backstory_prompts",
        "starting_assets",
        "max_starting_assets",
        "default_tone",
        "stats",
    }
    assert {f.name for f in fields(TruthOption)} == {"summary", "description"}


def test_truths_block_with_truths() -> None:
    game = make_game_state(player_name="Test", truths={"cataclysm": "The Sun Plague", "exodus": "We fled"})
    block = truths_block(game)
    assert "<world_truths>" in block
    assert "The Sun Plague" in block
    assert "We fled" in block


def test_truths_block_empty() -> None:
    game = make_game_state(player_name="Test")
    assert not truths_block(game)


_CREATION = CreationData(
    setting_id="starforged",
    tone="pulp",
    player_name="Kael",
    pronouns="she/her",
    paths=[],
    backstory="Raised on a derelict.",
    background_vow="Find the lost ship",
    background_vow_rank="",
    vow_subject="",
    stats={"edge": 3, "heart": 2, "iron": 2, "shadow": 1, "wits": 1},
    assets=[],
    truths={},
    wishes="",
    content_lines="",
)


@pytest.mark.parametrize(
    ("setting", "creation", "error_match"),
    [
        ("delve", replace(_CREATION, truths={"x": "y"}), "does not support truths"),
        ("starforged", replace(_CREATION, tone="whimsical"), "Unknown tone"),
        ("starforged", replace(_CREATION, player_name=""), "player_name is empty"),
    ],
)
def test_validate_creation_rejects_invalid(setting: str, creation: CreationData, error_match: str) -> None:
    pkg = load_package(setting)
    with pytest.raises(ValueError, match=error_match):
        validate_creation(creation, pkg)


def test_validate_creation_valid_passes() -> None:
    validate_creation(replace(_CREATION, truths={"x": "y"}, tone="cozy"), load_package("starforged"))


@pytest.mark.parametrize(
    ("setting", "creation", "error_match"),
    [
        ("starforged", replace(_CREATION, paths=["a", "b", "c"]), "Too many paths"),
        ("starforged", replace(_CREATION, paths=["alchemist"]), "not among the paths of"),
        ("starforged", replace(_CREATION, assets=["a", "b"]), "Too many starting assets"),
        ("starforged", replace(_CREATION, paths=["ace", "ace"]), "chosen twice"),
        ("classic", replace(_CREATION, paths=["alchemist"]), "Too many paths"),
        ("classic", replace(_CREATION, assets=["alchemist", "hawk", "archer", "augur"]), "Too many starting assets"),
        ("classic", replace(_CREATION, assets=["hawk", "hawk"]), "chosen twice"),
        ("starforged", replace(_CREATION, assets=["ace"]), "not in allowed categories"),
        ("delve", replace(_CREATION, assets=["ace"]), "not in allowed categories"),
        ("starforged", replace(_CREATION, background_vow_rank="legendary"), "Invalid vow rank"),
        ("starforged", replace(_CREATION, background_vow=""), "background_vow is empty"),
        ("starforged", replace(_CREATION, stats={"edge": 3}), "Stats must be"),
    ],
)
def test_make_character_rejects_invalid(setting: str, creation: CreationData, error_match: str) -> None:
    with pytest.raises(ValueError, match=error_match):
        make_character(creation, load_package(setting))


def test_a_character_takes_its_concept_from_its_paths() -> None:
    pkg = load_package("starforged")
    creation = replace(_CREATION, paths=["ace", "explorer"], background_vow_rank="epic")
    character = make_character(creation, pkg)
    game = make_game_state(player_name="Old", setting_id="starforged")
    take_up_character(game, character, creation, pkg)
    own = load_ruleset("starforged").setting_file
    names = [known_asset(own, "path", pid).name for pid in ("ace", "explorer")]
    assert concept(game) == ", ".join(names)
    assert character.background_vow_rank == "epic"


def test_a_classic_character_takes_the_paths_among_its_three_assets() -> None:
    character = make_character(replace(_CREATION, assets=["hawk", "alchemist", "archer"]), load_package("classic"))
    assert (character.paths, character.assets) == (["alchemist"], ["hawk", "archer"])


def _take_up(vow_subject: str) -> GameState:
    pkg = load_package("starforged")
    creation = replace(_CREATION, paths=["ace"], vow_subject=vow_subject)
    game = make_game_state(player_name="Old")
    take_up_character(game, make_character(creation, pkg), creation, pkg)
    return game


def test_a_new_game_and_a_successor_take_up_a_character_alike() -> None:
    game = _take_up("my sister")
    assert (game.player_name, game.setting_id, game.paths) == ("Kael", "starforged", ["ace"])
    assert game.stats == _CREATION.stats
    assert [t.id for t in game.progress_tracks] == ["vow_background"]
    assert [(c.name, c.entry_type, c.weight) for c in game.narrative.characters_list] == [
        ("my sister", "abstract", gm().random_events.seeded_list_weight)
    ]


def test_a_character_without_a_vow_subject_puts_no_one_on_the_characters_list() -> None:
    assert not _take_up("").narrative.characters_list


@pytest.mark.parametrize(
    ("move", "outcome", "disposition", "expected_fragment"),
    [
        ("combat/clash", "failure", "hostile", "fear_pain_hostile"),
        ("adventure/compel", "success", "friendly", "trusting_open_warm"),
        ("dialog", "dialog", "neutral", "neutral"),
        ("unknown_move", "failure", "neutral", "frustrated_setback"),
    ],
)
def test_derive_memory_emotion(move: str, outcome: str, disposition: str, expected_fragment: str) -> None:
    assert expected_fragment in derive_memory_emotion(move, outcome, disposition)


def test_derive_memory_emotion_recovery_strong() -> None:
    assert "devoted" in derive_memory_emotion("suffer/endure_harm", "success", "loyal")
