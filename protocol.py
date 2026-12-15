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

    @classmethod
    def load(cls, root=None):
        root = Path(root or Path(__file__).parent)
        c = configparser.ConfigParser(interpolation=None)
        c.read([root / 'config.ini', root / 'config.local.ini'], encoding='utf-8')
        m, r, t = c['mqtt'], c['robot'], c['topics']
        topics = {k: t[k] for k in ('state','visualization','connection','instantActions')}
        if len(set(topics.values())) != 4 or any(not v or '+' in v or '#' in v for v in topics.values()):
            raise ValueError('Los cuatro topics deben ser distintos, completos y sin comodines.')
        if r['timestamp_field'] not in ('timestamp','timeStamp'):
            raise ValueError('timestamp_field debe ser timestamp o timeStamp')
        result = cls(m['host'], m.getint('port'), m['username'], m['password'], r['manufacturer'], r['serial_number'],
                     r['command_version'], r['timestamp_field'], r.getboolean('empty_command_identity'),
                     *(r.getfloat(k) for k in ('state_timeout','connection_timeout','position_timeout','action_timeout')), topics)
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
    return isinstance(p, dict) and all(number(p.get(k)) for k in ('x','y','theta')) and abs(p['x']) <= 1e6 and abs(p['y']) <= 1e6


TERMINAL = {'FINISHED','FAILED'}
ACTIVE = {'WAITING','INITIALIZING','RUNNING','PAUSED'}


def action_payload(cfg, kind, header_id, action_id=None):
    if kind not in ('pick','drop'):
        raise ValueError('Solo se permite elevar o descender la plataforma.')
    aid = action_id or uuid.uuid4().hex
    return {'headerId': header_id,
            cfg.timestamp_field: datetime.now(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00','Z'),
            'version': cfg.version, 'manufacturer': '' if cfg.empty_identity else cfg.manufacturer,
            'serialNumber': '' if cfg.empty_identity else cfg.serial,
            'actions': [{'actionType': kind, 'actionId': aid, 'actionDescription': 'Lift' if kind == 'pick' else 'DropOff',
                         'blockingType': 'HARD', 'actionParameters': []}]}


class Telemetry:
    def __init__(self, cfg, clock=time.monotonic):
        self.cfg, self.clock = cfg, clock
        self.mqtt = False
        self.subscribed = False
        self.broker_note = 'Desconectado'
        self.state, self.pose = {}, {}
        self.state_at = self.pose_at = self.connection_at = None
        self.connection = None
        self.pending = None
        self.last_action = 'Sin acciones enviadas'
        self.header_id = 0
        self.position_source = ''

    def reset_link(self, note):
        self.mqtt = self.subscribed = False
        self.broker_note = note
        self.state_at = self.pose_at = self.connection_at = None
        self.connection = None
        if self.pending:
            self.pending['uncertain'] = True
            self.last_action = 'Conexión perdida · resultado sin confirmar'

    def accept(self, topic, data, retained=False):
        if not isinstance(data, dict):
            return 'JSON no válido (se esperaba un objeto)'
        if data.get('manufacturer') != self.cfg.manufacturer or data.get('serialNumber') != self.cfg.serial:
            return 'Identidad distinta o ausente: ' + str(data.get('manufacturer')) + '/' + str(data.get('serialNumber'))
        now, t = self.clock(), self.cfg.topics
        if topic == t['connection']:
            status = data.get('connectionState')
            if status not in ('ONLINE','OFFLINE','CONNECTIONBROKEN'):
                return 'Estado de conexión desconocido'
            if retained and status == 'ONLINE':
                return None  # nunca confirmar presencia a partir de un ONLINE histórico
            self.connection = status
            self.connection_at = None if retained else now
        elif topic == t['state']:
            if retained:
                return None
            self.state, self.state_at = data, now
            if 'agvPosition' in data:
                self._pose(data['agvPosition'], now, 'state')
            if self.pending:
                for a in records(data.get('actionStates')):
                    if a.get('actionId') == self.pending['id']:
                        status = str(a.get('actionStatus','DESCONOCIDO')).upper()
                        self.last_action = self.pending['label'] + ' · ' + status
                        if a.get('resultDescription'):
                            self.last_action += ' · ' + str(a['resultDescription'])
                        if status in TERMINAL:
                            self.pending = None
                        break
        elif topic == t['visualization']:
            if not retained and 'agvPosition' in data:
                self._pose(data['agvPosition'], now, 'visualization')
        return None

    def _pose(self, p, now, source):
        self.pose = p if pose_valid(p) else {}
        self.pose_at = now
        self.position_source = source

    def fresh(self, at, limit):
        return at is not None and self.clock() - at <= limit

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
        if s.get('paused') is True: return 'En pausa'
        if s.get('driving') is True: return 'En movimiento'
        if any(str(a.get('actionStatus')) in ACTIVE for a in records(s.get('actionStates'))): return 'Ejecutando acción'
        if s.get('nodeStates') or s.get('edgeStates'): return 'Orden pendiente / en curso'
        if not all(isinstance(s.get(k), list) for k in ('nodeStates','edgeStates','actionStates')) or s.get('driving') is not False:
            return 'Estado incompleto'
        return 'Sin tareas pendientes'

    def guard(self, ignore_pending=False):
        if not self.robot_online: return 'Sin conexión confirmada con el robot'
        if not self.state_fresh: return 'Esperando state reciente'
        if self.pending and not ignore_pending: return 'Hay una acción pendiente de confirmar'
        s = self.state
        if s.get('operatingMode') != 'AUTOMATIC': return 'El robot debe estar en modo AUTOMATIC'
        if s.get('driving') is not False or s.get('paused') is not False: return 'Robot en movimiento, en pausa o estado desconocido'
        if obj(s.get('batteryState')).get('charging') is not False: return 'En carga o estado de carga desconocido'
        safety = obj(s.get('safetyState'))
        if safety.get('eStop') != 'NONE' or safety.get('fieldViolation') is not False: return 'Seguridad no confirmada (parada / campo de protección)'
        for k in ('nodeStates','edgeStates','actionStates','errors'):
            if not isinstance(s.get(k), list) or any(not isinstance(x,dict) for x in s[k]): return 'Estado incompleto: ' + k
        if s['nodeStates'] or s['edgeStates'] or any(str(a.get('actionStatus')) not in TERMINAL for a in s['actionStates']): return 'Hay tareas o acciones pendientes'
        if any(str(e.get('errorLevel','')).upper() not in ('WARNING',) for e in s['errors']): return 'Hay errores activos o de gravedad desconocida'
        return ''

    def begin(self, kind):
        reason = self.guard()
        if reason: raise RuntimeError(reason)
        payload = action_payload(self.cfg, kind, self.header_id)
        self.header_id = (self.header_id + 1) % (2**32)
        self.pending = {'id': payload['actions'][0]['actionId'], 'label': 'Elevar' if kind == 'pick' else 'Descender',
                        'at': self.clock(), 'uncertain': False}
        self.last_action = self.pending['label'] + ' · esperando respuesta del robot'
        return payload

    def tick(self):
        if self.pending and self.clock() - self.pending['at'] > self.cfg.action_timeout and not self.pending['uncertain']:
            self.pending['uncertain'] = True
            self.last_action = self.pending['label'] + ' · tiempo agotado; resultado no confirmado'
