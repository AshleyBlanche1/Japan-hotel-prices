"""The hotel options (33 since 21 Dec 2026), read from hotels.json: the one list every check uses."""
import json
import pathlib
from datetime import date

OPTIONS = json.loads(pathlib.Path(__file__).with_name("hotels.json").read_text())["options"]


def nights(option):
    return (date.fromisoformat(option["checkout"]) - date.fromisoformat(option["checkin"])).days
