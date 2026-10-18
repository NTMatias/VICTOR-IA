"""Supabase email accounts. No password storage, key upload or local-profile migration."""
import json
import os
import re
from pathlib import Path
import threading
import time
import requests
from .credentials import CredentialStore
from .version import VERSION

class CloudAuth:
    cloud=True
    def __init__(self,data_dir,settings):
        self.data_dir=Path(data_dir);self.settings=settings;self.authenticated=False;self.session=None;self.lock=threading.RLock()
        self.session_file=self.data_dir/'cloud_session.dpapi';self.http=requests.Session();self.owner_id=None;self.record_thread=None
        self.generation=0;self.refresh_lock=threading.Lock();self.logout_thread=None;self.logout_error=False;self.signing_out=False
    def is_configured(self):return True
    def username(self):return (self.session or {}).get('user',{}).get('email','')
    def get_hint(self):return ''
    def _request(self,path,body=None,method='POST',authenticated=False):
        headers={'apikey':self.settings['publishable_key'],'Content-Type':'application/json'}
        if authenticated:
            with self.lock:
                if not self.authenticated or not self.session or self.signing_out:raise ValueError('Inicia sesión en la nube.')
                generation=self.generation;refresh=time.time()+60>=self.session.get('expires_at',0)
            if refresh:self._refresh()
            with self.lock:
                if generation!=self.generation or not self.authenticated or not self.session:raise ValueError('La sesión se cerró.')
                headers['Authorization']='Bearer '+self.session['access_token']
        try:
            with self.http.request(method,self.settings['url']+path,json=body,headers=headers,timeout=(5,15),allow_redirects=False) as response:
                if not 200<=response.status_code<300:
                    if response.status_code==429:raise ValueError('Demasiados intentos. Espera antes de volver a probar.')
                    try:code=response.json().get('code','')
                    except (ValueError,AttributeError):code=''
                    if code=='email_address_not_authorized':raise ValueError('El servicio de correo de VICTOR aún está en modo de pruebas. El administrador debe configurar SMTP antes de admitir registros públicos.')
                    raise ValueError('No se pudo completar el acceso. Revisa los datos, confirma tu correo o comprueba Internet.')
                return response.json() if response.content else {}
        except requests.RequestException:raise ValueError('No se pudo conectar con las cuentas de VICTOR. Comprueba Internet.') from None
    def signup(self,email,password):
        email=self._email(email)
        if not 12<=len(password)<=256:raise ValueError('Escribe una contraseña de entre 12 y 256 caracteres.')
        with self.lock:generation=self.generation
        payload=self._request('/auth/v1/signup',{'email':email,'password':password})
        # Confirmation is required for production. Do not trust metadata for admin privileges.
        if payload.get('access_token'):self._accept(payload,expected_generation=generation);return True
        raise ValueError('Cuenta creada: revisa tu correo y confírmalo antes de entrar.')
    def login(self,email,password):
        email=self._email(email)
        with self.lock:generation=self.generation
        self._accept(self._request('/auth/v1/token?grant_type=password',{'email':email,'password':password}),expected_generation=generation)
        return True
    @staticmethod
    def _email(value):
        value=value.strip()
        if len(value)>254 or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',value):raise ValueError('Escribe un correo electrónico válido.')
        return value
    def resend_confirmation(self,email):
        self._request('/auth/v1/resend',{'type':'signup','email':self._email(email)})
        return 'Si la cuenta necesita confirmación, recibirás un enlace. Revisa también el correo no deseado.'
    def request_password_reset(self,email):
        self._request('/auth/v1/recover',{'email':self._email(email)})
        return 'Si la cuenta existe, recibirás un enlace para recuperar la contraseña. Revisa también el correo no deseado.'
    def _accept(self,payload,record_login=True,expected_generation=None):
        if not payload.get('access_token') or not payload.get('refresh_token') or not payload.get('user',{}).get('id'):raise ValueError('La nube no devolvió una sesión válida.')
        import uuid
        uuid.UUID(payload['user']['id'])
        with self.lock:
            # A late login/refresh must never reopen a closed session or its profile.
            if self.signing_out or (expected_generation is not None and expected_generation!=self.generation):raise ValueError('La sesión se cerró. Inicia sesión de nuevo.')
            if self.owner_id and payload['user']['id']!=self.owner_id:raise ValueError('Usa Cerrar sesión y cambiar de cuenta para abrir otro perfil.')
            self.session={k:payload[k] for k in ('access_token','refresh_token','user')}
            self.session['expires_at']=time.time()+float(payload.get('expires_in',3600));self.authenticated=True
            self.owner_id=payload['user']['id']
            if record_login:self.generation+=1
        if record_login:
            def record():
                try:self._request('/rest/v1/rpc/record_victor_login',{'app_version':VERSION},authenticated=True)
                except (ValueError,TypeError):pass
            self.record_thread=threading.Thread(target=record,name='victor-cloud-access-record',daemon=True);self.record_thread.start()
    def _refresh(self):
        with self.refresh_lock:
            with self.lock:
                if not self.session or not self.authenticated or self.signing_out:raise ValueError('La sesión caducó.')
                if time.time()+60<self.session.get('expires_at',0):return
                generation=self.generation;token=self.session['refresh_token']
            payload=self._request('/auth/v1/token?grant_type=refresh_token',{'refresh_token':token})
            self._accept(payload,record_login=False,expected_generation=generation)
            with self.lock:
                if self.session_file.exists():self.save_session()
    def save_session(self,remember_days=14):
        with self.lock:
            if not self.authenticated or not self.session or self.signing_out:raise ValueError('Inicia sesión primero.')
            self.data_dir.mkdir(parents=True,exist_ok=True)
            record={'refresh_token':self.session['refresh_token'],'project':self.settings['url'],'until':time.time()+min(remember_days,14)*86400}
            tmp=self.session_file.with_suffix('.tmp');tmp.write_bytes(CredentialStore.crypt(json.dumps(record).encode()));os.replace(tmp,self.session_file)
        return 'encrypted'
    def check_saved_session(self):
        if not self.session_file.exists():return False
        with self.lock:generation=self.generation
        try:
            saved=json.loads(CredentialStore.crypt(self.session_file.read_bytes(),True))
            if saved['project']!=self.settings['url'] or saved['until']<time.time():return False
            self._accept(self._request('/auth/v1/token?grant_type=refresh_token',{'refresh_token':saved['refresh_token']}),expected_generation=generation);self.save_session();return True
        except Exception:
            with self.lock:
                if generation==self.generation:self.authenticated=False;self.session=None
            return False
    def clear_saved_session(self):
        with self.lock:self.session_file.unlink(missing_ok=True)
    def lock_session(self):
        with self.lock:
            self.generation+=1;self.authenticated=False;self.session=None;self.clear_saved_session()
    def logout(self):
        with self.lock:
            if self.signing_out:return self.logout_thread
            token=(self.session or {}).get('access_token','');self.signing_out=True
            self.lock_session()
        # Clear local access immediately; an unavailable cloud must not trap
        # the user inside the old account or block the Qt thread on logout.
        def revoke():
            try:
                with self.http.post(self.settings['url']+'/auth/v1/logout?scope=local',
                    headers={'apikey':self.settings['publishable_key'],'Authorization':'Bearer '+token},
                    timeout=(3,5),allow_redirects=False) as response:
                    self.logout_error=not 200<=response.status_code<300
            except (requests.RequestException,KeyError):self.logout_error=True
        if token:
            self.logout_thread=threading.Thread(target=revoke,name='victor-cloud-logout',daemon=True);self.logout_thread.start()
        return self.logout_thread
    def admin_profiles(self,offset=0):return self._request('/rest/v1/profiles?select=email,created_at,last_login_at,app_version&order=last_login_at.desc.nullslast&limit=200&offset='+str(max(0,int(offset))),method='GET',authenticated=True)
    def admin_events(self,offset=0):return self._request('/rest/v1/login_events?select=occurred_at,app_version,profiles(email)&order=occurred_at.desc&limit=200&offset='+str(max(0,int(offset))),method='GET',authenticated=True)
    def is_admin(self):return self._request('/rest/v1/rpc/is_victor_admin',{},authenticated=True) is True
    def change_password(self,current_password,new_password,new_hint=None):
        email=self.username();self.login(email,current_password)
        self._request('/auth/v1/user',{'password':new_password},method='PUT',authenticated=True);self.clear_saved_session();return True
