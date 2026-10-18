"""Google workspace tests: synthetic responses only, no credentials/network."""
import base64
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from victor.integrations.google import GoogleManager
from victor.gui.desktop_google import DesktopGoogle


class GoogleReads(unittest.TestCase):
    def manager(self):
        manager=object.__new__(GoogleManager)
        manager.request=Mock()
        return manager

    def test_email_html_is_text_without_script_or_remote_images(self):
        manager=self.manager()
        html='<p>Hola</p><script>secret()</script><img src="https://invalid.test/pixel"><b>Mundo</b>'
        manager.request.return_value={'payload':{'headers':[{'name':'Subject','value':'Ficticio'}],
            'mimeType':'text/html','body':{'data':base64.urlsafe_b64encode(html.encode()).decode()}}}
        result=manager.read_message('abc123')
        self.assertIn('Hola',result['body']);self.assertIn('Mundo',result['body'])
        self.assertNotIn('secret()',result['body']);self.assertNotIn('https:',result['body'])
        self.assertNotIn('<',result['body'])

    def test_plain_text_preferred_over_html_and_attachments(self):
        manager=self.manager()
        encode=lambda text:base64.urlsafe_b64encode(text.encode()).decode()
        manager.request.return_value={'payload':{'parts':[
            {'mimeType':'text/plain','body':{'data':encode('Texto seguro')}},
            {'mimeType':'text/html','body':{'data':encode('<b>Alternativo</b>')}},
            {'mimeType':'text/plain','filename':'adjunto.txt','body':{'data':encode('Adjunto omitido')}}]}}
        self.assertEqual(manager.read_message('abc')['body'],'Texto seguro')

    def test_message_id_cannot_supply_a_url_or_path(self):
        manager=self.manager()
        for value in ('../tokens','https://invalid.test','a?format=raw'):
            with self.assertRaises(Exception):manager.read_message(value)
        manager.request.assert_not_called()

    def test_recent_drive_listing_requires_no_new_scope(self):
        manager=self.manager();manager.request.return_value={'files':[{'id':'fake','name':'Prueba'}]}
        self.assertEqual(manager.recent_files()['archivos'][0]['id'],'fake')
        self.assertEqual(manager.request.call_args.kwargs['params']['q'],'trashed = false')


class Workspace(unittest.TestCase):
    def setUp(self):
        self.allowed=True
        self.app=SimpleNamespace(closing=False,core=SimpleNamespace(access_check=lambda:self.allowed,
            google=SimpleNamespace(cache=SimpleNamespace(path=Path('nonexistent-fictional-cache'))),
            registry=SimpleNamespace(execute=Mock(return_value={'ok':True,'result':{'messages':[{'id':'fictional','title':'Ficticio'}]}}))))
        self.workspace=DesktopGoogle(self.app,self.app.core.registry)
    def finish(self):
        end=time.monotonic()+2
        while self.workspace.busy and time.monotonic()<end:
            self.workspace.poll();time.sleep(.001)
        self.assertFalse(self.workspace.busy)
    def test_queries_and_message_read_use_registry_without_external_links(self):
        self.workspace.action({'action':'gmail'});self.finish()
        self.assertEqual(self.workspace.state['messages'][0]['title'],'Ficticio')
        self.workspace.action({'action':'open','kind':'mail','index':0});self.finish()
        self.app.core.registry.execute.assert_called_with('google_read_message',{'message_id':'fictional'})
    def test_locked_session_discards_pending_private_results(self):
        self.workspace.results.put([('messages',{'ok':True,'result':{'messages':[{'title':'Private fictional'}]}})])
        self.allowed=False;self.workspace.poll()
        self.assertEqual(self.workspace.state['messages'],[])
    def test_events_and_files_open_inline_and_indexes_are_validated(self):
        self.workspace.state['files']=[{'name':'Ficticio'}]
        self.workspace.action({'action':'open','kind':'drive','index':0})
        self.assertEqual(self.workspace.state['detail']['name'],'Ficticio')
        self.app.core.registry.execute.assert_not_called()
        for index in (-1,True,2):
            with self.assertRaises(ValueError):self.workspace.action({'action':'open','kind':'drive','index':index})
