from flask import Flask
from flask import request, jsonify
from .service.messageService import MessageService
from kafka import KafkaProducer
import json
import os
import uuid

app = Flask(__name__)
app.config.from_pyfile('config.py')

messageService = MessageService()
kafka_host = os.getenv('KAFKA_HOST', 'localhost')
kafka_port = os.getenv('KAFKA_PORT', '9092')
kafka_bootstrap_servers = f"{kafka_host}:{kafka_port}"
print("Kafka server is "+kafka_bootstrap_servers)
print("\n")
producer = KafkaProducer(bootstrap_servers=kafka_bootstrap_servers,
                         value_serializer=lambda v: json.dumps(v).encode('utf-8'))
#
# @app.route('/v1/ds/message', methods=['POST'])
# def handle_message():
#     user_id = request.headers.get('x-user-id')
#     if not user_id:
#         return jsonify({'error': 'x-user-id header is required'}), 400
#
#     message = request.json.get('message')
#     result = messageService.process_message(message)
#
#     if result is not None:
#         serialized_result = result.serialize()
#         serialized_result['user_id'] = user_id
#         producer.send('expense_service', serialized_result)
#         return jsonify(serialized_result)
#     else:
#         return jsonify({'error': 'Invalid message format'}), 400

@app.route('/v1/ds/message', methods=['POST'])
def handle_message():
    user_id = request.headers.get('x-user-id')
    if not user_id:
        return jsonify({'error': 'x-user-id header is required'}), 400

    message = request.json.get('message')
    result = messageService.process_message(message)




    if result is not None:
        # --- THE FIX ---
        # If the mock returned a dictionary, just copy it.
        # Otherwise, fall back to the original serialize method.
        if isinstance(result, dict):
            serialized_result = result.copy()
        else:
            serialized_result = result.serialize()
        # ---------------

        eventId = str(uuid.uuid4()) # for idempotency of message
        serialized_result['event_id'] = eventId
        serialized_result['user_id'] = user_id

        # Kafka automatically converts this dictionary to JSON via your lambda function
        producer.send('expense_service', serialized_result)
        return jsonify({
            "status" : "ACCEPTED",
            "data" : serialized_result
        }) ,202
    else:
        return jsonify({'error': 'Invalid message format'}), 400

@app.route('/', methods=['GET'])
def handle_get():
    return 'Hello world'

@app.route('/health', methods=['GET'])
def health_check():
    return 'OK'

if __name__ == "__main__":
    app.run(host="localhost", port=8010, debug=True)