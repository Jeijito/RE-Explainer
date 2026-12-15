import json
import sys

from django.contrib.auth.models import User
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from .models import Container, CountyPolygon, CountySelection, Definition
from .simulation import SIMULATABLE_FEATURES, MockSimulationProvider, get_provider

RANGE_KEYS = {"min", "max", "mean", "p25", "p75"}


class MockProviderTests(SimpleTestCase):
    """The placeholder must honour the shapes simulator.html reads."""

    def setUp(self):
        self.p = MockSimulationProvider()

    def test_counties_sorted_and_nonempty(self):
        counties = self.p.get_counties()
        self.assertEqual(counties, sorted(counties))
        self.assertIn("San Joaquin", counties)

    def test_feature_ranges_shape(self):
        for ranges in (self.p.get_feature_ranges(), self.p.get_county_ranges("Fresno")):
            self.assertEqual(set(ranges), set(SIMULATABLE_FEATURES))
            for rng in ranges.values():
                self.assertEqual(set(rng), RANGE_KEYS)
                self.assertLessEqual(rng["min"], rng["p25"])
                self.assertLessEqual(rng["p25"], rng["p75"])
                self.assertLessEqual(rng["p75"], rng["max"])

    def test_dates_ascending_iso(self):
        dates = self.p.get_available_dates("Kern")
        self.assertEqual(dates, sorted(dates))
        self.assertRegex(dates[-1], r"^\d{4}-\d{2}-\d{2}$")

    def test_baseline_within_county_ranges(self):
        date = self.p.get_available_dates("Napa")[-1]
        baseline = self.p.get_baseline("Napa", date)
        ranges = self.p.get_county_ranges("Napa")
        self.assertEqual(set(baseline), set(SIMULATABLE_FEATURES))
        for name, value in baseline.items():
            self.assertGreaterEqual(value, ranges[name]["min"], name)
            self.assertLessEqual(value, ranges[name]["max"], name)

    def test_baseline_unknown_date_is_none(self):
        self.assertIsNone(self.p.get_baseline("Napa", "1999-01-01"))

    def test_deterministic(self):
        date = self.p.get_available_dates("Napa")[-1]
        self.assertEqual(self.p.get_baseline("Napa", date), MockSimulationProvider().get_baseline("Napa", date))

    def test_unlisted_county_still_works(self):
        date = self.p.get_available_dates("Nowhere")[0]
        self.assertIsNotNone(self.p.get_baseline("Nowhere", date))

    def test_predict_shape_and_direction(self):
        date = self.p.get_available_dates("Napa")[-1]
        base = self.p.get_baseline("Napa", date)
        result = self.p.predict("Napa", date, mortgage_rate=base["mortgage_rate"] + 1)
        for key in (
            "county", "date", "baseline_zhvi", "baseline_pred_3mo_pct_change",
            "scenario_pred_3mo_pct_change", "difference_pct_points",
            "baseline_projected_zhvi_after_3mo", "scenario_projected_zhvi_after_3mo",
            "difference_in_projected_zhvi", "changes_applied", "confidence",
        ):
            self.assertIn(key, result)
        self.assertLess(result["difference_pct_points"], 0)  # higher rate -> lower prices
        self.assertLess(result["difference_in_projected_zhvi"], 0)

    def test_predict_confidence_tiers(self):
        date = self.p.get_available_dates("Napa")[-1]
        result = self.p.predict("Napa", date, mortgage_rate=20.0)
        self.assertEqual(result["confidence"]["overall"], "extrapolation")

    def test_predict_errors(self):
        with self.assertRaises(ValueError):
            self.p.predict("Napa", "1999-01-01", mortgage_rate=7)
        with self.assertRaises(ValueError):
            self.p.predict("Napa", self.p.get_available_dates("Napa")[0], bogus=1)

    def test_no_ml_libraries_loaded(self):
        for module in ("sklearn", "pandas", "numpy"):
            self.assertNotIn(module, sys.modules)


