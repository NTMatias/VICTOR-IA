"""React presenters over existing controllers; never shows the retired window."""
import json
import os
import queue
from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import QCheckBox,QComboBox,QPlainTextEdit,QLineEdit,QSlider,QFileDialog


class DesktopSections:
    def __init__(self,bridge):
        self.bridge=bridge;self.app=bridge.app;self.page='home';self.logs={'codex':'','claude':''};self.tool_result=None
        from .desktop_google import DesktopGoogle
        self.google=DesktopGoogle(self.app)
        self.embedded=None;self.agent_models=[]
        self.account_results=queue.Queue();self.admin_data=None;self.account_message=''
        for page in self.app.agent_pages.values():page.timer.stop()
        self.timer=QTimer(self.app);self.timer.setInterval(40);self.timer.timeout.connect(self.poll_agents);self.timer.start()
    def select(self,page):
        valid={'home','voice','history','memory','connections','codex','security','ia','general','personality','ollama','vision_settings','voice_settings','diagnostics','spotify','google','whatsapp','telegram','remote','windows','files','vision','internet','mail','claude'}
        if page not in valid:raise ValueError('Sección inválida.')
        if page!=self.page:self.hide_embed()
        self.page='codex' if page=='claude' else page
        self.app.current_page=page
        if page=='google' and not self.google.loaded and self.google.snapshot()['sessionSaved']:self.google.action({'action':'refresh'})
        self.bridge.schedule()
    def fields(self,group):
        owner=self.app.settings;rows=[]
        keys=[]
        for key in owner.GROUPS[group]:keys.extend(['model:'+p for p in ('OpenAI','Anthropic','Gemini','Ollama')] if key=='models' else [key])
        for key in keys:
            field=owner.fields.get(key)
            if field is None:continue
            row={'key':key,'label':owner.LABELS.get(key,key.replace('model:','Modelo ')),'enabled':field.isEnabled()}
            if isinstance(field,QCheckBox):row.update(type='boolean',value=field.isChecked())
            elif isinstance(field,QComboBox):
                row.update(type='select',value=field.currentData() if field.currentData() is not None else field.currentText(),choices=[{'value':field.itemData(i) if field.itemData(i) is not None else field.itemText(i),'label':field.itemText(i)} for i in range(field.count())])
            elif isinstance(field,QSlider):
                factor=field.property('factor') or 1;row.update(type='range',value=field.value()/factor,min=field.minimum()/factor,max=field.maximum()/factor,step=1/factor)
            elif isinstance(field,QPlainTextEdit):row.update(type='text',value=field.toPlainText())
            elif isinstance(field,QLineEdit):row.update(type='string',value=field.text())
            else:continue
            rows.append(row)
        return rows
    @staticmethod
    def items(widget):
        return [{'index':i,'text':widget.item(i).text()} for i in range(widget.count())]
    def state(self):
        app=self.app;owner=app.settings;result={}
        if self.page in owner.GROUPS:
            result['fields']=self.fields(self.page);result['settingsMessage']=owner.messages[self.page].text()
        if self.page=='general':
            result.update(cloud=bool(getattr(app.auth,'cloud',False)),admin=self.admin_data,accountMessage=self.account_message,accountBusy=bool(app.auth_thread and app.auth_thread.is_alive()))
        if self.page=='ia':
            app.quick_ai.bridge.refresh();result['ai']=dict(app.quick_ai.bridge.state)
            panel=owner.account_panels['OpenAI']
            result['account']={'method':app.config.get('auth_methods')['OpenAI'],'status':panel.state.text(),'busy':panel.active,
              'models':[{'value':panel.model.itemData(i),'label':panel.model.itemText(i)} for i in range(panel.model.count())],
              'model':panel.model.currentData(),'profiles':[{'value':panel.profiles.itemData(i),'label':panel.profiles.itemText(i)} for i in range(panel.profiles.count())], 'profile':panel.profiles.currentData()}
        if self.page=='memory':result['memories']=app.core.memory.search_memory('')
        if self.page in ('connections','spotify','google','whatsapp','telegram','remote'):
            app.quick_sections_bridge.refresh();result['services']=dict(app.quick_sections_bridge.state['services'])
        if self.page=='google':
            if not self.google.loaded and app.core.google.cache.path.exists():self.google.action({'action':'refresh'})
            result['google']=self.google.snapshot()
        if self.page=='telegram':result['telegram']={'status':app.sections.telegram_status.text(),'pair':app.sections.telegram_pair.text(),'users':self.items(app.sections.telegram_users)}
        if self.page=='remote':
            pix=app.qr_image.pixmap();result['remote']={'status':app.sections.remote_status.text(),'address':app.sections.remote_address.text(),'pair':app.integration_info.text(),'sessions':app.sections.remote_sessions.text(),'devices':self.items(app.sections.remote_devices),'qr':self.bridge.encode_image(pix.toImage(),320) if pix and not pix.isNull() else ''}
        if self.page=='codex':
            from victor.agents.terminal import executable
            result['agents']={key:{'running':page.backend.running(),'available':bool(executable(app.config,key)),'folder':page.folder.text(),'status':page.state.text(),'tail':self.logs[key]} for key,page in app.agent_pages.items()}
            result['agentModels']=self.agent_models
        if self.page=='voice':
            app.quick_sections_bridge.refresh();result['voice']=dict(app.quick_sections_bridge.state)
        if self.page in ('diagnostics','voice_settings','security'):
            result['diagnostics']={'status':app.maintenance.readiness.text(),'model':app.maintenance.label.text(),'ready':app.maintenance.ready}
        if self.page in ('windows','files','vision','internet','mail'):
            result['tools']=app.core.registry.specs();result['toolResult']=self.tool_result
        return result
    def handle(self,value):
        if not isinstance(value,dict) or not isinstance(value.get('operation'),str):raise ValueError('Acción inválida.')
        op=value['operation'];app=self.app;owner=app.settings
        if op=='page':self.select(value.get('page'));return
        if op=='save_settings':
            group=value.get('group');changes=value.get('values')
            if group not in owner.GROUPS or not isinstance(changes,dict):raise ValueError('Ajustes inválidos.')
            allowed={row['key'] for row in self.fields(group)}
            if not set(changes)<=allowed:raise ValueError('Ajuste no permitido.')
            for key,new in changes.items():
                field=owner.fields[key]
                if isinstance(field,QCheckBox):
                    if type(new) is not bool:raise ValueError('Valor inválido.')
                    field.setChecked(new)
                elif isinstance(field,QComboBox):
                    index=field.findData(new)
                    if index<0:index=field.findText(str(new))
                    if index<0 and not field.isEditable():raise ValueError('Opción inválida.')
                    field.setCurrentIndex(index) if index>=0 else field.setCurrentText(str(new))
                elif isinstance(field,QSlider):
                    if type(new) not in (int,float):raise ValueError('Número inválido.')
                    field.setValue(round(new*(field.property('factor') or 1)))
                elif isinstance(field,QPlainTextEdit):field.setPlainText(str(new)[:24000])
                elif isinstance(field,QLineEdit):field.setText(str(new)[:4096])
            owner.save(owner.GROUPS[group])
        elif op=='provider':app.quick_ai.bridge.selectProvider(value.get('provider',''))
        elif op=='api':
            provider=value.get('provider');action=value.get('action')
            if provider not in owner.api_key_fields or action not in ('save','test','remove','official'):raise ValueError('Clave inválida.')
            app.quick_ai.bridge.keyProvider(provider)
            if action=='save':
                key=value.get('key')
                if not isinstance(key,str) or not 1<=len(key)<=4096:raise ValueError('Clave inválida.')
                app.quick_ai.bridge.setKey(key)
            app.quick_ai.bridge.keyAction(action)
        elif op=='account':
            panel=owner.account_panels['OpenAI'];action=value.get('action')
            if action in ('connect','new','probe','disconnect'):panel.start(action)
            elif action=='cancel':panel.cancel.set()
            elif action=='method':
                if value.get('value') not in ('api','account'):raise ValueError('Método inválido.')
                panel.method.setCurrentIndex(panel.method.findData(value['value']))
            elif action in ('profile','model'):
                widget=panel.profiles if action=='profile' else panel.model;index=widget.findData(value.get('value'))
                if index<0:raise ValueError('Selección inválida.')
                widget.setCurrentIndex(index)
            else:raise ValueError('Acción inválida.')
        elif op=='memory':
            if value.get('action')=='save':app.run_tool('remember',{'key':value.get('key'),'value':value.get('text')})
            elif value.get('action')=='delete':app.run_tool('forget',{'key':value.get('key')})
            else:raise ValueError('Recuerdo inválido.')
        elif op=='google':self.google.action(value)
        elif op=='music':
            action=value.get('action')
            if action=='volume':
                level=value.get('level')
                if type(level) is not int or not 0<=level<=100:raise ValueError('Volumen inválido.')
                app.quick_home.bridge.volume(level,True)
            elif action=='mini':app.quick_home.bridge.toggleMini()
            else:raise ValueError('Control inválido.')
        elif op=='service':
            actions={'spotify_connect':app.connect_spotify,'telegram_toggle':app.toggle_telegram,'telegram_pair':app.pair_telegram,
              'remote_toggle':app.toggle_local_remote,'remote_qr':app.show_local_qr,'remote_stop':app.local_remote.stop,
              'whatsapp_restart':app.sections.whatsapp_embed.restart,'spotify_restart':app.sections.spotify_embed.restart}
            action=value.get('action')
            if action in actions:actions[action]()
            elif action in ('telegram_remove','remote_revoke'):
                widget=app.sections.telegram_users if action=='telegram_remove' else app.sections.remote_devices;index=value.get('index')
                if type(index) is not int or not 0<=index<widget.count():raise ValueError('Dispositivo inválido.')
                widget.setCurrentRow(index)
                (app.sections.remove_telegram_user if action=='telegram_remove' else app.sections.revoke_device)()
            else:raise ValueError('Servicio inválido.')
        elif op=='voice_mode':app.quick_sections_bridge.mode(value.get('value',''))
        elif op=='voice_action':app.quick_sections_bridge.voiceAction(value.get('action',''))
        elif op=='maintenance':
            actions={'refresh':app.maintenance.refresh,'download':lambda:app.maintenance.launch('download'),'test':app.test_microphone,'updates':owner.check_updates,'connections':app.maintenance.check_connections}
            if value.get('action') not in actions:raise ValueError('Acción inválida.')
            actions[value['action']]()
        elif op=='tool':
            name=value.get('name');args=value.get('args')
            if name not in app.core.registry.tools or not isinstance(args,dict):raise ValueError('Herramienta inválida.')
            app.run_tool(name,args)
        elif op=='agent':self.agent(value)
        elif op in ('admin','change_password'):self.account_operation(op,value)
        elif op=='embed':self.embed(value)
        else:raise ValueError('Acción no permitida.')
        self.bridge.schedule()
    def agent(self,value):
        name=value.get('agent');action=value.get('action')
        if name not in self.app.agent_pages:raise ValueError('Agente inválido.')
        page=self.app.agent_pages[name];backend=page.backend
        if action=='start':
            if backend.running():return
            model=value.get('model','')
            if not isinstance(model,str) or len(model)>512:raise ValueError('Modelo inválido.')
            self.logs[name]='';backend.start(page.folder.text(),model=model)
        elif action=='pick':page.pick()
        elif action=='stop':backend.stop()
        elif action=='interrupt':backend.interrupt()
        elif action=='input':
            text=value.get('text')
            if not isinstance(text,str) or len(text)>16384:raise ValueError('Entrada inválida.')
            backend.write(text)
        elif action=='resize':
            if type(value.get('cols')) is not int or type(value.get('rows')) is not int:raise ValueError('Tamaño inválido.')
            backend.resize(value['cols'],value['rows'])
        elif action=='attach':
            import subprocess
            paths,_=QFileDialog.getOpenFileNames(None,'Archivos para el agente',page.folder.text())
            if paths and backend.running():backend.write('\x1b[200~ '+subprocess.list2cmdline(paths)+' \x1b[201~')
        else:raise ValueError('Control inválido.')
    def poll_agents(self):
        if self.app.closing:self.google.cancel.set();self.timer.stop();self.hide_embed();return
        if not self.app.core.access_check():self.google.cancel.set();self.hide_embed();return
        if self.google.poll():self.bridge.schedule()
        while not self.account_results.empty():
            result=self.account_results.get_nowait()
            if result.get('kind')=='admin':self.admin_data=result.get('data')
            self.account_message=result['message'];self.bridge.schedule()
        for name,page in self.app.agent_pages.items():
            chunks=[]
            for _ in range(32):
                try:kind,value=page.backend.events.get_nowait()
                except queue.Empty:break
                if kind=='output':chunks.append(value)
                elif kind=='models':self.agent_models=value['items'];page.state.setText('Modelo: '+value['selected'])
                else:page.state.setText(str(value))
            if chunks:
                text=''.join(chunks);self.logs[name]=(self.logs[name]+text)[-131072:]
                self.bridge.write('agent',{'agent':name,'text':text})
    def account_operation(self,operation,value):
        import threading
        app=self.app
        if app.auth_thread and app.auth_thread.is_alive():raise ValueError('Hay una operación de cuenta pendiente.')
        if operation=='admin' and not getattr(app.auth,'cloud',False):raise ValueError('Se necesita una cuenta en la nube.')
        current,new=value.get('current'),value.get('password')
        if operation=='change_password' and (not isinstance(current,str) or not isinstance(new,str) or not 8<=len(new)<=256 or len(current)>256):raise ValueError('Contraseña inválida.')
        self.account_message='Comprobando cuenta…'
        def work():
            try:
                data=None
                if operation=='admin':
                    if not app.auth.is_admin():raise ValueError('Acceso reservado al administrador.')
                    data={'profiles':app.auth.admin_profiles(),'events':app.auth.admin_events()}
                else:
                    if not app.auth.change_password(current,new):raise ValueError('No se pudo cambiar la contraseña.')
                self.account_results.put({'kind':operation,'data':data,'message':'Datos actualizados.' if operation=='admin' else 'Contraseña actualizada.'})
            except Exception:self.account_results.put({'kind':operation,'data':None,'message':'No se pudo completar la operación. Revisa tus permisos o los datos introducidos.'})
        app.auth_thread=threading.Thread(target=work,name='victor-react-account',daemon=True);app.auth_thread.start()
    def hide_embed(self):
        if self.embedded and os.name=='nt':
            import ctypes
            ctypes.windll.user32.ShowWindow(self.embedded,0)
        self.embedded=None
    def embed(self,value):
        """Embed only our service surface into the authenticated parent's HWND."""
        if os.name!='nt':raise ValueError('La integración necesita Windows.')
        service=value.get('service')
        if service not in ('spotify','whatsapp'):raise ValueError('Vista inválida.')
        if value.get('visible') is not True:self.hide_embed();return
        if self.page!=service:raise ValueError('La sección no está activa.')
        rect=value.get('rect')
        if not isinstance(rect,list) or len(rect)!=4 or any(type(n) is not int or n<0 or n>16384 for n in rect):raise ValueError('Tamaño inválido.')
        import ctypes
        from ctypes import wintypes
        user=ctypes.windll.user32;user.SetParent.argtypes=[wintypes.HWND,wintypes.HWND];user.SetParent.restype=wintypes.HWND
        parent=int(os.environ.get('VICTOR_DESKTOP_HWND','0'));pid=wintypes.DWORD()
        user.GetWindowThreadProcessId(wintypes.HWND(parent),ctypes.byref(pid))
        import psutil
        expected=int(os.environ.get('VICTOR_DESKTOP_PARENT_PID','0'))
        ancestors={process.pid for process in psutil.Process().parents()}
        if not parent or not expected or pid.value!=expected or expected not in ancestors:raise ValueError('Ventana no autorizada.')
        owner=self.app.sections.spotify_embed if service=='spotify' else self.app.sections.whatsapp_embed
        surface=owner.surface;hwnd=int(surface.winId());surface.resize(rect[2],rect[3])
        user.SetParent(wintypes.HWND(hwnd),wintypes.HWND(parent))
        style=user.GetWindowLongW(wintypes.HWND(hwnd),-16);user.SetWindowLongW(wintypes.HWND(hwnd),-16,(style|0x40000000)&~0x80000000)
        user.MoveWindow(wintypes.HWND(hwnd),*rect,True);user.ShowWindow(wintypes.HWND(hwnd),5)
        self.embedded=hwnd
        if owner.process is None:owner.start()
