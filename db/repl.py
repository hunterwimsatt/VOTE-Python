import sys
import difflib

class VOTERepl:
    """
    The Command Line Interface for the VOTE system.
    Translates the (dbase) loop and input processing from db.lisp.
    """
    def __init__(self, manager):
        self.manager = manager
        self.running = True

    def print_help(self):
        print("Commands:")
        print("  help, ?               Show this help")
        print("  dbase <name>          Switch to database context (e.g. BILLS, MEMBERS)")
        print("  headers, h, ls        List current selection")
        print("  display, d            Show selected records")
        print("  and <kw...>           Filter by keyword(s)")
        print("  cd <name>             Change DB context")
        print("  save, s               Save current root DB")
        print("  edit <field>          Edit list field interactively")
        print("  append <field> <val>  Append value to field")
        print("  del | active | lock   Change status of selected")
        print("  undo, u               Undo last action")
        print("  quit, q, exit, bye    Exit shell")
        print("\nTips:")
        print("  - Enter numeric selectors like '1', '1-5', or '1,3,5' after headers.")
        print("  - Unknown input falls back to keyword search in current DB.")

    def get_prompt(self):
        """Generates the prompt string with state indicators."""
        db = self.manager.current_db
        if not db:
            return "VOTE> "
        
        root = db.find_root_db()
        # Mark with '*' if there are unsaved updates, '.' if loaded, '%' if empty
        if root.update_list:
            mark = "*..."
        elif db.all_items:
            mark = "...."
        else:
            mark = "%%%%"
            
        return f"{mark}{db.prompt}"

    def decode_numbers(self, input_str):
        """Parses numeric ranges and lists. 1-based UI to 0-based index."""
        results = []
        clean_input = input_str.replace(',', ' ').replace(';', ' ')
        parts = clean_input.split()

        for part in parts:
            if '-' in part:
                try:
                    start, end = map(int, part.split('-'))
                    results.extend(range(start - 1, end))
                except ValueError:
                    continue
            elif part.isdigit():
                results.append(int(part) - 1)
        return results

    def execute(self, user_input):
        """Dispatches user input to the manager."""
        if not user_input.strip():
            return

        parts = user_input.split()
        cmd_name = parts[0].lower()
        args = parts[1:]

        # 1. Check for numeric selection shortcut (e.g. "1-5" or "10")
        indices = self.decode_numbers(user_input)
        if indices and not cmd_name.isalpha():
            self.manager.current_db.set_current_items(indices)
            self.manager.headers_command()
            return

        # 2. Check for Aliases in the current DB
        if self.manager.current_db and cmd_name.upper() in self.manager.current_db.aliases:
            alias = self.manager.current_db.aliases[cmd_name.upper()]
            new_input = f"{' '.join(alias) if isinstance(alias, list) else alias} {' '.join(args)}"
            self.execute(new_input)
            return

        # 3. Standard Command Dispatch
        dispatch = {
            "?": self.print_help,
            "help": self.print_help,
            "dbase": self.manager.change_db_command,
            "h": self.manager.headers_command,
            "headers": self.manager.headers_command,
            "ls": self.manager.headers_command,
            "d": self.manager.display_command,
            "display": self.manager.display_command,
            "s": self.manager.save_command,
            "save": self.manager.save_command,
            "cd": self.manager.change_db_command,
            "cdb": self.manager.change_db_command,
            "mv": self.manager.move_command,
            "move": self.manager.move_command,
            "del": lambda: self.manager.set_status_command("Deleted"),
            "delete": lambda: self.manager.set_status_command("Deleted"),
            "lock": lambda: self.manager.set_status_command("Locked"),
            "active": lambda: self.manager.set_status_command("Active"),
            "undel": lambda: self.manager.set_status_command("Active"),
            "pend": lambda: self.manager.set_status_command("Pending"),
            "pending": lambda: self.manager.set_status_command("Pending"),
            "and": self.manager.and_command,
            "app": self.manager.append_command,
            "append": self.manager.append_command,
            "edit": self.manager.edit_command,
            "ed": self.manager.edit_command,
            "e": self.manager.edit_command,
            "exp": self.manager.expunge_command,
            "expunge": self.manager.expunge_command,
            "u": self.manager.undo_command,
            "undo": self.manager.undo_command,
            "q": self.quit,
            "quit": self.quit,
            "exit": self.quit,
            "bye": self.quit,
        }

        if cmd_name in dispatch:
            func = dispatch[cmd_name]
            try:
                if args:
                    func(*args)
                else:
                    func()
            except TypeError as e:
                print(f"Command Execution Error: {e}")
        else:
            # 4. Keyword Lookup Fallback
            self.manager.and_command(cmd_name)

    def quit(self):
        """Checks for unsaved changes before exiting."""
        if self.manager.current_db:
            root = self.manager.current_db.find_root_db()
            if root.update_list:
                confirm = input("You have unsaved changes. Save before exiting? (y/n): ")
                if confirm.lower().startswith('y'):
                    self.manager.save_command()
        
        print("Exiting VOTE system. Goodbye.")
        self.running = False

    def start(self):
        """The main REPL loop."""
        print("VOTE Decision Support System - Python Edition")
        print("Type 'help' for commands or '?' for a short list.\n")
        
        while self.running:
            try:
                prompt = self.get_prompt()
                user_input = input(prompt)
                self.execute(user_input)
            except KeyboardInterrupt:
                self.quit()
            except EOFError:
                self.running = False