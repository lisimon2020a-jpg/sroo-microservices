from flask import Flask, jsonify, request
from flask_restful import Api, Resource
from datetime import datetime

app = Flask(__name__)
api = Api(app)

# In-memory данные (аналог Справочник.Обращения)
appeals = [
    {
        "id": 1,
        "code": "1001",
        "name": "Линия встала, срочно нужен подшипник SKF 6205",
        "text": "Клиент звонил: линия встала, срочно нужен подшипник SKF 6205",
        "status": "Новое",
        "type": "НеисправностьОборудования",
        "typeAI": "НеисправностьОборудования",
        "priority": "Срочный",
        "priorityNumber": 5,
        "priorityNumberAI": 4,
        "tone": "Негативная",
        "sourceType": "Телеграм",
        "chatId": "7001",
        "executorId": 1,
        "classificationConfirmed": False,
        "createdAt": "2026-12-24T10:15:00",
        "sla": {
            "reaction": {"normMinutes": 15, "factMinutes": 3, "status": "completed"},
            "resolution": {"normMinutes": 240, "factMinutes": None, "status": "in_progress"},
            "repeatReaction": {"normMinutes": 30, "factMinutes": None, "status": "not_started"}
        }
    },
    {
        "id": 2,
        "code": "1002",
        "name": "Консультация по запчастям для насоса Grundfos",
        "text": "Нужен подшипник SKF 6205 для насоса Grundfos",
        "status": "ВРаботе",
        "type": "КонсультацияПоЗапчастям",
        "typeAI": "КонсультацияПоЗапчастям",
        "priority": "Высокий",
        "priorityNumber": 4,
        "priorityNumberAI": 3,
        "tone": "Нейтральная",
        "sourceType": "Сайт",
        "chatId": None,
        "executorId": 2,
        "classificationConfirmed": True,
        "createdAt": "2026-12-24T11:00:00",
        "sla": {
            "reaction": {"normMinutes": 30, "factMinutes": 12, "status": "completed"},
            "resolution": {"normMinutes": 480, "factMinutes": None, "status": "in_progress"},
            "repeatReaction": {"normMinutes": 60, "factMinutes": None, "status": "not_started"}
        }
    },
    {
        "id": 3,
        "code": "1003",
        "name": "Вопрос по договору на обслуживание",
        "text": "Хотим продлить договор на обслуживание оборудования",
        "status": "ОжидаетКлиента",
        "type": "ВопросПоДоговору",
        "typeAI": "Прочее",
        "priority": "Средний",
        "priorityNumber": 3,
        "priorityNumberAI": 2,
        "tone": "Позитивная",
        "sourceType": "Почта",
        "chatId": None,
        "executorId": 1,
        "classificationConfirmed": True,
        "createdAt": "2026-12-23T09:30:00",
        "sla": {
            "reaction": {"normMinutes": 60, "factMinutes": 25, "status": "completed"},
            "resolution": {"normMinutes": 1440, "factMinutes": 300, "status": "completed"},
            "repeatReaction": {"normMinutes": 120, "factMinutes": None, "status": "not_started"}
        }
    }
]

VALID_STATUSES = ["Новое", "ВРаботе", "ОжидаетКлиента", "ВозвращеноКлиентом", "Закрыто"]
VALID_TYPES = ["НеисправностьОборудования", "КонсультацияПоЗапчастям", "ВопросПоДоговору", "Жалоба", "Прочее"]


class AppealsList(Resource):
    def get(self):
        """GET /appeals — список обращений (фильтр по status, priorityMin)"""
        status = request.args.get('status')
        priority_min = request.args.get('priorityMin', type=int)
        result = appeals
        if status:
            result = [a for a in result if a["status"] == status]
        if priority_min:
            result = [a for a in result if a["priorityNumber"] >= priority_min]
        return jsonify(result)


