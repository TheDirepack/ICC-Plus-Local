from __future__ import annotations

import ast
import math
import re
from dataclasses import asdict, dataclass
from typing import Any, Protocol

from .js_compat import parse_int
from .model import ProjectIndex

# ICC Plus 2.11 comparison-target codes from store/constants.ts.
NUMBER = 0
POINT = 1
CHOICE = 2
ROW = 3
GROUP = 4

_COMPARISON_TYPES = {
    'points', 'pointCompare', 'selFromGroups', 'selFromRows', 'selFromWhole', 'choice',
}
_SEL_FROM_TYPES = {'selFromGroups', 'selFromRows', 'selFromWhole'}
_SEL_FROM_OPERATOR_MAP = {'1': '2', '2': '3', '3': '4', '4': '6'}
_CUSTOM_PLACEHOLDER = re.compile(r'\{([^:{}]+):([^{}]+)\}')


class StateLike(Protocol):
    activations: dict[str, int]
    points: dict[str, float]
    variables: dict[str, bool]
    words: dict[str, str]
    row_counts: dict[str, int]


@dataclass(slots=True)
class RequirementTrace:
    path: str
    type: str
    required: bool
    result: bool
    detail: str
    children: list['RequirementTrace']

    def to_dict(self) -> dict[str, Any]:
        value = asdict(self)
        return value


def compare(left: float, right: float, operator: str) -> bool:
    return {
        '1': left > right,
        '2': left >= right,
        '3': left == right,
        '4': left <= right,
        '5': left < right,
        '6': left != right,
    }.get(operator, False)


def selection_compare(count: int, target: int, operator: str) -> bool:
    """Legacy 2.10.x selFrom comparator, retained for migration tests."""
    op = operator or '1'
    if op == '1':
        return not (target > count or (target == 0 and count > 0))
    if op == '2':
        return target == count
    if op == '3':
        return not (target < count or (target == 0 and count > 0))
    if op == '4':
        return target != count
    return False


def _priority(operator: str, priority: int = 1) -> int:
    return priority * 10 + (1 if operator in {'3', '4', '5'} else 2)


@dataclass(slots=True)
class _Expr:
    left: float | '_Expr'
    operator: str
    right: float | '_Expr'
    priority: int


def _eval_expr(value: float | _Expr) -> float:
    if isinstance(value, (int, float)):
        return float(value)
    left, right = _eval_expr(value.left), _eval_expr(value.right)
    if value.operator == '1': return left + right
    if value.operator == '2': return left - right
    if value.operator == '3': return left * right
    if value.operator == '4': return left if right == 0 else left / right
    if value.operator == '5': return left if right == 0 else left % right
    return left


def migrate_requirement(req: dict[str, Any]) -> None:
    """Apply ICC Plus 2.11.4 ``migrateReq`` comparison-field upgrades in place.

    Official Viewer ``initializeApp`` calls ``migrateReq(req, tempApp.appVersion)``.
    Saved projects store ``version``, not ``appVersion``, so the Viewer default
    ``1.18.9`` is used and comparison requirements are migrated on every load.
    """
    if not isinstance(req, dict):
        return
    typ = str(req.get('type', ''))
    if typ in _SEL_FROM_TYPES or typ in {'points', 'pointCompare'}:
        if typ in _SEL_FROM_TYPES:
            if 'selNum' in req:
                req['reqPoints'] = req.get('selNum')
            if 'selFromOperators' in req:
                req['operator'] = _SEL_FROM_OPERATOR_MAP.get(str(req.get('selFromOperators')), req.get('operator', '1'))
            else:
                req['operator'] = '1'
        if 'cmpType' not in req:
            req['cmpType'] = POINT if typ == 'pointCompare' else NUMBER
        more = req.get('more')
        if isinstance(more, list):
            for item in more:
                if not isinstance(item, dict):
                    continue
                if item.get('type') == 'id':
                    item['cmpType'] = POINT
                elif item.get('type') == 'points':
                    item['cmpType'] = NUMBER
    elif typ == 'or':
        for child in req.get('orRequireds', []) if isinstance(req.get('orRequireds'), list) else []:
            if isinstance(child, dict):
                migrate_requirement(child)
    for child in req.get('requireds', []) if isinstance(req.get('requireds'), list) else []:
        if isinstance(child, dict):
            migrate_requirement(child)


