"""The name and the time zone of the room, as an adult chose them on the setup page."""

from app.application.room_identity import RoomIdentity
from app.domain.galaxy import Galaxy
from app.domain.setup_wizard import SetupChoices


class Store:
    def __init__(self, choices=None):
        self.choices = choices

    def load(self):
        return self.choices


def test_the_name_from_the_setup_page_is_the_name_of_the_room():
    identity = RoomIdentity(Store(SetupChoices(system_name="Salle Nord")), Galaxy())
    assert identity.galaxy().name == "Salle Nord"


def test_a_name_given_at_installation_stays_until_somebody_types_another():
    installed = Galaxy(name="Salle des Lucioles")
    assert RoomIdentity(Store(), installed).galaxy() == installed
    # The page was saved with the name it had suggested before it knew this one.
    assert RoomIdentity(Store(SetupChoices()), installed).galaxy() == installed


def test_the_name_can_change_while_the_room_is_open():
    store = Store()
    identity = RoomIdentity(store, Galaxy())
    assert identity.galaxy().name == "Kids Galaxy"
    store.choices = SetupChoices(system_name="Salle Nord")
    assert identity.galaxy().name == "Salle Nord"


def test_the_time_zone_is_unknown_until_it_was_chosen():
    assert RoomIdentity(Store(), Galaxy()).timezone() is None
    chosen = RoomIdentity(Store(SetupChoices(timezone="America/Vancouver")), Galaxy())
    assert chosen.timezone() == "America/Vancouver"
