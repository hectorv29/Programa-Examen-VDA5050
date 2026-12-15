"""MQTT: callbacks en hilo de Paho, eventos en cola hacia Tkinter."""
import json
import uuid
import time
from queue import Full, Queue
from threading import Lock, Thread


class MQTTLink:
    def __init__(self, cfg):
        self.cfg = cfg
        self.events = Queue(maxsize=600)
        self.lock = Lock()
        self.client = None
        self.generation = 0

    def start(self):
        if self.client is not None: return
        import paho.mqtt.client as mqtt
        self.generation += 1
        gen = self.generation
        self.events = Queue(maxsize=600)
        topics = [self.cfg.topics[k] for k in ('state','visualization','connection')]

        def emit(*args):
            with self.lock:
                if gen != self.generation:
                    return
                try:
                    self.events.put_nowait((gen, *args))
                except Full:
                    # No se puede reconstruir el orden de eventos con pérdidas.
                    self.events = Queue(maxsize=600)
                    self.events.put_nowait((gen, 'overflow'))
        c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id='examen-' + uuid.uuid4().hex[:16],
                        clean_session=True, protocol=mqtt.MQTTv311)
        if self.cfg.username:
            c.username_pw_set(self.cfg.username, self.cfg.password)
        c.reconnect_delay_set(1, 15)

        subscription_id = None

        def connected(client, userdata, flags, reason, properties):
            nonlocal subscription_id
            subscription_id = None
            if reason.is_failure:
                emit('down', 'Broker rechazó conexión: ' + str(reason)); return
            emit('up', 'Conectado al broker')
            rc, subscription_id = client.subscribe([(topics[0], 0), (topics[1], 0), (topics[2], 1)])
            if rc != mqtt.MQTT_ERR_SUCCESS:
                subscription_id = None
                emit('sub', False, 'Error al suscribirse · rc=' + str(rc))

        def subscribed(client, userdata, mid, reasons, properties):
            nonlocal subscription_id
            if subscription_id is None or mid != subscription_id:
                emit('sub', False, 'SUBACK inesperado')
                return
            subscription_id = None
            if len(reasons) != len(topics):
                emit('sub', False, 'SUBACK incompleto')
                return
            failed = [topic for topic, reason in zip(topics, reasons) if reason.is_failure]
            if failed:
                emit('sub', False, 'Suscripción rechazada · ' + ', '.join(failed))
            else:
                emit('sub', True, 'Suscripciones confirmadas · QoS ' +
                     '/'.join(str(r.value) for r in reasons))

        def message(client, userdata, msg):
            # Encolar inmediatamente. La interfaz decodifica fuera del hilo de red.
            emit('data', msg.topic, msg.payload, bool(msg.retain), time.monotonic())

        c.on_connect, c.on_subscribe, c.on_message = connected, subscribed, message
        c.on_disconnect = lambda client, userdata, flags, reason, props: emit('down', 'MQTT desconectado: ' + str(reason))
        c.on_connect_fail = lambda client, userdata: emit('down', 'Broker no accesible · reintentando')
        self.client = c
        try:
            c.connect_async(self.cfg.host, self.cfg.port, keepalive=30)
            if c.loop_start() != mqtt.MQTT_ERR_SUCCESS:
                raise RuntimeError('No se pudo iniciar el hilo MQTT')
        except Exception:
            self.stop(); raise

    def publish(self, model, kind, confirmation):
        # Barrera común a recepción y envío. Nunca esperar a la red dentro de ella.
        with self.lock:
            reason = model.guard(kind)
            if reason:
                raise RuntimeError(reason)
            if model.cfg != self.cfg or not self.cfg.write_confirmed:
                raise RuntimeError('Perfil de escritura sin confirmar')
            if self.client is None or not self.client.is_connected():
                raise RuntimeError('MQTT no conectado')
            if not self.events.empty() or not model.confirmed(confirmation, kind):
                raise RuntimeError('Datos nuevos o permiso caducado · revisa el estado')
            payload = model.begin(kind)  # comprueba de nuevo todas las protecciones
            try:
                info = self.client.publish(self.cfg.topics['instantActions'],
                                           json.dumps(payload, allow_nan=False), qos=0, retain=False)
                if info.rc != 0:
                    raise RuntimeError('Publicación no aceptada por Paho · rc=' + str(info.rc))
            except Exception:
                model.uncertain('Envío no confirmado')
                raise
            return model.pending['id']

    def stop(self):
        with self.lock:
            self.generation += 1
            c, self.client = self.client, None
        if c is not None:
            c.disconnect()
            # loop_stop puede esperar a que finalice un intento TCP.
            Thread(target=c.loop_stop, daemon=True).start()
