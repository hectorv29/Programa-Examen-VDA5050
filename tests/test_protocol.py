import unittest
from datetime import datetime, timezone
from unittest.mock import Mock, patch
from pathlib import Path
from io import StringIO
import json
import socket
from main import App
from mqtt_link import MQTTLink
from dataclasses import replace
from protocol import Config, Telemetry, action_payload, error_text, CANCEL, MANUAL_REASON


class ProtocolTest(unittest.TestCase):
    def setUp(self):
        # Nada de sockets, diálogos ni configuración privada durante la suite.
        self.enterContext(patch.object(socket, 'socket', side_effect=AssertionError('Red bloqueada')))
        self.cfg = replace(Config.load(use_local=False), write_confirmed=True)
        self.sequence = 0
        self.now = 100.0
        self.m = Telemetry(self.cfg, lambda: self.now, lambda: self.now)
        self.m.mqtt = self.m.subscribed = True
        self.identity = {'manufacturer': self.cfg.manufacturer, 'serialNumber': self.cfg.serial}
        self.state = {'orderId':'','lastNodeId':None,'operatingMode':'AUTOMATIC','driving':False,'paused':False,
                      'batteryState':{'batteryCharge':41,'charging':False},
                      'safetyState':{'eStop':'NONE','fieldViolation':False},
                      'errors':[],'nodeStates':[],'edgeStates':[],'actionStates':[],
                      'agvPosition':{'x':-0.247,'y':-0.609,'theta':0.033,'positionInitialized':True,'mapId':'test'}}

    def send(self, key, data, retained=False):
        return self.m.accept(self.cfg.topics[key], self.packet(data), retained)

    def packet(self, data):
        self.sequence += 1
        stamp = datetime.fromtimestamp(self.now, timezone.utc).isoformat()
        return {**self.identity, 'headerId': self.sequence, 'timestamp': stamp, **data}

    def online(self):
        self.send('connection', {'connectionState':'ONLINE'})
        self.send('state', self.state)

    def test_pudu_t300_prefixed_topics_and_firmware_header(self):
        topics = {
            'connection':'VDA/V2.0.0/T300/001/robot/connection',
            'state':'VDA/V2.0.0/T300/001/robot/state',
            'visualization':'VDA/V2.0.0/T300/001/robot/visualization',
            'instantActions':'VDA/V2.0.0/T300/001/robot/instantActions',
        }
        cfg = replace(self.cfg, topics=topics, write_confirmed=False)
        model = Telemetry(cfg, lambda:self.now, lambda:self.now)
        model.mqtt = model.subscribed = True
        stamp = datetime.fromtimestamp(self.now,timezone.utc).isoformat()
        identity = {'manufacturer':'T300','serialNumber':'001','timestamp':stamp,
                    'version':'1.0.23.189128f@dev_v1'}
        connection = {**identity,'headerId':40,'connectionState':'ONLINE'}
        state = {**identity,'headerId':64,'operatingMode':'AUTOMATIC','driving':False,'paused':False,
                 'orderId':'','lastNodeId':None,
                 'batteryState':{'batteryCharge':78,'charging':False},
                 'forkState':{'forkHeight':0},
                 'safetyState':{'eStop':'MANUAL','fieldViolation':False},
                 'errors':[],'nodeStates':[],'edgeStates':[],
                 'actionStates':[{'actionType':'drop','actionId':'drop-observado',
                                  'actionStatus':'FINISHED','actionDescription':'','resultDescription':''}],
                 'agvPosition':{'x':0.0389,'y':-0.0389,'theta':-0.0359,
                                'positionInitialized':True,'mapId':'mapa-observado'}}
        visualization = {**identity,'headerId':259,'agvPosition':state['agvPosition']}
        self.assertIsNone(model.accept(topics['connection'],connection,received=self.now))
        self.assertIsNone(model.accept(topics['state'],state,received=self.now))
        self.assertIsNone(model.accept(topics['visualization'],visualization,received=self.now))
        self.assertTrue(model.robot_online)
        self.assertEqual(model.state['batteryState']['batteryCharge'],78)
        self.assertEqual(model.state['operatingMode'],'AUTOMATIC')
        self.assertEqual(model.pose['mapId'],'mapa-observado')
        self.assertEqual(model.guard('pick'), 'Perfil de escritura pendiente de confirmar.')
        self.assertFalse(cfg.write_confirmed)

    def test_manual_profile(self):
        for kind in ('pick','drop'):
            p=action_payload(self.cfg,kind,12)
            self.assertEqual(p['version'],'v1'); self.assertIn('timeStamp',p)
            self.assertEqual(p['actions'][0]['blockingType'],'HARD')
            self.assertEqual(p['actions'][0]['actionParameters'],[])
            self.assertEqual(p['actions'][0]['actionType'],kind)
        drop = action_payload(replace(self.cfg, drop_blocking='omit'), 'drop', 0)
        self.assertNotIn('blockingType', drop['actions'][0])
        p=action_payload(replace(self.cfg,empty_identity=True,timestamp_field='timestamp'), 'pick', 0)
        self.assertEqual(p['manufacturer'],''); self.assertIn('timestamp',p)
        with self.assertRaises(ValueError): action_payload(self.cfg,'order',0)

    def test_offline_and_retained(self):
        self.assertTrue(self.m.guard())
        self.send('connection', {'connectionState':'ONLINE'}, True)
        self.send('state', self.state, True)
        self.assertFalse(self.m.robot_online); self.assertFalse(self.m.position_live)
        self.online(); self.assertFalse(self.m.guard()); self.assertTrue(self.m.position_live)
        self.send('connection', {'connectionState':'CONNECTIONBROKEN'})
        self.assertTrue(self.m.guard()); self.assertFalse(self.m.position_live)

    def test_identity(self):
        self.assertIsNotNone(self.send('connection',{'connectionState':'ONLINE','serialNumber':'999'}))
        self.assertFalse(self.m.robot_online)

    def test_pose(self):
        self.online(); self.assertTrue(self.m.position_live)
        self.send('visualization',{'agvPosition':{'x':1,'y':2,'theta':0,'positionInitialized':False}})
        self.assertFalse(self.m.position_live)
        self.send('visualization',{'agvPosition':{'x':float('nan'),'y':2,'theta':0,'positionInitialized':True}})
        self.assertFalse(self.m.position_live)
        self.send('visualization',{'agvPosition':{'x':0,'y':0,'theta':0,'positionInitialized':True}})
        self.assertTrue(self.m.position_live)

    def test_timeout(self):
        self.online(); self.now+=76
        self.assertFalse(self.m.robot_online); self.assertTrue(self.m.guard())
        self.send('connection',{'connectionState':'ONLINE'})
        self.assertTrue(self.m.robot_online); self.assertFalse(self.m.state_fresh)

    def test_safety(self):
        self.online()
        for overrides in ({'operatingMode':'MANUAL'},{'driving':True},{'paused':True},
                          {'batteryState':{'charging':True}},
                          {'safetyState':{'eStop':'AUTOACK','fieldViolation':False}},
                          {'safetyState':{'eStop':'REMOTE','fieldViolation':False}},
                          {'safetyState':{'eStop':'NONE','fieldViolation':True}},
                          {'safetyState':{'eStop':'MANUAL','fieldViolation':True}}, {'nodeStates':[{}]},
                          {'actionStates':[{'actionStatus':'RUNNING'}]}, {'errors':[{'errorLevel':'FATAL'}]}, {'errors':None}):
            self.send('state',{**self.state,**overrides}); self.assertTrue(self.m.guard(),overrides)
        self.send('state',{**self.state,'safetyState':{'eStop':'MANUAL','fieldViolation':False}})
        self.assertFalse(self.m.guard('pick'))
        self.assertFalse(self.m.guard('drop'))
        self.send('state',self.state); self.assertFalse(self.m.guard())

    def test_confirmation_and_lock(self):
        self.online(); p=self.m.begin('pick'); aid=p['actions'][0]['actionId']
        with self.assertRaises(RuntimeError): self.m.begin('drop')
        self.send('state',{**self.state,'actionStates':[{'actionId':'other','actionStatus':'FINISHED'}]})
        self.assertIsNotNone(self.m.pending)
        self.send('state',{**self.state,'actionStates':[{'actionId':aid,'actionStatus':'RUNNING'}]})
        self.assertIsNotNone(self.m.pending)
        self.send('state',{**self.state,'actionStates':[{'actionId':aid,'actionStatus':'FINISHED'}]})
        self.assertIsNone(self.m.pending); self.assertIn('FINISHED',self.m.last_action)
        q=self.m.begin('drop'); self.assertNotEqual(q['actions'][0]['actionId'],aid)
        self.now+=91; self.m.tick(); self.assertTrue(self.m.pending['uncertain']); self.assertTrue(self.m.guard())

    def test_disconnect_pending(self):
        self.online(); self.m.begin('pick'); self.m.reset_link('down')
        self.assertTrue(self.m.pending['uncertain']); self.assertFalse(self.m.position_live)
        self.m.mqtt=self.m.subscribed=True; self.online()
        self.assertTrue(self.m.guard())

    def test_failed(self):
        self.online(); p=self.m.begin('drop')
        self.send('state',{**self.state,'actionStates':[{'actionId':p['actions'][0]['actionId'],'actionStatus':'FAILED'}]})
        self.assertIsNone(self.m.pending); self.assertIn('FAILED',self.m.last_action)

    def test_no_fake_idle(self):
        self.send('connection',{'connectionState':'ONLINE'}); self.send('state',{})
        self.assertEqual(self.m.order_status(),'Estado incompleto'); self.assertTrue(self.m.guard())

    def test_disconnect_requires_new_state_and_pose(self):
        for status in ('OFFLINE', 'CONNECTIONBROKEN'):
            with self.subTest(status=status):
                self.online()
                self.send('connection', {'connectionState':status, 'timestamp':'antiguo'}, True)
                self.assertFalse(self.m.robot_online)
                self.send('state', self.state)
                self.send('connection', {'connectionState':'ONLINE'})
                self.assertTrue(self.m.robot_online)
                self.assertFalse(self.m.state_fresh)
                self.assertFalse(self.m.position_live)
                self.assertTrue(self.m.guard())
                self.send('state', self.state)
                self.assertFalse(self.m.guard())

    def test_heartbeat_timeout_discards_younger_state(self):
        self.online()
        self.now += 60
        self.send('state', self.state)
        self.now += 16
        self.send('connection', {'connectionState':'ONLINE'})
        self.assertTrue(self.m.robot_online)
        self.assertFalse(self.m.state_fresh)
        self.assertFalse(self.m.position_live)

    def test_state_and_position_expire_independently(self):
        self.online()
        self.now += 40
        self.send('connection', {'connectionState':'ONLINE'})
        self.send('visualization', {'agvPosition':self.state['agvPosition']})
        self.now += 36
        self.assertTrue(self.m.position_live)
        self.assertTrue(self.m.guard())
        self.send('connection', {'connectionState':'ONLINE'})
        self.send('state', {k:v for k,v in self.state.items() if k != 'agvPosition'})
        self.now += 40
        self.send('connection', {'connectionState':'ONLINE'})
        self.assertTrue(self.m.state_fresh)
        self.assertFalse(self.m.position_live)

    def test_delayed_packets_after_loss(self):
        self.online()
        self.now += 1
        online = self.packet({'connectionState':'ONLINE'})
        state = self.packet(self.state)
        self.now += 1
        self.send('connection', {'connectionState':'OFFLINE'})
        self.m.accept(self.cfg.topics['connection'], online)
        self.assertFalse(self.m.robot_online)
        self.send('connection', {'connectionState':'ONLINE'})
        self.m.accept(self.cfg.topics['state'], state)
        self.assertFalse(self.m.state_fresh)

    def test_queued_message_does_not_become_fresh(self):
        self.online()
        self.m.accept(self.cfg.topics['state'], self.packet(self.state), received=self.now-80)
        self.assertFalse(self.m.state_fresh)
        self.assertTrue(self.m.guard())

    def test_headers_and_clock_skew(self):
        self.online()
        for data in ({'headerId':True}, {'headerId':-1}, {'headerId':2**32},
                     {'timestamp':None}, {'timestamp':'2026-01-01T10:00:00'},
                     {'timestamp':'1970-01-01T00:00:00Z'}, {'timestamp':'1970-01-01T00:01:46Z'}):
            self.send('state', {**self.state, **data})
            self.assertTrue(self.m.guard(), data)
        self.send('connection', {'connectionState':'DESCONOCIDO'})
        self.assertFalse(self.m.robot_online)

    def test_duplicate_and_out_of_order(self):
        self.online()
        old = self.packet(self.state)
        self.now += 1
        new = self.packet({**self.state,'driving':True})
        for packet in (new, old, new):
            self.m.accept(self.cfg.topics['state'], packet)
            self.now += 1
        self.assertEqual(self.m.order_status(), 'En movimiento')
        self.assertEqual(self.m.state_at, 101)
        self.send('state', {**self.state, 'headerId':1})
        self.assertTrue(self.m.guard())

    def test_counter_wrap(self):
        self.send('connection', {'connectionState':'ONLINE'})
        self.send('state', {**self.state, 'headerId':2**32-1})
        self.send('state', {**self.state, 'headerId':0})
        self.assertFalse(self.m.guard())

    def test_retained_cannot_unlock_or_confirm(self):
        self.online()
        self.m.begin('pick')
        action = {'actionId':self.m.pending['id'],'actionStatus':'FINISHED'}
        self.send('state', {**self.state,'actionStates':[action]}, True)
        self.assertIsNotNone(self.m.pending)
        self.send('visualization', {'agvPosition':None}, True)
        self.assertTrue(self.m.position_live)

    def test_pose_sources_and_angle(self):
        self.online()
        state = self.packet(self.state)
        self.now += 1
        pos = {**self.state['agvPosition'],'x':2}
        self.send('visualization', {'agvPosition':pos})
        self.m.accept(self.cfg.topics['state'], state)
        self.assertEqual(self.m.pose, pos)
        self.send('visualization', {'agvPosition':{**pos,'theta':4}})
        self.assertFalse(self.m.position_live)

    def test_battery_and_mode(self):
        self.online()
        for charge in (None, True, -1, 101, float('nan'), '80'):
            self.send('state', {**self.state,'batteryState':{'charging':False,'batteryCharge':charge}})
            self.assertTrue(self.m.guard())
        for mode in ('MANUAL', 'SERVICE', 'TEACHIN', 'SEMIAUTOMATIC', None, 'otro'):
            self.send('state', {**self.state, 'operatingMode':mode})
            self.assertTrue(self.m.guard())

    def test_incomplete_activity_never_idle(self):
        self.online()
        for changes in ({'paused':None}, {'orderId':None}, {'nodeStates':None},
                        {'actionStates':[{}]}, {'edgeStates':[False]},
                        {'actionStates':[{'actionId':'a','actionStatus':'UNKNOWN'}]}):
            self.send('state',{**self.state,**changes})
            self.assertEqual(self.m.order_status(), 'Estado incompleto')
            self.assertTrue(self.m.guard())

    def test_order_and_action_labels(self):
        self.online()
        self.send('state', {**self.state,'orderId':'anterior'})
        self.assertEqual(self.m.order_status(), 'Sin tareas pendientes')
        for status, label in [('WAITING','Acción en espera'),('PAUSED','Acción en pausa'),
                              ('INITIALIZING','Iniciando acción'),('RUNNING','Ejecutando acción'),
                              ('FAILED','Acción fallida'),('FINISHED','Acción finalizada')]:
            self.send('state', {**self.state,'actionStates':[{'actionId':'a','actionStatus':status}]})
            self.assertEqual(self.m.order_status(), label)
            self.assertEqual(bool(self.m.guard()), status not in ('FINISHED','FAILED'))

    def test_warnings_and_unknown_errors(self):
        self.online()
        for code in (90014,90015,90016,90020,90025,90026,90028,90029,90031,'otro'):
            error = {'errorLevel':'warning','errorType':code}
            self.send('state', {**self.state,'errors':[error]})
            self.assertTrue(self.m.guard())
            self.assertIn(str(code), error_text(error))
        self.assertIn('Conflicto', error_text({'errorType':90029}))

    def test_uncertain_and_late_result(self):
        self.online()
        self.m.begin('drop')
        aid = self.m.pending['id']
        self.send('connection', {'connectionState':'CONNECTIONBROKEN'})
        self.assertTrue(self.m.pending['uncertain'])
        self.online()
        self.assertTrue(self.m.guard())
        action = {'actionId':aid,'actionStatus':'FAILED'}
        self.send('state', {**self.state,'actionStates':[action,action]})
        self.assertTrue(self.m.guard())
        self.send('state', {**self.state,'actionStates':[action]})
        self.assertIsNone(self.m.pending)
        self.assertIn('FAILED', self.m.last_action)

    def test_timeout_without_network_loss(self):
        self.online()
        self.m.begin('pick')
        for _ in range(2):
            self.now += 46
            self.online()
        self.m.tick()
        self.assertTrue(self.m.robot_online)
        self.assertTrue(self.m.pending['uncertain'])
        self.assertTrue(self.m.guard())

    def test_private_profile_required(self):
        base = (Path(__file__).resolve().parents[1] / 'config.ini').read_text(encoding='utf-8')
        def load_private(text):
            with patch('builtins.open', side_effect=[StringIO(base), StringIO(text)]):
                return Config.load()
        self.assertTrue(load_private('').write_confirmed)
        self.assertFalse(load_private('[robot]\nwrite_confirmed = false').write_confirmed)
        with self.assertRaises(ValueError):
            load_private('[robot]\nwrite_confirmed = true')
        private = base
        self.assertTrue(load_private(private).write_confirmed)
        for before, after in [('uuid_hex','sin_confirmar'),
                              ('VDA/V2.0.0/T300/001/robot/state','VDA/V2.0.0/T300/001/robot/#'),
                              ('VDA/V2.0.0/T300/001/robot/state','VDA/V2.0.0/T300/001/robot/connection'),
                              ('75','nan')]:
            with self.assertRaises(ValueError):
                load_private(private.replace(before,after))

    def app_without_network(self):
        # Usar el código de la interfaz sin crear ventanas ni iniciar Paho.
        app = App.__new__(App)
        app.cfg, app.model, app.link = self.cfg, self.m, MQTTLink(self.cfg)
        app.root, app.refresh, app.log_event = Mock(), Mock(), Mock()
        app.link.client = Mock()
        app.link.client.is_connected.return_value = True
        app.link.client.publish.return_value.rc = 0
        return app

    def queue_state(self, app, **changes):
        raw = json.dumps(self.packet({**self.state,**changes})).encode()
        app.link.events.put((app.link.generation, 'data', self.cfg.topics['state'], raw, False, self.now))

    def test_no_publication_with_provisional_profile(self):
        self.online()
        self.m.cfg = replace(Config.load(use_local=False), write_confirmed=False)
        link = MQTTLink(self.m.cfg)
        link.client = Mock()
        self.assertTrue(self.m.guard())
        with self.assertRaises(RuntimeError):
            link.publish(self.m, 'pick', self.m.confirmation('pick'))
        link.client.publish.assert_not_called()

    def test_cancel_and_mode_change_in_dialog(self):
        self.online()
        app = self.app_without_network()
        def changed(*args, **kwargs):
            self.queue_state(app, operatingMode='MANUAL')
            self.queue_state(app, operatingMode='AUTOMATIC')
            return True
        with patch('main.messagebox.askyesno', return_value=False) as ask, patch('main.messagebox.showwarning'):
            app.send('pick')
            ask.side_effect = changed
            app.send('pick')
            self.assertEqual(ask.call_count, 2)
        app.link.client.publish.assert_not_called()
        self.assertIsNone(self.m.pending)

    def test_queued_manual_mode_before_dialog(self):
        self.online()
        app = self.app_without_network()
        self.queue_state(app, operatingMode='MANUAL')
        with patch('main.messagebox.askyesno') as ask:
            app.send('drop')
            ask.assert_not_called()
        app.link.client.publish.assert_not_called()

    def test_permission_expiry_kind_and_backlog(self):
        self.online()
        app = self.app_without_network()
        token = self.m.confirmation('pick')
        with self.assertRaises(RuntimeError):
            app.link.publish(self.m, 'drop', token)
        self.now += 16
        with self.assertRaises(RuntimeError):
            app.link.publish(self.m, 'pick', token)
        self.queue_state(app)
        with self.assertRaises(RuntimeError):
            app.link.publish(self.m, 'pick', self.m.confirmation('pick'))
        app.link.client.publish.assert_not_called()

    def test_one_publication_no_replay(self):
        self.online()
        app = self.app_without_network()
        with patch('main.messagebox.askyesno', return_value=True):
            app.send('pick')
            app.send('drop')
        client = app.link.client
        client.publish.assert_called_once()
        (topic, body), options = client.publish.call_args
        self.assertEqual(topic, self.cfg.topics['instantActions'])
        self.assertEqual(options, {'qos':0, 'retain':False})
        self.assertEqual(json.loads(body)['actions'][0]['actionId'], self.m.pending['id'])
        for event in [('down','corte'),('up','conectado'),('sub',True,'suscrito')]:
            app.link.events.put((0,*event))
        app.drain()
        self.online()
        self.assertTrue(self.m.pending['uncertain'])
        self.assertTrue(self.m.guard())
        client.publish.assert_called_once()

    def test_publish_failure_blocks_retries(self):
        self.online()
        app = self.app_without_network()
        app.link.client.publish.return_value.rc = 4
        with self.assertRaises(RuntimeError):
            app.link.publish(self.m, 'drop', self.m.confirmation('drop'))
        self.assertTrue(self.m.pending['uncertain'])
        self.assertTrue(self.m.guard())
        app.link.client.publish.assert_called_once()

    def test_invalid_json_and_obsolete_generation(self):
        self.online()
        app = self.app_without_network()
        app.link.events.put((-1,'down','sesión antigua'))
        app.drain()
        self.assertTrue(self.m.robot_online)
        for raw in (b'{', b'\xff', b'[]'):
            app.link.events.put((0,'data',self.cfg.topics['state'],raw,False,self.now))
            app.drain()
            self.assertTrue(self.m.guard())
            self.assertFalse(self.m.state_fresh)

    def test_review_cannot_erase_late_result(self):
        self.online()
        app = self.app_without_network()
        self.m.begin('pick')
        self.m.pending['uncertain'] = True
        def finished(*args, **kwargs):
            self.queue_state(app, actionStates=[{'actionId':self.m.pending['id'],'actionStatus':'FINISHED'}])
            return True
        with patch('main.messagebox.askyesno', side_effect=finished):
            app.resolve_action()
        self.assertIn('FINISHED', self.m.last_action)

    def start_callbacks(self):
        app = self.app_without_network()
        app.link.client = None
        with patch('paho.mqtt.client.Client') as constructor:
            client = constructor.return_value
            client.loop_start.return_value = 0
            client.subscribe.return_value = (0,7)
            app.link.start()
        return app, client

    def test_connack_suback_and_reconnect(self):
        app, client = self.start_callbacks()
        ok = Mock(is_failure=False, value=0)
        denied = Mock(is_failure=True, value=128)
        for mid, reasons in [(8,[ok]*3),(7,[ok]),(7,[ok,denied,ok]),(7,[ok]*3)]:
            client.on_connect(client, None, None, ok, None)
            client.on_subscribe(client, None, mid, reasons, None)
            app.drain()
            self.assertEqual(self.m.subscribed, mid == 7 and reasons == [ok]*3)
            if denied in reasons:
                self.assertIn(self.cfg.topics['visualization'], self.m.broker_note)
        self.assertEqual(client.subscribe.call_args.args[0], [(self.cfg.topics[k],q) for k,q in
                         [('state',0),('visualization',0),('connection',1)]])
        self.online()
        client.on_disconnect(client, None, None, 'error', None)
        app.drain()
        self.assertFalse(self.m.mqtt)
        self.assertFalse(self.m.state_fresh)
        client.publish.assert_not_called()

    def test_connection_errors(self):
        app, client = self.start_callbacks()
        client.on_connect_fail(client,None)
        app.drain()
        self.assertIn('no accesible', self.m.broker_note)
        client.on_connect(client,None,None,Mock(is_failure=True),None)
        app.drain()
        self.assertIn('rechazó', self.m.broker_note)
        self.assertFalse(self.m.mqtt)
        client.publish.assert_not_called()

    def test_queue_overflow_stops_control(self):
        app, client = self.start_callbacks()
        self.online()
        for _ in range(app.link.events.maxsize+1):
            client.on_connect_fail(client,None)
        app.drain()
        self.assertIsNone(app.link.client)
        self.assertFalse(self.m.robot_online)
        self.assertTrue(self.m.guard())
        client.publish.assert_not_called()

    def test_conflicting_duplicate_invalidates_state(self):
        self.online()
        packet = {**self.m.state, 'operatingMode':'MANUAL'}
        self.m.accept(self.cfg.topics['state'], packet)
        self.assertFalse(self.m.state_fresh)
        self.assertTrue(self.m.guard())

    def test_pending_action_never_appears_idle(self):
        self.online()
        self.m.begin('pick')
        self.send('state', self.state)
        self.assertEqual(self.m.order_status(), 'Acción sin confirmar')

    def test_reconnect_cancels_permission(self):
        self.online()
        app = self.app_without_network()
        token = self.m.confirmation('pick')
        self.send('connection', {'connectionState':'CONNECTIONBROKEN'})
        self.online()
        self.assertFalse(self.m.guard())
        with self.assertRaises(RuntimeError):
            app.link.publish(self.m, 'pick', token)
        app.link.client.publish.assert_not_called()

    def test_final_check_rejects_lost_transport(self):
        self.online()
        app = self.app_without_network()
        token = self.m.confirmation('drop')
        app.link.client.is_connected.return_value = False
        with self.assertRaisesRegex(RuntimeError,'MQTT'):
            app.link.publish(self.m, 'drop', token)
        self.assertIsNone(self.m.pending)
        app.link.client.publish.assert_not_called()

    # Cancelación de tareas y avisos. Nunca se inicia un cliente de red real.
    def active_order(self, **changes):
        self.online()
        self.send('state', {**self.state, 'orderId':'ruta-1', 'driving':True, **changes})

    def cancel_result(self, status, **changes):
        action = {'actionType': CANCEL, 'actionId':self.m.pending['id'], 'actionStatus':status}
        self.send('state', {**self.state, 'orderId':'ruta-1', 'actionStates':[action], **changes})

    def test_manual_blocks_ui_model_and_transport(self):
        self.active_order(operatingMode='MANUAL')
        app = self.app_without_network()
        message = 'El robot se encuentra en modo manual. Cambia a modo automático para ejecutar órdenes.'
        with patch('main.messagebox.askyesno') as ask:
            for kind in ('pick','drop',CANCEL,'order'):
                app.send(kind)
                if kind != 'order':
                    self.assertEqual(app.notice_message, message)
                    app.log_event.assert_called_with('Orden no enviada. ' + message)
                with self.assertRaises(RuntimeError):
                    self.m.begin(kind)
                with self.assertRaises(RuntimeError):
                    app.link.publish(self.m, kind, self.m.confirmation(kind))
            ask.assert_not_called()
        app.link.client.publish.assert_not_called()
        self.assertIsNone(self.m.pending)

    def test_click_disabled_control_only_explains(self):
        self.active_order(operatingMode='MANUAL')
        app = self.app_without_network()
        btn = Mock()
        btn.cget.return_value = 'disabled'
        for kind in ('pick', 'drop', CANCEL):
            self.assertEqual(app.explain_disabled(btn, kind), 'break')
            self.assertEqual(app.notice_message, MANUAL_REASON)
            self.assertGreater(app.notice_until, self.now)
        app.link.client.publish.assert_not_called()

    def test_manual_during_confirmation(self):
        app = self.app_without_network()
        def manual(*args, **kwargs):
            self.queue_state(app, operatingMode='MANUAL')
            return True
        with patch('main.messagebox.askyesno', side_effect=manual) as ask:
            for kind in ('pick','drop',CANCEL):
                if kind == CANCEL:
                    self.active_order()
                else:
                    self.online()
                app.send(kind)
                self.assertEqual(app.notice_message, MANUAL_REASON)
            self.assertEqual(ask.call_count, 3)
        app.link.client.publish.assert_not_called()

    def test_connection_and_telemetry_notices(self):
        self.m.reset_link('corte')
        self.assertIn('Broker MQTT', self.m.guard())
        self.m.mqtt = True
        self.assertIn('Suscripciones', self.m.guard())
        self.m.subscribed = True
        self.assertIn('Robot desconectado', self.m.guard())
        self.send('connection', {'connectionState':'ONLINE'})
        self.assertIn('caducada', self.m.guard())
        self.send('state', {**self.state, 'paused':None})
        self.assertIn('incompleta', self.m.guard())
        self.m.cfg = replace(self.cfg, write_confirmed=False)
        self.active_order()
        self.assertIn('Perfil de escritura', self.m.guard(CANCEL))

    def test_specific_rejection_reasons(self):
        self.online()
        for change, reason in [
            ({'safetyState':{'eStop':'REMOTE','fieldViolation':False}}, 'Parada de emergencia'),
            ({'safetyState':{'eStop':'NONE','fieldViolation':True}}, 'Campo de protección'),
            ({'safetyState':{}}, 'seguridad incompleta'),
            ({'batteryState':{'charging':True,'batteryCharge':60}}, 'cargando'),
            ({'batteryState':{}}, 'batería incompleta'),
            ({'nodeStates':[{'nodeId':'A'}]}, 'tarea incompatible'),
            ({'operatingMode':'SERVICE'}, 'modo actual'),
            ({'errors':[{'errorType':90029}]}, 'error activo')]:
            with self.subTest(change=change):
                self.send('state', {**self.state, **change})
                self.assertIn(reason, self.m.guard())

    def test_cancel_no_current_order(self):
        self.online()
        app = self.app_without_network()
        with patch('main.messagebox.askyesno') as ask:
            for changes in ({}, {'orderId':'anterior'}, {'orderId':'anterior','paused':True}):
                self.send('state',{**self.state, **changes})
                app.send(CANCEL)
                self.assertEqual(app.notice_message, 'No hay ninguna orden activa.')
                with self.assertRaises(RuntimeError):
                    app.link.publish(self.m, CANCEL, self.m.confirmation(CANCEL))
            ask.assert_not_called()
        app.link.client.publish.assert_not_called()

    def test_cancel_requires_compatible_order(self):
        app = self.app_without_network()
        for changes in ({'orderId':' '}, {'paused':True}, {'edgeStates':[{}]},
                        {'nodeStates':[{'nodeId':None}]}, {'errors':[{'errorType':90025}]},
                        {'safetyState':None}, {'batteryState':{'batteryCharge':50,'charging':True}}):
            self.active_order(**changes)
            app.send(CANCEL)
            self.assertIn('No se puede solicitar la cancelación.', app.notice_message)
            with self.assertRaises(RuntimeError):
                app.link.publish(self.m,CANCEL,self.m.confirmation(CANCEL))
        app.link.client.publish.assert_not_called()

    def test_cancel_moving_and_paused_orders_only(self):
        for changes in ({}, {'driving':False,'paused':True,'nodeStates':[{'nodeId':'A'}]},
                        {'driving':False,'edgeStates':[{'edgeId':'A-B'}]}):
            self.active_order(**changes)
            self.assertFalse(self.m.guard(CANCEL))
            for kind in ('pick','drop'):
                self.assertTrue(self.m.guard(kind))
                with self.assertRaises(RuntimeError):
                    self.m.begin(kind)

    def test_cancel_does_not_interrupt_platform(self):
        for kind in ('pick','drop'):
            self.active_order(actionStates=[{'actionType':kind,'actionStatus':'RUNNING','actionId':'lift'}])
            self.assertIn('acción incompatible', self.m.guard(CANCEL))
        self.online()
        self.m.begin('pick')
        self.active_order()
        with self.assertRaises(RuntimeError):
            self.m.begin(CANCEL)

    def test_cancel_requires_private_profile(self):
        self.active_order()
        self.m.cfg = replace(self.cfg, write_confirmed=False)
        link = MQTTLink(self.m.cfg)
        link.client = Mock()
        with self.assertRaisesRegex(RuntimeError,'Perfil'):
            link.publish(self.m, CANCEL, self.m.confirmation(CANCEL))
        link.client.publish.assert_not_called()

    def test_cancel_pudu_message_and_no_duplicates(self):
        self.active_order()
        app = self.app_without_network()
        with patch('main.messagebox.askyesno', return_value=True) as ask:
            app.send(CANCEL)
            app.send(CANCEL)
            ask.assert_called_once()
            self.assertIn('ruta-1', ask.call_args.args[1])
            self.assertEqual(ask.call_args.kwargs['default'], 'no')
        app.link.client.publish.assert_called_once()
        (topic, body), options = app.link.client.publish.call_args
        self.assertEqual(topic, self.cfg.topics['instantActions'])
        self.assertEqual(options, {'qos':0, 'retain':False})
        payload = json.loads(body)
        self.assertIn('timeStamp',payload)
        self.assertEqual(payload['version'],self.cfg.version)
        self.assertNotIn('orderId',payload)
        self.assertEqual(payload['actions'], [{'actionId':self.m.pending['id'],
            'actionType':'cancelOrder','actionDescription':'TaskAction',
            'blockingType':'HARD','actionParameters':[]}])
        self.assertTrue(any('Solicitud de cancelación enviada.' in c.args[0] for c in app.log_event.call_args_list))
        self.assertEqual(self.m.cancel_status,'Esperando confirmación del robot.')

    def test_declined_cancel_not_sent(self):
        self.active_order()
        app = self.app_without_network()
        with patch('main.messagebox.askyesno', return_value=False):
            app.send(CANCEL)
        app.link.client.publish.assert_not_called()
        self.assertIsNone(self.m.pending)

    def test_cancel_order_changed_during_confirmation(self):
        self.active_order()
        app = self.app_without_network()
        def changed(*args, **kwargs):
            self.queue_state(app, orderId='otra', driving=True)
            return True
        with patch('main.messagebox.askyesno', side_effect=changed):
            app.send(CANCEL)
        app.link.client.publish.assert_not_called()
        self.assertIsNone(self.m.pending)

    def test_cancel_needs_id_and_end_of_activity(self):
        self.active_order()
        self.m.begin(CANCEL)
        self.send('state', self.state)
        self.send('state', {**self.state, 'actionStates':[{'actionId':'otra','actionStatus':'FINISHED'}]})
        self.assertIsNotNone(self.m.pending)
        self.cancel_result('RUNNING')
        self.cancel_result('FINISHED', driving=True)
        self.assertIsNotNone(self.m.pending)
        self.assertNotEqual(self.m.cancel_status, 'Orden cancelada.')
        self.send('state', self.state)
        self.assertEqual(self.m.cancel_status, 'Orden cancelada.')
        self.assertIsNone(self.m.pending)

    def test_cancel_rejected_by_robot(self):
        self.active_order()
        self.m.begin(CANCEL)
        self.cancel_result('FAILED', driving=True, errors=[{'errorType':90019}])
        self.assertEqual(self.m.cancel_status,'Cancelación rechazada.')
        self.assertIsNone(self.m.pending)
        self.assertTrue(self.m.guard(CANCEL))

    def test_unrelated_warning_is_not_a_result(self):
        self.active_order()
        self.m.begin(CANCEL)
        self.send('state',{**self.state,'errors':[{'errorType':90019}]})
        self.assertIn('No hay orden',error_text({'errorType':90019}))
        self.assertIsNotNone(self.m.pending)
        self.assertEqual(self.m.cancel_status,'Esperando confirmación del robot.')

    def test_cancel_wrong_type_and_other_order(self):
        self.active_order()
        self.m.begin(CANCEL)
        action = {'actionId':self.m.pending['id'],'actionStatus':'FINISHED','actionType':'drop'}
        self.send('state',{**self.state,'actionStates':[action]})
        self.assertTrue(self.m.pending['uncertain'])
        self.cancel_result('FINISHED',orderId='otra')
        self.send('state',self.state)
        self.assertTrue(self.m.pending['uncertain'])
        self.assertIn('incierto',self.m.cancel_status)

    def test_cancel_disconnection_without_replay(self):
        self.active_order()
        app = self.app_without_network()
        app.link.publish(self.m,CANCEL,self.m.confirmation(CANCEL))
        self.send('connection', {'connectionState':'CONNECTIONBROKEN'})
        self.assertIn('incierto', self.m.cancel_status)
        self.active_order()
        self.assertTrue(self.m.guard(CANCEL))
        self.cancel_result('FINISHED',orderId='')
        self.assertIsNone(self.m.pending)
        self.assertEqual(self.m.cancel_status, 'Orden cancelada.')
        app.link.client.publish.assert_called_once()

    def test_cancel_timeout_and_operator_review(self):
        self.active_order()
        self.m.begin(CANCEL)
        for _ in range(2):
            self.now += 46
            self.online()
        self.m.tick()
        self.assertIn('incierto', self.m.cancel_status)
        self.assertTrue(self.m.guard())
        app = self.app_without_network()
        with patch('main.messagebox.askyesno', return_value=True):
            app.resolve_action()
        self.assertIsNone(self.m.pending)
        self.assertIn('revisada', self.m.cancel_status)
        self.assertNotIn('cancelada', self.m.cancel_status)

    def test_cancel_publish_error_is_uncertain(self):
        self.active_order()
        app = self.app_without_network()
        app.link.client.publish.return_value.rc = 4
        with patch('main.messagebox.askyesno', return_value=True):
            app.send(CANCEL)
            app.send(CANCEL)
        self.assertTrue(self.m.pending['uncertain'])
        self.assertIn('incierto', self.m.cancel_status)
        app.link.client.publish.assert_called_once()

    def test_partial_result_cannot_cross_disconnection(self):
        self.active_order()
        self.m.begin(CANCEL)
        self.cancel_result('FINISHED', driving=True)
        self.m.reset_link('corte')
        self.m.mqtt = self.m.subscribed = True
        self.online()
        self.assertIn('incierto', self.m.cancel_status)
        self.assertIsNotNone(self.m.pending)
        self.cancel_result('FINISHED')
        self.assertEqual(self.m.cancel_status, 'Orden cancelada.')

    def test_cancel_success_clears_on_new_activity(self):
        self.active_order()
        self.m.begin(CANCEL)
        self.cancel_result('FINISHED')
        self.assertEqual(self.m.cancel_status, 'Orden cancelada.')
        self.send('state', {**self.state, 'orderId':'ruta-1','driving':True})
        self.assertEqual(self.m.cancel_status, '')
        self.assertEqual(self.m.order_status(), 'En movimiento')


if __name__=='__main__': unittest.main()
