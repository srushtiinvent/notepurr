//! The cat's menu: in the menu bar (Mac) or system tray (Windows), and on a right click.

use serde::Serialize;
use tauri::{
    AppHandle, Emitter, Manager, State, WebviewWindow, Wry,
    menu::{CheckMenuItem, Menu, MenuItem, PredefinedMenuItem},
    tray::TrayIconBuilder,
};

use tauri_plugin_autostart::ManagerExt;

use crate::{home, updates};

const CALL_IN: &str = "Call her in";
const LET_OUT: &str = "Let her out";

pub struct CatMenu {
    menu: Menu<Wry>,
    out: MenuItem<Wry>,
    sleep: MenuItem<Wry>,
    stay: CheckMenuItem<Wry>,
    login: CheckMenuItem<Wry>,
}

/// What her window shows. It asks again after every "settings-changed" event.
#[derive(Serialize)]
pub struct Settings {
    out: bool,
    login: bool,
    stay: bool,
    update: String,
    updating: bool,
    problem: Option<String>,
    version: String,
}

#[tauri::command]
pub fn settings(app: AppHandle, menu: State<CatMenu>) -> tauri::Result<Settings> {
    let (update, ready, problem) = updates::status(&app)?;
    Ok(Settings {
        out: is_out(&app)?,
        login: menu.login.is_checked()?,
        stay: menu.stay.is_checked()?,
        update,
        updating: !ready,
        problem,
        version: app.package_info().version.to_string(),
    })
}

#[tauri::command]
pub fn set_login(app: AppHandle, on: bool, menu: State<CatMenu>) -> tauri::Result<()> {
    menu.login.set_checked(on)?;
    start_at_login(&app, &menu.login)
}

#[tauri::command]
pub fn set_stay(app: AppHandle, on: bool, menu: State<CatMenu>) -> tauri::Result<()> {
    menu.stay.set_checked(on)?;
    stay_put(&app, on)
}

/// Lets her out on the desktop, or calls her in.
#[tauri::command]
pub fn toggle_cat(app: AppHandle) -> tauri::Result<()> {
    set_out(&app, !is_out(&app)?)
}

/// Opens the same menu at the mouse when you right-click the cat.
#[tauri::command]
pub fn show_menu(window: WebviewWindow, menu: State<CatMenu>) -> tauri::Result<()> {
    window.popup_menu(&menu.menu)
}

/// Keeps the menu right when she falls asleep or wakes up.
#[tauri::command]
pub fn set_asleep(asleep: bool, menu: State<CatMenu>) -> tauri::Result<()> {
    menu.sleep.set_text(if asleep {
        "Wake cat up"
    } else {
        "Make cat sleep"
    })
}

pub fn add(app: &AppHandle) -> tauri::Result<()> {
    let open = MenuItem::with_id(app, "open", "Open Notepurr", true, None::<&str>)?;
    let out = MenuItem::with_id(app, "out", CALL_IN, true, None::<&str>)?;
    let sleep = MenuItem::with_id(app, "sleep", "Make cat sleep", true, None::<&str>)?;
    let stay = CheckMenuItem::with_id(app, "stay", "Stay put", true, false, None::<&str>)?;
    let at_login = app.autolaunch().is_enabled().unwrap_or(false);
    let login =
        CheckMenuItem::with_id(app, "login", "Start at login", true, at_login, None::<&str>)?;
    let update = MenuItem::with_id(app, "update", "Check for updates", true, None::<&str>)?;
    let line = PredefinedMenuItem::separator(app)?;
    let quit = MenuItem::with_id(app, "quit", "Quit Notepurr", true, None::<&str>)?;
    let menu = Menu::with_items(
        app,
        &[&open, &out, &sleep, &stay, &login, &line, &update, &quit],
    )?;

    let tray = TrayIconBuilder::new()
        .tooltip("Notepurr")
        .menu(&menu)
        .on_menu_event(|app, event| {
            let menu = app.state::<CatMenu>();
            let result = match event.id().as_ref() {
                "open" => {
                    home::open(app);
                    Ok(())
                }
                "out" => toggle_cat(app.clone()),
                "sleep" => app.emit("toggle-sleep", ()),
                "stay" => menu.stay.is_checked().and_then(|on| stay_put(app, on)),
                "login" => start_at_login(app, &menu.login),
                "update" => {
                    updates::update(app.clone());
                    Ok(())
                }
                "quit" => {
                    app.exit(0);
                    Ok(())
                }
                _ => Ok(()),
            };
            if let Err(error) = result {
                eprintln!("The menu did not work: {error}");
            }
        });

    #[cfg(target_os = "macos")]
    let tray = tray.icon_templated(tauri::include_image!("icons/tray.png"));
    #[cfg(not(target_os = "macos"))]
    let tray = tray.icon(tauri::include_image!("icons/32x32.png"));

    app.manage(CatMenu {
        menu,
        out,
        sleep,
        stay,
        login,
    });
    updates::watch(app, update);
    tray.build(app)?;
    Ok(())
}

/// Tells her window that something in the menu is different now.
pub fn changed(app: &AppHandle) -> tauri::Result<()> {
    app.emit("settings-changed", ())
}

fn stay_put(app: &AppHandle, on: bool) -> tauri::Result<()> {
    app.emit("stay-put", on)?;
    changed(app)
}

/// Turns "Start at login" on or off. If that fails, the tick goes back to what is true.
fn start_at_login(app: &AppHandle, item: &CheckMenuItem<Wry>) -> tauri::Result<()> {
    let autostart = app.autolaunch();
    let result = if item.is_checked()? {
        autostart.enable()
    } else {
        autostart.disable()
    };
    if let Err(error) = result {
        eprintln!("Start at login did not change: {error}");
        item.set_checked(autostart.is_enabled().unwrap_or(false))?;
    }
    changed(app)
}

fn is_out(app: &AppHandle) -> tauri::Result<bool> {
    app.get_webview_window("main")
        .map_or(Ok(false), |window| window.is_visible())
}

/// Shows or hides the cat, and renames the menu item to match.
pub fn set_out(app: &AppHandle, out: bool) -> tauri::Result<()> {
    let Some(window) = app.get_webview_window("main") else {
        return Ok(());
    };
    if out {
        window.show()?;
    } else {
        window.hide()?;
    }
    let menu = app.state::<CatMenu>();
    menu.out.set_text(if out { CALL_IN } else { LET_OUT })?;
    app.emit("cat-hidden", !out)?;
    changed(app)
}