class SimulatorEndpointTests(TestCase):
    def setUp(self):
        self.date = get_provider().get_available_dates("Napa")[-1]

    def post(self, payload):
        return self.client.post(reverse("predict_api"), json.dumps(payload), content_type="application/json")

    def test_simulator_page_renders_with_ranges_and_counties(self):
        response = self.client.get(reverse("simulator"), {"county": "Napa"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '"mortgage_rate"')
        self.assertIn("Napa", response.context["counties"])
        self.assertEqual(CountySelection.objects.get(county="Napa").view_count, 1)

    def test_available_dates(self):
        response = self.client.get(reverse("get_available_dates"), {"county": "Napa"})
        self.assertEqual(response.status_code, 200)
        self.assertIn(self.date, response.json()["dates"])
        self.assertEqual(self.client.get(reverse("get_available_dates")).status_code, 400)

    def test_county_ranges(self):
        response = self.client.get(reverse("get_county_ranges"), {"county": "Napa"})
        self.assertEqual(set(response.json()["ranges"]), set(SIMULATABLE_FEATURES))
        self.assertEqual(self.client.get(reverse("get_county_ranges")).status_code, 400)

    def test_predict_baseline(self):
        response = self.post({"county": "Napa", "date": self.date, "get_baseline": True})
        self.assertEqual(set(response.json()["baseline_values"]), set(SIMULATABLE_FEATURES))
        missing = self.post({"county": "Napa", "date": "1999-01-01", "get_baseline": True})
        self.assertEqual(missing.status_code, 404)
        self.assertIn("error", missing.json())

    def test_predict_scenario_matches_page_payload(self):
        # Same payload simulator.html sends (percent fields already divided by 100)
        response = self.post({
            "county": "Napa", "date": self.date, "mortgage_rate": 7.5, "inflation_yoy": 3.0,
            "housing_growth_pct": 0.02, "population_growth_pct": 0.01,
            "median_age": 38, "share_25_44": 28, "share_65_plus": 17,
        })
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("scenario_projected_zhvi_after_3mo", data)
        self.assertEqual(data["county"], "Napa")

    def test_predict_errors(self):
        self.assertEqual(self.client.get(reverse("predict_api")).status_code, 400)
        self.assertEqual(self.post({"county": "Napa"}).status_code, 400)
        self.assertEqual(self.post({"county": "Napa", "date": self.date}).status_code, 400)
        bad = self.post({"county": "Napa", "date": "1999-01-01", "mortgage_rate": 7})
        self.assertEqual(bad.status_code, 400)
        self.assertIn("error", bad.json())


class MapPolygonEndpointTests(TestCase):
    """Map persistence endpoints do not depend on the simulation provider."""

    def test_get_polygons(self):
        CountyPolygon.objects.create(county="Napa", points="1,2 3,4 5,6")
        response = self.client.get(reverse("get_county_polygons"))
        self.assertEqual(response.json(), {"polygons": {"Napa": "1,2 3,4 5,6"}})

    def test_save_and_delete_require_staff(self):
        body = json.dumps({"county": "Napa", "points": "1,2 3,4 5,6"})
        self.assertEqual(
            self.client.post(reverse("save_county_polygon"), body, content_type="application/json").status_code, 403
        )
        User.objects.create_user("staff", password="pw-for-tests-123", is_staff=True)
        self.client.login(username="staff", password="pw-for-tests-123")
        saved = self.client.post(reverse("save_county_polygon"), body, content_type="application/json")
        self.assertTrue(saved.json()["created"])
        deleted = self.client.post(
            reverse("delete_county_polygon"), json.dumps({"county": "Napa"}), content_type="application/json"
        )
        self.assertTrue(deleted.json()["deleted"])
        self.assertFalse(CountyPolygon.objects.exists())

    def test_track_county(self):
        url = reverse("track_county_view")
        self.client.post(url, json.dumps({"county": " Napa "}), content_type="application/json")
        response = self.client.post(url, json.dumps({"county": "Napa"}), content_type="application/json")
        self.assertEqual(response.json()["view_count"], 2)

    def test_simulator_lists_drawn_counties(self):
        CountyPolygon.objects.create(county="Atlantis", points="1,2 3,4 5,6")
        User.objects.create_user("staff", password="pw-for-tests-123", is_staff=True)
        self.client.login(username="staff", password="pw-for-tests-123")  # edit dropdown is staff-only
        self.assertContains(self.client.get(reverse("simulator")), "Atlantis")


class CoreWorkflowSmokeTests(TestCase):
    """Non-ML parts of the application keep working."""

    def setUp(self):
        self.parent = Container.objects.create(title="Estates", slug="estates")
        self.child = Container.objects.create(title="Freehold", slug="freehold", parent=self.parent)
        Definition.objects.create(container=self.child, slug="freehold", definition="/b Owned /b land")
        self.user = User.objects.create_user("learner", password="pw-for-tests-123")

    def test_public_pages(self):
        for name in ("home", "definitions", "login", "register"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)
        self.assertContains(self.client.get(reverse("container_detail", args=["freehold"])), "<strong>Owned</strong>")
        self.assertEqual(self.client.get(reverse("search_api"), {"q": "free"}).json()["results"][0]["title"], "Freehold")

    def test_login_progress_and_bookmark(self):
        self.assertTrue(self.client.login(username="learner", password="pw-for-tests-123"))
        self.assertEqual(self.client.get(reverse("learning_progress")).status_code, 200)
        toggled = self.client.post(
            reverse("toggle_container_status_api"), json.dumps({"container_slug": "freehold"}),
            content_type="application/json",
        )
        self.assertEqual(toggled.json()["new_status"], "seen")
        bookmark = self.client.post(reverse("toggle_bookmark", args=["freehold"]), {"topic_title": "Freehold"})
        self.assertEqual(bookmark.status_code, 302)
        self.assertContains(self.client.get(reverse("my_bookmarks")), "Freehold")

    def test_staff_pages_require_staff(self):
        self.client.login(username="learner", password="pw-for-tests-123")
        self.assertEqual(self.client.get(reverse("edit_container", args=["freehold"])).status_code, 302)


class SecurityFixTests(TestCase):
    """Open redirect, XSS escaping and LOGIN_URL behaviour."""

    def setUp(self):
        self.user = User.objects.create_user("sec", "sec@example.com", "pw12345!")
        self.container = Container.objects.create(title="Sec Box", slug="sec-box")

    def _login(self, referrer):
        return self.client.post(
            reverse("login"),
            {"username": "sec", "password": "pw12345!", "referrer": referrer},
        )

    def test_login_rejects_offsite_redirect(self):
        resp = self._login("https://example.com/evil")
        self.assertRedirects(resp, reverse("home"), fetch_redirect_response=False)

    def test_login_allows_local_path(self):
        resp = self._login("/definitions/")
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(resp["Location"], "/definitions/")

    def test_logout_requires_post(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)

    def test_logout_rejects_offsite_referer(self):
        self.client.force_login(self.user)
        resp = self.client.post(reverse("logout"), HTTP_REFERER="https://example.com/x")
        self.assertRedirects(resp, reverse("home"), fetch_redirect_response=False)

    def test_script_in_definition_is_escaped(self):
        Definition.objects.create(
            container=self.container,
            slug="xss",
            definition="<script>alert(1)</script> /b bold /b",
        )
        resp = self.client.get(
            reverse("container_detail", args=[self.container.slug])
        )
        self.assertContains(resp, "&lt;script&gt;alert(1)&lt;/script&gt;")
        self.assertNotContains(resp, "<script>alert(1)</script>")
        self.assertContains(resp, "<strong>bold</strong>")

    def test_edit_page_redirects_anonymous_to_login(self):
        url = reverse("edit_container", args=[self.container.slug])
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(resp["Location"].startswith("/login/"))
