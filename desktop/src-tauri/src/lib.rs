mod home;
#[cfg(target_os = "macos")]
mod macos;
mod tray;
mod updates;
#[cfg(windows)]
mod windows;

use tauri::{Manager, WindowEvent};

/// Added when the computer starts her, so that her window does not open every morning.
const AT_LOGIN: &str = "--at-login";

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
    let builder = tauri::Builder::default();
    // Starting her twice on Windows opens her window. A Mac does this by itself.
    #[cfg(windows)]
    let builder = builder.plugin(tauri_plugin_single_instance::init(|app, _, _| {
        home::open(app);
    }));
    builder
        .plugin(tauri_plugin_autostart::Builder::new().arg(AT_LOGIN).build())
        .plugin(tauri_plugin_updater::Builder::new().build())
        .invoke_handler(tauri::generate_handler![
            mouse_is_down,
            time_away,
            tray::show_menu,
            tray::set_asleep,
            tray::settings,
            tray::toggle_cat,
            tray::set_login,
            tray::set_stay,
            updates::update,
            home::load,
            home::save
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
                macos::watch_mouse(&window)?;
                macos::watch_desktop_clicks(window);
            }
            #[cfg(windows)]
            {
                windows::stay_out_of_full_screen(window.clone());
                windows::watch_desktop_clicks(window);
            }
            if !std::env::args().any(|arg| arg == AT_LOGIN) {
                home::open(app.handle());
            }
            Ok(())
        })
        .on_window_event(|window, event| {
            // Closing the cat herself only calls her in. To stop her, use Quit.
            if window.label() == "main"
                && let WindowEvent::CloseRequested { api, .. } = event
            {
                api.prevent_close();
                if let Err(error) = tray::set_out(window.app_handle(), false) {
                    eprintln!("She could not go in: {error}");
                }
            }
        })
        .build(tauri::generate_context!())
        .expect("error while starting Notepurr")
        .run(|_app, _event| {
            // Clicking her in the Dock opens her window, like any other app.
            #[cfg(target_os = "macos")]
            if let tauri::RunEvent::Reopen { .. } = _event {
                home::open(_app);
            }
        });
}
