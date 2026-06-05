import unittest
from unittest.mock import MagicMock, mock_open, patch

from report_service import ReportService


class TestReportService(unittest.TestCase):
    def setUp(self):
        self.service = ReportService(output_dir="reports")
        self.data = [
            {"user": "alice", "score": 95},
            {"user": "bob", "score": 88},
        ]
        self.fixed_datetime = "2026-03-05T10:30:00"

    def tearDown(self):
        self.service.last_report_path = None
        self.service.generated_count = 0

    @patch("report_service.datetime")
    @patch("report_service.json.dump")
    @patch("report_service.open", new_callable=mock_open)
    def test_generate_report_success_writes_json_and_updates_state(
        self, open_mock, json_dump_mock, datetime_mock
    ):
        datetime_mock.now.return_value.isoformat.return_value = self.fixed_datetime

        result = self.service.generate_report(self.data, "users.json")

        self.assertEqual(result, "reports/users.json")
        open_mock.assert_called_once_with("reports/users.json", "w", encoding="utf-8")
        json_dump_mock.assert_called_once()
        payload, file_obj = json_dump_mock.call_args.args
        self.assertEqual(payload["generated_at"], self.fixed_datetime)
        self.assertEqual(payload["count"], 2)
        self.assertEqual(payload["items"], self.data)
        self.assertIs(file_obj, open_mock())
        self.assertEqual(json_dump_mock.call_args.kwargs, {"ensure_ascii": False, "indent": 2})
        open_mock.return_value.__enter__.assert_called_once_with()
        open_mock.return_value.__exit__.assert_called_once()
        self.assertEqual(self.service.last_report_path, "reports/users.json")
        self.assertEqual(self.service.generated_count, 1)

    @patch("report_service.datetime")
    @patch("report_service.json.dump")
    @patch("report_service.open", new_callable=mock_open)
    def test_generate_report_empty_data_raises_and_does_not_open_file(
        self, open_mock, json_dump_mock, datetime_mock
    ):
        with self.assertRaisesRegex(ValueError, "Report data must not be empty"):
            self.service.generate_report([], "empty.json")

        open_mock.assert_not_called()
        json_dump_mock.assert_not_called()
        datetime_mock.now.assert_not_called()
        self.assertIsNone(self.service.last_report_path)
        self.assertEqual(self.service.generated_count, 0)

    def test_generate_report_with_patch_multiple_and_json_payload(self):
        open_double = mock_open()
        datetime_double = MagicMock()
        json_double = MagicMock()
        datetime_double.now.return_value.isoformat.return_value = self.fixed_datetime

        with patch.multiple(
            "report_service",
            open=open_double,
            datetime=datetime_double,
            json=json_double,
            create=True,
        ):
            result = self.service.generate_report(self.data)

        self.assertEqual(result, "reports/report.json")
        open_double.assert_called_once_with("reports/report.json", "w", encoding="utf-8")
        datetime_double.now.assert_called_once_with()
        json_double.dump.assert_called_once()
        written_payload = json_double.dump.call_args.args[0]
        self.assertDictEqual(
            written_payload,
            {
                "generated_at": self.fixed_datetime,
                "count": 2,
                "items": self.data,
            },
        )
        self.assertEqual(json_double.dump.call_args.kwargs, {"ensure_ascii": False, "indent": 2})
        open_double.return_value.__enter__.assert_called_once_with()
        open_double.return_value.__exit__.assert_called_once()
        self.assertEqual(self.service.last_report_path, "reports/report.json")
        self.assertEqual(self.service.generated_count, 1)

    @patch("report_service.datetime")
    @patch("report_service.json.dump")
    @patch("report_service.open", new_callable=mock_open)
    def test_generate_report_can_be_called_multiple_times_and_counts_calls(
        self, open_mock, json_dump_mock, datetime_mock
    ):
        datetime_mock.now.return_value.isoformat.return_value = self.fixed_datetime

        first_path = self.service.generate_report(self.data, "first.json")
        second_path = self.service.generate_report(self.data, "second.json")

        self.assertEqual(first_path, "reports/first.json")
        self.assertEqual(second_path, "reports/second.json")
        self.assertEqual(open_mock.call_count, 2)
        open_mock.assert_any_call("reports/first.json", "w", encoding="utf-8")
        open_mock.assert_any_call("reports/second.json", "w", encoding="utf-8")
        self.assertEqual(json_dump_mock.call_count, 2)
        self.assertEqual(datetime_mock.now.call_count, 2)
        self.assertEqual(self.service.last_report_path, "reports/second.json")
        self.assertEqual(self.service.generated_count, 2)


if __name__ == "__main__":
    unittest.main()
