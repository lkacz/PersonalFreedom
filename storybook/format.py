"""Authoring format for the seven chapters of an interactive story."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Choice:
    scene: str
    prompt: str
    # Each option contains its button label, the stakes, and the immediate aftermath.
    a: tuple[str, str, str]
    b: tuple[str, str, str]


@dataclass(frozen=True)
class Story:
    title: str
    description: str
    titles: tuple[str, ...]
    opening: str
    decisions: tuple[Choice, Choice, Choice]
    first: dict[str, str]
    second: dict[str, str]
    endings: dict[str, tuple[str, str]]
