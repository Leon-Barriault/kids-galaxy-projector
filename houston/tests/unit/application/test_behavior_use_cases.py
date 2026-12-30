from dataclasses import replace
from datetime import date

from app.application.behavior_use_cases import (
    ForgetWallWordsUseCase,
    GetGalaxyBehaviorUseCase,
    UpdateGalaxyBehaviorUseCase,
)
from app.application.events import GalaxyBehaviorChanged
from app.domain.behavior import (
    BehaviorMode,
    GalaxyBehaviorSettings,
    GalaxyTheme,
    OneDaySky,
    SeasonalThemeResolver,
)


class FakeBehaviorRepository:
    def __init__(self, settings: GalaxyBehaviorSettings | None = None):
        self.settings = settings or GalaxyBehaviorSettings()
        self.saved = []

    def load(self):
        return self.settings

    def save(self, settings):
        self.settings = settings
        self.saved.append(settings)


class FixedClock:
    def __init__(self, day: date):
        self.day = day

    def today(self):
        return self.day


class FakePublisher:
    def __init__(self):
        self.published = []

    def publish(self, event):
        self.published.append(event)


def test_get_behavior_resolves_auto_schedule_without_mutating_settings():
    repository = FakeBehaviorRepository()
    use_case = GetGalaxyBehaviorUseCase(
        repository,
        FixedClock(date(2026, 10, 31)),
        SeasonalThemeResolver(),
    )

    state = use_case.execute()

    assert state.settings.mode == BehaviorMode.AUTO
    assert state.effective.theme == GalaxyTheme.HALLOWEEN
    assert repository.saved == []


def test_update_persists_settings_and_publishes_effective_behavior():
    repository = FakeBehaviorRepository()
    publisher = FakePublisher()
    use_case = UpdateGalaxyBehaviorUseCase(
        repository,
        publisher,
        FixedClock(date(2026, 12, 25)),
        SeasonalThemeResolver(),
    )
    settings = GalaxyBehaviorSettings(
        mode=BehaviorMode.MANUAL,
        manual_theme=GalaxyTheme.EASTER,
        planet_speed=1.25,
        ambient_effects=False,
    )

    state = use_case.execute(settings)

    assert repository.saved == [settings]
    assert state.effective.theme == GalaxyTheme.EASTER
    assert publisher.published == [GalaxyBehaviorChanged(state.effective)]


def test_auto_update_publishes_the_season_that_is_active_now():
    repository = FakeBehaviorRepository()
    publisher = FakePublisher()
    use_case = UpdateGalaxyBehaviorUseCase(
        repository,
        publisher,
        FixedClock(date(2026, 12, 24)),
        SeasonalThemeResolver(),
    )

    state = use_case.execute(GalaxyBehaviorSettings(mode=BehaviorMode.AUTO))

    assert state.effective.theme == GalaxyTheme.CHRISTMAS
    assert publisher.published[0].behavior.theme == GalaxyTheme.CHRISTMAS


def test_the_answer_says_what_the_calendar_shows_and_what_comes():
    use_case = GetGalaxyBehaviorUseCase(
        FakeBehaviorRepository(), FixedClock(date(2026, 12, 24)), SeasonalThemeResolver()
    )

    outlook = use_case.execute().outlook

    assert outlook.today == date(2026, 12, 24)
    assert outlook.now.theme == GalaxyTheme.CHRISTMAS
    assert outlook.next.theme == GalaxyTheme.NEW_YEAR


def test_after_midnight_the_room_forgets_the_sky_and_the_words_of_yesterday():
    yesterday = OneDaySky(GalaxyTheme.BIRTHDAY, date(2027, 5, 4), "Bonne fête, Léa !")
    settings = GalaxyBehaviorSettings(planet_speed=1.5, today_only=yesterday)
    repository = FakeBehaviorRepository(settings)
    use_case = GetGalaxyBehaviorUseCase(
        repository, FixedClock(date(2027, 5, 5)), SeasonalThemeResolver()
    )

    state = use_case.execute()

    assert state.settings == replace(settings, today_only=None)
    assert repository.saved == [state.settings]
    use_case.execute()
    assert len(repository.saved) == 1


def test_removing_the_names_takes_the_words_off_the_wall_and_leaves_the_sky():
    birthday = OneDaySky(GalaxyTheme.BIRTHDAY, date(2027, 5, 4), "Bonne fête, Léa !")
    repository = FakeBehaviorRepository(GalaxyBehaviorSettings(today_only=birthday))
    publisher = FakePublisher()
    update = UpdateGalaxyBehaviorUseCase(
        repository, publisher, FixedClock(date(2027, 5, 4)), SeasonalThemeResolver()
    )

    ForgetWallWordsUseCase(repository, update).execute()

    assert repository.settings.today_only == replace(birthday, words="")
    assert publisher.published[0].behavior.theme == GalaxyTheme.BIRTHDAY
    assert publisher.published[0].behavior.wall_words == ""


def test_a_wall_without_words_has_nothing_to_forget():
    repository = FakeBehaviorRepository()
    publisher = FakePublisher()
    update = UpdateGalaxyBehaviorUseCase(
        repository, publisher, FixedClock(date(2027, 5, 4)), SeasonalThemeResolver()
    )

    ForgetWallWordsUseCase(repository, update).execute()

    assert repository.saved == []
    assert publisher.published == []
