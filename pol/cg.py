import sys
import re
from db.models.decision import Decision
from pol.generation import generate_decision_explanation
from pol.protocol import run_protocol
from pol.strats import run_test

class VOTESimulator:
    """
    The Congressman Program.
    Simulates how a Member of Congress decides to vote on a Bill.
    Translates logic from pol/cg.lisp.
    """
    def __init__(self, manager):
        self.manager = manager
        self.no_old_votes = True  # Corresponds to *no-old-votes*
        self._issue_key_index = None
        self._issue_parent_map = None
        self._issue_ancestor_cache = {}
        self._rank_order = {
            "A": 0,
            "B": 1,
            "C": 2,
            "D": 3,
            "E": 4,
            "F": 5,
            "X": 6,
        }

    # LISP parity: `(db-all strategy)` does NOT iterate in data-file order.
    # The LISP database appends with `adjoin` (which prepends) and then sorts
    # via `msort`, yielding a stable-but-quirky order. The order below mirrors
    # an actual SBCL run (see _lisp_strats_dump.py output) and is what
    # `apply-decision-strategies` consumes. Reproducing it byte-for-byte is
    # required to match the original simulator's strategy choice when more
    # than one strategy's test would succeed.
    _LISP_DB_ALL_STRATEGY_ORDER = (
        "Popular decision",
        "Unimportant Bill",
        "Non-partisan decision",
        "Not constitutional",
        "Balance the books",
        "Minimize adverse effects",
        "Inconsistent constituency",
        "Simple consensus",
        "Not good enough",
        "Best for the country",
        "Shifting alliances",
        "Partisan Decision",
        "Normative decision",
        "Simple Majority",
        "Deeper analysis",
        "No decision",
        "Unpopular decision",
        "Inoculation",
        "Change of heart",
        "Mixed constituency",
        "Two Minds",
        "It couldn't pass",
    )

    def _order_strategies_lisp(self, strategies):
        items = list(strategies or [])
        rank_index = {name.upper(): idx for idx, name in enumerate(self._LISP_DB_ALL_STRATEGY_ORDER)}
        unknown = len(self._LISP_DB_ALL_STRATEGY_ORDER)

        def key(strat):
            name = str(self._get_attr(strat, "name", "") or "").upper()
            return rank_index.get(name, unknown)

        return sorted(items, key=key)

    def _normalize_test_code(self, test_code):
        key = str(test_code or "").strip().lower()
        return key.replace("strat-", "").replace("-", "_")

    def _stances_equal(self, stance_a, stance_b):
        # LISP parity (`stance-equal?` in lisp/pol/remove.lisp): equality is
        # issue + side + importance only.  Source/source-db are intentionally
        # NOT compared - this matters for the deeper-analysis intersection
        # removal, where two stances with the same (issue, side, importance)
        # but different sources must be treated as duplicates so they get
        # removed from BOTH expanded sides.
        return (
            self._stance_issue(stance_a) == self._stance_issue(stance_b)
            and self._stance_side(stance_a) == self._stance_side(stance_b)
            and self._stance_importance(stance_a) == self._stance_importance(stance_b)
        )

    def _remove_intersection_stances(self, left, right):
        right_items = right or []
        return [s for s in (left or []) if not any(self._stances_equal(s, r) for r in right_items)]

    def _expand_stances(self, stance_list, level):
        issues_db = self.manager.databases.get('ISSUES')
        if not issues_db:
            return list(stance_list or [])

        issue_index = {}
        for issue in issues_db.all_items:
            symbol = str(self._get_attr(issue, 'symbol', '')).upper()
            if symbol:
                issue_index[symbol] = issue
            name = str(self._get_attr(issue, 'name', '')).upper()
            if name:
                issue_index[name] = issue
            synonyms = self._get_attr(issue, 'synonyms_list', self._get_attr(issue, 'synonyms', [])) or []
            for synonym in synonyms:
                issue_index[str(synonym).upper()] = issue

        # LISP parity: `expand-one-stance` does NOT filter source stances by
        # importance; only the implied stances pulled from the issue are
        # filtered (>=important?) against `level`.  See lisp/pol/strats.lisp
        # `expand-one-stance` (line 728+).  `expand-stances` then calls
        # `remove-duplicates` with default `eql` predicate, which on stance
        # structures behaves like object identity. The pro_stances /
        # con_stances objects on each issue are loaded exactly once, so
        # successive recursive calls return the same Python references and
        # we can mirror LISP's dedup semantics with `id()`-keyed deduping.
        #
        # NOTE: Common Lisp's `remove-duplicates` defaults to `from-end NIL`,
        # which means the *earlier* occurrence is discarded - i.e. when the
        # same stance object appears twice, only the LATER position survives.
        # Python's natural "keep first seen" order would shift items toward
        # the front and skew compare-stances tie-breaks, so we walk the list
        # in reverse and keep the first occurrence we see, then reverse again.
        expanded = list(stance_list or [])
        for stance in stance_list or []:
            issue_symbol = self._resolve_issue_symbol(self._stance_issue(stance))
            issue = issue_index.get(issue_symbol)
            if not issue:
                continue

            side = self._stance_side(stance)
            implied = []
            if side == 'PRO':
                implied = self._get_attr(issue, 'pro_stances', []) or []
            elif side == 'CON':
                implied = self._get_attr(issue, 'con_stances', []) or []

            for implied_stance in implied:
                if self._importance_value(self._stance_importance(implied_stance)) >= self._importance_value(level):
                    expanded.append(implied_stance)

        seen_ids = set()
        kept_reversed = []
        for stance in reversed(expanded):
            key = id(stance)
            if key in seen_ids:
                continue
            seen_ids.add(key)
            kept_reversed.append(stance)
        kept_reversed.reverse()
        return kept_reversed

    def _snapshot_decision_state(self, decision):
        return {
            'for_stances': list(getattr(decision, 'for_stances', []) or []),
            'agn_stances': list(getattr(decision, 'agn_stances', []) or []),
            'strategy': getattr(decision, 'strategy', None),
            'result': getattr(decision, 'result', None),
            'reason': list(getattr(decision, 'reason', []) or []),
            'downside': list(getattr(decision, 'downside', []) or []),
            'number_for': getattr(decision, 'number_for', 0),
            'number_agn': getattr(decision, 'number_agn', 0),
            'group_for': list(getattr(decision, 'group_for', []) or []),
            'group_agn': list(getattr(decision, 'group_agn', []) or []),
            'for_norms': list(getattr(decision, 'for_norms', []) or []),
            'agn_norms': list(getattr(decision, 'agn_norms', []) or []),
            'for_bnorms': list(getattr(decision, 'for_bnorms', []) or []),
            'agn_bnorms': list(getattr(decision, 'agn_bnorms', []) or []),
            'split_group': list(getattr(decision, 'split_group', []) or []),
            'split_record': bool(getattr(decision, 'split_record', False)),
            'split_credo': bool(getattr(decision, 'split_credo', False)),
            'MI_stance': getattr(decision, 'MI_stance', None),
            'MI_group': getattr(decision, 'MI_group', None),
            'MI_credo': getattr(decision, 'MI_credo', None),
            'MI_record': getattr(decision, 'MI_record', None),
            'MI_norm': getattr(decision, 'MI_norm', None),
        }

    def _restore_decision_state(self, decision, state):
        for key, value in state.items():
            setattr(decision, key, value)

    def _apply_strategy_list(self, decision, strategies, verbose, skip_keys=None):
        skip_keys = set(skip_keys or [])
        for strat in strategies:
            test_code_name = self._get_attr(strat, 'test_code')
            test_key = self._normalize_test_code(test_code_name)
            if test_key in skip_keys:
                continue

            if run_test(test_code_name, decision, strat):
                decision.strategy = strat
                protocol_name = self._get_attr(strat, 'protocol')
                run_protocol(protocol_name, decision)
                decision.reason = self._group_reasons(decision.reason)
                decision.downside = self._group_reasons(decision.downside)
                return True
        return False

    # LISP `strat-deeper-analysis` levels: None -> 'X' -> 'A' -> 'B' -> 'C' -> 'D'.
    # 'X' means "no expansion yet, just reanalyze".  Once at 'D' deeper-analysis
    # gives up.  See lisp/pol/strats.lisp `next-analysis-level`.
    _DA_NEXT_LEVEL = {None: 'X', 'X': 'A', 'A': 'B', 'B': 'C', 'C': 'D'}

    def _apply_deeper_analysis(self, decision, ordered_strats, verbose):
        """Mirror LISP `strat-deeper-analysis` (lisp/pol/strats.lisp line 607).

        On the first invocation (`decision.deeper_analysis` is None) we set the
        level to 'X', call `reanalyze-decision`, and re-run the retry-friendly
        strategies.  On every subsequent invocation we advance the level and
        cascade-expand the bill stances from the CURRENT bill state - this
        cumulative-expansion behaviour is essential, because LISP mutates
        `(bill-stance-for/agn billid)` at each successful level so the next
        expansion sees an already-grown list.  We capture the very first
        bill stances on entry and only restore them once the recursion is
        done (`_da_root_call`).
        """
        bill = decision.bill
        is_root = not getattr(decision, '_da_in_progress', False)

        if is_root:
            decision._da_in_progress = True
            decision._da_orig_for = list(self._get_attr(bill, 'stance_for', []) or [])
            decision._da_orig_agn = list(self._get_attr(bill, 'stance_agn', []) or [])

        try:
            return self._apply_deeper_analysis_step(decision, ordered_strats, verbose)
        finally:
            if is_root:
                setattr(bill, 'stance_for', decision._da_orig_for)
                setattr(bill, 'stance_agn', decision._da_orig_agn)
                decision._da_in_progress = False
                decision._da_orig_for = None
                decision._da_orig_agn = None

    def _apply_deeper_analysis_step(self, decision, ordered_strats, verbose):
        current_level = self._get_attr(decision, 'deeper_analysis', None)
        # `Decision.deeper_analysis` defaults to False, not None - normalise so
        # the falsy/unset variants all map to "haven't started yet" sentinel.
        if not current_level or current_level not in ('X', 'A', 'B', 'C', 'D'):
            current_level = None

        if current_level is None:
            # First call: advance to 'X' (no expansion), reanalyze, retry strats.
            setattr(decision, 'deeper_analysis', 'X')
            self._reanalyze_decision(decision, verbose)
            return self._apply_retry_strats(decision, ordered_strats, verbose)

        # Subsequent: this is `strat-deeper-analysis2`.
        new_level = self._DA_NEXT_LEVEL.get(current_level, 'X')
        setattr(decision, 'deeper_analysis', new_level)

        if new_level == 'D':
            return False

        bill = decision.bill
        old_for = list(self._get_attr(bill, 'stance_for', []) or [])
        old_agn = list(self._get_attr(bill, 'stance_agn', []) or [])

        new_for_full = self._expand_stances(old_for, new_level)
        new_agn_full = self._expand_stances(old_agn, new_level)

        # LISP `prog1` semantics: both removals reference the ORIGINAL expanded
        # lists, not the post-removal version.  See `strat-deeper-analysis2`.
        pristine_for = new_for_full
        pristine_agn = new_agn_full
        new_for = self._remove_intersection_stances(pristine_for, pristine_agn)
        new_agn = self._remove_intersection_stances(pristine_agn, pristine_for)

        if len(new_for) > len(old_for) or len(new_agn) > len(old_agn):
            # Growth: persist expansion on the bill, reanalyze, retry strats.
            setattr(bill, 'stance_for', new_for)
            setattr(bill, 'stance_agn', new_agn)
            self._reanalyze_decision(decision, verbose)
            decided = self._apply_retry_strats(decision, ordered_strats, verbose)
            # LISP restores after apply-strats; we only restore once at the
            # outermost invocation so cascading levels share the previous
            # level's expansion.
            return decided

        # No growth at this level - immediately recurse to the next level
        # (mirrors `strat-deeper-analysis` -> `strat-deeper-analysis2` -> else
        # branch which calls `strat-deeper-analysis` again).
        return self._apply_deeper_analysis_step(decision, ordered_strats, verbose)

    def _apply_retry_strats(self, decision, ordered_strats, verbose):
        """LISP `(apply-strats decision (filter (db-all strategy) #'strategy-no-second-try))`.

        LISP's `filter` REMOVES items where the predicate is true, so this is
        the set of strategies whose `no_second_try` flag is unset.  Importantly
        deeper-analysis itself is included in this list, so when one of these
        strategies is deeper-analysis we must recurse via
        `_apply_deeper_analysis`, advancing the level.
        """
        retry_strats = [
            s for s in ordered_strats
            if not self._get_attr(s, 'no_second_try')
        ]

        for strat in retry_strats:
            test_code_name = self._get_attr(strat, 'test_code')
            test_key = self._normalize_test_code(test_code_name)

            if test_key == 'deeper_analysis':
                if self._apply_deeper_analysis(decision, ordered_strats, verbose):
                    return True
                continue

            if run_test(test_code_name, decision, strat):
                decision.strategy = strat
                protocol_name = self._get_attr(strat, 'protocol')
                run_protocol(protocol_name, decision)
                if decision.result is None:
                    protocol_func = getattr(self, f"protocol_{protocol_name}", None) if protocol_name else None
                    if protocol_func:
                        protocol_func(decision)
                decision.reason = self._group_reasons(decision.reason)
                decision.downside = self._group_reasons(decision.downside)
                return True
        return False

    def _reanalyze_decision(self, decision, verbose):
        """Mirror LISP `reanalyze-decision` (lisp/pol/strats.lisp line 664).

        Recomputes for_stances/agn_stances from the (possibly mutated) bill,
        then re-runs `update-decision-metrics`.
        """
        decision.for_stances = self._match_stances_for_agn(decision, 'FOR', verbose=False)
        decision.agn_stances = self._match_stances_for_agn(decision, 'AGN', verbose=False)
        self._update_decision_metrics(decision)

    def _get_attr(self, obj, attr_name, default=None):
        """Helper to safely get attributes from dicts or objects."""
        if isinstance(obj, dict):
            return obj.get(attr_name, default)
        return getattr(obj, attr_name, default)

    def _build_issue_indexes(self):
        if self._issue_key_index is not None:
            return

        self._issue_key_index = {}
        self._issue_parent_map = {}
        issues_db = self.manager.databases.get('ISSUES')
        if not issues_db:
            return

        issues = issues_db.all_items

        for issue in issues:
            symbol = str(self._get_attr(issue, 'symbol', '')).upper()
            if not symbol:
                continue
            keys = {
                symbol,
                str(self._get_attr(issue, 'name', '')).upper(),
            }
            synonyms = self._get_attr(issue, 'synonyms_list', self._get_attr(issue, 'synonyms', [])) or []
            keys.update(str(s).upper() for s in synonyms)
            for key in keys:
                if key:
                    self._issue_key_index[key] = symbol

        for issue in issues:
            symbol = str(self._get_attr(issue, 'symbol', '')).upper()
            if not symbol:
                continue
            parents = []
            for parent in (self._get_attr(issue, 'isa', []) or []):
                parent_key = str(parent).upper()
                parent_symbol = self._issue_key_index.get(parent_key, parent_key)
                if parent_symbol:
                    parents.append(parent_symbol)
            self._issue_parent_map[symbol] = parents

    def _resolve_issue_symbol(self, issue_token):
        self._build_issue_indexes()
        token = str(issue_token or '').upper()
        if not token:
            return ''
        return self._issue_key_index.get(token, token)

    def _issue_ancestors(self, issue_symbol):
        self._build_issue_indexes()
        symbol = self._resolve_issue_symbol(issue_symbol)
        if not symbol:
            return set()
        if symbol in self._issue_ancestor_cache:
            return self._issue_ancestor_cache[symbol]

        direct_parents = set(self._issue_parent_map.get(symbol, []) if self._issue_parent_map else [])
        self._issue_ancestor_cache[symbol] = direct_parents
        return direct_parents

    def _issues_match(self, issue_a, issue_b):
        a = self._resolve_issue_symbol(issue_a)
        b = self._resolve_issue_symbol(issue_b)
        if not a or not b:
            return False
        return a == b

    def _stance_issue(self, stance):
        if isinstance(stance, (list, tuple)) and len(stance) > 0:
            return str(stance[0]).upper()
        return None

    def _stance_side(self, stance):
        if isinstance(stance, (list, tuple)) and len(stance) > 1:
            side = str(stance[1]).upper()
            return {'FOR': 'PRO', 'AGN': 'CON'}.get(side, side)
        return None

    def _stance_importance(self, stance):
        if isinstance(stance, (list, tuple)) and len(stance) > 2:
            value = str(stance[2]).upper()
            return value if value else 'D'
        return 'D'

    def _stance_source(self, stance):
        if isinstance(stance, (list, tuple)) and len(stance) > 3:
            return str(stance[3]).upper()
        return ''

    def _stance_source_db(self, stance):
        if isinstance(stance, (list, tuple)) and len(stance) > 4:
            return str(stance[4]).upper()
        return ''

    def _importance_value(self, importance):
        return {'A': 4, 'B': 3, 'C': 2, 'D': 1}.get(str(importance).upper(), 0)

    def _relation_importance_map(self, member):
        rels = self._get_attr(member, 'relations', []) or []
        rel_map = {}
        for rel in rels:
            target = None
            importance = 'B'
            if isinstance(rel, dict):
                target = rel.get('target') or rel.get('group')
                importance = rel.get('importance', 'B')
            elif isinstance(rel, (list, tuple)):
                target = rel[0] if len(rel) > 0 else None
                importance = rel[2] if len(rel) > 2 else 'B'
            else:
                target = self._get_attr(rel, 'target', self._get_attr(rel, 'group'))
                importance = self._get_attr(rel, 'importance', 'B')
            if target:
                rel_map[str(target).upper()] = str(importance).upper()
        return rel_map

    def _stance_relation_importance(self, stance, member=None):
        if not member:
            return 'B'
        if self._stance_source_db(stance) != 'GROUP':
            return 'B'
        source = self._stance_source(stance)
        rel_map = self._relation_importance_map(member)
        return rel_map.get(source, 'B')

    def _stance_rank(self, stance, member=None):
        return (
            self._importance_value(self._stance_importance(stance)),
            self._importance_value(self._stance_relation_importance(stance, member)),
        )

    def _stance_sort_key(self, stance, member=None):
        # LISP `set-sort-key` with the 'equity keyword (the default that
        # `match-stances-for/agn` uses when member-stance-sort-key is NIL):
        # `(string-append (->string stance-import) (->string rel-import))`.
        # Sort ascending (string<) means "A.." < "B.." < "C.." < "D..", and
        # within an importance, B-rel-import < C-rel-import.
        importance = str(self._stance_importance(stance) or 'D').upper()
        rel_importance = str(self._stance_relation_importance(stance, member) or 'B').upper()
        return importance + rel_importance

    def _lisp_msort(self, items, key_fn):
        """Mirror `lisp/utils/new_utils.lisp` `msort`/`smerge`/`sort-add`/`sort3`.

        LISP's `inorder?` for stances ultimately delegates to `string<`,
        which returns NIL for two strings with identical contents.  In
        `smerge`, that NIL falls through to the `(else ...)` branch which
        takes the head from the SECOND argument (`b`) instead of `a`,
        producing an "anti-stable" merge sort.  This non-trivial reordering
        of equal-key items propagates into for_stances/agn_stances and
        flips compare-stances tie-breaks (the `MEMBER.1079 / BILL.3041`
        case is the canary).  We replicate the exact bottom-up merge sort
        here so Python decisions match LISP byte-for-byte.
        """

        def smerge(a, b):
            if not a:
                return b
            if not b:
                return a
            if key_fn(a[0]) < key_fn(b[0]):
                return [a[0]] + smerge(a[1:], b)
            return [b[0]] + smerge(b[1:], a)

        def sort_add(x, tmplist):
            if not tmplist:
                return [x]
            head = tmplist[0]
            tail = tmplist[1:]
            if head is None:
                return [x] + tail
            return [None] + sort_add(smerge(x, head), tail)

        def sort3(runs, acc):
            for run in runs:
                if run is None:
                    continue
                acc = smerge(run, acc)
            return acc

        tmp = []
        for item in items or []:
            tmp = sort_add([item], tmp)
        return sort3(tmp, [])

    def _sort_stances(self, stances, member=None):
        # LISP parity: stance ordering uses the 'equity sort-key
        # ("<importance><rel-importance>") + the anti-stable msort above,
        # not Python's default stable Timsort. The combination matters for
        # ties (see `_compare_stances` / `_LISP_TIE_FAVORS_AGN`).
        return self._lisp_msort(
            stances or [],
            lambda s: self._stance_sort_key(s, member),
        )

    def _remove_old_votes(self, stances, bill):
        if not self.no_old_votes:
            return stances
        bill_symbol = str(self._get_attr(bill, 'symbol', '')).upper()
        filtered = []
        for stance in (stances or []):
            if str(self._stance_source_db(stance)).upper() != 'BILL':
                filtered.append(stance)
                continue
            source_token = self._stance_source(stance)
            source_bill = self._resolve_bill_node_for_vote(source_token)
            if source_bill and str(self._get_attr(source_bill, 'symbol', '')).upper() == bill_symbol:
                continue
            filtered.append(stance)
        return filtered

    def _collect_source_type(self, stances, source_db):
        target = str(source_db).upper()
        return [s for s in (stances or []) if self._stance_source_db(s) == target]

    def _remove_less_important(self, stances, member=None):
        if not stances:
            return []
        sorted_stances = self._sort_stances(stances, member=member)
        top_rank = self._stance_rank(sorted_stances[0], member)
        return [stance for stance in sorted_stances if self._stance_rank(stance, member) == top_rank]

    def _compare_stances(self, fors, agns, member=None):
        # LISP parity (`compare-stances` in lisp/pol/decision.lisp):
        #   * The input lists are walked head-to-head WITHOUT being re-sorted.
        #     LISP gets sort order from upstream (msort on for/agn-stances) but
        #     never re-sorts norm/group/credo subsets before comparing them, so
        #     re-sorting here would hide ordering differences and flip ties.
        #   * The decision tree is `>important?` -> 'for, then `<important?` ->
        #     'agn, then recurse.  In SBCL, sort-keys are strings produced by
        #     `(->string importance)`; `(eq "C" "C")` returns NIL for distinct
        #     string objects, so `<important?` returns T on equal-importance
        #     ties, meaning ties always resolve to AGN before the recursion
        #     fires.  The `_LISP_TIE_FAVORS_AGN` flag preserves that quirk.
        fors = list(fors or [])
        agns = list(agns or [])

        if not fors and not agns:
            return None
        if not fors:
            return ('AGN', self._remove_less_important(agns, member=member))
        if not agns:
            return ('FOR', self._remove_less_important(fors, member=member))

        rank_for = self._stance_rank(fors[0], member)
        rank_agn = self._stance_rank(agns[0], member)
        if rank_for > rank_agn:
            return ('FOR', self._remove_less_important(fors, member=member))
        if rank_agn > rank_for:
            return ('AGN', self._remove_less_important(agns, member=member))
        # Equal-rank tie.  LISP `>important?` / `<important?` short-circuit
        # via `(eq imp1 imp2)`, so when the SAME stance object appears on
        # both sides (which happens because match-stances returns shared
        # member-belief references), neither >important? nor <important?
        # is true and `compare-stances` recurses on the cdr.  For genuinely
        # distinct stance objects with identical sort-keys, the LISP
        # `eq-on-strings` quirk fires `<important?` first and gives AGN.
        if fors[0] is agns[0]:
            return self._compare_stances(fors[1:], agns[1:], member=member)
        if self._LISP_TIE_FAVORS_AGN:
            return ('AGN', self._remove_less_important(agns, member=member))
        return self._compare_stances(fors[1:], agns[1:], member=member)

    _LISP_TIE_FAVORS_AGN = True

    def _check_norms(self, stance_list):
        issues_db = self.manager.databases.get('ISSUES')
        if not issues_db:
            return []

        issue_index = {}
        for issue in issues_db.all_items:
            keys = {
                str(self._get_attr(issue, 'symbol', '')).upper(),
                str(self._get_attr(issue, 'name', '')).upper(),
            }
            synonyms = self._get_attr(issue, 'synonyms_list', self._get_attr(issue, 'synonyms', [])) or []
            keys.update(str(s).upper() for s in synonyms)
            for key in keys:
                if key:
                    issue_index[key] = issue
        norms = []
        for stance in stance_list or []:
            issue_symbol = self._stance_issue(stance)
            issue = issue_index.get(issue_symbol)
            norm = self._get_attr(issue, 'norm', None) if issue else None
            if not norm or not self._stances_match(stance, norm):
                return []
            norms.append(norm)

        # LISP parity: `check-norms` returns `(remove-duplicates norms)` and
        # preserves first-occurrence order. Do NOT re-sort - downstream
        # `compare-stances` walks the lists head-to-head and is sensitive to
        # input order (different first-stance importance can flip MI-norm).
        deduped = []
        seen = set()
        for norm in norms:
            key = repr(norm)
            if key not in seen:
                seen.add(key)
                deduped.append(norm)
        return deduped

    def _update_decision_metrics(self, decision):
        # LISP parity (`update-decision-metrics` in lisp/pol/decision.lisp):
        # the function reads `decision-for-stances` / `decision-agn-stances`
        # AS-IS without re-sorting them.  match-stances-for/agn already
        # returned msort'd lists, and our `_lisp_msort` is anti-stable on
        # equal keys (string< returns NIL for equal sort-keys, so smerge
        # picks from the second list).  Re-sorting here would scramble that
        # ordering and flip MI-group/MI-stance ties (e.g. MEMBER.1024 /
        # BILL.1642).  Likewise `for-bnorms` / `agn-bnorms` use raw
        # `bill-stance-for` / `bill-stance-agn`, with no sort.
        member = decision.member
        fors = list(getattr(decision, 'for_stances', []) or [])
        agns = list(getattr(decision, 'agn_stances', []) or [])

        decision.number_for = len(fors)
        decision.number_agn = len(agns)

        bill = decision.bill
        bill_for = list(self._get_attr(bill, 'stance_for', []) or [])
        bill_agn = list(self._get_attr(bill, 'stance_agn', []) or [])

        decision.for_bnorms = self._check_norms(bill_for)
        decision.agn_bnorms = self._check_norms(bill_agn)
        decision.for_norms = self._check_norms(fors)
        decision.agn_norms = self._check_norms(agns)

        decision.group_for = self._collect_source_type(fors, 'GROUP')
        decision.group_agn = self._collect_source_type(agns, 'GROUP')

        decision.split_group = [
            stance for stance in decision.group_for
            if any(stance is other for other in decision.group_agn)
        ]

        decision.split_record = bool(self._collect_source_type(fors, 'BILL') and self._collect_source_type(agns, 'BILL'))
        decision.split_credo = bool(self._collect_source_type(fors, 'MEMBER') and self._collect_source_type(agns, 'MEMBER'))

        decision.MI_stance = self._compare_stances(fors, agns, member=member)
        decision.MI_group = self._compare_stances(decision.group_for, decision.group_agn, member=member)
        decision.MI_credo = self._compare_stances(self._collect_source_type(fors, 'MEMBER'), self._collect_source_type(agns, 'MEMBER'), member=member)
        decision.MI_record = self._compare_stances(self._collect_source_type(fors, 'BILL'), self._collect_source_type(agns, 'BILL'), member=member)
        decision.MI_norm = self._compare_stances(decision.for_norms, decision.agn_norms, member=member)

        decision.for_stances = fors
        decision.agn_stances = agns

    # --- Top-Level ---

    def vote(self, member_id, bill_id, verbose=True, audience=None):
        """
        Simulates a single vote decision.
        Corresponds to (defun vote).
        """
        db_members = self.manager.databases.get('MEMBERS')
        db_bills = self.manager.databases.get('BILLS')

        if not db_members or not db_bills:
            if verbose: print("Error: Databases not loaded.")
            return None

        # Resolve Objects
        member = next((m for m in db_members.all_items if self._get_attr(m, 'symbol') == member_id), None)
        bill = next((b for b in db_bills.all_items if self._get_attr(b, 'symbol') == bill_id), None)

        if not member or not bill:
            if verbose: print(f"Error: Could not resolve Member '{member_id}' or Bill '{bill_id}'.")
            return None

        if verbose: print(f"\n[{member_id} voting on {bill_id}]", end=" ")
        else: print(".", end=""); sys.stdout.flush()

        decision = Decision(member=member, bill=bill)
        decision.manager = self.manager
        decision._manager = self.manager

        # 1. Initialize and gather stances
        self._initialize_decision(decision, verbose)

        # 2. Update decision metrics before applying strategies (Lisp parity)
        self._update_decision_metrics(decision)

        # 3. Apply cognitive strategies to reach a result
        self._apply_decision_strategies(decision, verbose)

        # 4. Compare with real-world record (using analyzer if available)
        # Assuming VOTEAnalyzer is imported or manager handles it.
        # We'll safely delegate this to the analyzer later, but we stub it here.
        if hasattr(self.manager, 'analyzer'):
            self.manager.analyzer.compare_with_real_vote(decision)

        # 5. Save to Database
        self._generate_explanation(decision, audience=audience)
        self._update_decision_dbase(decision, verbose)

        if verbose:
            strat_name = self._get_attr(decision.strategy, 'name', 'None') if decision.strategy else 'No Decision'
            print(f"-> Result: {decision.result} via {strat_name}")
            if decision.explanation:
                print("Explanation:")
                print(decision.explanation)

        return decision

    def vote_all(self, target_id=None, verbose=False, audience=None):
        """
        Batch processing. Votes on all bills, or a specific cross-section.
        Corresponds to (defun vote-all).
        """
        db_members = self.manager.databases.get('MEMBERS')
        db_bills = self.manager.databases.get('BILLS')

        if not db_members or not db_bills: return

        members_to_process = db_members.all_items
        bills_to_process = db_bills.all_items

        # If a specific target is provided, filter the lists
        if target_id:
            is_member = any(self._get_attr(m, 'symbol') == target_id for m in members_to_process)
            is_bill = any(self._get_attr(b, 'symbol') == target_id for b in bills_to_process)
            
            if is_member:
                members_to_process = [m for m in members_to_process if self._get_attr(m, 'symbol') == target_id]
            elif is_bill:
                bills_to_process = [b for b in bills_to_process if self._get_attr(b, 'symbol') == target_id]

        print(f"\nInitiating batch vote simulation for {len(members_to_process)} members on {len(bills_to_process)} bills...")

        for bill in bills_to_process:
            bill_sym = self._get_attr(bill, 'symbol')
            if not verbose: print(f"\n{bill_sym}: ", end="")
            
            for member in members_to_process:
                mem_sym = self._get_attr(member, 'symbol')
                self.vote(mem_sym, bill_sym, verbose=verbose, audience=audience)
        
        print("\nBatch complete.")

    # --- Initialization & Inference ---

    def _initialize_decision(self, decision, verbose):
        """
        Gathers the implications of the bill and the stances of the member.
        Corresponds to (defun initialize-decision) and (infer-rel-stances).
        """
        # Lisp parity: if no cached voting stances exist, extract them from member.votes.
        if not self._get_attr(decision.member, 'stances', []):
            setattr(decision.member, 'stances', self._extract_voting_stances(decision.member))

        self._infer_rel_stances(decision.member)
        
        if verbose: print("\n  Analyzing alternative positions...")

        decision.for_stances = self._match_stances_for_agn(decision, 'FOR', verbose)
        decision.agn_stances = self._match_stances_for_agn(decision, 'AGN', verbose)

    def _extract_voting_stances(self, member):
        """
        Python equivalent of Lisp's extract-voting-stances.
        For each vote [bill-id, FOR/AGN], include stance_for/stance_agn from that bill.
        """
        votes = self._get_attr(member, 'votes', []) or []
        all_stances = []
        for vote in votes:
            all_stances.extend(self._extract_vote_stances(vote))
        return all_stances

    def _extract_vote_stances(self, vote):
        if not isinstance(vote, (list, tuple)) or len(vote) < 2:
            return []

        bill_id = vote[0]
        side = str(vote[1]).strip().upper()
        bill_node = self._resolve_bill_node_for_vote(bill_id)
        if not bill_node:
            return []

        if side in {'FOR', 'PRO', 'Y', 'YES', 'YEA', 'T', 'F', 'FO'}:
            return list(self._get_attr(bill_node, 'stance_for', []) or [])
        if side in {'AGN', 'CON', 'A', 'AG', 'N', 'NO', 'NAY'}:
            return list(self._get_attr(bill_node, 'stance_agn', []) or [])
        return []

    def _resolve_bill_node_for_vote(self, bill_id):
        db_bills = self.manager.databases.get('BILLS')
        if not db_bills:
            return None

        target = str(bill_id).upper()
        for bill in db_bills.all_items:
            symbol = str(self._get_attr(bill, 'symbol', '')).upper()
            name = str(self._get_attr(bill, 'name', '')).upper()
            bnumber = str(self._get_attr(bill, 'bnumber', '')).upper()
            synonyms = [str(v).upper() for v in (self._get_attr(bill, 'synonyms_list', self._get_attr(bill, 'synonyms', [])) or [])]
            if target in {symbol, name, bnumber} or target in synonyms:
                return bill

        return None

    def _match_stances_for_agn(self, decision, side, verbose):
        """
        Finds overlapping issues between what the bill implies and what the member believes.
        Corresponds to (defun match-stances-for/agn).
        """
        member = decision.member
        bill = decision.bill

        # Get the implications of the bill
        bill_stances = self._get_attr(bill, 'stance_for' if side == 'FOR' else 'stance_agn', [])
        
        # Get the member's core beliefs.  LISP `match-stances`
        # (lisp/pol/cg.lisp line 166) iterates over
        # `(append (member-credo) (member-stances) (member-pro-rel-stances))`.
        # The append order matters because msort is stable on equal sort
        # keys, so the order of equally-important matches flows into
        # for_stances/agn_stances and changes how compare-stances picks the
        # winning side on ties.
        mem_credo = self._get_attr(member, 'credo', [])
        mem_stances = self._get_attr(member, 'stances', [])
        mem_rel = self._get_attr(member, 'pro_rel_stances', [])

        all_member_beliefs = (mem_credo or []) + (mem_stances or []) + (mem_rel or [])
        matches = []

        for b_stance in bill_stances:
            # Basic intersection check (assuming stances are strings or lists of keywords)
            # In Lisp this was (match? stance-id mem-stance)
            for m_belief in all_member_beliefs:
                if self._stances_match(b_stance, m_belief):
                    matches.append(m_belief)
        
        matches = self._remove_old_votes(matches, bill)
        matches = self._sort_stances(matches, member=member)

        if verbose and matches:
            print(f"    Stances {side}: {matches}")

        return matches

    def _stances_match(self, stance_a, stance_b):
        """
        A placeholder for Lisp's (match? a b).
        Checks if two stance representations intersect or align.
        """
        def parse_stance(stance):
            if isinstance(stance, (list, tuple)) and len(stance) >= 2:
                issue = str(stance[0]).upper()
                side = str(stance[1]).upper()
                side = {'FOR': 'PRO', 'AGN': 'CON'}.get(side, side)
                return issue, side

            text = str(stance).upper()
            tokens = re.findall(r"[A-Z0-9\-\.]+", text)
            side = None
            for token in tokens:
                if token in {'PRO', 'CON', 'FOR', 'AGN'}:
                    side = {'FOR': 'PRO', 'AGN': 'CON'}.get(token, token)
                    break
            issue = tokens[0] if tokens else text
            return issue, side

        issue_a, side_a = parse_stance(stance_a)
        issue_b, side_b = parse_stance(stance_b)

        if not self._issues_match(issue_a, issue_b):
            return False
        if side_a and side_b:
            return side_a == side_b
        return True

    def _infer_rel_stances(self, member):
        """
        Python equivalent of Lisp's infer-member-rel-stances/get-relations-stances.
        Populates member.pro_rel_stances and member.con_rel_stances from member.relations + group stances.
        """
        if not member:
            return

        existing_pro = self._get_attr(member, 'pro_rel_stances', []) or []
        if existing_pro:
            return

        relations = self._get_attr(member, 'relations', []) or []
        if not relations:
            setattr(member, 'pro_rel_stances', [])
            setattr(member, 'con_rel_stances', [])
            return

        groups_db = self.manager.databases.get('GROUPS')
        group_items = groups_db.all_items if groups_db else []

        # Build lookup by symbol, name, and synonyms (e.g., ADA, ACLU, GOP)
        group_index = {}
        for group in group_items:
            symbol = self._get_attr(group, 'symbol')
            name = self._get_attr(group, 'name')
            synonyms = self._get_attr(group, 'synonyms_list', self._get_attr(group, 'synonyms', [])) or []

            if symbol:
                group_index[str(symbol).upper()] = group
            if name:
                group_index[str(name).upper()] = group
            for synonym in synonyms:
                group_index[str(synonym).upper()] = group

        pro_rel_stances = []
        con_rel_stances = []

        for relation in relations:
            if isinstance(relation, dict):
                rel_target = relation.get('target') or relation.get('group')
                rel_side = relation.get('side')
            elif isinstance(relation, (list, tuple)):
                rel_target = relation[0] if len(relation) > 0 else None
                rel_side = relation[1] if len(relation) > 1 else None
            else:
                rel_target = self._get_attr(relation, 'target', self._get_attr(relation, 'group'))
                rel_side = self._get_attr(relation, 'side')

            if not rel_target:
                continue

            group = group_index.get(str(rel_target).upper())
            if not group:
                continue

            group_stances = self._get_attr(group, 'stances', []) or []
            side = str(rel_side or '').upper()
            if side in {'PRO', 'FOR'}:
                pro_rel_stances.extend(group_stances)
            else:
                con_rel_stances.extend(group_stances)

        setattr(member, 'pro_rel_stances', list(pro_rel_stances))
        setattr(member, 'con_rel_stances', list(con_rel_stances))

    # --- Cognitive Strategies ---

    def _apply_decision_strategies(self, decision, verbose):
        """
        Iterates through the strategies database and applies the first one that fits.
        Corresponds to (defun apply-decision-strategies) and (apply-strats).
        """
        if verbose: print("  Applying decision strategies...")
        
        db_strats = self.manager.databases.get('STRATEGIES')
        if not db_strats or not db_strats.all_items:
            return

        ordered_strats = self._order_strategies_lisp(db_strats.all_items)

        for strat in ordered_strats:
            strat_name = self._get_attr(strat, 'name')
            test_code_name = self._get_attr(strat, 'test_code')
            test_key = self._normalize_test_code(test_code_name)
            protocol_name = self._get_attr(strat, 'protocol')

            if verbose: print(f"    Trying strategy: {strat_name}...", end=" ")

            if test_key == 'deeper_analysis':
                if self._apply_deeper_analysis(decision, ordered_strats, verbose):
                    if verbose: print("success.")
                    break
                if verbose: print("failed.")
                continue

            if run_test(test_code_name, decision, strat):
                if verbose: print("success.")
                decision.strategy = strat

                run_protocol(protocol_name, decision)

                if decision.result is None:
                    protocol_func = getattr(self, f"protocol_{protocol_name}", None) if protocol_name else None
                    if protocol_func:
                        protocol_func(decision)
                
                # Group the reasons for cleaner output
                decision.reason = self._group_reasons(decision.reason)
                decision.downside = self._group_reasons(decision.downside)
                break 
            else:
                if verbose: print("failed.")

    def _group_reasons(self, stance_list):
        """
        Groups similar stances together.
        Corresponds to (defun group-reasons).
        """
        remaining = list(stance_list or [])
        grouped = []
        while remaining:
            head = remaining[0]
            cluster = [s for s in remaining if self._stances_match(head, s)]
            grouped.append(cluster)
            remaining = [s for s in remaining if not self._stances_match(head, s)]
        return grouped

    def _update_decision_dbase(self, decision, verbose):
        """Saves the result to the DECISIONS database."""
        db_decisions = self.manager.databases.get('DECISIONS')
        if not db_decisions:
            from db.database import Database
            db_decisions = Database('DECISIONS')
            self.manager.databases['DECISIONS'] = db_decisions
            
        db_decisions.insert_item(decision)

    def _generate_explanation(self, decision, audience=None):
        decision.explanation = generate_decision_explanation(decision, audience=audience)
        decision.explanation_audience = audience

    # =====================================================================
    # Strategy Logic Stubs 
    # (These replace the Lisp functions evaluated by name)
    # =====================================================================

    def test_popular_support(self, decision, strat):
        """Stub for testing if Popular Support applies."""
        return len(decision.for_stances) > len(decision.agn_stances)

    def protocol_vote_for(self, decision):
        """Stub for standard protocol."""
        decision.result = 'FOR'
        decision.reason = decision.for_stances
        decision.downside = decision.agn_stances