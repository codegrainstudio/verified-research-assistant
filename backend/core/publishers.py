
# Centralized registry of supported academic publishers
# Publisher IDs are obtained from the OpenAlex API

PUBLISHERS = {
    "IEEE": "P4310319808",
    "IEEE Computer Society": "P4310320439",
    "ACM": "P4310319798",
    "Springer Nature": "P4310319965",
    "Elsevier": "P4310320990",
    "Wiley": "P4310320595",
    "Taylor & Francis": "P4310320547"
}


def get_publisher_id(name: str) -> str | None:
    """
    Return the OpenAlex ID of a supported publisher.
    """

    # Normalize the publisher name
    name = name.strip().casefold()

    # Search for the publisher in our registry
    for publisher_name, publisher_id in PUBLISHERS.items():

        if publisher_name.casefold() == name:
            return publisher_id

    return None


def get_available_publishers() -> list[str]:
    """
    Return publisher names for the frontend dropdown.
    """

    return list(PUBLISHERS.keys())
