"""Modelo de telemetría y comandos PUDU. No depende de la interfaz ni de MQTT."""
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import configparser
import math
import time
import uuid


@dataclass(frozen=True)
class Config:
    host: str
    port: int
    username: str
    password: str
    manufacturer: str
    serial: str
    version: str
    timestamp_field: str
    empty_identity: bool
    state_timeout: float
    connection_timeout: float
    position_timeout: float
    action_timeout: float
    topics: dict
    write_confirmed: bool = False
    drop_blocking: str = 'HARD'

    @classmethod
    def load(cls, root=None, *, use_local=True):
        root = Path(root or Path(__file__).parent)
        c = configparser.ConfigParser(interpolation=None)
        c.read(root / 'config.ini', encoding='utf-8')
        local = configparser.ConfigParser(interpolation=None)
        if use_local:
            local.read(root / 'config.local.ini', encoding='utf-8')
            c.read_dict(local)
        confirmed = c.getboolean('robot', 'write_confirmed', fallback=False)
        if confirmed:
            required = {
                'mqtt': ('host', 'port'),
                'robot': ('manufacturer', 'serial_number', 'command_version', 'timestamp_field',
                          'empty_command_identity', 'drop_blocking', 'action_id_format'),
                'topics': ('state', 'visualization', 'connection', 'instantActions'),
            }
            source = local if local.getboolean('robot', 'write_confirmed', fallback=False) else c
            if any(not source.get(section, k, fallback='').strip()
                   for section, keys in required.items() for k in keys):
                raise ValueError('Perfil de escritura incompleto')
            if source['robot']['action_id_format'] != 'uuid_hex':
                raise ValueError('Formato de actionId no admitido')
        m, r, t = c['mqtt'], c['robot'], c['topics']
        topics = {k: t[k] for k in ('state','visualization','connection','instantActions')}
        if len(set(topics.values())) != 4 or any(not v or '+' in v or '#' in v for v in topics.values()):
            raise ValueError('Los cuatro topics deben ser distintos, completos y sin comodines.')
        if r['timestamp_field'] not in ('timestamp','timeStamp'):
            raise ValueError('timestamp_field debe ser timestamp o timeStamp')
        blocking = r.get('drop_blocking', 'HARD')
        if blocking not in ('HARD', 'omit'):
            raise ValueError('drop_blocking debe ser HARD u omit')
        result = cls(m['host'], m.getint('port'), m['username'], m['password'], r['manufacturer'], r['serial_number'],
                     r['command_version'], r['timestamp_field'], r.getboolean('empty_command_identity'),
                     *(r.getfloat(k) for k in ('state_timeout','connection_timeout','position_timeout','action_timeout')), topics, confirmed, blocking)
        if not result.manufacturer or not result.serial or not result.version or not result.host or not 1 <= result.port <= 65535:
            raise ValueError('Revisar identidad, versión y dirección del broker.')
        if any(not math.isfinite(v) or v <= 0 for v in (result.state_timeout, result.connection_timeout, result.position_timeout, result.action_timeout)):
            raise ValueError('Los tiempos límite deben ser positivos y finitos.')
        return result


def number(v):
    try:
        return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
    except OverflowError:
        return False


def obj(v):
    return v if isinstance(v, dict) else {}


def records(v):
    return [x for x in v if isinstance(x, dict)] if isinstance(v, list) else []


def pose_valid(p):
    return (isinstance(p, dict) and all(number(p.get(k)) for k in ('x', 'y', 'theta'))
            and abs(p['x']) <= 1e6 and abs(p['y']) <= 1e6 and abs(p['theta']) <= math.pi)


CANCEL = 'cancelOrder'
MANUAL_REASON = 'El robot se encuentra en modo manual. Cambia a modo automático para ejecutar órdenes.'
NO_ORDER = 'No hay ninguna orden activa.'
WAIT_CANCEL = 'Esperando confirmación del robot.'
ACTION_LABELS = {'pick': 'Elevar', 'drop': 'Descender', CANCEL: 'Cancelar orden'}
DESCRIPTIONS = {'pick': 'Lift', 'drop': 'DropOff', CANCEL: 'TaskAction'}

