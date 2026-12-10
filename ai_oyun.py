import json
import os
import random
import subprocess
import urllib.request

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434/api/chat")
MODEL_NAME = os.environ.get("OLLAMA_MODEL", "qwen2.5-coder:14b")
GODOT_BIN = os.environ.get("GODOT_BIN", "godot")
PROJECT_DIR = os.environ.get("PROJECT_DIR", "./benim_ai_oyunum")
FIKIR_DOSYASI = os.environ.get("FIKIR_DOSYASI", "./fikirler_10000.txt")
EXPORT_PRESET = os.environ.get("EXPORT_PRESET", "Android")
APK_OUT = os.environ.get("APK_OUT", "./benim_oyunum.apk")


def ses_oku(metin: str):
    """Cevabı yazdırır; buraya yerel Piper TTS komutunu bağlayabilirsin."""
    print(f"\nAI: {metin}\n")


def ses_dinle() -> str:
    """Girdiyi alır; buraya yerel faster-whisper kodunu bağlayabilirsin."""
    return input("Sen: ").strip()


def yerel_model_sor(gecmis: list, sicaklik: float = 0.75) -> str:
    istek = {
        "model": MODEL_NAME,
        "messages": gecmis,
        "stream": False,
        "options": {"temperature": sicaklik},
    }
    req = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(istek).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=240) as resp:
        return json.loads(resp.read().decode("utf-8"))["message"]["content"]


def oyun_dosyalarini_kaydet(yanit_metni: str) -> list:
    os.makedirs(PROJECT_DIR, exist_ok=True)
    parcalar = yanit_metni.split("```")
    kaydedilen = []
    for i in range(1, len(parcalar), 2):
        blok = parcalar[i].strip()
        if "\n" not in blok:
            continue
        ilk_satir, icerik = blok.split("\n", 1)
        if ilk_satir.startswith("dosya:"):
            dosya_adi = ilk_satir.replace("dosya:", "", 1).strip()
            tam_yol = os.path.join(PROJECT_DIR, dosya_adi)
            os.makedirs(os.path.dirname(tam_yol), exist_ok=True)
            with open(tam_yol, "w", encoding="utf-8") as f:
                f.write(icerik.strip() + "\n")
            kaydedilen.append(dosya_adi)
    return kaydedilen


def havuzdan_fikir_cek(numara: str = "") -> str:
    if not os.path.exists(FIKIR_DOSYASI):
        return ""
    with open(FIKIR_DOSYASI, "r", encoding="utf-8") as f:
        satirlar = [s.strip() for s in f if s.strip()]
    if not satirlar:
        return ""
    if numara.isdigit():
        idx = int(numara) - 1
        if 0 <= idx < len(satirlar):
            return satirlar[idx]
    return random.choice(satirlar)


def githuba_gonder(mesaj: str = "AI oyun guncellemesi") -> str:
    try:
        subprocess.run(["git", "add", "."], check=True, capture_output=True, text=True)
        subprocess.run(["git", "commit", "-m", mesaj], check=True, capture_output=True, text=True)
        subprocess.run(["git", "push"], check=True, capture_output=True, text=True)
        return "GitHub'a gönderildi. Actions üzerinden APK derlemesini çalıştırabilirsin."
    except subprocess.CalledProcessError as e:
        return f"Git hatası: {e.stderr or e.stdout}"
    except FileNotFoundError:
        return "Git kurulu değil veya bu klasör bir Git deposu değil."


def apk_olustur() -> str:
    os.makedirs(PROJECT_DIR, exist_ok=True)
    komut = [
        GODOT_BIN,
        "--headless",
        "--path",
        PROJECT_DIR,
        "--export-debug",
        EXPORT_PRESET,
        os.path.abspath(APK_OUT),
    ]
    try:
        sonuc = subprocess.run(komut, capture_output=True, text=True)
        if sonuc.returncode == 0:
            return f"APK hazır: {APK_OUT}"
        return f"APK hatası: {sonuc.stderr[-400:]}"
    except FileNotFoundError:
        return "Godot bulunamadı; GODOT_BIN yolunu kontrol et."


sistem = {
    "role": "system",
    "content": (
        "Sen yerel çalışan, hem kullanıcının birebir söylediği oyun fikirlerini "
        "hem de seçilen fikir havuzunu oynanabilir Godot 4 oyununa dönüştüren gelişmiş bir AI'sın. "
        "Kısa konuş. Görsel efektlere, parçacıklara, ışık/renk kontrastına ve akıcı kontrollere önem ver. "
        "Dosyaları şu formatta üret:\n"
        "```dosya:project.godot\n...\n```\n"
        "```dosya:main.tscn\n...\n```\n"
        "```dosya:main.gd\n...\n```\n"
        "İstenirse ```dosya:glow.gdshader\n...\n``` dosyası da ekleyebilirsin."
    ),
}

gecmis = [sistem]
ses_oku("Hazırım. Kendi oyun fikrini söyleyebilir, 'rastgele fikir' diyebilir, 'githuba at' veya 'apk yap' diyebilirsin.")

while True:
    girdi = ses_dinle()
    if not girdi:
        continue

    alt = girdi.lower()
    if alt in ["çık", "cik", "kapat", "exit"]:
        ses_oku("Görüşürüz.")
        break

    if alt in ["apk yap", "apk çıkar", "apk derle"]:
        ses_oku(apk_olustur())
        continue

    if alt in ["githuba at", "github'a at", "push", "githuba gönder"]:
        ses_oku(githuba_gonder())
        continue

    if alt.startswith("rastgele fikir") or alt.startswith("fikir seç"):
        parcalar = girdi.split()
        no = parcalar[-1] if parcalar and parcalar[-1].isdigit() else ""
        secilen = havuzdan_fikir_cek(no)
        if not secilen:
            ses_oku("Fikir dosyası bulunamadı veya boş. Önce fikir üretebilir ya da kendi fikrini doğrudan söyleyebilirsin.")
            continue
        ses_oku(f"Seçilen fikir: {secilen}")
        girdi = f"Şu oyun fikrini görsel efektleriyle birlikte Godot 4 oyunu olarak kur: {secilen}"

    gecmis.append({"role": "user", "content": girdi})
    cevap = yerel_model_sor(gecmis)
    gecmis.append({"role": "assistant", "content": cevap})

    dosyalar = oyun_dosyalarini_kaydet(cevap)
    ses_oku(cevap)
    if dosyalar:
        ses_oku(f"Kaydedilen dosyalar: {', '.join(dosyalar)}.")
