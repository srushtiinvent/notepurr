//! The window where you name her, dress her up and write notes, and the file that remembers it.

use std::{fs, io, path::Path, thread};

use serde_json::Value;
use tauri::{AppHandle, Emitter, Manager, WebviewUrl, WebviewWindowBuilder, window::Color};

const WIDTH: f64 = 990.0;
const HEIGHT: f64 = 642.0;
const TITLE_BAR: f64 = 32.0;
const WALL: Color = Color(253, 235, 238, 255);

/// Opens her window, or brings it to the front.
pub fn open(app: &AppHandle) {
    if let Some(window) = app.get_webview_window("home") {
        let result = window
            .unminimize()
            .and_then(|()| window.show())
            .and_then(|()| window.set_focus());
        if let Err(error) = result {
            eprintln!("Her window did not come to the front: {error}");
        }
        return;
    }
    // On Windows a new window waits for the main thread, so it cannot be made there.
    let app = app.clone();
    thread::spawn(move || {
        if let Err(error) = create(&app) {
            eprintln!("Her window did not open: {error}");
        }
    });
}

fn create(app: &AppHandle) -> tauri::Result<()> {
    let screen = app.primary_monitor()?.map(|monitor| {
        monitor
            .work_area()
            .size
            .to_logical::<f64>(monitor.scale_factor())
    });
    let zoom = screen.map_or(1.0, |screen| zoom(screen.width, screen.height));
    let window = WebviewWindowBuilder::new(app, "home", WebviewUrl::App("home.html".into()))
        .title("Notepurr")
        .inner_size(WIDTH * zoom, HEIGHT * zoom)
        .resizable(false)
        .maximizable(false)
        .background_color(WALL)
        .center();
    #[cfg(target_os = "macos")]
    let window = window
        .title_bar_style(tauri::TitleBarStyle::Overlay)
        .hidden_title(true);
    // Windows needs the same browser settings in both windows. They keep the cat from
    // going blank after something has covered her.
    #[cfg(windows)]
    let window = match &app.config().app.windows[0].additional_browser_args {
        Some(args) => window.additional_browser_args(args),
        None => window,
    };
    let window = window.build()?;
    if zoom < 1.0 {
        window.set_zoom(zoom)?;
    }
    window.set_focus()
}

/// How much smaller her window has to be to fit on the screen.
fn zoom(width: f64, height: f64) -> f64 {
    (width / WIDTH)
        .min((height - TITLE_BAR) / HEIGHT)
        .clamp(0.5, 1.0)
}

/// Her look, her name and your notes, or nothing if you have not saved any yet.
#[tauri::command]
pub fn load(app: AppHandle) -> Result<Value, String> {
    let folder = app.path().app_data_dir().map_err(|e| e.to_string())?;
    read(&folder).map_err(|e| e.to_string())
}

#[tauri::command]
pub fn save(app: AppHandle, data: Value) -> Result<(), String> {
    let folder = app.path().app_data_dir().map_err(|e| e.to_string())?;
    write(&folder, &data).map_err(|e| e.to_string())?;
    app.emit("saved", data).map_err(|e| e.to_string())
}

fn read(folder: &Path) -> io::Result<Value> {
    let file = folder.join("notepurr.json");
    let text = match fs::read(&file) {
        Ok(text) => text,
        Err(error) if error.kind() == io::ErrorKind::NotFound => return Ok(Value::Null),
        Err(error) => return Err(error),
    };
    serde_json::from_slice(&text).or_else(|_| {
        // Keep a file we cannot read, so that the next save does not replace your notes.
        fs::rename(&file, folder.join("notepurr.broken.json"))?;
        Ok(Value::Null)
    })
}

/// Writes a new file first, so that a crash halfway never damages the old one.
fn write(folder: &Path, data: &Value) -> io::Result<()> {
    fs::create_dir_all(folder)?;
    let new = folder.join("notepurr.json.new");
    fs::write(&new, serde_json::to_vec_pretty(data)?)?;
    fs::rename(new, folder.join("notepurr.json"))
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    #[test]
    fn remembers_what_was_saved_and_never_throws_away_a_broken_file() {
        let folder = std::env::temp_dir().join(format!("notepurr-test-{}", std::process::id()));
        assert_eq!(read(&folder).unwrap(), Value::Null);

        write(&folder, &json!({ "name": "Mochi" })).unwrap();
        write(&folder, &json!({ "name": "Miso" })).unwrap();
        assert_eq!(read(&folder).unwrap(), json!({ "name": "Miso" }));

        fs::write(folder.join("notepurr.json"), "{ my notes").unwrap();
        assert_eq!(read(&folder).unwrap(), Value::Null);
        let kept = fs::read_to_string(folder.join("notepurr.broken.json")).unwrap();
        assert_eq!(kept, "{ my notes");
        fs::remove_dir_all(folder).unwrap();
    }

    #[test]
    fn fits_on_small_screens() {
        assert_eq!(zoom(1470.0, 900.0), 1.0);
        let small = zoom(1280.0, 560.0);
        assert!(small < 1.0 && HEIGHT * small + TITLE_BAR <= 560.0);
    }
}