TERMINAL = {'FINISHED','FAILED'}
ACTIVE = {'WAITING','INITIALIZING','RUNNING','PAUSED'}


def action_payload(cfg, kind, header_id, action_id=None):
    if kind not in DESCRIPTIONS:
        raise ValueError('Acción no admitida')
    aid = action_id or uuid.uuid4().hex
    payload = {'headerId': header_id,
            cfg.timestamp_field: datetime.now(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00','Z'),
            'version': cfg.version, 'manufacturer': '' if cfg.empty_identity else cfg.manufacturer,
            'serialNumber': '' if cfg.empty_identity else cfg.serial,
            'actions': [{'actionType': kind, 'actionId': aid, 'actionDescription': DESCRIPTIONS[kind],
                         'blockingType': 'HARD', 'actionParameters': []}]}
    if kind == 'drop' and cfg.drop_blocking == 'omit':
        del payload['actions'][0]['blockingType']
    return payload


# Manual PUDU, pp. 14–15. Mantener el código original para el diagnóstico.
ERRORS = {
    '90006': 'Ya hay una tarea en curso', '90013': 'Acción incorrecta',
    '90014': 'Acción no admitida', '90015': 'Acción repetida',
    '90016': 'Acción incompatible con la carga eléctrica', '90017': 'No hay tarea en ejecución',
    '90019': 'No hay orden que cancelar', '90020': 'Parámetro incorrecto',
    '90021': 'Orden incompatible con la carga', '90025': 'Tarea incompatible con la acción',
    '90026': 'El modo impide el control', '90028': 'JSON incorrecto',
    '90029': 'Conflicto de acción', '90031': 'Plataforma ya elevada al iniciar la orden',
}


def error_text(error):
    code = str(error.get('errorType', '?'))
    detail = error.get('errorDescription') or error.get('errorLevel', 'Sin descripción')
    return code + ' · ' + ERRORS.get(code, str(detail))


def activity_valid(s):
    if not isinstance(s.get('orderId'), str) or not isinstance(s.get('lastNodeId'), (str, type(None))):
        return False
    if not all(isinstance(s.get(k), bool) for k in ('paused', 'driving')):
        return False
    for key in ('nodeStates', 'edgeStates', 'actionStates'):
        if not isinstance(s.get(key), list) or any(not isinstance(x, dict) for x in s[key]):
            return False
    ids = set()
    for a in s['actionStates']:
        aid = a.get('actionId')
        if not isinstance(aid, str) or not aid.strip() or aid in ids:
            return False
        if str(a.get('actionStatus')) not in ACTIVE | TERMINAL:
            return False
        ids.add(aid)
    return True


class Telemetry:
    def __init__(self, cfg, clock=time.monotonic, wall=time.time):
        self.cfg, self.clock, self.wall = cfg, clock, wall
        self.revision = 0
        self.headers = {}
        self.min_online_stamp = None
        self.online_since = self.pose_stamp = None
        self.mqtt = False
        self.subscribed = False
        self.broker_note = 'Desconectado'
        self.state, self.pose = {}, {}
        self.state_at = self.pose_at = self.connection_at = None
        self.connection = None
        self.pending = None
        self.last_action = 'Sin acciones enviadas'
        self.cancel_status = ''
        self.cancel_order_id = None
        self.header_id = 0
        self.position_source = ''

    def reset_link(self, note):
        self.mqtt = self.subscribed = False
        self.broker_note = note
        self.lost()

    def lost(self, status=None, *, expired_at=None):
        # Un ONLINE retrasado de la sesión perdida no establece una sesión nueva.
        if self.connection == 'ONLINE' or status:
            self.min_online_stamp = self.wall() if expired_at is None else expired_at
        self.revision += 1
        self.state, self.pose = {}, {}
        self.state_at = self.pose_at = self.connection_at = None
        self.online_since = self.pose_stamp = None
        self.connection = status
        if self.pending:
            self.pending.pop('finished', None)
            self.uncertain('Conexión perdida')

    def uncertain(self, reason):
        self.pending['uncertain'] = True
        if self.pending['kind'] == CANCEL:
            self.cancel_status = 'Resultado incierto · ' + reason
        else:
            self.last_action = reason + ' · resultado sin confirmar'

    def invalid(self, topic, reason):
        if topic == self.cfg.topics['visualization']:
            self.pose, self.pose_at = {}, None
        elif topic == self.cfg.topics['state']:
            self.revision += 1
            self.state, self.state_at = {}, None
        elif topic == self.cfg.topics['connection']:
            self.lost()
        return reason

    def accept(self, topic, data, retained=False, received=None):
        t = self.cfg.topics
        if topic not in (t['connection'], t['state'], t['visualization']):
            return 'Topic inesperado'
        self.tick()
        if not isinstance(data, dict):
            return self.invalid(topic, 'JSON no válido')
        if data.get('manufacturer') != self.cfg.manufacturer or data.get('serialNumber') != self.cfg.serial:
            return self.invalid(topic, 'Identidad distinta o ausente')
        status = data.get('connectionState')
        # La última voluntad se prepara al conectar y puede llevar una hora antigua.
        if topic == t['connection'] and status in ('OFFLINE', 'CONNECTIONBROKEN'):
            self.lost(status)
            return None
        if retained:
            return 'Mensaje retenido ignorado'
        if topic == t['connection'] and status != 'ONLINE':
            return self.invalid(topic, 'Estado de conexión desconocido')
        if not self.mqtt or not self.subscribed:
            return 'Esperando suscripciones'
        if topic != t['connection'] and not self.robot_online:
            return 'Esperando ONLINE reciente'

        # La cola no rejuvenece mensajes. La hora UTC permite detectar retraso previo.
        now = self.clock()
        received = now if received is None else received
        header = data.get('headerId')
        try:
            stamp = datetime.fromisoformat(str(data.get('timestamp', '')).replace('Z', '+00:00'))
            if stamp.tzinfo is None or type(header) is not int or not 0 <= header < 2**32:
                raise ValueError
            stamp = stamp.timestamp()
        except (ValueError, OverflowError, OSError):
            return self.invalid(topic, 'Cabecera o timestamp inválido')
        age = self.wall() - stamp
        at = min(received, now - max(age, 0))
        limit = (self.cfg.connection_timeout if topic == t['connection'] else
                 self.cfg.state_timeout if topic == t['state'] else self.cfg.position_timeout)
        if age < -5 or not self.fresh(at, limit):
            return self.invalid(topic, 'Mensaje antiguo o reloj UTC desajustado')
        if topic == t['connection'] and self.min_online_stamp is not None and stamp < self.min_online_stamp:
            return 'ONLINE anterior a la pérdida de conexión'
        previous = self.headers.get(topic)
        if previous:
            old_stamp, old_id = previous
            # Solo se admite reinicio del contador en una nueva sesión de robot.
            restart = self.online_since is None or old_stamp < self.online_since
            if (stamp, header) == previous and topic == t['state'] and data != self.state:
                return self.invalid(topic, 'Estados distintos con la misma cabecera')
            if stamp < old_stamp or (stamp, header) == previous:
                return 'Mensaje duplicado o atrasado'
            if not restart and not 0 < (header - old_id) % 2**32 < 2**31:
                return self.invalid(topic, 'Secuencia de headerId inválida')
        if self.online_since is not None and stamp < self.online_since:
            return 'Mensaje de una sesión anterior'
        self.headers[topic] = (stamp, header)
        if topic == t['connection']:
            if not self.robot_online:
                self.online_since = stamp
                self.revision += 1
            self.connection, self.connection_at = status, at
            return None

        if topic == t['state']:
            self.revision += 1
            self.state, self.state_at = data, at
            if activity_valid(data):
                self.track_action(data)
        if self.pose_stamp is None or stamp >= self.pose_stamp:
            if 'agvPosition' in data or topic == t['visualization']:
                p = data.get('agvPosition')
                self.pose, self.pose_at, self.pose_stamp = p if pose_valid(p) else {}, at, stamp
                self.position_source = 'state' if topic == t['state'] else 'visualization'
        return None

    def track_action(self, state):
        pending = self.pending
        if self.cancel_status and (not pending or pending['kind'] != CANCEL):
            other = state['orderId'] and state['orderId'] != self.cancel_order_id
            resumed = state['driving'] or state['paused'] or state['nodeStates'] or state['edgeStates']
            if other or (resumed and self.cancel_status == 'Orden cancelada.'):
                self.cancel_status = ''
        if not pending:
            return
        action = next((a for a in state['actionStates'] if a['actionId'] == pending['id']), None)
        if action and action.get('actionType', pending['kind']) != pending['kind']:
            self.uncertain('Tipo de acción distinto')
            return
        result = action['actionStatus'] if action else None
        if pending['kind'] == CANCEL:
            if result == 'FAILED':
                self.cancel_status = 'Cancelación rechazada.'
                self.pending = None
                return
            if state['orderId'] not in ('', self.cancel_order_id):
                pending['changed_order'] = True
                self.uncertain('Orden distinta')
                return
            # FINISHED y el cese de actividad pueden llegar en mensajes separados.
            if result == 'FINISHED':
                pending['finished'] = True
            idle = (not state['driving'] and not state['paused'] and not state['nodeStates']
                    and not state['edgeStates'] and state.get('errors') == []
                    and all(a['actionStatus'] in TERMINAL for a in state['actionStates']))
            if pending.get('finished') and idle and not pending.get('changed_order'):
                self.cancel_status = 'Orden cancelada.'
                self.pending = None
            return
        if action:
            self.last_action = pending['label'] + ' · ' + result
            if action.get('resultDescription'):
                self.last_action += ' · ' + str(action['resultDescription'])
            if result in TERMINAL:
                self.pending = None

    def fresh(self, at, limit):
        return at is not None and 0 <= self.clock() - at <= limit

    @property
    def robot_online(self):
        return (self.mqtt and self.subscribed and self.connection == 'ONLINE'
                and self.fresh(self.connection_at, self.cfg.connection_timeout))

    @property
    def state_fresh(self):
        return self.robot_online and self.fresh(self.state_at, self.cfg.state_timeout)

    @property
    def position_live(self):
        return (self.robot_online and self.fresh(self.pose_at, self.cfg.position_timeout)
                and pose_valid(self.pose) and self.pose.get('positionInitialized') is True)

    def order_status(self):
        if not self.state_fresh:
            return 'Sin estado actual'
        s = self.state
        if not activity_valid(s):
            return 'Estado incompleto'
        if s['paused']: return 'En pausa'
        if s['driving']: return 'En movimiento'
        statuses = {a['actionStatus'] for a in s['actionStates']}
        for key, label in (('RUNNING', 'Ejecutando acción'), ('PAUSED', 'Acción en pausa'),
                           ('INITIALIZING', 'Iniciando acción'), ('WAITING', 'Acción en espera')):
            if key in statuses: return label
        if s['nodeStates'] or s['edgeStates']: return 'Orden pendiente / en curso'
        if self.pending: return 'Acción sin confirmar'
        if 'FAILED' in statuses: return 'Acción fallida'
        if 'FINISHED' in statuses: return 'Acción finalizada'
        return 'Sin tareas pendientes'

    def guard(self, kind='pick', *, ignore_pending=False):
        if kind not in ACTION_LABELS: return 'Acción no admitida.'
        if not self.mqtt: return 'Broker MQTT desconectado.'
        if not self.subscribed: return 'Suscripciones MQTT sin confirmar.'
        if not self.robot_online: return 'Robot desconectado o sin confirmar.'
        if not self.state_fresh: return 'Telemetría ausente o caducada.'
        s = self.state
        mode = s.get('operatingMode')
        if mode == 'MANUAL': return MANUAL_REASON
        if not mode: return 'Telemetría incompleta · falta el modo.'
        if mode != 'AUTOMATIC': return 'El modo actual no admite órdenes.'
        if self.pending and not ignore_pending: return 'Hay una acción pendiente de confirmar.'
        safety = obj(s.get('safetyState'))
        if safety.get('eStop') in ('AUTOACK','REMOTE'):
            return 'Parada de emergencia activa.'
        if safety.get('fieldViolation') is True: return 'Campo de protección ocupado.'
        if safety.get('eStop') not in ('NONE','MANUAL') or safety.get('fieldViolation') is not False:
            return 'Telemetría de seguridad incompleta.'
        battery = obj(s.get('batteryState'))
        if battery.get('charging') is True: return 'El robot está cargando.'
        charge = battery.get('batteryCharge')
        if battery.get('charging') is not False or not number(charge) or not 0 <= charge <= 100:
            return 'Telemetría de batería incompleta.'
        if not activity_valid(s) or not isinstance(s.get('errors'), list):
            return 'Telemetría de actividad incompleta.'
        if s['errors']: return 'Aviso o error activo · revisar diagnóstico.'
        if any(a['actionStatus'] not in TERMINAL for a in s['actionStates']):
            return 'El robot ejecuta una acción incompatible.'
        if kind == CANCEL:
            reason = self.cancel_guard()
            if reason: return reason
        else:
            if s['driving']: return 'Robot en movimiento.'
            if s['paused']: return 'Robot en pausa.'
            if s['nodeStates'] or s['edgeStates']: return 'Hay una tarea incompatible en curso.'
        if not self.cfg.write_confirmed: return 'Perfil de escritura pendiente de confirmar.'
        return ''

    def cancel_guard(self):
        # El orderId puede persistir al terminar. Una pausa aislada tampoco acredita tarea.
        s = self.state
        if not (s['driving'] or s['nodeStates'] or s['edgeStates']):
            return NO_ORDER
        if not s['orderId'].strip() or (s['paused'] and s['driving']):
            return 'No se puede identificar una orden activa compatible.'
        for key, field in (('nodeStates','nodeId'), ('edgeStates','edgeId')):
            if any(not isinstance(x.get(field), str) or not x[field].strip() for x in s[key]):
                return 'Telemetría de la orden incompleta.'
        return ''

    def confirmation(self, kind):
        return kind, self.revision, self.clock()

    def confirmed(self, token, kind):
        requested, revision, at = token
        return requested == kind and revision == self.revision and self.fresh(at, 15)

    def begin(self, kind):
        reason = self.guard(kind)
        if reason: raise RuntimeError(reason)
        payload = action_payload(self.cfg, kind, self.header_id)
        self.header_id = (self.header_id + 1) % (2**32)
        self.revision += 1  # consumir el permiso, incluso si falla el envío
        self.pending = {'id': payload['actions'][0]['actionId'], 'kind': kind,
                        'label': ACTION_LABELS[kind], 'at': self.clock(), 'uncertain': False}
        if kind == CANCEL:
            self.cancel_order_id = self.state['orderId']
            self.cancel_status = WAIT_CANCEL
        else:
            self.last_action = ACTION_LABELS[kind] + ' · esperando respuesta del robot'
        return payload

    def tick(self):
        if self.connection == 'ONLINE' and not self.robot_online:
            # La caducidad ocurre al vencer el plazo, aunque Tk procese la cola más tarde.
            deadline = self.connection_at + self.cfg.connection_timeout
            self.lost(expired_at=self.wall() - max(0, self.clock() - deadline))
        if self.pending and self.clock() - self.pending['at'] > self.cfg.action_timeout and not self.pending['uncertain']:
            self.uncertain('Tiempo agotado')
