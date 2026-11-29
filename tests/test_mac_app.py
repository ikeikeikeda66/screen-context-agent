"""MenuController.refresh must skip redundant AppKit updates when state is unchanged (#110)."""
import pytest

pytest.importorskip("AppKit")
from screen_context import mac_app
from screen_context.config import Settings


class FakeWidget:
    def __init__(self, tag=0):
        self._tag = tag
        self.titles = []
        self.states = []
        self.enabled = []

    def tag(self): return self._tag
    def setTitle_(self, value): self.titles.append(value)
    def setState_(self, value): self.states.append(value)
    def setEnabled_(self, value): self.enabled.append(value)


class FakeStatusItem:
    def __init__(self):
        self._button = FakeWidget()

    def button(self): return self._button


class FakeWorkers:
    def __init__(self, state="running"):
        self.state = state
        self.polls = 0

    def poll(self):
        self.polls += 1
        return {"index": self.state}


def make_controller(tmp_path):
    settings = Settings(root=tmp_path, plaintext=True)
    settings.prepare()
    controller = mac_app.MenuController.alloc().init()
    controller.settings = settings
    controller.item = FakeStatusItem()
    controller.today_item = FakeWidget()
    controller.delete_parent = FakeWidget()
    controller.delete_items = [FakeWidget(5)]
    controller.toggle_item = FakeWidget()
    controller.interval_parent = FakeWidget()
    controller.interval_items = [FakeWidget(t) for t in mac_app.INTERVALS]
    controller.language_parent = FakeWidget()
    controller.language_items = [FakeWidget(i) for i in range(len(mac_app.CHOICES))]
    controller.quit_item = FakeWidget()
    controller.login = None
    controller.login_item = FakeWidget()
    controller.workers = FakeWorkers()
    controller.indexer_note = "stopped"
    controller.indexer_item = FakeWidget()
    return controller


def test_refresh_skips_ui_updates_when_state_is_unchanged(tmp_path):
    controller = make_controller(tmp_path)
    controller.refresh()
    assert len(controller.item.button().titles) == 1
    assert controller.workers.polls == 1

    # Calling refresh() again with identical state polls workers but does not touch AppKit widgets.
    controller.refresh()
    assert len(controller.item.button().titles) == 1
    assert len(controller.toggle_item.titles) == 1
    assert controller.workers.polls == 2


def test_refresh_updates_ui_when_state_changes(tmp_path):
    controller = make_controller(tmp_path)
    controller.refresh()
    assert len(controller.item.button().titles) == 1

    (tmp_path / "paused").touch()
    controller.refresh()
    assert len(controller.item.button().titles) == 2

    controller.workers.state = "stopped"
    controller.refresh()
    assert len(controller.item.button().titles) == 3
