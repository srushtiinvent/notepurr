//! Finds new versions on GitHub and installs one when you ask.

use std::{sync::Mutex, thread, time::Duration};

use tauri::{AppHandle, Manager, Wry, async_runtime, menu::MenuItem};
use tauri_plugin_updater::{Result, Update, UpdaterExt};

use crate::tray;

const DAY: Duration = Duration::from_secs(24 * 60 * 60);

struct Updates {
    item: MenuItem<Wry>,
    found: Mutex<Option<Update>>,
}

/// Looks for a new version now and then once a day. Says so in the menu only if there is one.
pub fn watch(app: &AppHandle, item: MenuItem<Wry>) {
    app.manage(Updates {
        item,
        found: Mutex::new(None),
    });
    if tauri::is_dev() {
        return;
    }
    let app = app.clone();
    thread::spawn(move || {
        loop {
            if let Err(error) = async_runtime::block_on(look(&app)) {
                eprintln!("Could not check for updates: {error}");
            }
            thread::sleep(DAY);
        }
    });
}

/// The text of the menu item, and whether it can be clicked now.
pub fn status(app: &AppHandle) -> tauri::Result<(String, bool)> {
    let item = &app.state::<Updates>().item;
    Ok((item.text()?, item.is_enabled()?))
}

/// Changes the menu item, and tells her window about it.
fn say(app: &AppHandle, text: &str, ready: bool) {
    let item = &app.state::<Updates>().item;
    let result = item
        .set_text(text)
        .and_then(|()| item.set_enabled(ready))
        .and_then(|()| tray::changed(app));
    if let Err(error) = result {
        eprintln!("The menu did not change: {error}");
    }
}

/// Installs the update that was found, or looks for one.
#[tauri::command]
pub fn update(app: AppHandle) {
    async_runtime::spawn(async move {
        let updates = app.state::<Updates>();
        let found = updates.found.lock().unwrap().take();
        let message = match found {
            Some(update) => {
                say(&app, "Updating...", false);
                match update.download_and_install(|_, _| {}, || {}).await {
                    Ok(()) => app.restart(),
                    Err(error) => {
                        eprintln!("The update failed: {error}");
                        *updates.found.lock().unwrap() = Some(update);
                        Some("Update failed, try again")
                    }
                }
            }
            None => {
                say(&app, "Checking...", false);
                match look(&app).await {
                    Ok(true) => None,
                    Ok(false) => Some("Notepurr is up to date"),
                    Err(error) => {
                        eprintln!("Could not check for updates: {error}");
                        Some("Could not check, try again")
                    }
                }
            }
        };
        if let Some(message) = message {
            say(&app, message, true);
        }
    });
}

/// True when there is a newer version. The menu then offers it.
async fn look(app: &AppHandle) -> Result<bool> {
    let Some(update) = app.updater()?.check().await? else {
        return Ok(false);
    };
    let updates = app.state::<Updates>();
    let text = format!("Update to {}", update.version);
    *updates.found.lock().unwrap() = Some(update);
    say(app, &text, true);
    Ok(true)
}
