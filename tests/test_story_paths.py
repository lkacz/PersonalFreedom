import itertools
import json
import re

import pytest

from gamification import (
    AVAILABLE_STORIES, STORY_DATA, STORY_THRESHOLDS, can_read_chapter,
    ensure_hero_structure, get_chapter_content, get_decision_path,
    get_next_readable_chapter, get_story_progress, make_story_decision,
    mark_chapter_read, select_story,
)


@pytest.mark.parametrize("story_id", AVAILABLE_STORIES)
@pytest.mark.parametrize("path", map("".join, itertools.product("AB", repeat=3)))
def test_play_through_and_resume_every_ending(story_id, path):
    state = {}
    select_story(state, story_id)
    state["max_power_reached"] = STORY_THRESHOLDS[-1]
    chapters = STORY_DATA[story_id]["chapters"]

    for number, chapter in enumerate(chapters, 1):
        assert get_next_readable_chapter(state) == number
        assert can_read_chapter(state, number)[0]
        result = get_chapter_content(number, state)
        assert result["unlocked"]
        assert result["title"] == chapter["title"]
        assert "{" not in result["content"]
        assert mark_chapter_read(state, number)

        if chapter["has_decision"]:
            key = path[number // 2 - 1]
            assert result["has_decision"]
            assert {"A", "B"} == result["decision"]["choices"].keys()
            assert not can_read_chapter(state, number + 1)[0]
            assert get_next_readable_chapter(state) == number
            action = make_story_decision(state, number, key)
            assert action["success"]
            assert action["outcome"] == chapter["content_after_decision"][key]
            state = json.loads(json.dumps(state))
            revisit = get_chapter_content(number, state)
            assert revisit["decision_made"]
            assert not revisit["has_decision"]
            assert revisit["content"].startswith(result["content"])
            assert len(revisit["content"]) > len(result["content"])
            assert not make_story_decision(state, number, key)["success"]
        elif "content_variations" in chapter:
            expected = chapter["content_variations"][path[:number // 2]]
            for passage in re.split(r"\{\w+\}", expected):
                assert passage in result["content"]

    ending = chapters[-1]["endings"][path]
    assert get_decision_path(state) == path
    assert ending["title"] in result["content"]
    for passage in re.split(r"\{\w+\}", ending["content"]):
        assert passage in result["content"]
    assert get_story_progress(state)["next_readable_chapter"] is None


def test_new_stories_start_unread_and_keep_each_existing_hero():
    gear = {"Helmet": {"name": "Kask", "power": 50}}
    old_choices = {"warrior_mirror": "B"}
    state = {
        "active_story": "warrior", "story_mode": "story", "coins": 200,
        "equipped": gear, "max_power_reached": 1500,
        "unlocked_stories": ["warrior", "scholar"],
        "story_decisions": old_choices, "chapters_read": [1, 2],
        "story_heroes": {
            "warrior": {"equipped": gear, "max_power_reached": 1500,
                        "story_decisions": old_choices, "chapters_read": [1, 2]},
            "scholar": {"max_power_reached": 800, "chapters_read": [1]},
        },
    }
    ensure_hero_structure(state)
    assert state["story_decisions"] == {}
    assert state["chapters_read"] == []
    assert state["story_heroes"]["warrior"]["previous_story_progress"]["story_decisions"] == old_choices
    assert state["unlocked_stories"] == ["warrior", "scholar"]
    assert state["coins"] == 200
    assert state["equipped"] == gear
    assert state["max_power_reached"] == 1500

    mark_chapter_read(state, 1)
    make_story_decision(state, 2, "A")
    select_story(state, "scholar")
    assert get_next_readable_chapter(state) == 1
    assert state["max_power_reached"] == 800
    assert state["story_heroes"]["scholar"]["previous_story_progress"]["chapters_read"] == [1]
    select_story(state, "warrior")
    state = json.loads(json.dumps(state))
    assert get_decision_path(state) == "A"
    assert state["chapters_read"] == [1]
