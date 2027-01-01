#[cfg(target_os = "macos")]
mod macos;
mod tray;
mod updates;
#[cfg(windows)]
mod windows;

use tauri::Manager;

/// True while the left mouse button is held, so she never drops out of your hand.
#[tauri::command]
fn mouse_is_down() -> bool {
    #[cfg(target_os = "macos")]
    return macos::mouse_is_down();
    #[cfg(windows)]
    return windows::mouse_is_down();
    #[cfg(not(any(target_os = "macos", windows)))]
    false
}

/// Milliseconds since the keyboard, mouse or trackpad was last used.
#[tauri::command]
fn time_away() -> f64 {
    #[cfg(target_os = "macos")]
    return macos::seconds_away() * 1000.0;
    #[cfg(windows)]
    return windows::seconds_away() * 1000.0;
    #[cfg(not(any(target_os = "macos", windows)))]
    0.0
}

pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_autostart::Builder::new().build())
        .plugin(tauri_plugin_updater::Builder::new().build())
        .invoke_handler(tauri::generate_handler![
            mouse_is_down,
            time_away,
            tray::show_menu,
            tray::set_asleep
        ])
        .setup(|app| {
            tray::add(app.handle())?;
            let window = app
                .get_webview_window("main")
                .expect("the cat window exists");
            #[cfg(target_os = "macos")]
            {
                macos::show_plain_dock_icon();
                macos::stay_on_desktop(&window)?;
                macos::watch_desktop_clicks(window);
            }
            #[cfg(windows)]
            {
                windows::stay_out_of_full_screen(window.clone());
                windows::watch_desktop_clicks(window);
            }
            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("error while running Notepurr");
}
