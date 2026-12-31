from flask import Flask, render_template, request, jsonify, send_from_directory
from werkzeug.utils import secure_filename
import requests, json, os, uuid, time

BASE = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE, 'uploads')
OUTPUT_DIR = os.path.join(BASE, 'downloads')
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)
app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 30 * 1024 * 1024
COMFY = os.environ.get('COMFY_URL', 'http://127.0.0.1:8188').rstrip('/')
CONFIG_PATH = os.path.join(BASE, 'workflow_config.json')


def config():
    if not os.path.exists(CONFIG_PATH):
        return {}
    with open(CONFIG_PATH, encoding='utf-8') as f:
        return json.load(f)

@app.get('/')
def home():
    return render_template('index.html')

@app.get('/api/status')
def status():
    try:
        r = requests.get(COMFY + '/system_stats', timeout=3)
        r.raise_for_status()
        return jsonify(connected=True, comfy_url=COMFY)
    except Exception as e:
        return jsonify(connected=False, comfy_url=COMFY, error=str(e)), 200

@app.post('/api/generate')
def generate():
    cfg = config()
    mode = request.form.get('mode', 't2v')
    workflow_path = os.path.join(BASE, f'workflow_api_{mode}.json')
    if not os.path.exists(workflow_path):
        workflow_path = os.path.join(BASE, 'workflow_api.json')
    if not os.path.exists(workflow_path):
        return jsonify(error='workflow_api.json नहीं मिला। ComfyUI से API-format workflow export करके इस फोल्डर में रखें।'), 400
    try:
        with open(workflow_path, encoding='utf-8') as f:
            workflow = json.load(f)
        prompt = request.form.get('prompt', '').strip()
        negative = request.form.get('negative', '').strip()
        if not prompt:
            return jsonify(error='पहले prompt लिखें।'), 400
        ids = cfg.get('nodes', {})
        if ids.get('positive') and ids['positive'] in workflow:
            workflow[ids['positive']]['inputs'][cfg.get('fields', {}).get('positive', 'text')] = prompt
        if ids.get('negative') and ids['negative'] in workflow:
            workflow[ids['negative']]['inputs'][cfg.get('fields', {}).get('negative', 'text')] = negative
        seed_node = ids.get('seed')
        if seed_node and seed_node in workflow:
            workflow[seed_node]['inputs'][cfg.get('fields', {}).get('seed', 'seed')] = int(time.time()) % 2147483647
        image = request.files.get('image')
        if image and image.filename:
            filename = secure_filename(image.filename)
            local = os.path.join(UPLOAD_DIR, f'{uuid.uuid4().hex}_{filename}')
            image.save(local)
            with open(local, 'rb') as f:
                up = requests.post(COMFY + '/upload/image', files={'image': (os.path.basename(local), f)}, data={'overwrite': 'true'}, timeout=120)
            up.raise_for_status()
            uploaded_name = up.json().get('name')
            image_node = ids.get('image')
            if image_node and image_node in workflow:
                workflow[image_node]['inputs'][cfg.get('fields', {}).get('image', 'image')] = uploaded_name
        res = requests.post(COMFY + '/prompt', json={'prompt': workflow, 'client_id': uuid.uuid4().hex}, timeout=30)
        res.raise_for_status()
        data = res.json()
        return jsonify(prompt_id=data.get('prompt_id'), queue=data.get('number', 0))
    except requests.RequestException as e:
        return jsonify(error=f'ComfyUI से कनेक्शन/वर्कफ़्लो त्रुटि: {e}'), 502
    except Exception as e:
        return jsonify(error=str(e)), 500

@app.get('/api/job/<prompt_id>')
def job(prompt_id):
    try:
        r = requests.get(f'{COMFY}/history/{prompt_id}', timeout=10)
        r.raise_for_status()
        data = r.json().get(prompt_id, {})
        outputs = []
        for node in data.get('outputs', {}).values():
            for kind in ('videos', 'gifs', 'images'):
                for item in node.get(kind, []):
                    outputs.append({'filename': item.get('filename'), 'subfolder': item.get('subfolder', ''), 'type': item.get('type', 'output'), 'kind': kind})
        status = data.get('status', {})
        return jsonify(done=bool(outputs), outputs=outputs, status=status)
    except Exception as e:
        return jsonify(error=str(e)), 502

@app.get('/api/output')
def output():
    filename = request.args.get('filename', '')
    subfolder = request.args.get('subfolder', '')
    typ = request.args.get('type', 'output')
    try:
        r = requests.get(COMFY + '/view', params={'filename': filename, 'subfolder': subfolder, 'type': typ}, timeout=120)
        r.raise_for_status()
        ext = os.path.splitext(filename)[1] or '.mp4'
        target = f'AI_Studio_{uuid.uuid4().hex[:8]}{ext}'
        path = os.path.join(OUTPUT_DIR, target)
        with open(path, 'wb') as f: f.write(r.content)
        return send_from_directory(OUTPUT_DIR, target, as_attachment=True)
    except Exception as e:
        return jsonify(error=str(e)), 502

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=False)
