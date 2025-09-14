from flask import Flask, jsonify, request
app = Flask('mock_payment')

@app.route('/health')
def health():
    return jsonify({"status": "ok"}), 200

@app.route('/payment/charge', methods=['POST'])
def charge():
    data = request.get_json() or {}
    # simple deterministic behaviour for CI: if amount>1000 simulate failure
    if data.get('amount',0) > 1000:
        return jsonify({'status':'failed','reason':'limit'}), 402
    return jsonify({'status':'success','transaction_id':'tx_'+str(12345)})


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8081)