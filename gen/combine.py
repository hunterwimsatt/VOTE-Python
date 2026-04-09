from gen.clusters import cluster_objs
from gen.nouns import gen_np


siblings = []


def combine_stances(stance_list):
    clusters = cluster_objs(stance_list)
    out = []
    for cluster in clusters:
        out.append(cluster[0])
    return out


def create_sibling_np(stance):
    if isinstance(stance, (list, tuple)) and len(stance) > 3:
        return gen_np(stance[3])
    return gen_np(stance)


def generate_sibling_phrase(sibs):
    if not sibs:
        return ""
    if len(sibs) == 1:
        return str(sibs[0])
    if len(sibs) == 2:
        return f"{sibs[0]} and {sibs[1]}"
    return ", ".join(map(str, sibs[:-1])) + f", and {sibs[-1]}"