class AppealById(Resource):
    def get(self, appeal_id):
        """GET /appeals/<id> — карточка обращения"""
        appeal = next((a for a in appeals if a["id"] == appeal_id), None)
        if not appeal:
            return jsonify({"error": "Обращение не найдено"}), 404
        return jsonify(appeal)

    def put(self, appeal_id):
        """PUT /appeals/<id> — сменить статус / тип / приоритет"""
        appeal = next((a for a in appeals if a["id"] == appeal_id), None)
        if not appeal:
            return jsonify({"error": "Обращение не найдено"}), 404
        data = request.get_json()
        if "status" in data:
            if data["status"] not in VALID_STATUSES:
                return jsonify({"error": f"Недопустимый статус. Допустимо: {VALID_STATUSES}"}), 400
            appeal["status"] = data["status"]
        if "type" in data:
            if data["type"] not in VALID_TYPES:
                return jsonify({"error": f"Недопустимый тип. Допустимо: {VALID_TYPES}"}), 400
            appeal["type"] = data["type"]
        if "priorityNumber" in data:
            p = data["priorityNumber"]
            if not (1 <= p <= 5):
                return jsonify({"error": "Приоритет должен быть 1-5"}), 400
            appeal["priorityNumber"] = p
            labels = {1: "Низкий", 2: "Низкий", 3: "Средний", 4: "Высокий", 5: "Срочный"}
            appeal["priority"] = labels[p]
        if "classificationConfirmed" in data:
            appeal["classificationConfirmed"] = data["classificationConfirmed"]
        return jsonify(appeal)


class AppealCreate(Resource):
    def post(self):
        """POST /appeals — создать обращение (аналог СоздатьОбращениеИзТекстаDeepSeek)"""
        data = request.get_json()
        if not data or "text" not in data:
            return jsonify({"error": "Поле text обязательно"}), 400

        # Имитация классификации DeepSeek
        text_lower = data["text"].lower()
        if "линия" in text_lower or "встала" in text_lower or "срочно" in text_lower:
            ai_type = "НеисправностьОборудования"
            ai_priority = 5
            ai_tone = "Негативная"
        elif "запчасть" in text_lower or "подшипник" in text_lower or "цена" in text_lower:
            ai_type = "КонсультацияПоЗапчастям"
            ai_priority = 3
            ai_tone = "Нейтральная"
        elif "договор" in text_lower:
            ai_type = "ВопросПоДоговору"
            ai_priority = 3
            ai_tone = "Позитивная"
        else:
            ai_type = "Прочее"
            ai_priority = 3
            ai_tone = "Нейтральная"

        # Буст приоритета по тону (бизнес-правило 1С)
        final_priority = ai_priority
        if ai_tone == "Негативная":
            final_priority = min(5, ai_priority + 2)

        labels = {1: "Низкий", 2: "Низкий", 3: "Средний", 4: "Высокий", 5: "Срочный"}
        new_id = max((a["id"] for a in appeals), default=0) + 1
        new_appeal = {
            "id": new_id,
            "code": str(1000 + new_id),
            "name": data["text"][:50] + ("..." if len(data["text"]) > 50 else ""),
            "text": data["text"],
            "status": "Новое",
            "type": ai_type,
            "typeAI": ai_type,
            "priority": labels[final_priority],
            "priorityNumber": final_priority,
            "priorityNumberAI": ai_priority,
            "tone": ai_tone,
            "sourceType": data.get("sourceType", "СозданиеИзФормыОбработки"),
            "chatId": data.get("chatId"),
            "executorId": None,
            "classificationConfirmed": False,
            "createdAt": datetime.now().isoformat(),
            "sla": {
                "reaction": {"normMinutes": 15 if final_priority >= 5 else 30, "factMinutes": None, "status": "not_started"},
                "resolution": {"normMinutes": 240 if final_priority >= 5 else 480, "factMinutes": None, "status": "not_started"},
                "repeatReaction": {"normMinutes": 30, "factMinutes": None, "status": "not_started"}
            }
        }
        appeals.append(new_appeal)
        return jsonify(new_appeal), 201


api.add_resource(AppealsList, '/appeals')
api.add_resource(AppealById, '/appeals/<int:appeal_id>')
api.add_resource(AppealCreate, '/appeals/create')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True)