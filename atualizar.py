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

def atualizar_liturgia(dados):
    hoje = datetime.now()
    url = f"https://liturgia.up.railway.app/v2/?dia={hoje.day}&mes={hoje.month}&ano={hoje.year}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            lit = json.loads(resp.read().decode("utf-8"))

        # Garante que o dicionário liturgia existe
        lit_atual = dados.setdefault("liturgia", {})

        # Atualiza data
        lit_atual["data"] = lit.get("data") or f"Atualizado em {hoje.strftime('%d/%m/%Y')}"

        # Atualiza título da celebração / liturgia do dia
        if lit.get("liturgia"):
            lit_atual["titulo"] = lit["liturgia"]

        # Atualiza selo de tempo/cor litúrgica
        if lit.get("cor"):
            lit_atual["tempo"] = lit["cor"]

        # Atualiza Evangelho (referência e frase curta)
        evangelhos = lit.get("leituras", {}).get("evangelho", [])
        if evangelhos:
            ev = evangelhos[0]
            ref = ev.get("referencia", "")
            texto = ev.get("texto", "").strip()
            if ref:
                lit_atual["evangelho"] = f"Evangelho: {ref}"
            if texto:
                # Pega a primeira frase ou primeiros 110 caracteres
                frase = texto.split(".")[0].strip()
                if len(frase) > 110:
                    frase = frase[:107].rstrip() + "..."
                lit_atual["frase"] = f'"{frase}."'

        print(f"OK Liturgia: {lit_atual.get('titulo')} | {lit_atual.get('evangelho')}")
    except Exception as e:
        print(f"Erro ao atualizar liturgia: {e}")
        dados.setdefault("liturgia", {})["data"] = f"Atualizado em {hoje.strftime('%d/%m/%Y')}"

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

    for entry in entries:
        title = entry.find("atom:title", ns).text or ""
        if any(p.lower() in title.lower() for p in palavras_chave):
            video_id = entry.find("yt:videoId", ns).text
            return {
                "title": title,
                "url": f"https://youtu.be/{video_id}",
                "thumb": f"https://img.youtube.com/vi/{video_id}/hqdefault.jpg"
            }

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

    # 1. Atualiza o card inicial com a Liturgia Diária
    atualizar_liturgia(dados)

    # 2. Atualiza os vídeos dos 3 canais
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

if __name__ == "__main__":
    main()
