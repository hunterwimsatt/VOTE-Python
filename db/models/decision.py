class Decision:
    """
    Python translation of (defclass decision).
    A comprehensive ledger recording the rationale, metrics, and conflicts 
    underlying a simulated vote.
    """
    def __init__(self, **kwargs):
        # --- Base Record Fields ---
        self.symbol = kwargs.get('symbol')
        self.status = kwargs.get('status', 'Active')
        self.index = kwargs.get('index', 0)
        self.current_flag = False
        
        # --- Core Identifiers ---
        self.isa_depth = kwargs.get('isa_depth', '')
        self.sort_key = kwargs.get('sort_key', '')
        self.bill = kwargs.get('bill')
        self.member = kwargs.get('member')
        
        # --- Stances & Implications ---
        self.for_stances = kwargs.get('for_stances', [])
        self.agn_stances = kwargs.get('agn_stances', [])
        self.neg_for_stances = kwargs.get('neg_for_stances', [])
        self.neg_agn_stances = kwargs.get('neg_agn_stances', [])
        self.con_rel_for_stances = kwargs.get('con_rel_for_stances', [])
        self.con_rel_agn_stances = kwargs.get('con_rel_agn_stances', [])
        
        # --- Decision Metrics (populated by update_metrics) ---
        self.no_update = kwargs.get('no_update', True)
        self.number_for = kwargs.get('number_for', 0)
        self.number_agn = kwargs.get('number_agn', 0)
        
        self.group_for = kwargs.get('group_for', [])
        self.group_agn = kwargs.get('group_agn', [])
        
        self.for_norms = kwargs.get('for_norms', [])
        self.agn_norms = kwargs.get('agn_norms', [])
        self.for_bnorms = kwargs.get('for_bnorms', [])
        self.agn_bnorms = kwargs.get('agn_bnorms', [])
        
        self.split_group = kwargs.get('split_group', [])
        self.split_record = kwargs.get('split_record', False)
        self.split_credo = kwargs.get('split_credo', False)
        
        # --- Most Important (MI) Factors ---
        self.MI_stance = kwargs.get('MI_stance') # [Side, [Stances]]
        self.MI_group = kwargs.get('MI_group')
        self.MI_credo = kwargs.get('MI_credo')
        self.MI_record = kwargs.get('MI_record')
        self.MI_norm = kwargs.get('MI_norm')
        
        # --- Result Data ---
        self.strategy = kwargs.get('strategy')
        self.result = kwargs.get('result')       # 'FOR' or 'AGN'
        self.reason = kwargs.get('reason', [])
        self.downside = kwargs.get('downside', [])
        self.downside_record = kwargs.get('downside_record', [])
        self.deeper_analysis = kwargs.get('deeper_analysis', False)
        self.real_vote = kwargs.get('real_vote')
        self.score = kwargs.get('score')
        self.explanation = kwargs.get('explanation', '')
        self.explanation_audience = kwargs.get('explanation_audience')

    @property
    def id(self):
        return self.symbol

    # --- Display Methods ---

    def print_header(self):
        """Corresponds to (defmethod print-header)."""
        stat_char = " " if self.status in ['Active', 'Open'] else str(self.status)[0]
        cur_mark = "*" if self.current_flag else " "
        
        bill_num = getattr(self.bill, 'bnumber', 'UNK') if self.bill else 'UNK'
        mem_name = getattr(self.member, 'name', 'UNK') if self.member else 'UNK'
        party = getattr(self.member, 'party', '') if self.member else ''
        district = getattr(self.member, 'district', '') if self.member else ''
        strat_name = getattr(self.strategy, 'name', '') if self.strategy else ''
        
        score_mark = self.score if self.score else " "
        da_mark = "D" if self.deeper_analysis else " "

        return (f"{stat_char}{cur_mark} {self.index:<4} "
                f"{self.result:<5} {bill_num:<8} {mem_name:<15} {party:<3} "
                f"{score_mark}:{district:<5} {da_mark} {strat_name}")

    def pretty_print(self):
        """Corresponds to (defmethod pretty-print)."""
        print(f"\n--- Decision @{id(self)} ---")
        print(f"Member:   {getattr(self.member, 'name', 'Unknown')}")
        print(f"Bill:     {getattr(self.bill, 'name', getattr(self.bill, 'bnumber', 'Unknown'))}")
        if self.result:
            print(f"Result:   {self.result} (via {getattr(self.strategy, 'name', 'Unknown')})")
            print(f"Score:    {self.score} (Real vote: {self.real_vote})")
            if self.reason:
                print(f"Reasons:  {self.reason}")
            if self.downside:
                print(f"Downside: {self.downside}")
            if self.explanation:
                print("Explanation:")
                print(self.explanation)
        else:
            print("Status:   No decision reached yet.")
        print("-" * 25)

    # --- Metrics Updaters (Translating update-decision-metrics) ---

    def update_metrics(self, manager):
        """
        Calculates all the derived metrics, conflict flags, and Most Important factors.
        Corresponds to (defun update-decision-metrics).
        """
        self.number_for = len(self.for_stances)
        self.number_agn = len(self.agn_stances)

        # Check norms against the bill's implications
        bill_stance_for = getattr(self.bill, 'stance_for', []) if self.bill else []
        bill_stance_agn = getattr(self.bill, 'stance_agn', []) if self.bill else []
        
        self.for_bnorms = self._check_norms(bill_stance_for, manager)
        self.agn_bnorms = self._check_norms(bill_stance_agn, manager)

        # Check norms against the member's matched stances
        self.for_norms = self._check_norms(self.for_stances, manager)
        self.agn_norms = self._check_norms(self.agn_stances, manager)

        # Categorize stance origins
        self.group_for = self._collect_source_type(self.for_stances, 'group')
        self.group_agn = self._collect_source_type(self.agn_stances, 'group')
        
        self.split_group = list(set(self.group_for) & set(self.group_agn))
        self.split_record = bool(self._collect_source_type(self.for_stances, 'bill') and 
                                 self._collect_source_type(self.agn_stances, 'bill'))
        self.split_credo = bool(self._collect_source_type(self.for_stances, 'member') and 
                                self._collect_source_type(self.agn_stances, 'member'))

        self._update_MI_stances()
        self.no_update = False

    def _collect_source_type(self, stances, db_name):
        """Helper to find stances originating from a specific entity (group, bill, member)."""
        return [s for s in stances if getattr(s, 'source_db', '').lower() == db_name.lower()]

    def _update_MI_stances(self):
        """Calculates Most Important (MI) indicators. Corresponds to (update-MI-stances)."""
        self.MI_stance = self._MI_stance()
        self.MI_group = self._MI_stance('group')
        self.MI_credo = self._MI_stance('member')
        self.MI_record = self._MI_stance('bill')
        self.MI_norm = self._compare_stances(self.for_norms, self.agn_norms)

    def _MI_stance(self, db_type=None):
        """Corresponds to (defun MI-stance)."""
        fors = self.for_stances
        agns = self.agn_stances
        if db_type:
            fors = self._collect_source_type(fors, db_type)
            agns = self._collect_source_type(agns, db_type)
        return self._compare_stances(fors, agns)

    def _compare_stances(self, fors, agns):
        """
        Determines which side has the higher priority stances.
        Corresponds to (defun compare-stances).
        Returns a tuple: ('FOR' or 'AGN', [list of filtered stances])
        """
        if not fors and not agns: return None
        if not fors: return ('AGN', self._remove_less_important(agns))
        if not agns: return ('FOR', self._remove_less_important(fors))

        # Compare the top stance of both lists
        # We assume lists are pre-sorted by importance (A > B > C)
        imp_for = getattr(fors[0], 'importance', 'C')
        imp_agn = getattr(agns[0], 'importance', 'C')

        if imp_for < imp_agn: # In grades, 'A' < 'B' string-wise, meaning 'A' is better
            return ('FOR', self._remove_less_important(fors))
        elif imp_for > imp_agn:
            return ('AGN', self._remove_less_important(agns))
        else:
            # If tied, recursively check the next ones down the list
            return self._compare_stances(fors[1:], agns[1:])

    def _remove_less_important(self, stances):
        """
        Takes a sorted list and drops anything less important than the first item.
        Corresponds to (defun remove-less-important).
        """
        if not stances: return []
        top_imp = getattr(stances[0], 'importance', 'C')
        return [s for s in stances if getattr(s, 'importance', 'C') <= top_imp]

    def _check_norms(self, stances, manager):
        """
        Checks if stances match the prevailing 'norm' of the issue.
        Corresponds to (defun check-norms) and (normative-stance?).
        """
        if not stances: return []
        
        valid_norms = []
        db_issues = manager.databases.get('ISSUES')
        if not db_issues: return []

        for stance in stances:
            issue_sym = getattr(stance, 'issue', None)
            issue_obj = next((i for i in db_issues.all_items if getattr(i, 'symbol') == issue_sym), None)
            
            if issue_obj:
                norm = getattr(issue_obj, 'norm', None)
                # If the stance matches the issue's norm, it's a normative stance
                if norm and str(norm).lower() in str(stance).lower():
                    valid_norms.append(stance)
                    
        # Remove duplicates
        return list(set(valid_norms))

    @classmethod
    def table_index_fields(cls):
        return ['bill', 'member', 'strategy']