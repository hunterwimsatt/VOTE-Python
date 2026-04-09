from gen.gen_utils import get_importance, get_side


def imp_side_eq(obj1, obj2):
    return get_importance(obj1) == get_importance(obj2) and get_side(obj1) == get_side(obj2)


def cluster_objs(obj_list):
    clusters = {}
    for obj in obj_list:
        key = (get_side(obj), get_importance(obj))
        clusters.setdefault(key, []).append(obj)
    return list(clusters.values())


def cluster_objs2(obj_list, cluster):
    return [obj for obj in obj_list if any(imp_side_eq(obj, c) for c in cluster)]


def gen_conjunction():
    return "and"


def eng_stance_clusters(stance_list):
    return cluster_objs(stance_list)


def say_cluster_reasons(subject, reasons, stream=None):
    clusters = cluster_objs(reasons)
    text = f"{subject} has {len(clusters)} reason cluster(s)"
    if stream is not None:
        stream.write(text)
    return text


def say_reason_clusters(subject, stance_list):
    return say_cluster_reasons(subject, stance_list)
