from flask import Flask, request, jsonify, send_file, render_template_string
import cv2
import pytesseract
import re
import simplekml
import numpy as np
import os
import base64
from io import BytesIO

app = Flask(__name__)
UPLOAD_FOLDER = '/tmp/uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

HTML = open('templates/index.html').read()

@app.route('/')
def index():
    return render_template_string(HTML)

@app.route('/process', methods=['POST'])
def process():
    if 'image' not in request.files:
        return jsonify({'error': 'Görsel bulunamadı'}), 400

    file = request.files['image']
    img_bytes = file.read()
    nparr = np.frombuffer(img_bytes, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    if img is None:
        return jsonify({'error': 'Görsel okunamadı'}), 400

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gray = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY)[1]
    text = pytesseract.image_to_string(gray)

    coords = re.findall(r'(\d+\.\d+)[ ,]+(\d+\.\d+)', text)
    coords = [(float(x), float(y)) for x, y in coords]

    if not coords:
        return jsonify({'error': 'Koordinat bulunamadı', 'ocr_text': text}), 404

    # KML oluştur
    kml = simplekml.Kml()
    for i, c in enumerate(coords):
        kml.newpoint(name=f"P{i+1}", coords=[(c[1], c[0])])

    kml_path = os.path.join(UPLOAD_FOLDER, 'output.kml')
    kml.save(kml_path)

    with open(kml_path, 'r') as f:
        kml_content = f.read()

    kml_b64 = base64.b64encode(kml_content.encode()).decode()

    return jsonify({
        'coords': coords,
        'ocr_text': text,
        'kml_b64': kml_b64,
        'count': len(coords)
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
