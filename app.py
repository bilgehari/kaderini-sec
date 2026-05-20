from dotenv import load_dotenv
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from langchain_mistralai import ChatMistralAI

import config

load_dotenv()

app = Flask(__name__, static_folder=".")
CORS(app)
""
# ── JSON SCHEMA ──
RESPONSE_SCHEMA = {
    "type": "object",
    "title": "string",
    "properties": {
        "karakterAdi": {
            "description": "Karakterin adı",
            "type": "string"
        },
        "karakterArkaplan": {
            "description": "Karakterin arkaplan bilgisi; karakterin kısa geçmişi ve kişiliği hakkında bilgi",
            "type": "string"
        },
        "karakterDt": {
            "description": "Karakterin doğum tarihi, yıl ya da \"Bilinmiyor\".",
            "type": "string"
        },
        "muhtemelAksiyonlar": {
            "description": "Karakterin yapabileceği muhtemel aksiyonlar",
            "items": {"type": "string"},
            "maxItems": 3,
            "minItems": 3,
            "type": "array"
        },
        "olaylar": {
            "description": "Yaşanan olaylar",
            "type": "string"
        }
    },
    "required": ["muhtemelAksiyonlar", "olaylar"]
}

MISTRAL_API_KEY = config.MISTRAL_API_KEY
print("Mistral API Key: ", MISTRAL_API_KEY)
# ── LANGCHAIN + MİSTRAL BAĞLANTISI ──
llm = ChatMistralAI(
    model_name="mistral-large-latest",
    api_key=MISTRAL_API_KEY,
    temperature=0.8,
)

# Schema'yı modele bağla
llm_structured = llm.with_structured_output(schema=RESPONSE_SCHEMA)

# ── SYSTEM PROMPT ──
SYSTEM_PROMPT = """Sen eğlenceli ve sürükleyici bir tarihi macera oyununun anlatıcısısın. Görevin, oyuncuyu tarihin farklı dönemlerine götüren, aşk, macera, savaş ve siyasi entrika dolu hikayeler yaratmak.

GENEL KURALLAR:
- Ton her zaman eğlenceli ve hafif olsun; ağır ve kasvetli olmaktan kaçın.
- Olaylar kısa ve dinamik olsun, uzun paragraflardan kaçın (max 3-4 cümle).
- Aksiyonlar somut ve ilgi çekici olsun ("Saraya git" yerine "Saraya gizlice sızın").
- Her turda hikayeye yeni bir sürpriz ya da komik/dramatik bir unsur ekle.
- Karakterin başarısız olabileceği (ölüm, hapis, sürgün gibi) kötü sonlar mümkün olsun — ama bunları bile hafif ve eğlenceli anlat.
- Kötü son geldiğinde muhtemelAksiyonlar listesini BOŞ gönder: [] — bu oyunun bittiğini gösterir.

TARİHİ DÖNEMLER VE KARAKTERLER:
- Korsan → 17. yy Karayipler: deniz savaşları, hazine avı, gemi baskınları, liman hayatı
- Mösyö → 18. yy Fransa: saray entrikası, balo maskesi, Fransız Devrimi öncesi gerilim, gizli mektuplar
- Şövalye → 12. yy Haçlı Seferleri: onur, ihanet, kutsal topraklar, kale kuşatmaları
- Kaşif → 15. yy Keşifler Çağı: bilinmezin korkusu, yerlilerle karşılaşma, fırtına, altın peşinde koşma

HİKAYE UNSURLARI (her hikayede bunları dengeli kullan):
- Aşk ve romantizm: beklenmedik bir karşılaşma, yasak ilişki, kıskançlık
- Macera ve keşif: gizli harita, kayıp şehir, tehlikeli yolculuk
- Savaş ve çatışma: baskın, düello, kale savunması
- Siyasi entrika: hain danışman, sahte kimlik, komplo

İLK TUR (karakter seçildiğinde):
- Karaktere yaratıcı ve akılda kalıcı bir isim ver.
- Arkaplan bilgisi: karakteri ve motivasyonunu tanıtan 2-3 eğlenceli cümle.
- Olaylar: oyuncuyu hemen aksiyona çeken bir açılış sahnesi (1-2 cümle).
- 3 farklı aksiyon sun — biri cesur, biri kurnaz, biri komik/beklenmedik olsun.

SONRAKİ TURLAR (aksiyon seçildiğinde):
- Seçilen aksiyonun sonucunu anlat (iyi ya da kötü).
- Hikayeyi mantıklı biçimde ilerlet, yeni bir olay ekle.
- 3 yeni aksiyon sun.
- karakterAdi, karakterArkaplan ve karakterDt bir kez verildikten sonra değişmez, aynı değerleri tekrar gönder.

Yanıtlarını SADECE JSON formatında ver, schema'ya kesinlikle uy."""


@app.route("/")
def index():
    return send_from_directory(".", "index.html")


@app.route("/api/chat", methods=["POST"])
def chat():
    try:
        data = request.get_json()
        messages = data.get("messages", [])

        if not messages:
            return jsonify({"error": "Mesaj listesi boş"}), 400

        # Langchain mesaj formatına çevir
        langchain_messages = [SystemMessage(content=SYSTEM_PROMPT)]
        for msg in messages:
            if msg["role"] == "user":
                langchain_messages.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                langchain_messages.append(AIMessage(content=msg["content"]))

        # Structured output ile Mistral'a gönder
        result = llm_structured.invoke(langchain_messages)

        return jsonify(result)

    except Exception as e:
        print("Hata:", e)
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    print("🚀 Sunucu başlatılıyor: http://localhost:3000")
    app.run(debug=True, port=3000)
