import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime

# 3 Canais oficiais (o robô descobre o channel_id real sozinho a partir do @)
CANAIS = [
    {
        "id": 1,
        "p": "Pe. Mário Sartori",
        "i": "MS",
        "c": "YouTube • Padre Mario Sartori",
        "url_canal": "https://www.youtube.com/@padremariosartori",
        "palavras_chave": ["homilia", "evangelho"],
        "fw": 1
    },
    {
        "id": 2,
        "p": "Frei Gilson",
        "i": "FG",
        "c": "YouTube • Frei Gilson / Som do Monte - OFICIAL",
        "url_canal": "https://www.youtube.com/@freigilsonsomdomonteoficial",
        "palavras_chave": ["meditação da palavra", "homilia", "evangelho", "meditação"],
        "fw": 0
    },
    {
        "id": 3,
        "p": "Instituto Hesed",
        "i": "IH",
        "c": "YouTube • Ir Kelly Patricia OFICIAL / Instituto Hesed",
        "url_canal": "https://www.youtube.com/@institutohesed",
        "palavras_chave": ["palavra de deus", "evangelho", "liturgia"],
        "fw": 0
    }
]

def descobrir_channel_id(url_canal):
    req = urllib.request.Request(
        url_canal,
        headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        html = resp.read().decode("utf-8", errors="ignore")

    for padrao in [
        r'<meta itemprop="channelId" content="(UC[\w-]+)"',
        r'"channelId":"(UC[\w-]+)"',
        r'https://www\.youtube\.com/feeds/videos\.xml\?channel_id=(UC[\w-]+)'
    ]:
        match = re.search(padrao, html)
        if match:
            return match.group(1)
    return None

def buscar_ultimo_video(channel_id, palavras_chave):
    rss_url = f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"
    req = urllib.request.Request(rss_url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        xml_data = resp.read()

    root = ET.fromstring(xml_data)
    ns = {"atom": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
    entries = root.findall("atom:entry", ns)

    if not entries:
        return None

    # Procura o vídeo mais recente que contenha uma das palavras-chave no título
    for entry in entries:
        title = entry.find("atom:title", ns).text or ""
        title_lower = title.lower()
        if any(p.lower() in title_lower for p in palavras_chave):
            video_id = entry.find("yt:videoId", ns).text
            return {
                "title": title,
                "url": f"https://youtu.be/{video_id}",
                "thumb": f"https://img.youtube.com/vi/{video_id}/hqdefault.jpg"
            }

    # Se nenhum bater com a palavra-chave, pega o último vídeo postado
    entry = entries[0]
    video_id = entry.find("yt:videoId", ns).text
    title = entry.find("atom:title", ns).text or ""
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
            cid = descobrir_channel_id(canal["url_canal"])
            if not cid:
                print(f"Não encontrei channel_id para {canal['p']}")
                continue

            vid = buscar_ultimo_video(cid, canal["palavras_chave"])
            if vid:
                print(f"OK {canal['p']}: {vid['title']}")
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
    else:
        print("Nenhum vídeo novo encontrado.")

if __name__ == "__main__":
    main()
