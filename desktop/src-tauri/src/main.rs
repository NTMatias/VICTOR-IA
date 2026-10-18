#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]
use serde_json::{json, Value};
use std::{
    io::{BufRead, BufReader, Read, Write},
    path::PathBuf,
    process::{Child, ChildStdin, Command, Stdio},
    sync::{Arc, Mutex},
    time::{Duration, Instant},
};
use tauri::{Emitter, Manager};

#[derive(Default)]
struct Engine {
    child: Option<Child>,
    input: Option<ChildStdin>,
    latest: Value,
    generation: u64,
}
type Shared = Arc<Mutex<Engine>>;

fn project_root() -> Result<PathBuf, String> {
    let exe = std::env::current_exe().map_err(|_| "No se pudo localizar VICTOR.")?;
    for ancestor in exe.ancestors().skip(1) {
        if ancestor.join("desktop_backend.py").is_file() && ancestor.join("main.py").is_file() {
            return Ok(ancestor.to_path_buf());
        }
    }
    Err("Coloca el ejecutable dentro de la carpeta de VICTOR.IA con su motor Python.".into())
}
fn write_command(engine: &mut Engine, command: &Value) -> Result<(), String> {
    let input = engine.input.as_mut().ok_or("El motor no está conectado.")?;
    let mut bytes = serde_json::to_vec(command).map_err(|_| "Acción inválida.")?;
    if bytes.len() > 65536 {
        return Err("La acción excede el límite permitido.".into());
    }
    bytes.push(b'\n');
    input
        .write_all(&bytes)
        .and_then(|_| input.flush())
        .map_err(|_| "El motor se desconectó.".into())
}
#[tauri::command]
fn desktop_start(app: tauri::AppHandle, state: tauri::State<Shared>) -> Result<Value, String> {
    let shared = state.inner().clone();
    let mut engine = shared.lock().map_err(|_| "El motor no está disponible.")?;
    if let Some(child) = engine.child.as_mut() {
        if matches!(child.try_wait(), Ok(None)) {
            if engine.latest["authenticated"] == false {
                let _ = write_command(&mut engine, &json!({"action":"login"}));
            }
            return Ok(engine.latest.clone());
        }
    }
    let root = project_root()?;
    let python = if root.join("python/python.exe").is_file() {
        root.join("python/python.exe")
    } else {
        root.join(".venv/Scripts/python.exe")
    };
    if !python.is_file() {
        return Err("Falta el entorno Python de VICTOR.IA. Ejecuta instalar.bat.".into());
    }
    let mut command = Command::new(python);
    let fixture =
        cfg!(debug_assertions) && std::env::var("VICTOR_UI_SMOKE_TEST").as_deref() == Ok("1");
    let entry = if fixture {
        root.join("tests/desktop_smoke_backend.py")
    } else {
        root.join("desktop_backend.py")
    };
    command
        .args(["-B", "-X", "utf8"])
        .arg(entry)
        .current_dir(&root)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::null());
    #[cfg(windows)]
    if let Some(window) = app.get_webview_window("main") {
        if let Ok(hwnd) = window.hwnd() {
            command.env("VICTOR_DESKTOP_HWND", (hwnd.0 as isize).to_string());
            command.env("VICTOR_DESKTOP_PARENT_PID", std::process::id().to_string());
        }
    }
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        command.creation_flags(0x08000000);
    }
    let mut child = command
        .spawn()
        .map_err(|_| "No se pudo iniciar el motor Python.".to_string())?;
    let stdout = child.stdout.take().ok_or("No se pudo conectar el motor.")?;
    engine.input = child.stdin.take();
    engine.child = Some(child);
    engine.latest = Value::Null;
    engine.generation += 1;
    let generation = engine.generation;
    let watcher = shared.clone();
    std::thread::spawn(move || {
        // A bounded reader prevents a malformed child from allocating arbitrary RAM.
        let mut reader = BufReader::new(stdout);
        loop {
            let mut line = Vec::new();
            let read = reader.by_ref().take(4_194_305).read_until(b'\n', &mut line);
            if !matches!(read,Ok(n) if n>0) || line.len() > 4_194_304 {
                break;
            }
            if let Ok(event) = serde_json::from_slice::<Value>(&line) {
                if let Ok(mut engine) = watcher.lock() {
                    if engine.generation != generation {
                        return;
                    }
                    if event["type"] == "snapshot" {
                        engine.latest = event["data"].clone();
                    }
                }
                let _ = app.emit("victor:event", event);
            }
        }
        if let Ok(mut engine) = watcher.lock() {
            if engine.generation != generation {
                return;
            }
            engine.input = None;
            engine.latest = Value::Null;
        }
        let _ = app.emit("victor:event", json!({"type":"closed","data":null}));
    });
    Ok(Value::Null)
}
#[tauri::command]
fn desktop_command(command: Value, state: tauri::State<Shared>) -> Result<(), String> {
    const ACTIONS: &[&str] = &[
        "send",
        "stop",
        "new_conversation",
        "conversation",
        "native_section",
        "quick_action",
        "microphone",
        "player",
        "seek",
        "open_link",
        "logout",
        "snapshot",
        "auth",
        "section",
    ];
    if !ACTIONS.contains(&command["action"].as_str().unwrap_or("")) {
        return Err("Acción no permitida.".into());
    }
    let mut engine = state.lock().map_err(|_| "El motor no está disponible.")?;
    write_command(&mut engine, &command)
}
fn main() {
    let shared: Shared = Arc::new(Mutex::new(Engine::default()));
    let app = tauri::Builder::default()
        .manage(shared.clone())
        .invoke_handler(tauri::generate_handler![desktop_start, desktop_command])
        .setup(|app| {
            let url = tauri::WebviewUrl::App("index.html".into());
            let window = tauri::WebviewWindowBuilder::new(app, "main", url)
                .title("VICTOR.IA")
                .inner_size(1440., 900.)
                .min_inner_size(480., 600.)
                .decorations(false)
                .on_navigation(|url| {
                    let bundled = (url.scheme() == "tauri" && url.host_str() == Some("localhost"))
                        || (url.scheme() == "http" && url.host_str() == Some("tauri.localhost"));
                    let dev = cfg!(debug_assertions)
                        && url.scheme() == "http"
                        && url.host_str() == Some("127.0.0.1")
                        && url.port() == Some(1420);
                    bundled || dev
                })
                .build()?;
            let handle = app.handle().clone();
            let engine = app.state::<Shared>().inner().clone();
            window.on_window_event(move |event| {
                if let tauri::WindowEvent::CloseRequested { api, .. } = event {
                    api.prevent_close();
                    let engine = engine.clone();
                    let handle = handle.clone();
                    if let Some(window) = handle.get_webview_window("main") {
                        let _ = window.hide();
                    }
                    std::thread::spawn(move || {
                        if let Ok(mut state) = engine.lock() {
                            let _ = write_command(&mut state, &json!({"action":"close"}));
                            state.input = None;
                        }
                        let deadline = Instant::now() + Duration::from_secs(13);
                        loop {
                            let finished = if let Ok(mut state) = engine.lock() {
                                match state.child.as_mut() {
                                    Some(child) => matches!(child.try_wait(), Ok(Some(_))),
                                    None => true,
                                }
                            } else {
                                true
                            };
                            if finished || Instant::now() > deadline {
                                break;
                            }
                            std::thread::sleep(Duration::from_millis(100));
                        }
                        if let Ok(mut state) = engine.lock() {
                            if let Some(child) = state.child.as_mut() {
                                if matches!(child.try_wait(), Ok(None)) {
                                    let _ = child.kill();
                                    let _ = child.wait();
                                }
                            }
                        }
                        handle.exit(0);
                    });
                }
            });
            Ok(())
        })
        .build(tauri::generate_context!())
        .expect("No se pudo abrir VICTOR.IA");
    app.run(|_, _| {});
}
