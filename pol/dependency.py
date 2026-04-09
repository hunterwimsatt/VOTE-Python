import sys

class DecisionDependencyTracker:
    """
    Python translation of the (defclass dd) and related dependency logic.
    Tracks database updates and flags generated decisions that need re-evaluation.
    """
    def __init__(self, manager):
        self.manager = manager
        
        self.updates = []               # slot + item pairs that changed
        self.old_updates = []           # processed updates
        self.decisions_to_recheck = []  # decisions affected by updates
        self.old_decisions = []         # previously rechecked decisions
        self.changed_strategy = []      # pairs of (old_dec, new_dec)
        self.changed_result = []        # pairs of (old_dec, new_dec)

        # Fields that trigger a dependency check
        self.dependency_slots = [
            'pro_stances', 'con_stances', 'norm',            # Issue
            'stance_for', 'stance_agn', 'importance',        # Bill
            'credo', 'votes', 'relations', 'stance_sort_key',# Member
            'stances'                                        # Group
        ]

    def _get_attr(self, obj, attr_name, default=None):
        if isinstance(obj, dict): return obj.get(attr_name, default)
        return getattr(obj, attr_name, default)

    # --- Update Tracking ---

    def push_update(self, item, slot):
        """
        Intercepts changes in the database.
        Corresponds to the modified (defun push-update) in dd.lisp.
        """
        if slot in self.dependency_slots:
            self.updates.append((slot, item))

    def process_updates(self):
        """
        Iterates through recent updates to see what decisions they impact.
        Corresponds to (defun process-dd-updates).
        """
        db_decisions = self.manager.databases.get('DECISIONS')
        if not db_decisions or not db_decisions.all_items:
            print("No decisions to check dependencies against.")
            return

        if not self.updates:
            print("No data dependency updates.")
            return

        print("Checking decision implications of updates...")
        for update in self.updates:
            slot, item = update
            for decision in db_decisions.all_items:
                self.check_one_decision(decision, slot, item)
        
        self.old_updates.extend(self.updates)
        self.updates = []
        
        self.print_results()

    def check_one_decision(self, decision, slot, item):
        """
        Determines if a specific change invalidates this decision.
        Corresponds to (defun check-one-decision).
        """
        affected = False
        item_id = self._get_attr(item, 'symbol', self._get_attr(item, 'name'))

        # Check Issue dependencies
        if slot in ['pro_stances', 'con_stances', 'norm']:
            # Simplified logic for issue propagation
            affected = True 

        # Check Bill dependencies
        elif slot in ['stance_for', 'stance_agn', 'importance']:
            bill = self._get_attr(decision, 'bill')
            if item_id == self._get_attr(bill, 'symbol', self._get_attr(bill, 'name')):
                affected = True

        # Check Member dependencies
        elif slot in ['credo', 'votes', 'relations', 'stance_sort_key']:
            mem = self._get_attr(decision, 'member')
            if item_id == self._get_attr(mem, 'symbol', self._get_attr(mem, 'name')):
                affected = True

        # Check Group dependencies
        elif slot == 'stances':
            # Simplified: assumes if a group changes, any decision by a member might be affected
            affected = True

        if affected and decision not in self.decisions_to_recheck:
            self.decisions_to_recheck.append(decision)

    # --- Re-evaluation ---

    def process_decisions(self, simulator):
        """
        Takes the flagged decisions and re-runs them through the VOTE simulator.
        Corresponds to (defun process-dd-decisions).
        """
        if not self.decisions_to_recheck:
            return

        print(f"Reprocessing {len(self.decisions_to_recheck)} affected decisions...")
        
        for old_dec in self.decisions_to_recheck:
            self._process_one_decision(old_dec, simulator)
            
        self.old_decisions.extend(self.decisions_to_recheck)
        self.decisions_to_recheck = []
        print("Dependency re-evaluation complete.")

    def _process_one_decision(self, old_dec, simulator):
        """
        Re-runs a single vote and logs if the result or strategy shifted.
        Corresponds to (defun process-one-dd-decision).
        """
        mem = self._get_attr(old_dec, 'member')
        bill = self._get_attr(old_dec, 'bill')

        # 1. Sanitize the member (clear cached inferred stances)
        self._sanitize_member(mem)

        mem_id = self._get_attr(mem, 'symbol', self._get_attr(mem, 'name'))
        bill_id = self._get_attr(bill, 'symbol', self._get_attr(bill, 'name'))

        # 2. Re-run the vote silently
        new_dec = simulator.vote(mem_id, bill_id, verbose=False)

        if not new_dec: return

        # 3. Compare Results
        old_result = self._get_attr(old_dec, 'result')
        new_result = self._get_attr(new_dec, 'result')
        
        old_strat_sym = self._get_attr(self._get_attr(old_dec, 'strategy'), 'symbol')
        new_strat_sym = self._get_attr(self._get_attr(new_dec, 'strategy'), 'symbol')

        if old_result != new_result:
            print(f"  [Changed Result] {mem_id} on {bill_id}: {old_result} -> {new_result}")
            self.changed_result.append((old_dec, new_dec))
        elif old_strat_sym != new_strat_sym:
            print(f"  [Changed Strategy] {mem_id} on {bill_id}: {old_strat_sym} -> {new_strat_sym}")
            self.changed_strategy.append((old_dec, new_dec))

    def _sanitize_member(self, member):
        """
        Clears inferred stances so they are recalculated from scratch.
        Corresponds to (defun sanitize-member).
        """
        if isinstance(member, dict):
            member['pro_rel_stances'] = []
            member['con_rel_stances'] = []
            member['stances'] = []
        else:
            if hasattr(member, 'pro_rel_stances'): member.pro_rel_stances = []
            if hasattr(member, 'con_rel_stances'): member.con_rel_stances = []
            if hasattr(member, 'stances'): member.stances = []

    def print_results(self):
        """
        Prints the list of decisions flagged for recheck.
        Corresponds to (defun print-dd-results).
        """
        if self.decisions_to_recheck:
            print("\nVotes that may be affected by changes:")
            for dec in self.decisions_to_recheck:
                bill_id = self._get_attr(self._get_attr(dec, 'bill'), 'bnumber', 'UNK')
                mem_name = self._get_attr(self._get_attr(dec, 'member'), 'name', 'UNK')
                print(f"  {bill_id:<10} {mem_name}")