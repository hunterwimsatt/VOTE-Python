class AreaCode:
    def __init__(self, ac, state, tz, cities):
        self.ac = ac
        self.state = state
        self.tz = tz
        self.cities = cities

    def __repr__(self):
        return f"<AreaCode ac={self.ac} state='{self.state}' tz='{self.tz}'>"

    def pretty_print(self):
        print(f"  Area code: {self.ac}")
        print(f"      State: {self.state.upper()}")
        print(f"  Time Zone: {self.tz.capitalize()}")
        print(f"     Cities: {', '.join(self.cities)}")