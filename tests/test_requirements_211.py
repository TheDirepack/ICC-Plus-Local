"""ICC Plus 2.11.0-2.11.4 requirement, row-deselect, and Build Form encoding."""
from __future__ import annotations

from iccplus_tools.build_string import decode_build_string, encode_build_string
from iccplus_tools.requirements import migrate_requirement
from iccplus_tools.simulator import Simulator


def _req(typ: str, **extra):
    value = {
        'id': '', 'required': True, 'requireds': [], 'orRequired': [], 'orRequireds': [],
        'type': typ, 'reqId': '', 'reqId1': '', 'reqId2': '', 'reqId3': '', 'reqPoints': 0,
        'showRequired': False, 'operator': '1', 'afterText': '', 'beforeText': '',
        'orNum': 1, 'selNum': 1, 'selFromOperators': '1', 'more': [],
    }
    value.update(extra)
    return value


def _choice(ident: str, **extra):
    value = {
        'id': ident, 'index': 0, 'title': ident, 'text': '', 'isActive': False,
        'multipleUseVariable': 0, 'requireds': [], 'scores': [], 'addons': [], 'groups': [],
    }
    value.update(extra)
    return value


def _project(*choices, rows=None, points=None, groups=None, words=None, variables=None, global_requirements=None):
    if rows is None:
        rows = [{'id': 'r', 'index': 0, 'title': 'R', 'allowedChoices': 0, 'requireds': [], 'objects': list(choices)}]
    return {
        'version': '2.10.16',
        'pointTypes': list(points or [{'id': 'p', 'name': 'p', 'startingSum': 10, 'initValue': 10}]),
        'groups': list(groups or []),
        'words': list(words or []),
        'variables': list(variables or []),
        'globalRequirements': list(global_requirements or []),
        'rows': rows,
        'backpack': [],
    }


def test_migrate_sel_from_maps_legacy_operators_and_counts():
    req = _req('selFromGroups', selNum=2, selFromOperators='1', selGroups=['g'])
    migrate_requirement(req)
    assert req['reqPoints'] == 2
    assert req['operator'] == '2'
    assert req['cmpType'] == 0


def test_migrated_sel_from_groups_uses_greater_or_equal():
    groups = [{'id': 'g', 'name': 'g', 'elements': ['a', 'b'], 'rowElements': []}]
    req = _req('selFromGroups', selNum=1, selFromOperators='1', selGroups=['g'])
    sim = Simulator(_project(_choice('a'), _choice('b'), _choice('target', requireds=[req]), groups=groups))
    assert not sim.choice_status('target').selectable
    assert sim.select('a').ok
    assert sim.choice_status('target').selectable


def test_choice_comparison_requirement_counts_selection():
    req = _req('choice', reqId='counter', reqPoints=2, operator='2', cmpType=0)
    counter = _choice('counter', isSelectableMultiple=True, isMultipleUseVariable=True, numMultipleTimesPluss=5)
    sim = Simulator(_project(counter, _choice('target', requireds=[req])))
    assert not sim.choice_status('target').selectable
    assert sim.select('counter').ok
    assert sim.select('counter').ok
    assert sim.choice_status('target').selectable


def test_comparison_can_target_row_and_group_counts():
    groups = [{'id': 'g', 'name': 'g', 'elements': ['a'], 'rowElements': []}]
    req = _req('points', reqId='p', operator='3', cmpType=4, selTargets=['g'])
    sim = Simulator(_project(_choice('a', groups=['g']), _choice('target', requireds=[req]), groups=groups,
                             points=[{'id': 'p', 'name': 'p', 'startingSum': 0, 'initValue': 0}]))
    assert sim.choice_status('target').selectable
    assert sim.select('a').ok
    assert not sim.choice_status('target').selectable


def test_custom_requirement_evaluates_placeholders_and_logic():
    req = _req('custom', reqId='{choice:a} === 1 && {point:p} > 5')
    sim = Simulator(_project(_choice('a'), _choice('target', requireds=[req])))
    assert not sim.choice_status('target').selectable
    assert sim.select('a').ok
    assert sim.choice_status('target').selectable


def test_custom_requirement_double_equals_is_unmet_like_antv_expr():
    req = _req('custom', reqId='{choice:a} == 1')
    sim = Simulator(_project(_choice('a'), _choice('target', requireds=[req])))
    assert sim.select('a').ok
    assert not sim.choice_status('target').selectable


def test_custom_requirement_invalid_expression_is_unmet():
    req = _req('custom', reqId='{choice:a} ===')
    sim = Simulator(_project(_choice('a'), _choice('target', requireds=[req])))
    assert sim.select('a').ok
    assert not sim.choice_status('target').selectable


def test_deselect_choices_is_mounted_viewer_ui_not_store_cleanup():
    # 2.11.1 ViewRow deselects when the Row component is mounted and disabled.
    # The official store-only Chromium harness does not mount ViewRow, so the
    # headless store keeps the selection after the Row Requirements fail.
    rows = [
        {'id': 'gate', 'index': 0, 'title': 'Gate', 'allowedChoices': 0, 'requireds': [],
         'objects': [_choice('open')]},
        {'id': 'locked', 'index': 1, 'title': 'Locked', 'allowedChoices': 0, 'deselectChoices': True,
         'requireds': [_req('id', reqId='open')], 'objects': [_choice('prize')]},
    ]
    sim = Simulator(_project(rows=rows))
    assert sim.select('open').ok
    assert sim.select('prize').ok
    assert sim.deselect('open').ok
    assert sim._active('prize')
    assert not sim.row_visible('locked')


def test_hidden_row_without_deselect_choices_keeps_selection():
    rows = [
        {'id': 'gate', 'index': 0, 'title': 'Gate', 'allowedChoices': 0, 'requireds': [],
         'objects': [_choice('open')]},
        {'id': 'locked', 'index': 1, 'title': 'Locked', 'allowedChoices': 0, 'deselectChoices': False,
         'requireds': [_req('id', reqId='open')], 'objects': [_choice('prize')]},
    ]
    sim = Simulator(_project(rows=rows))
    assert sim.select('open').ok
    assert sim.select('prize').ok
    assert sim.deselect('open').ok
    assert sim._active('prize')


def test_build_form_encode_round_trip():
    raw = 'sword/ON#2,fire'
    encoded = encode_build_string(raw)
    assert encoded != raw
    assert decode_build_string(encoded) == raw


def test_point_compare_more_choice_operand():
    req = _req('pointCompare', reqId='p', reqId1='p', operator='1', cmpType=0, reqPoints=0, more=[
        {'operator': '1', 'cmpType': 2, 'id': 'a', 'priority': 1},
    ])
    sim = Simulator(_project(_choice('a'), _choice('target', requireds=[req]),
                             points=[{'id': 'p', 'name': 'p', 'startingSum': 1, 'initValue': 1}]))
    assert sim.choice_status('target').selectable
    assert sim.select('a').ok
    assert not sim.choice_status('target').selectable
