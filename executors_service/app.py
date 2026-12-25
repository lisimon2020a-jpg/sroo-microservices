from flask import Flask, jsonify, request
from flask_restful import Api, Resource

app = Flask(__name__)
api = Api(app)

# In-memory данные (аналог Справочник.Пользователи + РегистрСведений.НавыкиСотрудников)
executors = [
    {
        "id": 1,
        "name": "Иванов И. И.",
        "specialization": "НеисправностьОборудования",
        "line": "Первая",
        "skillScore": 4.6,
        "openCount": 2,
        "totalQuestions": 20,
        "totalPoints": 92
    },
    {
        "id": 2,
        "name": "Петров П. П.",
        "specialization": "КонсультацияПоЗапчастям",
        "line": "Первая",
        "skillScore": 3.8,
        "openCount": 1,
        "totalQuestions": 15,
        "totalPoints": 57
    },
    {
        "id": 3,
        "name": "Сидоров С. С.",
        "specialization": "ВопросПоДоговору",
        "line": "Вторая",
        "skillScore": 2.5,
        "openCount": 0,
        "totalQuestions": 10,
        "totalPoints": 25
    },
    {
        "id": 4,
        "name": "Козлов К. К.",
        "specialization": "Жалоба",
        "line": "Вторая",
        "skillScore": 1.8,
        "openCount": 0,
        "totalQuestions": 8,
        "totalPoints": 14
    }
]

VALID_SPECIALIZATIONS = [
    "НеисправностьОборудования", "КонсультацияПоЗапчастям",
    "ВопросПоДоговору", "Жалоба", "Прочее"
]


class ExecutorsList(Resource):
    def get(self):
        """GET /executors — список исполнителей (фильтр по specialization, line)"""
        spec = request.args.get('specialization')
        line = request.args.get('line')
        result = executors
        if spec:
            result = [e for e in result if e["specialization"] == spec]
        if line:
            result = [e for e in result if e["line"] == line]
        return jsonify(result)


class ExecutorById(Resource):
    def get(self, exec_id):
        """GET /executors/<id> — карточка исполнителя"""
        executor = next((e for e in executors if e["id"] == exec_id), None)
        if not executor:
            return jsonify({"error": "Исполнитель не найден"}), 404
        return jsonify(executor)


class AssignExecutor(Resource):
    def post(self):
        """POST /executors/assign — подобрать исполнителя (аналог ЗаполнитьИсполнителя)

        Body: { "type": "НеисправностьОборудования", "priority": 5 }
        Логика:
          1. Кандидаты: Специализация = type
          2. Порог: Срочный>4, Высокий>3, Средний>2, Низкий>0
          3. Сортировка: openCount ASC, skillScore DESC
        """
        data = request.get_json()
        if not data or "type" not in data:
            return jsonify({"error": "Поле type обязательно"}), 400

        appeal_type = data["type"]
        priority = data.get("priority", 3)

        if priority >= 5:
            min_score = 4.0
        elif priority == 4:
            min_score = 3.0
        elif priority == 3:
            min_score = 2.0
        else:
            min_score = 0.0

        candidates = [e for e in executors if e["specialization"] == appeal_type]
        candidates = [e for e in candidates if e["skillScore"] > min_score]
        candidates.sort(key=lambda e: (e["openCount"], -e["skillScore"]))

        if not candidates:
            return jsonify({"error": "Не удалось подобрать исполнителя", "assigned": None}), 200

        assigned = candidates[0]
        assigned["openCount"] += 1
        return jsonify({
            "assigned": assigned,
            "candidates": candidates,
            "minScore": min_score
        })


api.add_resource(ExecutorsList, '/executors')
api.add_resource(ExecutorById, '/executors/<int:exec_id>')
api.add_resource(AssignExecutor, '/executors/assign')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5002, debug=True)