from flask import Flask, render_template, request, jsonify
import requests

app = Flask(__name__)

API_GATEWAY_URL = "http://localhost:8000"


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/appeals')
def appeals():
    try:
        resp = requests.get(f"{API_GATEWAY_URL}/appeals", timeout=10)
        data = resp.json()
    except Exception as e:
        data = []
        error = str(e)
    else:
        error = None
    return render_template('appeals.html', appeals=data, error=error)


@app.route('/appeals/create', methods=['POST'])
def create_appeal():
    text = request.form.get('text', '')
    source_type = request.form.get('sourceType', 'СозданиеИзФормыОбработки')
    try:
        resp = requests.post(
            f"{API_GATEWAY_URL}/appeals/create",
            json={"text": text, "sourceType": source_type},
            timeout=10
        )
        if resp.status_code == 201:
            return redirect('/appeals')
    except Exception:
        pass
    return redirect('/appeals')


@app.route('/executors')
def executors():
    try:
        resp = requests.get(f"{API_GATEWAY_URL}/executors", timeout=10)
        data = resp.json()
    except Exception as e:
        data = []
        error = str(e)
    else:
        error = None
    return render_template('executors.html', executors=data, error=error)


@app.route('/integrations')
def integrations():
    try:
        resp_settings = requests.get(f"{API_GATEWAY_URL}/integrations/settings", timeout=10)
        settings = resp_settings.json()
        resp_log = requests.get(f"{API_GATEWAY_URL}/integrations/http-log", timeout=10)
        log = resp_log.json()
    except Exception as e:
        settings = []
        log = []
        error = str(e)
    else:
        error = None
    return render_template('integrations.html', settings=settings, log=log, error=error)


from flask import redirect

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5004, debug=True)