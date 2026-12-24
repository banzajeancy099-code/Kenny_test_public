from scripts.build_serie_a_three_season_descriptive_memory import phase_for_round, slug

def test_six_phase_boundaries():
    assert [phase_for_round(x) for x in (1,3,4,9,10,19,20,24,25,34,35,38)] == [1,1,2,2,3,3,4,4,5,5,6,6]

def test_team_slug_is_stable():
    assert slug("FC Internazionale Milano") == "fc-internazionale-milano"

def test_round_out_of_range_rejected():
    try:
        phase_for_round(39)
    except ValueError as exc:
        assert "round_out_of_range" in str(exc)
    else:
        raise AssertionError("round 39 must be rejected")
