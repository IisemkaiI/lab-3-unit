"""Report generation service used for unit testing practice."""

from __future__ import annotations

import json
import os
from datetime import datetime
from typing import Any


class ReportService:
    """Generate JSON reports and keep basic generation state."""

    def __init__(self, output_dir: str = ".") -> None:
        self.output_dir = output_dir
        self.last_report_path: str | None = None
        self.generated_count = 0

    def generate_report(self, data: list[dict[str, Any]], filename: str = "report.json") -> str:
        """Generate a JSON report file and return the report path.

        Raises:
            ValueError: if data is empty.
        """
        if not data:
            raise ValueError("Report data must not be empty")

        report = {
            "generated_at": datetime.now().isoformat(),
            "count": len(data),
            "items": data,
        }
        path = os.path.join(self.output_dir, filename)

        with open(path, "w", encoding="utf-8") as file_obj:
            json.dump(report, file_obj, ensure_ascii=False, indent=2)

        self.last_report_path = path
        self.generated_count += 1
        return path
