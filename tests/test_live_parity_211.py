"""Local traces for 2.11 requirements that the Chromium harness also exercises."""
from iccplus_tools.live_parity import live_cases
from iccplus_tools.simulator import Simulator


def test_live_cases_include_211_requirement_shapes():
    names = {case['name'] for case in live_cases()}
    assert 'custom_requirement_choice_and_point' in names
    assert 'choice_comparison_requirement' in names
    assert 'choice_comparison_requirement' in names
