"""The crossings we follow. Each has two directions: into Kosovo and out of Kosovo."""

# id: (name on the Kosovo side, name on the other side, other country, latitude, longitude, page out, page in)
CROSSINGS = {
    "hani-i-elezit": ("Hani i Elezit", "Blace", "MK", 42.1466, 21.2966, "hani-i-elezit-blace", "blace-hani-i-elezit"),
    "merdare": ("Merdarë", "Merdare", "RS", 42.9797, 21.2736, "merdare-merdare", "merdare-merdare-2"),
    "dheu-i-bardhe": ("Dheu i Bardhë", "Končulj", "RS", 42.4594, 21.6289, "dheu-i-bardhe-konculj", "konculj-dheu-i-bardhe"),
    "mutivode": ("Mutivodë", "Mutivode", "RS", 42.7597, 21.4511, "mutivode-mutivode-2", "mutivode-mutivode"),
    "jarinje": ("Jarinjë", "Jarinje", "RS", 43.2131, 20.6906, "jarinja-jarinje", "jarinje-jarinja"),
    "vermice": ("Vërmicë", "Morinë", "AL", 42.1631, 20.5672, "vermice-ks-vermice-al", "vermice-al-vermice-ks"),
    "qafe-morine": ("Qafë Morinë", "Qafë Morinë", "AL", 42.3869, 20.1986, "qafe-morine-ks-qafe-morine-al", "qafe-morine-al-qafe-morine-ks"),
    "kulle": ("Kullë", "Kula", "ME", 42.8253, 20.3711, "kulle-kula-rozaje", "kula-rozaje-kulle"),
}
COUNTRY = {"MK": "North Macedonia", "RS": "Serbia", "AL": "Albania", "ME": "Montenegro"}
BASE = "https://borderalarm.com/bottlenecks/"


def pages():
    """(crossing, direction, page address) for every page we read."""
    for cid, c in CROSSINGS.items():
        yield cid, "out", BASE + c[5] + "/"
        yield cid, "in", BASE + c[6] + "/"


def expected_countries(cid, direction):
    other = COUNTRY[CROSSINGS[cid][2]]
    return ("Kosovo", other) if direction == "out" else (other, "Kosovo")
