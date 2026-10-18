"""Isolated UI checks for musical artwork, controls, voice and connections."""
import unittest
from unittest.mock import Mock
from tests import test_quick_ui as support


class SectionsQuickUI(unittest.TestCase):
    setUpClass=classmethod(support.QuickUI.setUpClass.__func__)
    setUp=support.QuickUI.setUp;tearDown=support.QuickUI.tearDown
    pump=support.QuickUI.pump;item=support.QuickUI.item;click=support.QuickUI.click
    def art(self,color):
        from PySide6.QtCore import QByteArray,QBuffer,QIODevice
        from PySide6.QtGui import QImage,QColor
        image=QImage(40,60,QImage.Format.Format_ARGB32);image.fill(QColor(color))
        data=QByteArray();buffer=QBuffer(data);buffer.open(QIODevice.OpenModeFlag.WriteOnly);image.save(buffer,'PNG');return bytes(data)
    def test_message_art_is_per_track_rounded_and_bounded(self):
        app=self.app;images=app.quick_home.images
        bubble=app.append_message('assistant','')
        bubble.show_music({'name':'Canción ficticia','artists':'Artista ficticio','art':self.art('#EE3344')})
        self.pump();music=app.quick_home.bridge.messages.rows[-1]['music'];self.assertTrue(music['cover'])
        cover=images.track_covers[music['cover'].rsplit('/',1)[-1]]
        self.assertEqual(cover.pixelColor(0,0).alpha(),0);self.assertEqual(cover.pixelColor(80,80).alpha(),255)
        from PySide6.QtCore import QUrl
        self.assertEqual(self.item(app.quick_home,'quickMessageCover').property('source'),QUrl(music['cover']))
        # An unrelated currently-playing track must not replace the message's art.
        app.player.update_state({'id':'another','name':'Otra canción','artists':'Otro artista','art':self.art('#2288FF'),'playing':False,'volume':30,'duration':180000,'position':0})
        self.assertEqual(app.quick_home.bridge.messages.rows[-1]['music']['cover'],music['cover'])
        bubble.show_music({'name':'Canción ficticia','artists':'Artista ficticio','playing':True})
        self.assertEqual(app.quick_home.bridge.messages.rows[-1]['music']['cover'],music['cover'])
        for value in range(24):images.track_art(self.art('#%02x3344'%value))
        self.assertLessEqual(len(images.track_covers),16)

    def test_mini_player_header_icons_fit_the_buttons_and_frame(self):
        from PySide6.QtCore import QPointF
        app=self.app;app.resize(1600,900)
        app.player.update_state({'id':'fixture','name':'Prueba','artists':'Ficticio','art':self.art('#AA44FF'),'duration':180000,'playing':False,'volume':30,'position':0})
        app.navigate('home');self.pump()
        for name in ('quickPlayerOpen','quickPlayerDismiss'):
            button=self.item(app.quick_home,name);pending=list(button.childItems());icons=[]
            while pending:
                child=pending.pop();pending.extend(child.childItems())
                if child.property('source') is not None and child.isVisible():icons.append(child)
            self.assertTrue(icons)
            for icon in icons:
                point=icon.mapToItem(button,QPointF(0,0))
                self.assertGreaterEqual(point.x(),0);self.assertGreaterEqual(point.y(),0)
                self.assertLessEqual(point.x()+icon.width(),button.width()+1)
                self.assertLessEqual(point.y()+icon.height(),button.height()+1)

    def test_requested_song_stays_in_chat_after_playback_advances(self):
        app=self.app;app.current_bubble=app.append_message('assistant','')
        app.spotify_result_card('spotify_play',{'ok':True,'result':{'seleccion':{'id':'requested','name':'Canción pedida','subtitle':'Artista de prueba','image':''}}})
        first={'id':'requested','name':'Canción pedida','artists':'Artista de prueba','playing':True,'art':self.art('#8822EE'),'art_url':'','duration':180000,'volume':30,'position':0}
        app.present_spotify(first);self.assertIsNone(app.spotify_turn['expected'])
        original=dict(app.quick_home.bridge.messages.rows[-1]['music'])
        following=dict(first,id='following',name='Siguiente canción',art=self.art('#2288EE'))
        app.player.update_state(following);app.present_spotify(following);self.pump()
        self.assertEqual(app.player.state['name'],'Siguiente canción')
        self.assertEqual(app.quick_home.bridge.messages.rows[-1]['music'],original)
        self.assertEqual(app.spotify_turn['state']['name'],'Canción pedida')
        # A later explicit request creates another answer without rewriting history.
        app.current_bubble=app.append_message('assistant','')
        app.spotify_result_card('spotify_play',{'ok':True,'result':{'seleccion':{'id':'following','name':'Siguiente canción','subtitle':'Artista de prueba','image':''}}})
        app.present_spotify(following);self.pump()
        self.assertEqual(app.quick_home.bridge.messages.rows[-2]['music'],original)
        self.assertEqual(app.quick_home.bridge.messages.rows[-1]['music']['name'],'Siguiente canción')

    def test_result_without_selection_also_stops_following_the_player(self):
        app=self.app;app.current_bubble=app.append_message('assistant','')
        app.spotify_result_card('spotify_play',{'ok':True,'result':{'aceptada_por_api':True}})
        self.assertFalse(app.spotify_turn['requested'])
        state={'id':'first','name':'Canción original','artists':'Prueba','playing':True,'art':self.art('#9922FF'),'duration':180000,'volume':30,'position':0}
        app.present_spotify(state)
        original=dict(app.quick_home.bridge.messages.rows[-1]['music'])
        for name in ('Segunda','Tercera','Cuarta'):
            state=dict(state,id=name,name=name);app.player.update_state(state);app.present_spotify(state)
            self.assertEqual(app.player.state['name'],name)
            self.assertEqual(app.quick_home.bridge.messages.rows[-1]['music'],original)

    def test_voice_modes_controls_and_live_snapshot_reuse_existing_actions(self):
        app=self.app;view=app.quick_voice;app.navigate('voice');self.pump()
        self.assertIs(view.engine(),app.quick_home.engine())
        app.voice_panel.set_mode=Mock();self.click(view,self.item(view,'quickVoiceModecontinua'))
        app.voice_panel.set_mode.assert_called_once_with('continua')
        app.toggle_mic=Mock();app.mic_press=Mock();app.mic_release=Mock()
        self.click(view,self.item(view,'quickVoiceOrb'))
        app.toggle_mic.assert_called_once();app.mic_press.assert_called_once();app.mic_release.assert_called_once()
        app.stop=Mock();self.click(view,self.item(view,'quickVoiceStop'));app.stop.assert_called_once()
        app.handle_event('mic_level',0.6);self.pump()
        self.assertAlmostEqual(app.quick_sections_bridge.state['inputLevel'],0.6)
        app.voice_panel.transcript.setText('Transcripción ficticia');app.handle_event('notice','Prueba de interfaz');self.pump()
        self.assertEqual(app.quick_sections_bridge.state['transcript'],'Transcripción ficticia')

    def test_connections_preserve_service_status_and_google_shortcuts(self):
        app=self.app;app.navigate('connections');self.pump()
        self.assertIs(app.quick_connections.engine(),app.quick_home.engine())
        app.sections.refresh_connections();app.quick_sections_bridge.refresh()
        self.assertIn('Sin cuenta',app.quick_sections_bridge.state['services']['google'])
        app.quick_sections_bridge.googleService('drive');self.pump();self.assertEqual(app.current_page,'google')
        app.quick_sections_bridge.googleService('unknown');self.assertEqual(app.current_page,'google')

    def test_responsive_voice_columns_and_graphics_recovery(self):
        from victor.gui.quick_home import recover_widgets
        app=self.app
        for width,height in ((420,760),(911,512),(1600,900)):
            app.resize(width,height)
            for key in ('voice','connections'):
                app.navigate(key);self.pump();view=app.page_widgets[key]
                self.assertEqual(view.rootObject().width(),view.width())
                scroll=self.item(view,'quickVoiceScroll' if key=='voice' else 'quickConnectionsScroll')
                self.assertLessEqual(scroll.property('contentWidth'),scroll.property('availableWidth')+1)
                if key=='voice':self.assertGreater(self.item(view,'quickVoiceOrb').width(),200)
        voice=app.voice_panel;legacy=app.quick_connections.legacy
        recover_widgets(app);self.pump()
        self.assertIs(app.page_widgets['voice'],voice);self.assertIs(app.page_widgets['connections'],legacy)
        self.assertFalse(hasattr(app,'quick_sections_bridge'))


if __name__=='__main__':unittest.main()
