import json
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime

# Canais oficiais (RSS público do YouTube - gratuito, sem chave de API)
CANAIS = [
    {
        "id": 1,
        "p": "Pe. Mário Sartori",
        "i": "MS",
        "c": "YouTube • Padre Mario Sartori",
        "rss": "https://www.youtube.com/feeds/videos.xml?channel_id=UCfW2V21C0lA8jJ6nB4P5P6g",
        "fw": 1
    },
    {
        "id": 2,
        "p": "Frei Gilson",
        "i": "FG",
        "c": "YouTube • Frei Gilson / Som do Monte - OFICIAL",
        "rss": "https://www.youtube.com/feeds/videos.xml?channel_id=UCOk3B18lF3C3V1gG0p7X5Xw",
        "fw": 0
    },
    {
        "id": 3,
        "p": "Instituto Hesed",
        "i": "IH",
        "c": "YouTube • Ir Kelly Patricia OFICIAL / Instituto Hesed",
        "rss": "https://www.youtube.com/feeds/videos.xml?channel_id=UCc9U4R2zR7U0K5p3S8X1Z9w",
        "fw": 0
    }
]

def buscar_ultimo_video(rss_url):
    req = urllib.request.Request(rss_url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        xml_data = resp.read()
    root = ET.fromstring(xml_data)
    ns = {"atom": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
    entry = root.find("atom:entry", ns)
    if entry is None:
        return None
    video_id = entry.find("yt:videoId", ns).text
    title = entry.find("atom:title", ns).text
    return {
        "title": title,
        "url": f"https://youtu.be/{video_id}",
        "thumb": f"https://img.youtube.com/vi/{video_id}/hqdefault.jpg"
    }

def main():
    with open("homilias.json", "r", encoding="utf-8") as f:
        dados = json.load(f)

    hoje = datetime.now().strftime("%d/%m/%Y")
    dados["liturgia"]["data"] = f"Atualizado em {hoje}"

    novas = []
    for canal in CANAIS:
        try:
            vid = buscar_ultimo_video(canal["rss"])
            if vid:
                novas.append({
                    "id": canal["id"],
                    "p": canal["p"],
                    "i": canal["i"],
                    "c": canal["c"],
                    "pl": "youtube",
                    "fl": "YouTube • Vídeo",
                    "d": "Vídeo",
                    "ti": vid["title"],
                    "am": 0,
                    "lk": 0,
                    "it": 0,
                    "fw": canal["fw"],
                    "url": vid["url"],
                    "thumb": vid["thumb"]
                })
        except Exception as e:
            print(f"Erro ao atualizar {canal['p']}: {e}")

    if novas:
        dados["homilias"] = novas
        with open("homilias.json", "w", encoding="utf-8") as f:
            json.dump(dados, f, ensure_ascii=False, indent=2)
        print("homilias.json atualizado com sucesso!")

if __name__ == "__main__":
    main()
