"""Testing module for :py:mod:`core.views_display`."""

import json

import pytest
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from core.views_display import MAX_BELOW, MAX_BODY, MAX_HIDDEN, clean_choices
from utils.constants.users import SUBSCRIPTION_TIER_PERMISSIONS

CHOICES = {
    "hidden": ["31566704"],
    "below": 1.5,
    "mask": True,
    "short": False,
    "title": True,
    "noborrow": True,
    "flash": 5,
}


class TestCleanChoices:
    """The stored shape, and what is refused."""

    def test_core_views_display_clean_choices_keeps_a_valid_body(self):
        assert clean_choices(CHOICES) == CHOICES

    def test_core_views_display_clean_choices_fills_defaults(self):
        assert clean_choices({}) == {
            "hidden": [],
            "below": 0,
            "flash": 2,
            "mask": False,
            "short": False,
            "title": False,
            "noborrow": False,
        }

    def test_core_views_display_clean_choices_flash_zero_is_off_not_default(self):
        assert clean_choices({"flash": 0})["flash"] == 0
        assert clean_choices({"flash": 0.5})["flash"] == 0.5

    def test_core_views_display_clean_choices_ids_as_strings_once(self):
        assert clean_choices({"hidden": [1, "1", "2"]})["hidden"] == ["1", "2"]

    @pytest.mark.parametrize(
        "body",
        [
            [],
            {"hidden": "1"},
            {"hidden": ["1"] * (MAX_HIDDEN + 1)},
            {"hidden": ["x"]},
            {"hidden": [True]},
            {"hidden": ["1" * 21]},
            {"below": "1"},
            {"below": True},
            {"below": -1},
            {"below": MAX_BELOW * 10},
            {"below": float("nan")},
            {"mask": "y"},
            {"short": 1},
            {"title": None},
            {"noborrow": "y"},
            {"flash": "2"},
            {"flash": True},
            {"flash": -1},
            {"flash": 101},
            {"flash": float("inf")},
        ],
    )
    def test_core_views_display_clean_choices_refuses(self, body):
        with pytest.raises(ValueError):
            clean_choices(body)


class DisplayChoicesViewTest(TestCase):
    """GET and POST, by who is asking."""

    def setUp(self):
        self.url = reverse("display_choices")

    def _sign_in(self, permission=SUBSCRIPTION_TIER_PERMISSIONS["Intro"]):
        user = get_user_model().objects.create_user(
            username="display@example.com", email="display@example.com", password="x"
        )
        user.profile.permission = permission
        user.profile.save()
        self.client.force_login(user)
        return user

    def _post(self, body, **extra):
        data = body if isinstance(body, (bytes, str)) else json.dumps(body)
        return self.client.post(self.url, data, content_type="application/json", **extra)

    def test_core_views_display_anonymous_does_not_sync(self):
        response = self.client.get(self.url)
        assert response.status_code == 200
        assert response.json() == {"sync": False}
        assert "no-cache" in response["Cache-Control"]

    def test_core_views_display_below_intro_does_not_sync(self):
        self._sign_in(permission=SUBSCRIPTION_TIER_PERMISSIONS["Intro"] - 1)
        assert self.client.get(self.url).json() == {"sync": False}
        assert self._post(CHOICES).status_code == 403

    def test_core_views_display_anonymous_post_is_refused(self):
        response = self._post(CHOICES)
        assert response.status_code == 403
        assert response.json() == {"sync": False}

    def test_core_views_display_intro_reads_nothing_saved_then_saves(self):
        user = self._sign_in()
        body = self.client.get(self.url).json()
        assert body["sync"] is True
        assert body["choices"] is None
        assert body["csrf"]

        response = self._post(CHOICES)
        assert response.status_code == 200
        assert response.json() == {"sync": True, "choices": CHOICES}
        user.profile.refresh_from_db()
        assert user.profile.display_choices == CHOICES
        assert self.client.get(self.url).json()["choices"] == CHOICES

    def test_core_views_display_invalid_body_is_refused_and_not_saved(self):
        user = self._sign_in()
        for body in ("not json", b"\xff", {"mask": "yes"}):
            assert self._post(body).status_code == 400
        user.profile.refresh_from_db()
        assert user.profile.display_choices == {}

    def test_core_views_display_oversized_body_is_refused(self):
        self._sign_in()
        response = self._post("x" * (MAX_BODY + 1))
        assert response.status_code == 413

    def test_core_views_display_post_needs_the_csrf_token(self):
        self._sign_in()
        from django.test import Client

        strict = Client(enforce_csrf_checks=True)
        strict.force_login(get_user_model().objects.get(username="display@example.com"))
        refused = strict.post(self.url, json.dumps(CHOICES), content_type="application/json")
        assert refused.status_code == 403
        token = strict.get(self.url).json()["csrf"]
        accepted = strict.post(
            self.url,
            json.dumps(CHOICES),
            content_type="application/json",
            HTTP_X_CSRFTOKEN=token,
        )
        assert accepted.status_code == 200

    def test_core_views_display_other_methods_are_not_allowed(self):
        self._sign_in()
        assert self.client.put(self.url, "{}").status_code == 405
