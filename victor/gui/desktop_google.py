"""Read-only Google workspace for React. Results stay in this account process."""
import queue
import threading


class DesktopGoogle:
    def __init__(self, app, registry=None):
        self.app=app
        self.cancel=threading.Event()
        if registry is None:
            from victor.tools.registry import ToolRegistry
            registry=ToolRegistry(app.core.security,self.cancel,app.emit)
            registry.tools=app.core.registry.tools
            registry.access_check=app.core.access_check
        self.registry=registry
        self.results=queue.Queue(maxsize=1)
        self.busy=False
        self.loaded=False
        self.state={'messages':[],'events':[],'files':[],'status':'Conecta tu cuenta para ver tus servicios.','detail':None}

    def snapshot(self):
        self.state['sessionSaved']=self.app.core.google.cache.path.exists()
        return dict(self.state,busy=self.busy)

    def start(self, jobs):
        if self.busy:return
        if not self.app.core.access_check():return
        self.cancel.clear()
        self.busy=True
        self.state['status']='Actualizando tus servicios…'
        def work():
            rows=[]
            for key,name,args in jobs:
                if self.cancel.is_set() or self.app.closing or not self.app.core.access_check():break
                try:result=self.registry.execute(name,args)
                except Exception:result={'ok':False,'error':'No se pudo completar la consulta.'}
                rows.append((key,result))
            self.results.put(rows)
        threading.Thread(target=work,name='victor-google-workspace',daemon=True).start()

    def poll(self):
        try:rows=self.results.get_nowait()
        except queue.Empty:return False
        self.busy=False
        if not self.app.core.access_check():
            self.state={'messages':[],'events':[],'files':[],'detail':None,'status':''}
            return True
        errors=[]
        for key,result in rows:
            if not result.get('ok'):
                errors.append(result.get('error','No se pudo completar la consulta.'));continue
            value=result.get('result',{})
            if key=='messages':self.state[key]=value.get('messages',[])
            elif key=='events':self.state[key]=value.get('eventos',[])
            elif key=='files':self.state[key]=value.get('archivos',[])
            elif key=='detail':self.state[key]=dict(value,kind='mail')
        self.state['status']=' · '.join(dict.fromkeys(errors)) if errors else 'Actualizado · Tus datos se muestran dentro de VICTOR.'
        return True

    def action(self, value):
        action=value.get('action')
        if action=='connect':self.app.connect_google()
        elif action in ('refresh','gmail','unread','events','calendar','drive','search'):
            if action=='refresh':
                jobs=[('messages','google_inbox',{}),('events','google_events',{}),('files','google_drive_recent',{})]
            elif action in ('gmail','unread'):jobs=[('messages','google_inbox',{})]
            elif action in ('events','calendar'):jobs=[('events','google_events',{})]
            elif action=='search':
                query=value.get('query','')
                if not isinstance(query,str) or len(query)>200:raise ValueError('Búsqueda inválida.')
                jobs=[('files','google_drive_search',{'query':query})] if query.strip() else [('files','google_drive_recent',{})]
            else:jobs=[('files','google_drive_recent',{})]
            self.loaded=True
            self.start(jobs)
        elif action=='open':
            kind=value.get('kind');index=value.get('index')
            key={'mail':'messages','events':'events','drive':'files'}.get(kind)
            if not key or type(index) is not int or not 0<=index<len(self.state[key]):raise ValueError('Elemento inválido.')
            item=self.state[key][index]
            if kind=='mail':
                self.state['detail']=None
                self.start([('detail','google_read_message',{'message_id':item['id']})])
            else:self.state['detail']=dict(item,kind=kind)
        elif action=='close_detail':self.state['detail']=None
        elif action=='compose':self.app.desktop_bridge.sections.select('mail')
        elif action in ('contacts','keep','tasks'):
            self.state['status']='Este servicio todavía no dispone de lectura integrada. Correo, calendario y Drive sí están disponibles aquí.'
        else:raise ValueError('Acción de Google inválida.')
