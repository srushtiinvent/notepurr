//! The cat's menu: in the menu bar (Mac) or system tray (Windows), and on a right click.

use tauri::{
    AppHandle, Emitter, Manager, State, WebviewWindow, Wry,
    menu::{CheckMenuItem, Menu, MenuItem, PredefinedMenuItem},
    tray::TrayIconBuilder,
};

use tauri_plugin_autostart::ManagerExt;

use crate::updates;

pub struct CatMenu {
    menu: Menu<Wry>,
    sleep: MenuItem<Wry>,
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
    let hide = MenuItem::with_id(app, "hide", "Hide cat", true, None::<&str>)?;
    let sleep = MenuItem::with_id(app, "sleep", "Make cat sleep", true, None::<&str>)?;
    let stay = CheckMenuItem::with_id(app, "stay", "Stay put", true, false, None::<&str>)?;
    let at_login = app.autolaunch().is_enabled().unwrap_or(false);
    let login =
        CheckMenuItem::with_id(app, "login", "Start at login", true, at_login, None::<&str>)?;
    let update = MenuItem::with_id(app, "update", "Check for updates", true, None::<&str>)?;
    let line = PredefinedMenuItem::separator(app)?;
    let quit = MenuItem::with_id(app, "quit", "Quit Notepurr", true, None::<&str>)?;
    let menu = Menu::with_items(app, &[&hide, &sleep, &stay, &login, &line, &update, &quit])?;

    let tray = TrayIconBuilder::new()
        .tooltip("Notepurr")
        .menu(&menu)
        .on_menu_event(move |app, event| {
            let result = match event.id().as_ref() {
                "hide" => toggle_cat(app, &hide),
                "sleep" => app.emit("toggle-sleep", ()),
                "stay" => stay.is_checked().and_then(|on| app.emit("stay-put", on)),
                "login" => start_at_login(app, &login),
                "update" => {
                    updates::clicked(app);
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

    tray.build(app)?;
    app.manage(CatMenu { menu, sleep });
    updates::watch(app, update);
    Ok(())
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
    Ok(())
}

/// Hides the cat, or brings her back, and renames the menu item to match.
fn toggle_cat(app: &AppHandle, item: &MenuItem<Wry>) -> tauri::Result<()> {
    let Some(window) = app.get_webview_window("main") else {
        return Ok(());
    };
    let hiding = window.is_visible()?;
    if hiding {
        window.hide()?;
    } else {
        window.show()?;
    }
    item.set_text(if hiding { "Show cat" } else { "Hide cat" })?;
    app.emit("cat-hidden", hiding)
}
