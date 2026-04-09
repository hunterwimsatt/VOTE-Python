from gen.nouns import gen_np, gen_np_list


def _rel_target(relation):
    if isinstance(relation, (list, tuple)) and relation:
        return relation[0]
    if isinstance(relation, dict):
        return relation.get("target")
    return getattr(relation, "target", relation)


def _rel_side(relation):
    if isinstance(relation, (list, tuple)) and len(relation) > 1:
        return str(relation[1]).upper()
    if isinstance(relation, dict):
        return str(relation.get("side", "")).upper()
    return str(getattr(relation, "side", "")).upper()


def english_group_phrase(group, side):
    phrase = gen_np(group)
    if str(side).upper() in {"PRO", "FOR"}:
        return f"support from {phrase}"
    return f"opposition from {phrase}"


def eng_relation(subject, relation):
    target = _rel_target(relation)
    side = _rel_side(relation)
    subj = gen_np(subject)
    if side in {"PRO", "FOR"}:
        return f"{subj} aligns with {gen_np(target)}"
    return f"{subj} conflicts with {gen_np(target)}"


def eng_relation2(subject, relation):
    return eng_relation(subject, relation)


def eng_relation_group(relation):
    return english_group_phrase(_rel_target(relation), _rel_side(relation))


def eng_test_group(side, imp, group_list):
    return f"{side}/{imp}: {gen_np_list(group_list)}"


def say_relations(subject, relations):
    return "; ".join(eng_relation(subject, relation) for relation in relations)


def say_cluster_relations(subject, stream):
    text = f"{gen_np(subject)} has clustered constituency relations"
    if stream is not None:
        stream.write(text)
    return text


def say_group_clusters(subject, relation_list):
    return f"{gen_np(subject)} balances {gen_np_list([_rel_target(r) for r in relation_list])}"


def eng_relation_clusters(relation_list):
    return [eng_relation_group(r) for r in relation_list]
