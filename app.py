from flask import Flask, request, jsonify
from flask_cors import CORS
import json
import os
from datetime import datetime
import random

app = Flask(__name__)
CORS(app)

DATA_FILE = 'swamp_land_data.json'

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r') as f:
            return json.load(f)
    return []

def save_data(data):
    with open(DATA_FILE, 'w') as f:
        json.dump(data, f, indent=2)

def get_frequencies(rounds, level):
    key = f'niv{level}'
    freq = [0, 0, 0, 0, 0]
    for r in rounds:
        for col in r.get(key, []):
            if col < 5:
                freq[col] += 1
    total = sum(freq)
    if total == 0:
        return None, 0
    return freq, total

@app.route('/ping', methods=['GET'])
def ping():
    return jsonify({'status': 'online', 'timestamp': datetime.now().isoformat()})

@app.route('/api/learn', methods=['POST'])
def learn():
    data = request.json
    rounds = load_data()
    
    rounds.append({
        'id': len(rounds) + 1,
        'timestamp': datetime.now().isoformat(),
        'game': 'swamp-land',
        'bookmaker': data.get('bookmaker', 'unknown'),
        'niv1': data.get('niv1', []),
        'niv2': data.get('niv2', []),
        'niv3': data.get('niv3', []),
        'niv4': data.get('niv4', []),
        'result': 'loss'
    })
    
    save_data(rounds)
    print(f"✅ Nouveau round ({data.get('bookmaker')}) - Total: {len(rounds)}")
    
    return jsonify({
        'status': 'ok',
        'message': 'Round enregistré',
        'total': len(rounds)
    })

@app.route('/api/predict', methods=['POST'])
def predict():
    data = request.json
    level = data.get('level', 1)
    bookmaker = data.get('bookmaker', 'unknown')
    rounds = load_data()
    
    rounds = [r for r in rounds if r.get('bookmaker') == bookmaker]
    total_rounds = len(rounds)
    
    if total_rounds < 3:
        return jsonify({
            'status': 'error',
            'message': f'Pas assez de données ({total_rounds}/3)',
            'suggestion': -1,
            'confidence': 0,
            'total_rounds': total_rounds
        })
    
    freq, total = get_frequencies(rounds, level)
    
    if freq is None:
        return jsonify({
            'status': 'error',
            'message': 'Aucune donnée pour ce niveau',
            'suggestion': -1,
            'confidence': 0
        })
    
    freq_percent = [round((f / total) * 100, 1) for f in freq]
    
    recent = rounds[-10:] if len(rounds) >= 10 else rounds
    recent_freq, recent_total = get_frequencies(recent, level)
    recent_percent = [round((f / recent_total) * 100, 1) for f in recent_freq] if recent_total > 0 else freq_percent
    
    combined = []
    for i in range(5):
        score = (freq_percent[i] * 0.7) + (recent_percent[i] * 0.3)
        combined.append(round(score, 1))
    
    sorted_cols = sorted(range(5), key=lambda i: combined[i], reverse=True)
    top_3 = sorted_cols[:3]
    
    scores = [combined[i] for i in top_3]
    total_score = sum(scores)
    if total_score > 0:
        probs = [s / total_score for s in scores]
    else:
        probs = [1/3, 1/3, 1/3]
    
    chosen_col = random.choices(top_3, weights=probs, k=1)[0]
    confidence = combined[chosen_col]
    
    avg = total / 5 if total > 0 else 0
    hot = [i for i, v in enumerate(freq) if v > avg * 1.2]
    cold = [i for i, v in enumerate(freq) if v < avg * 0.8]
    
    return jsonify({
        'status': 'ok',
        'level': level,
        'bookmaker': bookmaker,
        'total_rounds': total_rounds,
        'suggestion': chosen_col,
        'confidence': confidence,
        'frequencies': combined,
        'details': {
            'global_freq': freq_percent,
            'recent_freq': recent_percent
        },
        'hot_cells': hot,
        'cold_cells': cold,
        'top_3': [{'col': c, 'score': combined[c]} for c in top_3]
    })

@app.route('/api/stats', methods=['GET'])
def get_stats():
    bookmaker = request.args.get('bookmaker')
    rounds = load_data()
    
    if bookmaker:
        rounds = [r for r in rounds if r.get('bookmaker') == bookmaker]
    
    total = len(rounds)
    
    niv1_freq = [0, 0, 0, 0, 0]
    niv2_freq = [0, 0, 0, 0, 0]
    niv3_freq = [0, 0, 0, 0, 0]
    niv4_freq = [0, 0, 0, 0, 0]
    
    for r in rounds:
        for col in r.get('niv1', []):
            if col < 5: niv1_freq[col] += 1
        for col in r.get('niv2', []):
            if col < 5: niv2_freq[col] += 1
        for col in r.get('niv3', []):
            if col < 5: niv3_freq[col] += 1
        for col in r.get('niv4', []):
            if col < 5: niv4_freq[col] += 1
    
    return jsonify({
        'total': total,
        'bookmaker': bookmaker or 'all',
        'niv1_freq': niv1_freq,
        'niv2_freq': niv2_freq,
        'niv3_freq': niv3_freq,
        'niv4_freq': niv4_freq
    })

@app.route('/api/data', methods=['GET'])
def get_data():
    return jsonify(load_data())

if __name__ == '__main__':
    if not os.path.exists(DATA_FILE):
        save_data([])
    print("🚀 Serveur Swamp Land IA v2")
    print(f"📊 Données : {len(load_data())} rounds")
    app.run(host='0.0.0.0', port=5000, debug=True)