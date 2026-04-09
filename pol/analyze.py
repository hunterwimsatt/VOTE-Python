import sys

class VOTEAnalyzer:
    """
    Analytics and reporting module for the VOTE system.
    Translates logic from pol/anal2.lisp, pol/anal3.lisp, and analyze.lisp.
    Evaluates generated decisions against real-world voting records.
    """
    def __init__(self, manager):
        self.manager = manager
        
        # Stat containers replacing Lisp's property lists (get/setf)
        self.bill_stats = {}
        self.member_stats = {}
        self.strat_stats = {}
        self.totals = {'FOR+': 0, 'AGN+': 0, 'FOR-': 0, 'AGN-': 0}
        
        self.aggregate_total = {'RIGHT': 0, 'WRONG': 0, 'NA': 0}

    # --- Utility Helpers ---

    def _init_stats_record(self):
        """Returns a blank stats dictionary for a new record."""
        return {'FOR+': 0, 'AGN+': 0, 'FOR-': 0, 'AGN-': 0}

    def _get_attr(self, obj, attr_name, default=None):
        """Helper to get attributes from either an object or a dictionary."""
        if isinstance(obj, dict):
            return obj.get(attr_name, default)
        return getattr(obj, attr_name, default)

    def _percentage(self, a, b):
        """Corresponds to (defun percentage)."""
        if b == 0: return 0
        return int((a / b) * 100)

    # --- Core Scoring Logic (from analyze.lisp) ---

    def compare_with_real_vote(self, decision):
        """
        Sets the real vote and evaluates the score (+, -, or ?).
        Corresponds to (defun compare-with-real-vote).
        """
        real_vote = self.set_real_vote(decision)
        if real_vote:
            return self.set_score(decision)
        return 'not-a-test-vote'

    def set_real_vote(self, decision):
        """
        Looks up the member's actual vote on the bill in question.
        Corresponds to (defun set-real-vote) and (find-real-vote).
        """
        mem_id = self._get_attr(decision, 'member')
        bill_id = self._get_attr(decision, 'bill')
        
        if not mem_id or not bill_id: return None

        # Resolve IDs if they are objects
        mem_symbol = self._get_attr(mem_id, 'symbol', mem_id)
        bill_symbol = self._get_attr(bill_id, 'symbol', bill_id)

        # Get Member object to read their 'votes'
        db_members = self.manager.databases.get('MEMBERS')
        if not db_members: return None
        
        member = next((m for m in db_members.all_items if self._get_attr(m, 'symbol') == mem_symbol), None)
        if not member: return None

        votes = self._get_attr(member, 'votes', [])
        
        # We need to check the bill's synonyms (e.g. X3 might be a synonym for a specific bill)
        db_bills = self.manager.databases.get('BILLS')
        bill_names = [bill_symbol]
        if db_bills:
            bill_obj = next((b for b in db_bills.all_items if self._get_attr(b, 'symbol') == bill_symbol), None)
            if bill_obj:
                if hasattr(bill_obj, 'get_synonyms'):
                    synonyms = bill_obj.get_synonyms() or []
                else:
                    synonyms = self._get_attr(bill_obj, 'synonyms', self._get_attr(bill_obj, 'synonyms_list', []))
                bill_names.extend(synonyms)

        # Search the member's voting record
        for vote_record in votes:
            # vote_record is expected to be [BILL_NAME, VOTE_RESULT]
            if len(vote_record) >= 2 and vote_record[0] in bill_names:
                real_vote = str(vote_record[1]).upper()
                if isinstance(decision, dict):
                    decision['real_vote'] = real_vote
                else:
                    decision.real_vote = real_vote
                return real_vote
                
        return None

    def set_score(self, decision):
        """
        Assigns a + or - if the predicted result matches the real vote.
        Corresponds to (defun set-score).
        """
        result = str(self._get_attr(decision, 'result')).upper()
        real_vote = str(self._get_attr(decision, 'real_vote')).upper()

        if not real_vote: return None

        if result == real_vote:
            score = '+'
        elif real_vote in ['FOR', 'AGN']:
            score = '-'
        else:
            score = '?'

        if isinstance(decision, dict):
            decision['score'] = score
        else:
            decision.score = score
            
        return score

    # --- Tallying & Printing (from analyze.lisp & anal3.lisp) ---

    def print_scores(self, correct_for, correct_agn, wrong_for, wrong_agn):
        """
        Prints the standard summary table for a tally.
        Corresponds to (defun print-scores).
        """
        correct = correct_for + correct_agn
        wrong = wrong_for + wrong_agn
        total = correct + wrong

        print(f"{'':<30}For{'':<5}Agn")
        print(f"Correct:       {correct} ({self._percentage(correct, total)}%){'':<13}{correct_for:<8}{correct_agn}")
        print(f"Wrong:         {wrong} ({self._percentage(wrong, total)}%){'':<13}{wrong_for:<8}{wrong_agn}")
        print(f"Total:         {total}\n")

    def tally_scores(self):
        """
        Counts total right/wrong for all decisions in the database.
        Corresponds to (defun tally-scores).
        """
        db_decisions = self.manager.databases.get('DECISIONS')
        if not db_decisions: return

        cf, ca, wf, wa = 0, 0, 0, 0

        for dec in db_decisions.all_items:
            score = self._get_attr(dec, 'score')
            result = str(self._get_attr(dec, 'result')).upper()
            
            if score == '+':
                if result == 'FOR': cf += 1
                elif result == 'AGN': ca += 1
            elif score == '-':
                if result == 'FOR': wf += 1
                elif result == 'AGN': wa += 1

        print("--- Overall Score Totals ---")
        self.print_scores(cf, ca, wf, wa)

    def tally_da_scores(self):
        """
        Counts total right/wrong ONLY for Deeper Analysis decisions.
        Corresponds to (defun tally-da-scores).
        """
        db_decisions = self.manager.databases.get('DECISIONS')
        if not db_decisions: return

        cf, ca, wf, wa = 0, 0, 0, 0

        for dec in db_decisions.all_items:
            if self._get_attr(dec, 'deeper_analysis'):
                score = self._get_attr(dec, 'score')
                result = str(self._get_attr(dec, 'result')).upper()
                
                if score == '+':
                    if result == 'FOR': cf += 1
                    elif result == 'AGN': ca += 1
                elif score == '-':
                    if result == 'FOR': wf += 1
                    elif result == 'AGN': wa += 1

        print("\n--- Deeper Analysis Score Totals ---")
        self.print_scores(cf, ca, wf, wa)

    def tally_party(self, party):
        """
        Calculates and prints decision accuracy for a specific political party.
        Corresponds to (defun tally-party).
        """
        db_decisions = self.manager.databases.get('DECISIONS')
        if not db_decisions: return

        cf, ca, wf, wa = 0, 0, 0, 0

        db_members = self.manager.databases.get('MEMBERS')

        for dec in db_decisions.all_items:
            mem_symbol = self._get_attr(self._get_attr(dec, 'member'), 'symbol', self._get_attr(dec, 'member'))
            
            # Lookup the member to get their party
            member_obj = next((m for m in db_members.all_items if self._get_attr(m, 'symbol') == mem_symbol), None) if db_members else None
            
            if member_obj and str(self._get_attr(member_obj, 'party')).upper() == str(party).upper():
                score = self._get_attr(dec, 'score')
                result = str(self._get_attr(dec, 'result')).upper()
                
                if score == '+':
                    if result == 'FOR': cf += 1
                    elif result == 'AGN': ca += 1
                elif score == '-':
                    if result == 'FOR': wf += 1
                    elif result == 'AGN': wa += 1

        print(f"\n--- Accuracy Tally for Party: {str(party).upper()} ---")
        self.print_scores(cf, ca, wf, wa)

    # --- Bill/Member/Strategy Analysis (from anal2.lisp) ---

    def analyze_scores(self, deep_only=False):
        """
        Calculates granular statistics for bills, members, and strategies.
        Corresponds to (defun analyze-scores).
        """
        db_decisions = self.manager.databases.get('DECISIONS')
        if not db_decisions or not db_decisions.all_items:
            print("No decisions available to analyze.")
            return

        decisions = db_decisions.all_items
        if deep_only:
            decisions = [d for d in decisions if self._get_attr(d, 'deeper_analysis')]

        print("\nProcessing decisions", end="")
        
        self.bill_stats = {}
        self.member_stats = {}
        self.strat_stats = {}
        self.totals = self._init_stats_record()

        for dec in decisions:
            # Ensure the decision has a real_vote and score calculated before analyzing
            self.compare_with_real_vote(dec)

            strat = self._get_attr(dec, 'strategy')
            side = str(self._get_attr(dec, 'result')).upper()
            score_val = self._get_attr(dec, 'score') 
            
            bill = self._get_attr(dec, 'bill')
            member = self._get_attr(dec, 'member')

            bill_id = self._get_attr(bill, 'symbol', bill) if bill else 'UNKNOWN_BILL'
            mem_id = self._get_attr(member, 'symbol', member) if member else 'UNKNOWN_MEMBER'
            strat_id = self._get_attr(strat, 'symbol', strat) if strat else 'UNKNOWN_STRAT'

            if score_val in ['+', '-']:
                stat_key = f"{side}{score_val}"
                
                if bill_id not in self.bill_stats: self.bill_stats[bill_id] = self._init_stats_record()
                if mem_id not in self.member_stats: self.member_stats[mem_id] = self._init_stats_record()
                if strat_id not in self.strat_stats: self.strat_stats[strat_id] = self._init_stats_record()

                self.bill_stats[bill_id][stat_key] += 1
                self.member_stats[mem_id][stat_key] += 1
                self.strat_stats[strat_id][stat_key] += 1
                self.totals[stat_key] += 1

            print(".", end="")
            sys.stdout.flush()
        
        print("\n")
        self.print_score_results()

    def _calc_right_wrong(self, stats_dict):
        """Returns: [Right%, Wrong%, FOR+, AGN+, FOR-, AGN-]"""
        for_plus = stats_dict.get('FOR+', 0)
        agn_plus = stats_dict.get('AGN+', 0)
        for_minus = stats_dict.get('FOR-', 0)
        agn_minus = stats_dict.get('AGN-', 0)

        right = for_plus + agn_plus
        wrong = for_minus + agn_minus
        total = right + wrong

        right_pct = round((right / total * 100) if total > 0 else 0, 1)
        wrong_pct = round((wrong / total * 100) if total > 0 else 0, 1)

        return [right_pct, wrong_pct, for_plus, agn_plus, for_minus, agn_minus]

    def _print_one_line_scores(self, title, data_list, indent=25):
        title_str = str(title).ljust(indent)
        data_str = "".join([f"{str(d):>8}" for d in data_list])
        print(f"{title_str}{data_str}")

    def get_predicted_outcome(self, bill_id):
        stats = self.bill_stats.get(bill_id, self._init_stats_record())
        fors = stats['FOR+'] + stats['FOR-']
        agns = stats['AGN+'] + stats['AGN-']
        factor = 1 
        return 'FOR' if fors >= (factor * agns) else 'AGN'

    def print_aggregate_scores(self):
        self._print_one_line_scores("Bills", ["FOR", "AGN", "DIF", "Pred", "Real", "Right/Wrong"])
        self.aggregate_total = {'RIGHT': 0, 'WRONG': 0, 'NA': 0}

        for bill_id in self.bill_stats.keys():
            real_outcome = self.get_real_outcome(bill_id)
            predicted_outcome = self.get_predicted_outcome(bill_id)

            stats = self.bill_stats[bill_id]
            fors = stats['FOR+'] + stats['FOR-']
            agns = stats['AGN+'] + stats['AGN-']
            diff = abs(fors - agns)

            if real_outcome in ['FOR', 'AGN']:
                outcome = 'RIGHT' if real_outcome == predicted_outcome else 'WRONG'
            else:
                outcome = 'NA'

            self.aggregate_total[outcome] += 1

            self._print_one_line_scores(
                bill_id, 
                [fors, agns, diff, predicted_outcome, real_outcome or "N/A", outcome]
            )

        right = self.aggregate_total['RIGHT']
        total = right + self.aggregate_total['WRONG']
        pct = round((right / total * 100) if total > 0 else 0, 1)

        print(f"\nAggregate correct: {right} out of {total}. {pct} percent.")
        if self.aggregate_total['NA'] > 0:
            print(f"{self.aggregate_total['NA']} hypothetical votes not included.")

    def print_score_results(self):
        top_stats = ['RGT%', 'WRG%', 'FOR+', 'AGN+', 'FOR-', 'AGN-']

        self.print_aggregate_scores()

        print("\nScore Results:\n")
        self._print_one_line_scores("Bill", top_stats)
        print("-" * 75)
        for bill_id, stats in self.bill_stats.items():
            self._print_one_line_scores(bill_id, self._calc_right_wrong(stats))
        
        print("-" * 75)
        self._print_one_line_scores("Bill Totals.", self._calc_right_wrong(self.totals))

        print("\n")
        self._print_one_line_scores("Member", top_stats)
        print("-" * 75)
        for mem_id, stats in self.member_stats.items():
            name = mem_id
            db_members = self.manager.databases.get('MEMBERS')
            if db_members:
                member_obj = next((m for m in db_members.all_items if self._get_attr(m, 'symbol') == mem_id), None)
                if member_obj:
                    name = self._get_attr(member_obj, 'name', mem_id)

            self._print_one_line_scores(name[:24], self._calc_right_wrong(stats))
            
        print("-" * 75)
        self._print_one_line_scores("Member Totals.", self._calc_right_wrong(self.totals))

        print("\n")
        self._print_one_line_scores("Strategy & Number", top_stats)
        print("-" * 75)
        for strat_id, stats in self.strat_stats.items():
            name = strat_id
            db_strats = self.manager.databases.get('STRATEGIES')
            if db_strats:
                strat_obj = next((s for s in db_strats.all_items if self._get_attr(s, 'symbol') == strat_id), None)
                if strat_obj:
                    name = self._get_attr(strat_obj, 'name', strat_id)

            self._print_one_line_scores(name[:24], self._calc_right_wrong(stats))

        print("-" * 75)
        self._print_one_line_scores("Strategy Totals.", self._calc_right_wrong(self.totals))

        grand_total = sum(self.totals.values())
        print(f"\nTotal decisions: {grand_total}.\n")

def analyze_all(manager):
    """
    Convenience function simulating (defun analyze-all).
    Calculates tallies and prints full aggregate reports.
    """
    analyzer = VOTEAnalyzer(manager)
    # The Lisp (analyze-all) called these three sequential reports
    analyzer.tally_scores()
    analyzer.tally_da_scores()
    analyzer.analyze_scores()