def pp_item(item):
    if hasattr(item, "pretty_print"):
        item.pretty_print()
    else:
        print(item)


def pp_list(items):
    for item in items:
        pp_item(item)
