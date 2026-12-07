"""Polish interactive stories, keyed by the existing playable heroes."""

from . import robot, scholar, scientist, space_pirate, thief, underdog, wanderer, warrior, zoo_worker
from .format import Story


STORY_THRESHOLDS = [0, 50, 120, 250, 450, 800, 1500]
STORY_EDITION = 2

_CATALOG = {
    "warrior": (warrior.STORY, "⚔️", "combat"),
    "scholar": (scholar.STORY, "📚", "intellect"),
    "wanderer": (wanderer.STORY, "🌙", "mystical"),
    "underdog": (underdog.STORY, "🏆", "realistic"),
    "scientist": (scientist.STORY, "🔬", "scientific"),
    "robot": (robot.STORY, "🤖", "industrial"),
    "space_pirate": (space_pirate.STORY, "🪐", "space_heist"),
    "thief": (thief.STORY, "🕵️", "redemption"),
    "zoo_worker": (zoo_worker.STORY, "🦩", "mythic_realism"),
}


def _chapter_data(story_id: str, story: Story) -> dict:
    chapters = [
        {"title": f"Rozdział {number}. {title}", "threshold": threshold, "has_decision": False}
        for number, (title, threshold) in enumerate(zip(story.titles, STORY_THRESHOLDS, strict=True), 1)
    ]
    chapters[0]["content"] = story.opening
    chapters[2]["content_variations"] = story.first
    chapters[4]["content_variations"] = story.second
    chapters[6]["endings"] = {
        path: {"title": title, "content": prose} for path, (title, prose) in story.endings.items()
    }

    decisions = {}
    for number, decision in zip((2, 4, 6), story.decisions, strict=True):
        decision_id = f"{story_id}_pl_{number}"
        options = {"A": decision.a, "B": decision.b}
        decisions[number] = {
            "id": decision_id,
            "prompt": decision.prompt,
            "choices": {
                key: {"label": label, "short": label, "description": stakes}
                for key, (label, stakes, _) in options.items()
            },
        }
        chapters[number - 1].update(
            has_decision=True,
            decision_id=decision_id,
            content=decision.scene,
            content_after_decision={key: option[2] for key, option in options.items()},
        )
    return {"chapters": chapters, "decisions": decisions}


AVAILABLE_STORIES = {
    story_id: {"id": story_id, "title": f"{icon} {story.title}", "description": story.description, "theme": theme}
    for story_id, (story, icon, theme) in _CATALOG.items()
}
STORY_DATA = {story_id: _chapter_data(story_id, story) for story_id, (story, _, _) in _CATALOG.items()}
