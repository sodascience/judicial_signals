"""
Court mappings for Rechtspraak.nl
Maps court URIs to court information (name, code, type)
Source: https://data.rechtspraak.nl/Waardelijst/Instanties

Includes historical courts. Advocate General opinions are excluded in 020.
"""

COURTS = {

    # Hoge Raad 
    "http://standaarden.overheid.nl/owms/terms/Hoge_Raad_der_Nederlanden": {
        "name": "Hoge Raad",
        "code": "HR",
        "type": "TypeHR",
    },

    # Bijzondere hoogste bestuursrechters 
    "http://standaarden.overheid.nl/owms/terms/Raad_van_State": {
        "name": "Raad van State",
        "code": "RVS",
        "type": "TypeRvS",
    },
    "http://standaarden.overheid.nl/owms/terms/Centrale_Raad_van_Beroep": {
        "name": "Centrale Raad van Beroep",
        "code": "CRVB",
        "type": "TypeCRvB",
    },
    "http://standaarden.overheid.nl/owms/terms/College_van_Beroep_voor_het_bedrijfsleven": {
        "name": "College van Beroep voor het bedrijfsleven",
        "code": "CBB",
        "type": "TypeCBB",
    },

    # Gerechtshoven (active >2013)
    "http://standaarden.overheid.nl/owms/terms/Gerechtshof_Amsterdam": {
        "name": "Gerechtshof Amsterdam",
        "code": "GHAMS",
        "type": "Gerechtshof",
    },
    "http://standaarden.overheid.nl/owms/terms/Gerechtshof_Arnhem-Leeuwarden": {
        "name": "Gerechtshof Arnhem-Leeuwarden",
        "code": "GHARL",
        "type": "Gerechtshof",
    },
    "http://standaarden.overheid.nl/owms/terms/Gerechtshof_Den_Haag": {
        "name": "Gerechtshof Den Haag",
        "code": "GHDHA",
        "type": "Gerechtshof",
    },
    "http://standaarden.overheid.nl/owms/terms/Gerechtshof_'s-Hertogenbosch": {
        "name": "Gerechtshof 's-Hertogenbosch",
        "code": "GHSHE",
        "type": "Gerechtshof",
    },

    # Rechtbanken (active 2013+)       
    "http://standaarden.overheid.nl/owms/terms/Rechtbank_Amsterdam": {
        "name": "Rechtbank Amsterdam",
        "code": "RBAMS",
        "type": "Rechtbank",
    },
    "http://standaarden.overheid.nl/owms/terms/Rechtbank_Den_Haag": {
        "name": "Rechtbank Den Haag",
        "code": "RBDHA",
        "type": "Rechtbank",
    },
    "http://standaarden.overheid.nl/owms/terms/Rechtbank_Gelderland": {
        "name": "Rechtbank Gelderland",
        "code": "RBGEL",
        "type": "Rechtbank",
    },
    "http://standaarden.overheid.nl/owms/terms/Rechtbank_Limburg": {
        "name": "Rechtbank Limburg",
        "code": "RBLIM",
        "type": "Rechtbank",
    },
    "http://standaarden.overheid.nl/owms/terms/Rechtbank_Midden-Nederland": {
        "name": "Rechtbank Midden-Nederland",
        "code": "RBMNE",
        "type": "Rechtbank",
    },
    "http://standaarden.overheid.nl/owms/terms/Rechtbank_Noord-Holland": {
        "name": "Rechtbank Noord-Holland",
        "code": "RBNHO",
        "type": "Rechtbank",
    },
    "http://standaarden.overheid.nl/owms/terms/Rechtbank_Noord-Nederland": {
        "name": "Rechtbank Noord-Nederland",
        "code": "RBNNE",
        "type": "Rechtbank",
    },
    "http://standaarden.overheid.nl/owms/terms/Rechtbank_Oost-Brabant": {
        "name": "Rechtbank Oost-Brabant",
        "code": "RBOBR",
        "type": "Rechtbank",
    },
    "http://standaarden.overheid.nl/owms/terms/Rechtbank_Overijssel": {
        "name": "Rechtbank Overijssel",
        "code": "RBOVE",
        "type": "Rechtbank",
    },
    "http://standaarden.overheid.nl/owms/terms/Rechtbank_Rotterdam": {
        "name": "Rechtbank Rotterdam",
        "code": "RBROT",
        "type": "Rechtbank",
    },
    "http://standaarden.overheid.nl/owms/terms/Rechtbank_Zeeland-West-Brabant": {
        "name": "Rechtbank Zeeland-West-Brabant",
        "code": "RBZWB",
        "type": "Rechtbank",
    },
    # Active Jan-March 2013 only; merged into RBGEL and RBOVE
    "http://standaarden.overheid.nl/owms/terms/Rechtbank_Oost-Nederland": {
        "name": "Rechtbank Oost-Nederland",
        "code": "RBONE",
        "type": "Rechtbank",
    },
    
    # Legacy/merged courts
    "http://standaarden.overheid.nl/owms/terms/Gerechtshof_Arnhem": {
        "name": "Gerechtshof Arnhem",
        "code": "GHARN",
        "type": "Gerechtshof",
    },
    "http://standaarden.overheid.nl/owms/terms/Gerechtshof_s-Gravenhage": {
        "name": "Gerechtshof 's-Gravenhage",
        "code": "GHSGR",
        "type": "Gerechtshof",
    },
    "http://standaarden.overheid.nl/owms/terms/Gerechtshof_Leeuwarden": {
        "name": "Gerechtshof Leeuwarden",
        "code": "GHLEE",
        "type": "Gerechtshof",
    },
    "http://standaarden.overheid.nl/owms/terms/Rechtbank_Arnhem": {
        "name": "Rechtbank Arnhem",
        "code": "RBARN",
        "type": "Rechtbank",
    },
    "http://standaarden.overheid.nl/owms/terms/Rechtbank_Breda": {
        "name": "Rechtbank Breda",
        "code": "RBBRE",
        "type": "Rechtbank",
    },
    "http://standaarden.overheid.nl/owms/terms/Rechtbank_s-Gravenhage": {
        "name": "Rechtbank 's-Gravenhage",
        "code": "RBSGR",
        "type": "Rechtbank",
    },
    "http://standaarden.overheid.nl/owms/terms/Rechtbank_'s-Hertogenbosch": {
        "name": "Rechtbank 's-Hertogenbosch",
        "code": "RBSHE",
        "type": "Rechtbank",
    },
    "http://standaarden.overheid.nl/owms/terms/Rechtbank_Almelo": {
        "name": "Rechtbank Almelo",
        "code": "RBALM",
        "type": "Rechtbank",
    },
    "http://standaarden.overheid.nl/owms/terms/Rechtbank_Groningen": {
        "name": "Rechtbank Groningen",
        "code": "RBGRO",
        "type": "Rechtbank",
    },
    "http://standaarden.overheid.nl/owms/terms/Rechtbank_Haarlem": {
        "name": "Rechtbank Haarlem",
        "code": "RBHAA",
        "type": "Rechtbank",
    },
    "http://standaarden.overheid.nl/owms/terms/Rechtbank_Leeuwarden": {
        "name": "Rechtbank Leeuwarden",
        "code": "RBLEE",
        "type": "Rechtbank",
    },
    "http://standaarden.overheid.nl/owms/terms/Rechtbank_Middelburg": {
        "name": "Rechtbank Middelburg",
        "code": "RBMID",
        "type": "Rechtbank",
    },
}


# Helper functions

def court_type(by="code"):
    """Map court code or name to court type."""
    if by == "code":
        return {info["code"]: info.get("type", "UNKNOWN") for info in COURTS.values()}
    return {info["name"]: info.get("type", "UNKNOWN") for info in COURTS.values()}

