"""MQTT: callbacks en hilo de Paho, eventos en cola hacia Tkinter."""
import json
import uuid
from queue import Queue


class MQTTLink:
    def __init__(self, cfg):
        self.cfg = cfg
        self.events = Queue()
        self.client = None
        self.generation = 0

    def start(self):
        if self.client is not None: return
        import paho.mqtt.client as mqtt
        self.generation += 1
        gen = self.generation
        def emit(*args): self.events.put((gen, *args))
        c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id='examen-' + uuid.uuid4().hex[:16],
                        clean_session=True, protocol=mqtt.MQTTv311)
        if self.cfg.username:
            c.username_pw_set(self.cfg.username, self.cfg.password)
        c.reconnect_delay_set(1, 15)

        def connected(client, userdata, flags, reason, properties):
            if reason.is_failure:
                emit('down', 'Broker rechazó conexión: ' + str(reason)); return
            emit('up', 'Conectado al broker')
            rc, _ = client.subscribe([(self.cfg.topics[k], 0) for k in ('state','visualization','connection')])
            if rc != mqtt.MQTT_ERR_SUCCESS: emit('sub', False)

        def subscribed(client, userdata, mid, reasons, properties):
            emit('sub', len(reasons) == 3 and all(not r.is_failure for r in reasons))

        def message(client, userdata, msg):
            try:
                data = json.loads(msg.payload.decode('utf-8'))
                emit('data', msg.topic, data, bool(msg.retain))
            except (ValueError, UnicodeError) as e:
                emit('log', 'JSON inválido en ' + msg.topic + ': ' + str(e))

        c.on_connect, c.on_subscribe, c.on_message = connected, subscribed, message
        c.on_disconnect = lambda client, userdata, flags, reason, props: emit('down', 'MQTT desconectado: ' + str(reason))
        c.on_connect_fail = lambda client, userdata: emit('down', 'Broker no accesible · reintentando')
        self.client = c
        try:
            c.connect_async(self.cfg.host, self.cfg.port, keepalive=30)
            c.loop_start()
        except Exception:
            self.stop(); raise

    def publish(self, payload):
        # QoS 0 + retain=False: no almacenar ni retransmitir órdenes tras reconexión.
        # La ejecución se confirma exclusivamente por actionStates, nunca por publish().
        if self.client is None or not self.client.is_connected():
            raise RuntimeError('MQTT no conectado')
        info = self.client.publish(self.cfg.topics['instantActions'], json.dumps(payload, allow_nan=False), qos=0, retain=False)
        if info.rc != 0:
            raise RuntimeError('Publicación no aceptada por Paho (rc=' + str(info.rc) + ')')

    def stop(self):
        self.generation += 1
        c, self.client = self.client, None
        if c is not None:
            c.disconnect()
            c.loop_stop()
