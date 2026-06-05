import unittest
from unittest.mock import MagicMock, call, patch

from weather_service import WeatherAPI, WeatherService


class TestWeatherService(unittest.TestCase):
    def setUp(self):
        self.api = WeatherAPI()
        self.clock = MagicMock(return_value=1000.0)
        self.service = WeatherService(self.api, ttl_seconds=60, clock=self.clock)

    def tearDown(self):
        self.service.clear_cache()
        self.clock.reset_mock()

    @patch.object(WeatherAPI, "get_temperature", return_value=21.5)
    def test_first_call_calls_api_and_saves_to_cache(self, get_temperature_mock):
        result = self.service.get_temperature("Moscow")

        self.assertEqual(result, 21.5)
        get_temperature_mock.assert_called_once_with("Moscow")
        self.clock.assert_called_once_with()
        self.assertIn("Moscow", self.service.cache)
        self.assertEqual(self.service.cache["Moscow"], (21.5, 1000.0))

    @patch.object(WeatherAPI, "get_temperature", return_value=18.0)
    def test_second_call_uses_cache_and_does_not_call_api_again(self, get_temperature_mock):
        first = self.service.get_temperature("Paris")
        second = self.service.get_temperature("Paris")

        self.assertEqual(first, 18.0)
        self.assertEqual(second, 18.0)
        get_temperature_mock.assert_called_once_with("Paris")
        self.assertEqual(get_temperature_mock.call_count, 1)
        self.assertEqual(self.clock.call_count, 2)
        self.assertEqual(self.service.cache["Paris"], (18.0, 1000.0))

    @patch.object(WeatherAPI, "get_temperature", side_effect=[10.0, 20.0])
    def test_multiple_cities_use_side_effect_and_independent_cache_entries(self, get_temperature_mock):
        moscow_temperature = self.service.get_temperature("Moscow")
        berlin_temperature = self.service.get_temperature("Berlin")

        self.assertEqual(moscow_temperature, 10.0)
        self.assertEqual(berlin_temperature, 20.0)
        self.assertEqual(get_temperature_mock.call_count, 2)
        get_temperature_mock.assert_has_calls([call("Moscow"), call("Berlin")])
        self.assertEqual(self.service.cache["Moscow"], (10.0, 1000.0))
        self.assertEqual(self.service.cache["Berlin"], (20.0, 1000.0))

    @patch.object(WeatherAPI, "get_temperature", side_effect=[7.0, 9.0])
    def test_expired_ttl_calls_api_again_and_replaces_cache(self, get_temperature_mock):
        self.clock.side_effect = [100.0, 120.0, 161.0]

        first = self.service.get_temperature("London")
        second = self.service.get_temperature("London")
        third = self.service.get_temperature("London")

        self.assertEqual((first, second, third), (7.0, 7.0, 9.0))
        self.assertEqual(get_temperature_mock.call_count, 2)
        get_temperature_mock.assert_has_calls([call("London"), call("London")])
        self.assertEqual(self.clock.call_count, 3)
        self.assertEqual(self.service.cache["London"], (9.0, 161.0))

    @patch.object(WeatherAPI, "get_temperature", side_effect=TimeoutError("timeout"))
    def test_api_exception_is_wrapped_and_value_is_not_cached(self, get_temperature_mock):
        with self.assertRaisesRegex(RuntimeError, "Weather API error for Rome: timeout"):
            self.service.get_temperature("Rome")

        get_temperature_mock.assert_called_once_with("Rome")
        self.assertNotIn("Rome", self.service.cache)
        self.assertEqual(self.service.cache, {})

    @patch.object(WeatherAPI, "get_temperature")
    def test_empty_city_raises_value_error_and_does_not_call_api(self, get_temperature_mock):
        with self.assertRaisesRegex(ValueError, "City must not be empty"):
            self.service.get_temperature("   ")

        get_temperature_mock.assert_not_called()
        self.clock.assert_not_called()
        self.assertEqual(self.service.cache, {})

    @patch.object(WeatherAPI, "get_temperature", return_value=5.0)
    def test_city_is_stripped_before_api_call_and_cache_key_is_normalized(self, get_temperature_mock):
        result = self.service.get_temperature("  Oslo  ")

        self.assertEqual(result, 5.0)
        get_temperature_mock.assert_called_once_with("Oslo")
        self.assertIn("Oslo", self.service.cache)
        self.assertNotIn("  Oslo  ", self.service.cache)


if __name__ == "__main__":
    unittest.main()
