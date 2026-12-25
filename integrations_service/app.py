from flask import Flask, jsonify, request
from flask_restful import Api, Resource
from datetime import datetime

app = Flask(__name__)
api = Api(app)

# In-memory данные (аналог Справочник.НастройкиПодключения)
settings = [
    {
        "key": "ПодключениеDeepSeek",
        "name": "DeepSeek",
        "url": "https://api.deepseek.com",
        "token": "sk-****",
        "methods": ["/chat/completions"],
        "systemPrompt": "Ты — классификатор обращений... Верни ТОЛЬКО JSON...",
        "draftPrompt": "Ты — оператор технической поддержки... Не выдумывай цены...",
        "timeoutSeconds": 90
    },
    {
        "key": "ПодключениеYandexSpeechKit",
        "name": "Yandex SpeechKit",
        "url": "https://stt.api.cloud.yandex.net",
        "token": "yandex-****",
        "methods": ["/speech/v0/stt:recognize"],
        "systemPrompt": None,
        "draftPrompt": None,
        "timeoutSeconds": 90
    },
    {
        "key": "Telegram",
        "name": "Telegram Bot",
        "url": "https://api.telegram.org",
        "token": "123456:ABC-****",
        "methods": ["/getUpdates", "/sendMessage"],
        "systemPrompt": None,
        "draftPrompt": None,
        "timeoutSeconds": 30
    },
    {
        "key": "AmoCRM",
        "name": "AmoCRM",
        "url": "https://company.amocrm.ru",
        "token": "amocrm-****",
        "methods": ["/api/v1/contacts"],
        "systemPrompt": None,
        "draftPrompt": None,
        "timeoutSeconds": 30
    },
    {
        "key": "СервисДескЭлемент",
        "name": "1С:Элемент",
        "url": "https://element.example.local",
        "token": "elem-****",
        "methods": ["/oauth/token", "/PUT_Request"],
        "systemPrompt": None,
        "draftPrompt": None,
        "timeoutSeconds": 90
    },
    {
        "key": "ОпубликованныйСервер",
        "name": "FAQ Server",
        "url": "http://localhost:8000",
        "token": None,
        "methods": ["/fast_answer", "/faq"],
        "systemPrompt": None,
        "draftPrompt": None,
        "timeoutSeconds": 90
    },
    {
        "key": "ПодключениеGemini",
        "name": "Gemini (резерв)",
        "url": "https://generativelanguage.googleapis.com",
        "token": "gemini-****",
        "methods": ["/v1beta/models/gemini-pro:generateContent"],
        "systemPrompt": None,
        "draftPrompt": None,
        "timeoutSeconds": 15
    },
    {
        "key": "Прокси",
        "name": "HTTP Proxy",
        "url": "http://proxy.example.local",
        "token": None,
        "methods": [],
        "systemPrompt": None,
        "draftPrompt": None,
        "timeoutSeconds": 30
    }
]

# In-memory лог (аналог РегистрСведений.СтатусыHTTPЗапросов)
http_log = [
    {
        "id": 1,
        "period": "2026-12-24T10:15:02",
        "action": "ОтправкаТекстаИИ",
        "httpStatus": 200,
        "description": "Классификация обращения через DeepSeek успешна"
    },
    {
        "id": 2,
        "period": "2026-12-24T10:15:03",
        "action": "СозданиеОбращенияНаОснованииИсточника",
        "httpStatus": 200,
        "description": "На основании источника было создано новое обращение 1"
    },
    {
        "id": 3,
        "period": "2026-12-24T11:00:01",
        "action": "ПолучениеДанныхИзТГ",
        "httpStatus": 200,
        "description": "Источник обращения успешно создан и заполнен данными из ТГ"
    },
    {
        "id": 4,
        "period": "2026-12-24T11:05:00",
        "action": "ПоискОтветаВFAQ",
        "httpStatus": 200,
        "description": "Ответ из FAQ найден"
    },
    {
        "id": 5,
        "period": "2026-12-24T12:00:00",
        "action": "ОтправкаДанныхВЭлемент",
        "httpStatus": 200,
        "description": "Данные отправлены в Элемент"
    }
]

VALID_ACTIONS = [
    "СозданиеИсточникаДаннымиИзЭлемента",
    "ОбновлениеОбращенийДаннымиИзЭлемента",
    "ПолучениеДанныхИзЭлемента",
    "ПолучениеДанныхИзТГ",
    "ОбновлениеОбращенийДаннымиИзТГ",
    "ОтправкаТекстаИИ",
    "ПоискОтветаВFAQ",
    "СозданиеОбращенияНаОснованииИсточника",
    "ОтправкаДанныхВЭлемент"
]


class SettingsList(Resource):
    def get(self):
        """GET /integrations/settings — список настроек подключения"""
        return jsonify(settings)


class SettingByKey(Resource):
    def get(self, key):
        """GET /integrations/settings/<key> — получить настройку"""
        s = next((x for x in settings if x["key"] == key), None)
        if not s:
            return jsonify({"error": f"Настройка '{key}' не найдена"}), 404
        return jsonify(s)

    def put(self, key):
        """PUT /integrations/settings/<key> — изменить настройку (промпт, URL, токен)"""
        s = next((x for x in settings if x["key"] == key), None)
        if not s:
            return jsonify({"error": f"Настройка '{key}' не найдена"}), 404
        data = request.get_json()
        for field in ["url", "systemPrompt", "draftPrompt", "timeoutSeconds"]:
            if field in data:
                s[field] = data[field]
        if "token" in data and data["token"]:
            s["token"] = data["token"][:3] + "****"
        return jsonify(s)


class HttpLogList(Resource):
    def get(self):
        """GET /integrations/http-log — лог HTTP-запросов"""
        action = request.args.get('action')
        result = http_log
        if action:
            result = [l for l in result if l["action"] == action]
        return jsonify(result)


class HttpLogCreate(Resource):
    def post(self):
        """POST /integrations/http-log — добавить запись в лог"""
        data = request.get_json()
        if not data or "action" not in data:
            return jsonify({"error": "Поле action обязательно"}), 400
        if data["action"] not in VALID_ACTIONS:
            return jsonify({"error": f"Недопустимое действие. Допустимо: {VALID_ACTIONS}"}), 400
        new_id = max((l["id"] for l in http_log), default=0) + 1
        entry = {
            "id": new_id,
            "period": datetime.now().isoformat(),
            "action": data["action"],
            "httpStatus": data.get("httpStatus", 200),
            "description": data.get("description", "")
        }
        http_log.append(entry)
        return jsonify(entry), 201


api.add_resource(SettingsList, '/integrations/settings')
api.add_resource(SettingByKey, '/integrations/settings/<string:key>')
api.add_resource(HttpLogList, '/integrations/http-log')
api.add_resource(HttpLogCreate, '/integrations/http-log/create')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5003, debug=True)