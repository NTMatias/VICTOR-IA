"""Render real Qt widgets against a temporary, explicitly fictional profile.

No personal account, microphone, AI provider, external browser or message service
is opened. This is visual validation, not a live integration test.
"""
import argparse,json,os,tempfile,time
from pathlib import Path
from unittest.mock import patch

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--scale',default='1');parser.add_argument('--all',action='store_true');parser.add_argument('--pages',nargs='+')
    parser.add_argument('--google-fixture',action='store_true',help='Populate Google cards with explicitly fictional results, without network calls')
    parser.add_argument('--music-fixture',action='store_true',help='Use generated fictional cover art in the message and player')
    args=parser.parse_args();os.environ['QT_QPA_PLATFORM']='offscreen';os.environ['QT_SCALE_FACTOR']=args.scale
    from PySide6.QtWidgets import QApplication
    from victor.config import ConfigManager
    from tests.gui_support import authenticated_gui
    app=QApplication.instance() or QApplication([]);app.setQuitOnLastWindowClosed(False)
    args.output.mkdir(parents=True,exist_ok=True)
    def pump():
        until=time.monotonic()+.15
        while time.monotonic()<until:app.processEvents();time.sleep(.005)
    def overflow(page):
        if hasattr(page,'horizontalScrollBar'):
            return page.horizontalScrollBar().maximum()
        if hasattr(page,'rootObject') and page.rootObject():
            pending=[page.rootObject()]
            while pending:
                item=pending.pop();pending.extend(item.childItems())
                if item.objectName() in ('quickAiScroll','quickGoogleScroll','quickConnectionsScroll','quickVoiceScroll','quickConversation'):
                    available=item.property('availableWidth') if item.objectName()!='quickConversation' else item.width()
                    return max(0,round(float(item.property('contentWidth'))-float(available)))
        return None
    with tempfile.TemporaryDirectory(prefix='victor-ui-') as temporary, \
         patch('victor.gui.spotify_embed.SpotifyEmbed.start'), \
         patch('victor.gui.whatsapp_embed.WhatsAppEmbed.start'), \
         patch('victor.gui.agents.AgentPage.ensure_surface'), \
         patch('victor.gui.metrics.MetricsWorker.start'):
        config=ConfigManager(Path(temporary));config.save({'voice_background_listening':False,'desktop_orb_enabled':False})
        window=authenticated_gui(config);window.show();window.error_label.clear()
        window.append_message('user','Vista de prueba: muestra un ejemplo de Python.')
        window.append_message('assistant','**Vista de prueba · datos ficticios.**\n\nEste bloque permite comprobar la lectura y el botón Copiar.\n\n```python\nfrom pathlib import Path\n\ndef listar(carpeta):\n    return [archivo.name for archivo in Path(carpeta).iterdir()]\n```\n\nNo se ha ejecutado ningún código.')
        fixture_art=b''
        if args.music_fixture:
            from PySide6.QtCore import QBuffer,QByteArray,QIODevice,Qt
            from PySide6.QtGui import QImage,QColor,QPainter,QFont
            cover=QImage(160,160,QImage.Format.Format_ARGB32);cover.fill(QColor('#5C24B8'))
            painter=QPainter(cover);painter.setPen(QColor('#DDC5FF'));painter.setFont(QFont('Inter',16));painter.drawText(cover.rect(),Qt.AlignmentFlag.AlignCenter,'PRUEBA');painter.end()
            data=QByteArray();buffer=QBuffer(data);buffer.open(QIODevice.OpenModeFlag.WriteOnly);cover.save(buffer,'PNG');fixture_art=bytes(data)
            fixture_state=dict(id='preview-only',name='Canción de prueba',artists='Datos ficticios · sin reproducción real',playing=False,position=15000,duration=180000,volume=30,art=fixture_art)
            window.append_message('assistant','').show_music(fixture_state);window.player.update_state(fixture_state)
        if args.google_fixture:
            window.handle_event('tool_result',('google_drive_search',{'ok':True,'result':{'archivos':[
                {'name':'Plan de contenido · FICTICIO','mimeType':'application/vnd.google-apps.document','webViewLink':'https://docs.google.com/document/d/fixture'},
                {'name':'Ideas de funcionalidades · FICTICIO','mimeType':'application/vnd.google-apps.spreadsheet','webViewLink':'https://docs.google.com/spreadsheets/d/fixture'}]}}))
            window.handle_event('tool_result',('google_unread',{'ok':True,'result':{'correos_no_leidos':[{'asunto':'Mensaje ficticio de validación','remitente':'Prueba <demo@example.invalid>','resumen':'Datos de prueba, sin cuenta personal','thread_id':'fixture'}]}}))
            window.handle_event('tool_result',('google_events',{'ok':True,'result':{'eventos':[
                {'titulo':'Reunión de planificación · FICTICIO','inicio':'2026-10-17T10:00:00-05:00','lugar':'Datos de prueba','url':'https://calendar.google.com/calendar/'},
                {'titulo':'Desarrollo VICTOR.IA · FICTICIO','inicio':'2026-10-17T14:00:00-05:00','lugar':'Datos de prueba','url':'https://calendar.google.com/calendar/'}]}}))
        pages=['home','voice','history','memory','spotify','google','whatsapp','telegram','remote','codex','claude','security','diagnostics','ia','connections','general','voice_settings']
        results=[]
        try:
            for theme in ('Dark','Light'):
                window.config.save({'theme':theme});window.refresh_config();window.error_label.clear()
                for width,height in ((1366,768),(1600,900),(1920,1080)):
                    window.resize(round(width/float(args.scale)),round(height/float(args.scale)));pump()
                    for key in args.pages or (pages if args.all else ['home','voice','connections','security','ia']):
                        window.navigate(key);pump();path=args.output/f'{theme}-{width}-{key}.png'
                        window.grab().save(str(path))
                        page=window.page_widgets[key]
                        results.append({'theme':theme,'requested_size':[width,height], 'size':[window.width(),window.height()],
                            'scale':args.scale,'page':key,'horizontal_overflow':overflow(page)})
            window.resize(420,760);window.navigate('home');pump()
            window.grab().save(str(args.output/'compact-home.png'))
            results.append({'page':'home','size':[window.width(),window.height()],'entry_width':window.entry.width()})
            for key in ('ia','spotify','google'):
                window.navigate(key);pump();window.grab().save(str(args.output/f'compact-{key}.png'))
                results.append({'page':key,'size':[window.width(),window.height()],'horizontal_overflow':overflow(window.page_widgets[key])})
            window.config.save({'theme':'Dark'});window.refresh_config();window.error_label.clear()
            window.resize(1600,900);window.navigate('home');window.player.update_state(dict(id='preview-only',name='Vista de prueba',artists='Datos ficticios · sin reproducción real',playing=False,position=15000,duration=180000,volume=30,art=fixture_art));pump()
            window.grab().save(str(args.output/'player-preview-fictional.png'))
            window.navigate('voice');pump();window.grab().save(str(args.output/'player-footer-fictional.png'))
            window.player.expand_button.setChecked(True);pump();window.grab().save(str(args.output/'player-expanded-fictional.png'))
        finally:
            window.close()
            deadline=time.monotonic()+8
            while not window.closed_cleanly and time.monotonic()<deadline:app.processEvents();time.sleep(.01)
        (args.output/'layout-checks.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
        # Contact sheet of Qt renders for comparison; never used by the app itself.
        from PIL import Image,ImageDraw
        sheet=Image.new('RGB',(1600,1000),'#090B16');draw=ImageDraw.Draw(sheet)
        for i,key in enumerate(pages[:14]):
            source=args.output/f'Dark-1366-{key}.png'
            if not source.exists():continue
            with Image.open(source) as screenshot:
                screenshot.thumbnail((400,225));x=(i%4)*400;y=(i//4)*250
                sheet.paste(screenshot,(x,y+20));draw.text((x+8,y+3),key,fill='#F5F5FB')
        sheet.save(args.output/'all-screens.png')
        over=[r for r in results if r.get('horizontal_overflow')]
        print(json.dumps({'captures':len(results),'horizontal_overflows':over,'closed_cleanly':window.closed_cleanly},ensure_ascii=False))

if __name__=='__main__':main()
