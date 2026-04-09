from dataclasses import dataclass
from typing import Dict, Optional


_NP_TABLE: Dict[str, "NP"] = {}


@dataclass
class NP:
    name: str
    person: str = "3"
    number: str = "SING"
    gender: str = "ANY"
    determiner: str = ""

    def render(self, case: str = "NOM") -> str:
        return self.name


def np_table(key=None):
    if key is None:
        return _NP_TABLE
    return _NP_TABLE.get(str(key).upper())


def set_np_table(val, key):
    _NP_TABLE[str(key).upper()] = val


def get_np(val):
    return np_table(val)


def proto_dnp(proto: Optional[NP], **kwargs):
    proto = proto or NP(name="")
    return NP(
        name=kwargs.get("name", proto.name),
        person=kwargs.get("person", proto.person),
        number=kwargs.get("number", proto.number),
        gender=kwargs.get("gender", proto.gender),
        determiner=kwargs.get("determiner", proto.determiner),
    )


def dnp(name, **kwargs):
    phrase = NP(name=name, **kwargs)
    set_np_table(phrase, name)
    return phrase


def dnp2(np_obj, updates):
    data = {
        "name": np_obj.name,
        "person": np_obj.person,
        "number": np_obj.number,
        "gender": np_obj.gender,
        "determiner": np_obj.determiner,
    }
    data.update(updates)
    return NP(**data)


def gen_norm_np():
    return NP(name="people", person="3", number="PLUR", gender="ANY")


def verb_test_person(person, number, gender):
    return {
        "person": str(person).upper(),
        "number": str(number).upper(),
        "gender": str(gender).upper(),
    }
