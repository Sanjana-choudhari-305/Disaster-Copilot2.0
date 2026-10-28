import importlib


class _Container:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False


class _SessionState(dict):
    __getattr__ = dict.__getitem__
    __setattr__ = dict.__setitem__


class _StreamlitStub:
    def __init__(self):
        self.session_state = _SessionState()

    def set_page_config(self, **kwargs):
        pass

    def columns(self, widths):
        return [_Container() for _ in widths]

    def tabs(self, labels):
        return [_Container() for _ in labels]

    def expander(self, label, expanded=False):
        return _Container()

    def title(self, text):
        pass

    def caption(self, text):
        pass

    def markdown(self, text, **kwargs):
        pass


def test_main_routes_all_dashboard_views(monkeypatch):
    from utils import logger

    monkeypatch.setattr(logger, "setup_logger", lambda: None)
    application = importlib.import_module("main")
    monkeypatch.setattr(application, "st", _StreamlitStub())
    calls = []
    for name in (
        "render_danger_locations_tab", "render_home_tab",
        "render_location_selection", "render_prediction_tab",
        "render_response_tab", "render_analytics_tab", "render_report_tab",
        "render_india_hazard_map",
    ):
        monkeypatch.setattr(
            application, name,
            lambda *args, _name=name, **kwargs: calls.append((_name, args, kwargs)),
        )

    application.main()

    assert [call[0] for call in calls] == [
        "render_danger_locations_tab", "render_home_tab", "render_location_selection",
        "render_india_hazard_map",
        "render_prediction_tab", "render_response_tab", "render_analytics_tab",
        "render_report_tab",
    ]
    assert calls[1][1] == (None,)
    assert calls[1][2] == {"map_only": True}
    assert calls[2][2] == {"show_snapshot": False}
    assert calls[3][1] == ([],)