def migrate_project_requirements(project: dict[str, Any]) -> None:
    """Migrate every Requirement list the Viewer visits during initializeApp."""

    def walk_requireds(value: Any) -> None:
        if not isinstance(value, list):
            return
        for req in value:
            if isinstance(req, dict):
                migrate_requirement(req)

    def walk_choice(choice: Any) -> None:
        if not isinstance(choice, dict):
            return
        walk_requireds(choice.get('requireds'))
        for score in choice.get('scores', []) if isinstance(choice.get('scores'), list) else []:
            if isinstance(score, dict):
                walk_requireds(score.get('requireds'))
        for addon in choice.get('addons', []) if isinstance(choice.get('addons'), list) else []:
            if isinstance(addon, dict):
                walk_requireds(addon.get('requireds'))
                if addon.get('isSelectable'):
                    for score in addon.get('scores', []) if isinstance(addon.get('scores'), list) else []:
                        if isinstance(score, dict):
                            walk_requireds(score.get('requireds'))

    def walk_rows(rows: Any) -> None:
        if not isinstance(rows, list):
            return
        for row in rows:
            if not isinstance(row, dict):
                continue
            walk_requireds(row.get('requireds'))
            for choice in row.get('objects', []) if isinstance(row.get('objects'), list) else []:
                walk_choice(choice)

    walk_rows(project.get('rows'))
    walk_rows(project.get('backpack'))
    for item in project.get('globalRequirements', []) if isinstance(project.get('globalRequirements'), list) else []:
        if isinstance(item, dict):
            walk_requireds(item.get('requireds'))
    for item in project.get('soundEffects', []) if isinstance(project.get('soundEffects'), list) else []:
        if isinstance(item, dict):
            walk_requireds(item.get('requireds'))
    for item in project.get('pointTypes', []) if isinstance(project.get('pointTypes'), list) else []:
        if isinstance(item, dict):
            walk_requireds(item.get('requireds'))


def _js_truthy(value: Any) -> bool:
    if value is None or value is False:
        return False
    if value is True:
        return True
    if isinstance(value, (int, float)):
        return value != 0 and not (isinstance(value, float) and math.isnan(value))
    if isinstance(value, str):
        return value != ''
    return True


class _CustomExprParser:
    """Evaluate the 2.11 custom-requirement expression subset used by Viewer."""

    def __init__(self, text: str):
        self.text = text
        self.i = 0

    def parse(self) -> Any:
        value = self._ternary()
        self._skip()
        if self.i != len(self.text):
            raise ValueError('unexpected trailing expression input')
        return value

    def _skip(self) -> None:
        while self.i < len(self.text) and self.text[self.i].isspace():
            self.i += 1

    def _ternary(self) -> Any:
        cond = self._or()
        self._skip()
        if self._eat('?'):
            left = self._ternary()
            self._skip()
            if not self._eat(':'):
                raise ValueError('expected : in ternary')
            right = self._ternary()
            return left if _js_truthy(cond) else right
        return cond

    def _or(self) -> Any:
        left = self._and()
        while True:
            self._skip()
            if self._eat('||'):
                right = self._and()
                left = left if _js_truthy(left) else right
            else:
                return left

    def _and(self) -> Any:
        left = self._cmp()
        while True:
            self._skip()
            if self._eat('&&'):
                right = self._cmp()
                left = right if _js_truthy(left) else left
            else:
                return left

    def _cmp(self) -> Any:
        left = self._add()
        self._skip()
        # @antv/expr, used by ICC Plus 2.11 custom Requirements, accepts ===/!==
        # and rejects == / !=.
        for op in ('===', '!==', '<=', '>=', '<', '>'):
            if self._eat(op):
                right = self._add()
                if op in {'==', '==='}:
                    return left == right
                if op in {'!=', '!=='}:
                    return left != right
                lf, rf = float(left), float(right)
                return {'<': lf < rf, '>': lf > rf, '<=': lf <= rf, '>=': lf >= rf}[op]
        return left

    def _add(self) -> Any:
        left = self._mul()
        while True:
            self._skip()
            if self._eat('+'):
                left = float(left) + float(self._mul())
            elif self._eat('-'):
                left = float(left) - float(self._mul())
            else:
                return left

    def _mul(self) -> Any:
        left = self._pow()
        while True:
            self._skip()
            if self._eat('*'):
                left = float(left) * float(self._pow())
            elif self._eat('/'):
                right = float(self._pow())
                left = float(left) / right if right != 0 else float('nan')
            elif self._eat('%'):
                right = float(self._pow())
                left = float(left) % right if right != 0 else float('nan')
            else:
                return left

    def _pow(self) -> Any:
        left = self._unary()
        self._skip()
        if self._eat('**') or self._eat('^'):
            return float(left) ** float(self._pow())
        return left

    def _unary(self) -> Any:
        self._skip()
        if self._eat('!'):
            return not _js_truthy(self._unary())
        if self._eat('+'):
            return float(self._unary())
        if self._eat('-'):
            return -float(self._unary())
        return self._primary()

    def _primary(self) -> Any:
        self._skip()
        if self._eat('('):
            value = self._ternary()
            self._skip()
            if not self._eat(')'):
                raise ValueError('missing closing parenthesis')
            return value
        if self.i < len(self.text) and self.text[self.i] in {'"', "'"}:
            quote = self.text[self.i]
            self.i += 1
            start = self.i
            while self.i < len(self.text) and self.text[self.i] != quote:
                self.i += 1
            if self.i >= len(self.text):
                raise ValueError('unterminated string')
            value = self.text[start:self.i]
            self.i += 1
            return value
        match = re.match(r'\d+(?:\.\d+)?', self.text[self.i:])
        if match:
            raw = match.group(0)
            self.i += len(raw)
            return float(raw) if '.' in raw else int(raw)
        raise ValueError(f'unsupported expression at {self.text[self.i:]!r}')

    def _eat(self, token: str) -> bool:
        if self.text.startswith(token, self.i):
            self.i += len(token)
            return True
        return False


