#[cfg(target_os = "macos")]
mod macos;

/// True while the left mouse button is held, so she never drops out of your hand.
#[tauri::command]
fn mouse_is_down() -> bool {
    #[cfg(target_os = "macos")]
    return macos::mouse_is_down();
    #[cfg(not(target_os = "macos"))]
    false
}

/// Milliseconds since the keyboard, mouse or trackpad was last used.
#[tauri::command]
fn time_away() -> f64 {
    #[cfg(target_os = "macos")]
    return macos::seconds_away() * 1000.0;
    #[cfg(not(target_os = "macos"))]
    0.0
}

pub fn run() {
    tauri::Builder::default()
        .invoke_handler(tauri::generate_handler![mouse_is_down, time_away])
        .setup(|app| {
            #[cfg(target_os = "macos")]
            {
                use tauri::Manager;
                let window = app
                    .get_webview_window("main")
                    .expect("the cat window exists");
                macos::stay_on_desktop(&window)?;
                macos::watch_desktop_clicks(window);
            }
            #[cfg(not(target_os = "macos"))]
            let _ = app;
            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("error while running Notepurr");
}
