"""The location card of the mobile app (mobile/app.html).

The page's own script runs in Node.js with a stand-in for the few browser
objects it uses, and the test plays the browser's location answers to it.
"""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

APP_HTML = Path(__file__).parent.parent.parent / "mobile" / "app.html"
NODE = shutil.which("node")

pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js is not installed")

NO_POSITION = {"lon": "—", "region": "—", "api": "api.eosim.io"}
PARIS = {"coords": {"latitude": 48.85661, "longitude": 2.35222}}
PARIS_SHOWN = {
    "lat": "48.85661",
    "lon": "2.35222",
    "region": "Europe/Africa",
    "api": "eu.api.eosim.io",
}
TOKYO = {"coords": {"latitude": 35.6895, "longitude": 139.69171}}

# Error codes of the Geolocation API.
DENIED = {"code": 1}
UNAVAILABLE = {"code": 2}
TIMEOUT = {"code": 3}

HARNESS = """
const { page, script, answers } = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const elements = {};
const element = (id) => elements[id] ??= {
  textContent: page[id] ?? '', children: [], classList: { add() {}, remove() {} },
};
let ready, onPosition, onError;
const document = {
  documentElement: {}, getElementById: element, querySelectorAll: () => [],
  addEventListener: (name, handler) => { ready = handler; },
};
const geolocation = { watchPosition(ok, failed) { onPosition = ok; onError = failed; } };
const navigator = answers === null ? {} : { geolocation };
const localStorage = { getItem: () => null, setItem() {} };
const fetch = async () => { throw new Error('no network in this test'); };
new Function('document', 'navigator', 'localStorage', 'fetch', 'setInterval', script)(
  document, navigator, localStorage, fetch, () => {});
ready();
for (const answer of answers ?? []) {
  if (answer.coords) onPosition(answer);
  else onError({ PERMISSION_DENIED: 1, POSITION_UNAVAILABLE: 2, TIMEOUT: 3, ...answer });
}
const text = (id) => element(id).textContent;
console.log(JSON.stringify({
  lat: text('gpsLat'), lon: text('gpsLon'), region: text('gpsRegion'), api: text('gpsApiRegion'),
}));
"""


def location_card(answers):
    """Return the four values on the card after the browser gave ``answers``.

    ``None`` stands for a browser without a location service.
    """
    html = APP_HTML.read_text(encoding="utf-8")
    script = re.search(r"<script>(.*)</script>", html, re.S).group(1)
    page = dict(re.findall(r'<span class="gps-value" id="(\w+)">([^<]*)</span>', html))
    assert len(page) == 4
    result = subprocess.run(
        [NODE, "-e", HARNESS],
        input=json.dumps({"page": page, "script": script, "answers": answers}),
        capture_output=True,
        encoding="utf-8",
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


@pytest.mark.parametrize(
    ("error", "message"),
    [(DENIED, "Permission denied"), (UNAVAILABLE, "Not available"), (TIMEOUT, "Timed out")],
    ids=["denied", "unavailable", "timeout"],
)
class TestLocationErrors:
    def test_error_before_any_position(self, error, message):
        assert location_card([error]) == {"lat": message, **NO_POSITION}

    def test_error_after_a_position(self, error, message):
        assert location_card([PARIS, error]) == {"lat": message, **NO_POSITION}

    def test_position_after_an_error(self, error, message):
        assert location_card([error, PARIS]) == PARIS_SHOWN


def test_browser_without_location_service():
    assert location_card(None) == {"lat": "Not available", **NO_POSITION}


def test_waiting_for_the_first_answer():
    assert location_card([]) == {"lat": "Acquiring...", **NO_POSITION, "lon": "Acquiring..."}


def test_card_follows_the_position():
    assert location_card([PARIS]) == PARIS_SHOWN
    assert location_card([PARIS, TOKYO]) == {
        "lat": "35.68950",
        "lon": "139.69171",
        "region": "Asia/Pacific",
        "api": "ap.api.eosim.io",
    }
