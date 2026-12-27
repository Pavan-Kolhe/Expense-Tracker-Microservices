import os
import json
import uuid
from flask import Flask, request, jsonify
from kafka import KafkaProducer
from app.service.messageService import MessageService

def create_app():
    app = Flask(__name__)
    message_service = MessageService()

    kafka_host = os.getenv('KAFKA_HOST', 'localhost')
    kafka_port = os.getenv('KAFKA_PORT', '9092')
    kafka_bootstrap = f"{kafka_host}:{kafka_port}"

    producer = None
    try:
        producer = KafkaProducer(
            bootstrap_servers=kafka_bootstrap,
            value_serializer=lambda v: json.dumps(v).encode('utf-8')
        )
    except Exception as e:
        print(f"Warning: Kafka Producer connection deferred: {e}")

    @app.route('/v1/ds/message', methods=['POST'])
    def handle_message():
        user_id = request.headers.get('x-user-id')
        if not user_id:
            return jsonify({'error': 'x-user-id header is required'}), 400

        data = request.get_json(silent=True) or {}
        raw_message = data.get('message')
        if not raw_message:
            return jsonify({'error': 'Missing message field'}), 400

        result = message_service.process_message(raw_message)
        if result is None:
            return jsonify({'error': 'Non-financial or unparseable message'}), 400

        correlation_id = (
            request.headers.get('x-correlation-id')
            or request.headers.get('X-Correlation-ID')
            or request.headers.get('x-request-id')
            or str(uuid.uuid4())
        )

        event_id = str(uuid.uuid4())
        result['event_id'] = event_id
        result['user_id'] = user_id
        result['correlation_id'] = correlation_id

        if producer:
            kafka_headers = [('correlation_id', correlation_id.encode('utf-8'))]
            kafka_key = str(user_id).encode('utf-8') if user_id else None
            producer.send('expense_service', key=kafka_key, value=result, headers=kafka_headers)
            print(f"[Trace: {correlation_id}] Event {event_id} produced to Kafka for user: {user_id}")

        resp = jsonify({
            "status": "ACCEPTED",
            "data": result
        })
        resp.headers['X-Correlation-ID'] = correlation_id
        return resp, 202

    @app.route('/health', methods=['GET'])
    def health():
        return jsonify({"status": "UP"}), 200

    return app

app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8010, debug=True)
