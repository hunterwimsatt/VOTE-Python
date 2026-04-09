import datetime

class Database:
    """
    Python translation of the VOTE system's (defclass db).
    Manages a collection of records (Bills, Members, etc.) and 
    handles selection, sorting, and indexing.
    """
    def __init__(self, name, class_type=None, prompt=None):
        self.name = name
        self.class_type = class_type  # The specific model class (e.g., Member)
        self.prompt = prompt if prompt else f"{name}> "
        
        self.table = {}            # Key/Keyword index table (hash-table)
        self.parent = None         # superior data base (pointer to another Database)
        self.current_items = []    # Selection set (current-items)
        self.all_items = []        # Master list of all items in database (all)
        self.commands = []         # List of commands available to this DB
        self.aliases = {}          # Command aliases specific to this DB
        self.update_list = []      # Change log for persistence (update-list)
        self.synonym_table = {}    # Inverted keyword synonyms
        self.synonym_alist = []    # Raw list of synonym pairs
        
        # File management
        self.data_file = f"db/data/{name.lower()}.json"
        self.print_file = f"db/data/{name.lower()}.print"
        
        # Metadata
        self.compile_date = None   # last compiled
        self.print_date = None     # last printed

    def find_root_db(self):
        """
        Recursively traverses up the parent chain to find the top-level database.
        Corresponds to (defun find-root-db).
        """
        if self.parent:
            return self.parent.find_root_db()
        return self

    def insert_item(self, item):
        """
        Adds an item to the database, updates selection, and indexes it.
        Corresponds to (defmethod insert-item).
        """
        if item not in self.all_items:
            self.all_items.append(item)
        
        # In the VOTE system, the last item touched becomes the current selection
        self.set_current_items([item])
        
        # In a full implementation, index_insert_item logic would go here
        # to populate self.table based on keywords or symbols.
        self._index_item(item)

    def _index_item(self, item):
        """Internal helper to populate the lookup table."""
        # Index by symbol if available
        symbol = getattr(item, 'symbol', item.get('symbol') if isinstance(item, dict) else None)
        if symbol:
            self.table[symbol] = item
        
        # Index by name if available
        name = getattr(item, 'name', item.get('name') if isinstance(item, dict) else None)
        if name:
            self.table[name.lower()] = item

    def set_current_items(self, items):
        """
        Updates the active selection. Handles object references or 
        numeric indices from the master list.
        Corresponds to (defmethod set-current-items).
        """
        # 1. Clear 'current_flag' from existing current items
        for item in self.current_items:
            if hasattr(item, 'current_flag'):
                item.current_flag = False
            elif isinstance(item, dict):
                item['current_flag'] = False

        processed_items = []
        
        # Ensure input is a list
        if not isinstance(items, list):
            items = [items]

        # 2. Process items (resolving indices if necessary)
        for it in items:
            if isinstance(it, int):
                # Resolve index from all_items (0-based internal indexing)
                if 0 <= it < len(self.all_items):
                    processed_items.append(self.all_items[it])
                else:
                    print(f"Warning: Index {it+1} out of range for {self.name}.")
            else:
                processed_items.append(it)

        # 3. Set 'current_flag' on new items
        for item in processed_items:
            if hasattr(item, 'current_flag'):
                item.current_flag = True
            elif isinstance(item, dict):
                item['current_flag'] = True
        
        self.current_items = processed_items

    def sort_db(self, key_func=None):
        """
        Sorts the master list and updates the 'index' attribute on each item.
        Corresponds to (defmethod sort-db).
        """
        if not key_func:
            # Default sort by name or symbol
            def default_key(x):
                if isinstance(x, dict):
                    return x.get('name', x.get('symbol', ''))
                return getattr(x, 'name', getattr(x, 'symbol', ''))
            key_func = default_key

        self.all_items.sort(key=key_func)

        # Update the 'index' attribute on all items (1-based to match Lisp UI)
        for i, item in enumerate(self.all_items):
            if hasattr(item, 'index'):
                item.index = i
            elif isinstance(item, dict):
                item['index'] = i

    def remove_item(self, predicate):
        """
        Removes items from the database that match a specific condition.
        Corresponds to (defmethod remove-item).
        """
        initial_len = len(self.all_items)
        self.all_items = [item for item in self.all_items if not predicate(item)]
        
        # Re-index remaining items
        self.sort_db()
        return initial_len - len(self.all_items)

    def __repr__(self):
        """Corresponds to (defmethod print-object)."""
        return f"<Database {self.name} | Items: {len(self.all_items)} | Selection: {len(self.current_items)}>"