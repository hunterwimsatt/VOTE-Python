from gen.clusters import cluster_objs
from gen.english import eng_stance
from gen.nouns import gen_np


def coerce_subj(subject):
    return gen_np(subject)


def gen_test(source, db, issue):
    subject = source
    stance = [issue, "PRO", "B", source, db]
    return eng_stance(subject, stance)


def gen_record_test(member, issue):
    return gen_test(member, "MEMBER", issue)


def gen_test_np(item, db, case):
    return gen_np(item, case=case)


def gen_test_no_cluster(subject, stances):
    return [eng_stance(subject, s) for s in stances]


def gen_test_cluster(subject, stances):
    clusters = cluster_objs(stances)
    return {
        "subject": coerce_subj(subject),
        "cluster_count": len(clusters),
        "clusters": clusters,
    }
