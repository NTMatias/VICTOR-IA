"""Punto de entrada de VICTOR.IA para Python 3.11+."""
import argparse
import json
import sys
from pathlib import Path


def account_config(root, auth):
    """Select local data exclusively by the authenticated server user UUID."""
    from victor.config import ConfigManager
    if not auth.authenticated:raise ValueError('Inicia sesión antes de abrir un perfil.')
    if not getattr(auth,'cloud',False):return ConfigManager(root)
    import uuid
    user_id=str(uuid.UUID(auth.session['user']['id']))
    return ConfigManager(root,data_dir=Path(root)/'data/profiles'/user_id)


def restart_signed_out(root):
    import subprocess
    return subprocess.Popen([sys.executable,'-X','utf8',str(Path(root)/'main.py'),'--signed-out'],
        cwd=str(root),creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),shell=False,close_fds=True)


def main(desktop_output=None):
    parser = argparse.ArgumentParser(description="VICTOR.IA — asistente de escritorio")
    parser.add_argument("--speak-worker", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--signed-out", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--smoke-test", metavar="RESULT_JSON", help="Abre la GUI real y la cierra; guarda evidencia de arranque.")
    args = parser.parse_args()
    if sys.version_info < (3, 11):
        raise SystemExit("Se necesita Python 3.11 o posterior.")
    if args.speak_worker:
        from victor.voice.output import speak_worker
        speak_worker()
        return
    if desktop_output is None and not args.smoke_test:
        import subprocess
        root=Path(__file__).resolve().parent
        candidates=(root/'VICTOR.IA.exe',root/'desktop/src-tauri/target/release/victor-desktop.exe')
        executable=next((path for path in candidates if path.is_file()),None)
        if executable is None:raise SystemExit('La interfaz nueva necesita compilarse: ejecuta iniciar_moderno.bat. No se abrirá la interfaz anterior.')
        subprocess.Popen([str(executable)],cwd=str(root),shell=False)
        return
    try:
        from victor.config import ConfigManager
        from victor.logger import setup_logging
        from victor.gui.app import GUIManager
        from PySide6.QtWidgets import QApplication
        from PySide6.QtCore import QTimer
        config = ConfigManager()
        log = setup_logging(config.data_dir)
        log.info("startup Python=%s", sys.version.split()[0])
        qt = QApplication.instance() or QApplication(sys.argv[:1])
        from victor.gui.updates import run_startup_update_gate
        if not run_startup_update_gate(config):
            return
        from victor.auth import create_auth
        from victor.gui.login import LoginOverlay
        from PySide6.QtWidgets import QDialog,QVBoxLayout
        auth=create_auth(config.data_dir)
        if desktop_output is not None:
            from victor.gui.desktop_session import DesktopSession
            qt.setQuitOnLastWindowClosed(False)
            session=DesktopSession(config,auth,desktop_output)
            qt.exec()
            return
        if args.signed_out or getattr(auth,'cloud',False) or not auth.check_saved_session():
            gate=QDialog();gate.setWindowTitle('Entrar a VICTOR.IA');gate.resize(500,760)
            gate_layout=QVBoxLayout(gate);gate_layout.setContentsMargins(0,0,0,0)
            login=LoginOverlay(auth,gate,restore_session=not args.signed_out);gate_layout.addWidget(login);login.authenticated.connect(gate.accept)
            if gate.exec()!=QDialog.DialogCode.Accepted:return
            gate.deleteLater();qt.processEvents()
        config=account_config(config.root,auth)
        log=setup_logging(config.data_dir)
        app = GUIManager(config,auth=auth)
        if desktop_output is not None:
            from victor.gui.desktop_bridge import DesktopBridge
            qt.setQuitOnLastWindowClosed(False)
            app.desktop_bridge=DesktopBridge(app,desktop_output)
            app.desktop_bridge.start_reader(sys.stdin)
        else:
            app.show()
        if args.smoke_test:
            def verify_window():
                result = {"window_open": app.isVisible(), "geometry": [app.width(), app.height()],
                          "title": app.windowTitle(), "tools": len(app.core.registry.tools), "python": sys.version}
                try:
                    if not app.grab().save(str(Path(args.smoke_test).with_suffix(".png"))):
                        raise RuntimeError("Qt no pudo guardar la captura del widget.")
                    result["screenshot"] = str(Path(args.smoke_test).with_suffix(".png"))
                except Exception as exc:
                    result["screenshot_error"] = type(exc).__name__ + ": " + str(exc)
                Path(args.smoke_test).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
                app.close()
            QTimer.singleShot(2400, verify_window)
        qt.exec()
        log.info("shutdown")
        if app.switch_account_requested and not args.smoke_test and desktop_output is None:
            try:restart_signed_out(config.root)
            except OSError:
                from PySide6.QtWidgets import QMessageBox
                QMessageBox.warning(None,'Sesión cerrada','No pude volver a abrir VICTOR. Ábrelo de nuevo para iniciar sesión. Tus datos se conservaron.')
    except ImportError as exc:
        message = f"Falta una dependencia: {exc.name}. Ejecuta instalar.bat y después iniciar.bat."
        print(message)
        try:
            from PySide6.QtWidgets import QApplication, QMessageBox
            qt = QApplication.instance() or QApplication([])
            QMessageBox.critical(None, "VICTOR.IA", message)
        except Exception:
            pass
        raise SystemExit(1)


if __name__ == "__main__":
    main()
