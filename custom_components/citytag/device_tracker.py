import json, base64, logging
from datetime import timedelta
import requests
from Crypto.Cipher import DES3
from Crypto.Util.Padding import pad, unpad
from homeassistant.components.device_tracker import SourceType
from homeassistant.components.device_tracker.config_entry import TrackerEntity
from homeassistant.util import Throttle

_LOGGER = logging.getLogger(__name__)
MIN_TIME_BETWEEN_UPDATES = timedelta(minutes=5)

UID = 292638
TOKEN = "BasZC3OLam2DAGhF8XHGRZ5L"
URL = "https://" + "citytag.yuminstall.top/api/interface/v2/device3/" + str(UID)

HEADERS = {"channel": "china", "Content-Type": "application/json; charset=utf-8", "lanuage": "lt_LT", "User-Agent": "Android-14/CityTag-1.9.6", "X-Access-Token": TOKEN}

def enc(txt, key):
    cipher = DES3.new(key.encode("utf-8"), DES3.MODE_ECB)
    return base64.b64encode(cipher.encrypt(pad(txt.encode("utf-8"), 8))).decode("utf-8")

def dec(b64, key):
    cipher = DES3.new(key.encode("utf-8"), DES3.MODE_ECB)
    return unpad(cipher.decrypt(base64.b64decode(b64)), 8).decode("utf-8")

def fetch_tags():
    payload = json.dumps({"pageNo": 1, "pageSize": 10, "uid": UID}, separators=(",", ":"))
    r = requests.post(URL, headers=HEADERS, json={"encryption": enc(payload, TOKEN)}, timeout=15).json()
    if r.get("code") == "00000":
        return json.loads(dec(r["data"], TOKEN))
    return list()

def setup_platform(hass, config, add_entities, discovery_info=None):
    tags = fetch_tags()
    entities = [CityTagTracker(t) for t in tags if t.get("sn")]
    add_entities(entities, True)

class CityTagTracker(TrackerEntity):
    def __init__(self, tag_data):
        self._sn = tag_data.get("sn")
        self._name = tag_data.get("name", self._sn)
        self._lat = None
        self._lng = None
        self._battery = None
        self._update_from_dict(tag_data)

    def _update_from_dict(self, d):
        ll = d.get("lastLatLng", "")
        if ll and "," in ll:
            self._lat, self._lng = map(float, ll.split(","))
        bat = d.get("voltageval") or d.get("batteryLevel")
        if bat is not None:
            self._battery = int(bat)

    @property
    def name(self):
        return f"CityTag {self._name}"

    @property
    def unique_id(self):
        return f"citytag_{self._sn.lower()}"

    @property
    def latitude(self):
        return self._lat

    @property
    def longitude(self):
        return self._lng

    @property
    def battery_level(self):
        return self._battery

    @property
    def source_type(self):
        return SourceType.GPS

    @Throttle(MIN_TIME_BETWEEN_UPDATES)
    def update(self):
        for t in fetch_tags():
            if t.get("sn") == self._sn:
                self._update_from_dict(t)
                break
