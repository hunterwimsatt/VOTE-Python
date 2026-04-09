from __future__ import annotations


x = 10


def run_test_message() -> str:
    return f"This is a test. X = {x}"


if __name__ == "__main__":
    print(run_test_message())
