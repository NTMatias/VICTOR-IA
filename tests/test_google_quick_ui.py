"""Google UI regression checks with fictional profiles and no service calls."""
import unittest
from unittest.mock import Mock
from tests import test_quick_ui as support


class GoogleQuickUI(unittest.TestCase):
    setUpClass=classmethod(support.QuickUI.setUpClass.__func__)
    setUp=support.QuickUI.setUp
    tearDown=support.QuickUI.tearDown
    pump=support.QuickUI.pump
    item=support.QuickUI.item
    click=support.QuickUI.click

    def test_shared_engine_and_visible_connection_and_compose_buttons(self):
        from PySide6.QtQuickWidgets import QQuickWidget
        app=self.app;view=app.quick_google;app.navigate('google');self.pump()
        self.assertEqual(view.status(),QQuickWidget.Status.Ready)
        self.assertIs(view.engine(),app.quick_home.engine())
        self.assertIs(app.page_widgets['google'],view)
        self.assertFalse(view.bridge.state['sessionSaved'])
        self.assertFalse(view.bridge.state['unreadLoaded'])
        app.connect_google=Mock()
        self.click(view,self.item(view,'quickGoogleConnect'));app.connect_google.assert_called_once()
        self.click(view,self.item(view,'quickGoogleCompose'));self.assertEqual(app.current_page,'mail')

    def test_drive_search_filters_and_existing_open_route(self):
        app=self.app;view=app.quick_google;app.navigate('google');app.run_tool=Mock();self.pump()
        field=self.item(view,'quickGoogleDriveQuery');field.setProperty('text','Proyecto de prueba')
        # The search lives below the fold; scroll it into view before clicking.
        scroll=self.item(view,'quickGoogleScroll');view.bridge.revealSection(2);self.pump()
        self.assertGreater(scroll.property('contentItem').property('contentY'),0)
        self.click(view,self.item(view,'quickGoogleDriveSearch'))
        app.run_tool.assert_called_with('google_drive_search',{'query':'Proyecto de prueba'})
        result={'ok':True,'result':{'archivos':[
            {'name':'Documento ficticio','mimeType':'application/vnd.google-apps.document','webViewLink':'https://docs.google.com/document/d/fixture'},
            {'name':'Hoja ficticia','mimeType':'application/vnd.google-apps.spreadsheet','webViewLink':'https://docs.google.com/spreadsheets/d/fixture'}]}}
        app.handle_event('tool_result',('google_drive_search',result));self.pump()
        self.assertEqual(len(view.bridge.state['files']),2);self.assertTrue(view.bridge.state['filesLoaded'])
        view.bridge.selectFilter('sheet');self.assertEqual([r['title'] for r in view.bridge.state['files']],['Hoja ficticia'])
        app.sections.open_service_item=Mock();view.bridge.openItem('drive',1)
        app.sections.open_service_item.assert_called_once_with(app.sections.drive_results.item(1))
        view.bridge.openItem('drive',10000);view.bridge.openItem('unknown',0)
        self.assertEqual(app.sections.open_service_item.call_count,1)

    def test_inbox_events_and_errors_update_the_dashboard(self):
        app=self.app;bridge=app.quick_google.bridge;app.run_tool=Mock()
        bridge.action('unread');app.run_tool.assert_called_with('google_unread',{})
        app.handle_event('tool_result',('google_unread',{'ok':True,'result':{'correos_no_leidos':[{'asunto':'Correo ficticio','remitente':'Prueba <demo@example.invalid>','resumen':'Mensaje de prueba','thread_id':'fixture'}]}}))
        self.assertTrue(bridge.state['inbox']);self.assertTrue(bridge.state['unreadLoaded']);self.assertEqual(bridge.state['unreadCount'],1)
        self.assertEqual(bridge.state['mail'][0]['title'],'Correo ficticio')
        bridge.action('events');app.run_tool.assert_called_with('google_events',{})
        app.handle_event('tool_result',('google_events',{'ok':True,'result':{'eventos':[{'titulo':'Evento ficticio','inicio':'2026-10-17T10:00:00-05:00','url':'https://calendar.google.com/calendar/event?eid=fixture'}]}}))
        self.assertEqual(bridge.state['events'][0]['title'],'Evento ficticio')
        app.handle_event('panel_result',('google_events',{'ok':False,'error':'Error de prueba controlado'},0.1))
        self.assertIn('Error de prueba',bridge.state['status'])
        app.handle_event('panel_result',('google_events',{'ok':True,'result':{'eventos':[]}},0.1))
        self.assertTrue(bridge.state['eventsLoaded']);self.assertEqual(bridge.state['events'],[])

    def test_external_shortcuts_and_close_guard(self):
        app=self.app;bridge=app.quick_google.bridge;app.run_tool=Mock();app.connect_google=Mock()
        for name,url in bridge.URLS.items():
            bridge.action(name);app.run_tool.assert_called_with('open_url',{'url':url})
        app.run_tool.reset_mock();bridge.action('arbitrary_command');app.run_tool.assert_not_called()
        app.closing=True
        try:
            bridge.action('connect');bridge.search('No ejecutar');bridge.openItem('drive',0)
            app.run_tool.assert_not_called();app.connect_google.assert_not_called()
        finally:app.closing=False

    def test_google_recovers_and_resizes_with_other_surfaces(self):
        from victor.gui.quick_home import recover_widgets
        app=self.app
        for size in ((420,760),(911,512),(1366,768),(1672,941)):
            app.resize(*size);app.navigate('google');self.pump()
            view=app.quick_google;self.assertAlmostEqual(view.width(),view.rootObject().width(),delta=2)
            scroll=self.item(view,'quickGoogleScroll')
            self.assertLessEqual(scroll.property('contentWidth'),scroll.property('availableWidth')+1)
        fields=app.sections.drive_results;recover_widgets(app);self.pump()
        self.assertIs(app.page_widgets['google'],app.sections.pages['google'])
        self.assertIs(app.sections.drive_results,fields);self.assertFalse(hasattr(app,'quick_google'))


if __name__=='__main__':unittest.main()
