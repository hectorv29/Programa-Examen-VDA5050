import unittest
from dataclasses import replace
from protocol import Config, Telemetry, action_payload


class ProtocolTest(unittest.TestCase):
    def setUp(self):
        self.cfg = Config.load()
        self.now = 100.0
        self.m = Telemetry(self.cfg, lambda: self.now)
        self.m.mqtt = self.m.subscribed = True
        self.identity = {'manufacturer': self.cfg.manufacturer, 'serialNumber': self.cfg.serial}
        self.state = {'operatingMode':'AUTOMATIC','driving':False,'paused':False,
                      'batteryState':{'batteryCharge':41,'charging':False},
                      'safetyState':{'eStop':'NONE','fieldViolation':False},
                      'errors':[],'nodeStates':[],'edgeStates':[],'actionStates':[],
                      'agvPosition':{'x':-0.247,'y':-0.609,'theta':0.033,'positionInitialized':True,'mapId':'test'}}

    def send(self, key, data, retained=False):
        return self.m.accept(self.cfg.topics[key], {**self.identity,**data}, retained)

    def online(self):
        self.send('connection', {'connectionState':'ONLINE'})
        self.send('state', self.state)

    def test_manual_profile(self):
        for kind in ('pick','drop'):
            p=action_payload(self.cfg,kind,12)
            self.assertEqual(p['version'],'v1'); self.assertIn('timeStamp',p)
            self.assertEqual(p['actions'][0]['blockingType'],'HARD')
            self.assertEqual(p['actions'][0]['actionParameters'],[])
            self.assertEqual(p['actions'][0]['actionType'],kind)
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
                          {'batteryState':{'charging':True}}, {'safetyState':{'eStop':'MANUAL','fieldViolation':False}},
                          {'safetyState':{'eStop':'NONE','fieldViolation':True}}, {'nodeStates':[{}]},
                          {'actionStates':[{'actionStatus':'RUNNING'}]}, {'errors':[{'errorLevel':'FATAL'}]}, {'errors':None}):
            self.send('state',{**self.state,**overrides}); self.assertTrue(self.m.guard(),overrides)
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


if __name__=='__main__': unittest.main()
