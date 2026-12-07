import pytest

import gamification as game


def test_random_and_supplied_percentiles_use_one_draw_and_match_displayed_odds(monkeypatch):
    rarities = game.get_standard_reward_rarity_order()
    weights = [5, 10, 30, 35, 20]
    samples = iter([0.75])
    monkeypatch.setattr(game.random, "random", lambda: next(samples))
    random_result = game.evaluate_power_gated_rarity_roll(rarities, weights, hero_power=0)
    replay = game.evaluate_power_gated_rarity_roll(rarities, weights, hero_power=0, roll=75)
    assert random_result == replay
    assert replay["roll"] == pytest.approx(33.75)
    assert replay["probabilities"] == pytest.approx([100/9, 200/9, 200/3, 0, 0])
    counts = dict.fromkeys(rarities, 0)
    for index in range(900):
        outcome = game.evaluate_power_gated_rarity_roll(
            rarities, weights, hero_power=0, roll=(index + 0.5) / 9
        )
        counts[outcome["rarity"]] += 1
    assert list(counts.values()) == [100, 200, 600, 0, 0]


def test_endpoint_cannot_award_a_zero_weight_tier():
    rarities = game.get_standard_reward_rarity_order()
    resolution = game.evaluate_power_gated_rarity_roll(rarities, [0, 2, 1, 0, 0], roll=100, hero_power=1000)
    assert resolution["rarity"] == "Rare"
    fallback = game.evaluate_power_gated_rarity_roll(rarities, [0, 0, 0, 0, 100], roll=77, hero_power=0)
    assert fallback["probabilities"] == [0, 0, 100, 0, 0]
    assert fallback["rarity"] == "Rare"


@pytest.mark.parametrize("duration", [15, 60, 120])
def test_each_artisan_guild_upgrade_improves_focus_odds(duration):
    def mean_tier(level):
        profile = {"city": {"grid": [[{"building_id": "artisan_guild", "level": level, "status": "complete"}]]}}
        weights = game.get_focus_rarity_distribution(duration, adhd_buster=profile if level else {})["weights"]
        return sum(index * w for index, w in enumerate(weights)) / sum(weights)
    means = [mean_tier(level) for level in range(4)]
    assert all(after > before for before, after in zip(means, means[1:]))


def test_daily_item_and_automatic_long_session_item_respect_profile_power():
    profile = {"equipped": {"Helmet": {"name": "Helmet", "rarity": "Rare", "power": 1}}}
    assert game.generate_daily_reward_item(profile)["rarity"] == "Rare"
    assert game.generate_item(session_minutes=480, adhd_buster=profile)["rarity"] == "Rare"


def test_priority_result_and_tooltip_use_obtainable_tiers(qapp, monkeypatch):
    from lottery_animation import PriorityLotteryDialog
    profile = {"equipped": {}}
    result = game.roll_priority_completion_reward(adhd_buster=profile, win_roll_override=0, rarity_roll_override=25)
    dialog = PriorityLotteryDialog(0.15, "Test", pre_rolled_result=result, adhd_buster=profile)
    assert dialog.stage2_slider.get_rarity_at_position(dialog.rarity_roll) == result["item"]["rarity"] == "Uncommon"
    assert "Legendary: 0.0%" in dialog.stage2_title.toolTip()
    assert "Rare: 66.7%" in dialog.stage2_title.toolTip()
    dialog.close()


def test_eye_animation_percentile_replays_to_the_same_marker(qapp, monkeypatch):
    from lottery_animation import MergeTwoStageLotteryDialog
    profile = {"equipped": {}}
    probe = game.roll_eye_routine_reward_outcome(1, "Rare", profile, success_roll=0, tier_roll=0)
    monkeypatch.setattr(game.random, "random", lambda: 0.8)
    dialog = MergeTwoStageLotteryDialog(0, 1, base_rarity="Rare", tier_weights=probe["tier_weights"],
                                       power_gating=probe["power_gating"])
    result = game.roll_eye_routine_reward_outcome(1, "Rare", profile, success_roll=0,
                                                  tier_roll=dialog.tier_roll_percentile)
    assert result["tier_roll"] == pytest.approx(dialog.tier_roll)
    assert result["rolled_tier"] == dialog.rolled_tier
    dialog.close()