class RequirementEngine:
    def __init__(self, index: ProjectIndex):
        self.index = index

    def evaluate(self, requirements: Any, state: StateLike, base_path: str = '/requirements') -> tuple[bool, list[RequirementTrace]]:
        reqs = [x for x in requirements if isinstance(x, dict)] if isinstance(requirements, list) else []
        return self._list(reqs, state, base_path, [])

    def _list(self, reqs: list[dict[str, Any]], state: StateLike, base: str, stack: list[str]) -> tuple[bool, list[RequirementTrace]]:
        met = True
        traces: list[RequirementTrace] = []
        for i, req in enumerate(reqs):
            trace = self._one(req, state, f'{base}/{i}', stack)
            traces.append(trace)
            prereq_prefix = trace.path + '/requireds/'
            direct_children = [
                c for c in trace.children
                if c.path.startswith(prereq_prefix) and '/' not in c.path[len(prereq_prefix):]
            ]
            if all(c.result for c in direct_children):
                met = met and trace.result
        return met, traces

    def _choice_source(self, ident: str, state: StateLike) -> float:
        ent = self.index.one(ident, 'choice') or self.index.one(ident, 'selectable_addon')
        # Local runtime stores ordinary selections as activations[id] == 0.
        # Presence means active; multiple-use counts live in the stored value.
        if ident not in state.activations:
            return 0.0
        count = int(state.activations.get(ident, 0) or 0)
        if ent and ent.value.get('isSelectableMultiple') and ent.value.get('isMultipleUseVariable'):
            return float(count)
        return 1.0

    def _group_count(self, targets: Any, state: StateLike) -> float:
        total = 0.0
        if not isinstance(targets, list):
            return total
        for gid in targets:
            for ident in self.index.group_members(str(gid)):
                if ident in state.activations:
                    total += 1
        return total

    def _row_count(self, targets: Any, state: StateLike) -> float:
        total = 0.0
        if not isinstance(targets, list):
            return total
        for row_id in targets:
            total += float(state.row_counts.get(str(row_id), 0) or 0)
        return total

    def _cmp_value(self, cmp_type: Any, req: dict[str, Any], state: StateLike, *, more: bool = False) -> float:
        code = int(cmp_type) if isinstance(cmp_type, (int, float)) and not isinstance(cmp_type, bool) else None
        if code == NUMBER:
            raw = req.get('points' if more else 'reqPoints', 0)
            try:
                return float(raw or 0)
            except (TypeError, ValueError):
                return 0.0
        if code == POINT:
            ident = str(req.get('id' if more else 'reqId1', '') or '')
            if ident in state.points:
                return float(state.points[ident])
            return 0.0
        if code == CHOICE:
            ident = str(req.get('id' if more else 'reqId', '') or '')
            return self._choice_source(ident, state)
        if code == GROUP:
            return self._group_count(req.get('selTargets'), state)
        if code == ROW:
            return self._row_count(req.get('selTargets'), state)
        return 0.0

    def _more_value(self, target: float, more: Any, state: StateLike) -> float:
        current: float | _Expr = target
        if not isinstance(more, list):
            return float(target)
        for item in more:
            if not isinstance(item, dict):
                continue
            operator = str(item.get('operator', '1') or '1')
            raw_priority = item.get('priority', 1)
            priority = _priority(operator, int(raw_priority) if isinstance(raw_priority, (int, float)) and not isinstance(raw_priority, bool) else 1)
            rhs = self._cmp_value(item.get('cmpType'), item, state, more=True)
            node = _Expr(current, operator, rhs, priority)
            if isinstance(current, _Expr) and priority < current.priority:
                current = _Expr(current.left, current.operator, _Expr(current.right, operator, rhs, priority), current.priority)
            else:
                current = node
        return _eval_expr(current)

    def _comparison_source(self, req: dict[str, Any], state: StateLike) -> float:
        typ = str(req.get('type', ''))
        if typ in {'points', 'pointCompare'}:
            ident = str(req.get('reqId', '') or '')
            return float(state.points[ident]) if ident in state.points else 0.0
        if typ == 'choice':
            return self._choice_source(str(req.get('reqId', '') or ''), state)
        if typ == 'selFromGroups':
            return self._group_count(req.get('selGroups'), state)
        if typ == 'selFromRows':
            return self._row_count(req.get('selRows'), state)
        if typ == 'selFromWhole':
            normal_rows = {x.id for x in self.index.by_kind.get('row', [])}
            return float(sum(int(v) for k, v in state.row_counts.items() if k in normal_rows))
        return 0.0

    def _eval_custom(self, req: dict[str, Any], state: StateLike, stack: list[str]) -> tuple[bool, str]:
        raw = str(req.get('reqId', '') or '')

        def replace(match: re.Match[str]) -> str:
            kind, ident = match.group(1), match.group(2)
            if kind == 'point':
                return str(state.points.get(ident, 0) if ident in state.points else 0)
            if kind == 'choice':
                return str(self._choice_source(ident, state)).rstrip('0').rstrip('.') if '.' in str(self._choice_source(ident, state)) else str(int(self._choice_source(ident, state)))
            if kind == 'row':
                row = self.index.one(ident, 'row') or self.index.one(ident, 'backpack_row')
                return str(int(state.row_counts.get(ident, 0) or 0) if row else 0)
            if kind == 'word':
                return '"' + str(state.words.get(ident, '')).replace('"', '') + '"'
            if kind == 'variable':
                return '1' if state.variables.get(ident) else '0'
            if kind == 'req':
                if ident in stack:
                    return '0'
                global_req = self.index.one(ident, 'global_requirement')
                if not global_req:
                    return '0'
                met, _ = self._list(global_req.value.get('requireds', []), state, global_req.path + '/requireds', [*stack, ident])
                return '1' if met else '0'
            return '0'

        expression = _CUSTOM_PLACEHOLDER.sub(replace, raw)
        try:
            return _js_truthy(_CustomExprParser(expression).parse()), f'custom expression {expression!r}'
        except (ValueError, TypeError, ZeroDivisionError, SyntaxError, OverflowError):
            # Viewer logs a warning and treats a failed custom expression as unmet.
            try:
                ast.parse(expression, mode='eval')
            except SyntaxError:
                pass
            return False, f'custom expression failed: {expression!r}'

    def _one(self, req: dict[str, Any], state: StateLike, path: str, stack: list[str]) -> RequirementTrace:
        working = dict(req)
        migrate_requirement(working)
        typ = str(working.get('type', ''))
        required = working.get('required') is not False
        nested = [x for x in working.get('requireds', []) if isinstance(x, dict)] if isinstance(working.get('requireds'), list) else []
        children = [self._one(x, state, f'{path}/requireds/{i}', stack) for i, x in enumerate(nested)]
        result = False
        detail = ''

        if required:
            if typ == 'id':
                raw = str(working.get('reqId', ''))
                if '/ON#' in raw:
                    ident, n = raw.split('/ON#', 1)
                    threshold = parse_int(n)
                    count = state.activations.get(ident)
                    if threshold is not None and threshold > 0:
                        result = count is not None and count >= threshold
                        detail = f'{ident} activation count is {count if count is not None else 0}; need at least {threshold}'
                    else:
                        result = ident in state.activations
                        detail = f'{ident} is ' + ('active' if result else 'not active')
                else:
                    result = raw in state.activations
                    detail = f'{raw} is ' + ('active' if result else 'not active')
            elif typ in _COMPARISON_TYPES:
                source = self._comparison_source(working, state)
                target = self._cmp_value(working.get('cmpType'), working, state)
                computed = self._more_value(target, working.get('more'), state)
                result = compare(float(source), float(computed), str(working.get('operator', '')))
                detail = f'{typ} source {source} compared with {computed} using operator {working.get("operator")}'
            elif typ == 'or':
                alts = [x for x in working.get('orRequireds', []) if isinstance(x, dict)] if isinstance(working.get('orRequireds'), list) else []
                alt_traces = [self._one(x, state, f'{path}/orRequireds/{i}', stack) for i, x in enumerate(alts)]
                children.extend(alt_traces)
                got = sum(1 for x in alt_traces if x.result)
                raw_need = working.get('orNum', 1)
                need = int(raw_need) if isinstance(raw_need, (int, float)) and not isinstance(raw_need, bool) else 1
                result = got >= need
                detail = f'{got} of {len(alts)} alternatives met; need {need}'
            elif typ == 'gid':
                ident = str(working.get('reqId', ''))
                if ident in stack:
                    detail = 'global requirement cycle: ' + ' -> '.join([*stack, ident])
                else:
                    global_req = self.index.one(ident, 'global_requirement')
                    if global_req:
                        result, more = self._list(global_req.value.get('requireds', []), state, global_req.path + '/requireds', [*stack, ident])
                        children.extend(more)
                        detail = f'global requirement {ident}'
                    else:
                        detail = f'global requirement {ident} not found'
            elif typ == 'word':
                ident = str(working.get('reqId', ''))
                expected = {str(x.get('req')) for x in working.get('orRequired', []) if isinstance(x, dict) and x.get('req') is not None} if isinstance(working.get('orRequired'), list) else set()
                actual = state.words.get(ident, '')
                result = actual in expected
                detail = f'{ident}={actual!r}; accepted values={sorted(expected)!r}'
            elif typ == 'custom':
                result, detail = self._eval_custom(working, state, stack)
            else:
                detail = f'unknown requirement type {typ!r}'
        else:
            if typ == 'id':
                raw = str(working.get('reqId', ''))
                if '/ON#' in raw:
                    ident, n = raw.split('/ON#', 1)
                    threshold = parse_int(n)
                    count = state.activations.get(ident)
                    if threshold is not None and threshold > 0:
                        result = count is None or count < threshold
                    else:
                        result = ident not in state.activations
                else:
                    result = raw not in state.activations
                detail = f'negative id requirement for {raw}'
            elif typ == 'or':
                alts = [x for x in working.get('orRequireds', []) if isinstance(x, dict)] if isinstance(working.get('orRequireds'), list) else []
                alt_traces = [self._one(x, state, f'{path}/orRequireds/{i}', stack) for i, x in enumerate(alts)]
                children.extend(alt_traces)
                got = sum(1 for x in alt_traces if x.result)
                raw_need = working.get('orNum', 1)
                need = int(raw_need) if isinstance(raw_need, (int, float)) and not isinstance(raw_need, bool) else 1
                result = got < len(alts) - need + 1
                detail = f'inverted X-of rule with {got} met of {len(alts)}'
            elif typ == 'gid':
                positive = dict(working); positive['required'] = True
                trace = self._one(positive, state, path, stack)
                children.extend(trace.children)
                result = not trace.result
                detail = 'inverted ' + trace.detail
            elif typ == 'word':
                ident = str(working.get('reqId', ''))
                expected = {str(x.get('req')) for x in working.get('orRequired', []) if isinstance(x, dict) and x.get('req') is not None} if isinstance(working.get('orRequired'), list) else set()
                actual = state.words.get(ident, '')
                # 2.11.4 negative word requirements return true on the first match.
                result = actual in expected
                detail = f'negative word requirement {ident}={actual!r}'
            else:
                detail = f'ICC Plus negative semantics are not defined for {typ!r}'

        return RequirementTrace(path, typ, required, result, detail, children)
