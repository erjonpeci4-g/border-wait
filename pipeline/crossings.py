"""The thirteen road crossings the ministry reports on."""

# id: (name, name on the other side, other country, latitude, longitude, spellings used by the ministry over the years)
CROSSINGS = {
    "merdare": ("Merdarë", "Merdare", "RS", 42.9797, 21.2736, ["merdar"]),
    "dheu-i-bardhe": ("Dheu i Bardhë", "Končulj", "RS", 42.4594, 21.6289, ["dheu i bardh", "dheu bardh"]),
    "jarinje": ("Jarinjë", "Jarinje", "RS", 43.2131, 20.6906, ["jarinj"]),
    "bernjak": ("Bërnjak", "Tabalije", "RS", 42.9553, 20.4892, ["bernjak", "brnjak"]),
    "mutivode": ("Mutivodë", "Mutivode", "RS", 42.7597, 21.4511, ["mutivod"]),
    "mucibabe": ("Muçibabë", "Depce", "RS", 42.3786, 21.5794, ["mucibab"]),
    "hani-i-elezit": ("Hani i Elezit", "Blace", "MK", 42.1466, 21.2966, ["hani i elezit", "han i elezit", "elez"]),
    "glloboqice": ("Glloboçicë", "Jazhincë", "MK", 42.1531, 21.1586, ["gllobo", "globo"]),
    "stanciq": ("Stançiq", "Tanushë", "MK", 42.2350, 21.4400, ["stanciq", "stanqiq"]),
    "vermice": ("Vërmicë", "Morinë", "AL", 42.1631, 20.5672, ["vermic"]),
    "qafe-morine": ("Qafa e Morinës", "Qafë Morinë", "AL", 42.3869, 20.1986, ["morin"]),
    "qafe-prushit": ("Qafa e Prushit", "Qafë Prush", "AL", 42.3131, 20.3525, ["prush"]),
    "kulle": ("Kullë", "Kula", "ME", 42.8253, 20.3711, ["kull"]),
}


def plain(text):
    return text.lower().translate(str.maketrans("ëçšćčžáé", "ecsccza" + "e")).replace("‘", "").strip()


def crossing_id(name):
    """The crossing a table row belongs to, or None when the name is unknown."""
    name = plain(name)
    for cid, c in CROSSINGS.items():
        if any(s in name for s in c[5]):
            return cid
    return None
