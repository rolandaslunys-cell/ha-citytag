import time
import json
import base64
import os
import threading
import webbrowser
from http.server import HTTPServer, SimpleHTTPRequestHandler
from datetime import datetime
import requests
from cryptography.hazmat.decrepit.ciphers import algorithms
from cryptography.hazmat.primitives.ciphers import Cipher, modes
from cryptography.hazmat.primitives import padding

UID = 292638
TOKEN = "BasZC3OLam2DAGhF8XHGRZ5L"
TIKRINIMO_INTERVALAS_SEK = 300
DUOMENU_FAILAS = r"C:\ManoCityTag\keliones.json"
URL = "https://" + "citytag.yuminstall.top/api/interface/v2/device3/" + str(UID)

HEADERS = {
    "channel": "china",
    "Content-Type": "application/json; charset=utf-8",
    "lanuage": "lt_LT",
    "User-Agent": "Android-14/CityTag-1.9.6",
    "X-Access-Token": TOKEN
}

def encrypt_3des(plain_text: str, key: str) -> str:
    cipher = Cipher(algorithms.TripleDES(key.encode("utf-8")), modes.ECB())
    encryptor = cipher.encryptor()
    padder = padding.PKCS7(64).padder()
    padded_data = padder.update(plain_text.encode("utf-8")) + padder.finalize()
    encrypted = encryptor.update(padded_data) + encryptor.finalize()
    return base64.b64encode(encrypted).decode("utf-8")

def decrypt_3des(b64_text: str, key: str) -> str:
    cipher = Cipher(algorithms.TripleDES(key.encode("utf-8")), modes.ECB())
    decryptor = cipher.decryptor()
    decrypted_padded = decryptor.update(base64.b64decode(b64_text)) + decryptor.finalize()
    unpadder = padding.PKCS7(64).unpadder()
    unpadded = unpadder.update(decrypted_padded) + unpadder.finalize()
    return unpadded.decode("utf-8")

def ikrauti_istorija():
    if os.path.exists(DUOMENU_FAILAS):
        with open(DUOMENU_FAILAS, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def issaugoti_istorija(istorija):
    with open(DUOMENU_FAILAS, "w", encoding="utf-8") as f:
        json.dump(istorija, f, ensure_ascii=False, indent=2)

def gauti_duomenis():
    payload_json = json.dumps({"pageNo": 1, "pageSize": 10, "uid": UID}, separators=(",", ":"))
    encrypted_body = {"encryption": encrypt_3des(payload_json, TOKEN)}

    response = requests.post(URL, headers=HEADERS, json=encrypted_body, timeout=15)
    resp_json = response.json()

    if resp_json.get("code") != "00000":
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Klaida iš serverio:", resp_json)
        return

    decrypted_data = json.loads(decrypt_3des(resp_json["data"], TOKEN))
    istorija = ikrauti_istorija()
    nauju_tasku = 0

    for tag in decrypted_data:
        sn = tag.get("sn")
        name = tag.get("name")
        lat_lng = tag.get("lastLatLng", "")
        if not lat_lng or "," not in lat_lng:
            continue

        lat, lng = map(float, lat_lng.split(","))
        tag_time = tag.get("timestamp") or tag.get("updatetime")
        battery = tag.get("voltageval") or tag.get("batteryLevel")

        if sn not in istorija:
            istorija[sn] = {"name": name, "points": list()}

        istorija[sn]["name"] = name
        points = istorija[sn]["points"]

        if not points or points[-1]["time"] != tag_time or points[-1]["lat"] != lat or points[-1]["lng"] != lng:
            points.append({
                "time": tag_time,
                "checked_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "lat": lat,
                "lng": lng,
                "battery": battery
            })
            nauju_tasku += 1

    issaugoti_istorija(istorija)
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Patikrinta sėkmingai! Naujų taškų: {nauju_tasku}")

def sekimo_ciklas():
    while True:
        try:
            gauti_duomenis()
        except Exception as e:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Klaida: {e}")
        time.sleep(TIKRINIMO_INTERVALAS_SEK)

if __name__ == "__main__":
    os.chdir(r"C:\ManoCityTag")
    threading.Thread(target=sekimo_ciklas, daemon=True).start()
    server = HTTPServer(("127.0.0.1", 8085), SimpleHTTPRequestHandler)
    print("Programa veikia! Žemėlapis: http://127.0.0")
    webbrowser.open("http://127.0.0")
    server.serve_forever()
