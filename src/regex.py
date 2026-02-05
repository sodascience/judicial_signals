import re

# this regex implements exactly the ECLI specification here:
# https://eur-lex.europa.eu/content/help/eurlex-content/ecli.html
# The identifier consists of five parts in the following order, with each separated by a colon:
# Abbreviation "ECLI"
# Country code (2 characters)
# Court code (1-7 characters)
# Year of the decision (4 digits)
# Unique identifying number (max. 25 characters, dots allowed)
ECLI_REGEX = re.compile(r"ECLI:[A-Z]{2}:[A-Z]{1,7}:\d{4}:[\.\w\d]{1,25}")

# This regex implements how 
LJN_REGEX = re.compile(r"LJN(\s?:?)(\w{2}\d{4})")


def main():
    test_text = """
    ECLI:NL:HR:2015:3031
    dit is aangegeven in ECLI:NL:RVS:2011:BR1425.
    LJN BR3538
    LJN :AV3538
    LJN:AV3538
    LJN:AZ5407
    LJN Ha1235
    LJN nr. HA1234

    LJN123
    """


    [f"LJN:{number}" for separator, number in re.findall(ljn_regex, test_text)]

if __name__ == "__main__":
    main()
