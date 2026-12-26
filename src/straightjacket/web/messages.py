from dataclasses import dataclass

from straightjacket.engine.ruleset.character import CreationData


@dataclass(frozen=True)
class EmptyMessage:
    pass


@dataclass(frozen=True)
class NameMessage:
    name: str


@dataclass(frozen=True)
class TextMessage:
    text: str


@dataclass(frozen=True)
class CreationMessage:
    creation_data: CreationData


@dataclass(frozen=True)
class BurnMessage:
    accept: bool


@dataclass(frozen=True)
class AdvanceMessage:
    kind: str
    asset_id: str
