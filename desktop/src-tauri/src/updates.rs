//! Finds new versions on GitHub and installs one when you ask.

use std::{sync::Mutex, thread, time::Duration};

use tauri::{AppHandle, Manager, Wry, async_runtime, menu::MenuItem};
use tauri_plugin_updater::{Error, Result, Update, UpdaterExt};

use crate::tray;

const HOUR: Duration = Duration::from_secs(60 * 60);
const TRIES: u32 = 3;
const WEBSITE: &str = "https://srushtiinvent.github.io/notepurr";

struct Updates {
    item: MenuItem<Wry>,
    found: Mutex<Option<Update>>,
    problem: Mutex<Option<String>>, // why the last try did not work
}

/// Looks for a new version now and then once a day. Says so in the menu only if there is one.
pub fn watch(app: &AppHandle, item: MenuItem<Wry>) {
    app.manage(Updates {
        item,
        found: Mutex::new(None),
        problem: Mutex::new(None),
    });
    if tauri::is_dev() {
        return;
    }
    let app = app.clone();
    thread::spawn(move || {
        loop {
            let result = look(&app);
            if let Err(error) = &result {
                eprintln!("Could not check for updates: {error}");
            }
            // There is often no internet yet just after the computer starts.
            thread::sleep(if result.is_ok() { HOUR * 24 } else { HOUR });
        }
    });
}

/// The text of the menu item, whether it can be clicked now, and what went wrong, if anything.
pub fn status(app: &AppHandle) -> tauri::Result<(String, bool, Option<String>)> {
    let updates = app.state::<Updates>();
    let problem = updates.problem.lock().unwrap().clone();
    Ok((updates.item.text()?, updates.item.is_enabled()?, problem))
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

/// Installs the update that was found, or looks for one. If that fails, the next click opens
/// the download page, so that nobody is ever stuck on an old version.
#[tauri::command]
pub fn update(app: AppHandle) {
    thread::spawn(move || {
        let updates = app.state::<Updates>();
        if updates.problem.lock().unwrap().take().is_some() {
            if let Err(error) = tauri_plugin_opener::open_url(WEBSITE, None::<&str>) {
                eprintln!("The download page did not open: {error}");
            }
            say(&app, "Check for updates", true);
            return;
        }
        let found = updates.found.lock().unwrap().take();
        let error = if let Some(update) = found {
            say(&app, "Updating...", false);
            match async_runtime::block_on(update.download_and_install(|_, _| {}, || {})) {
                Ok(()) => app.restart(),
                Err(error) => error,
            }
        } else {
            say(&app, "Checking...", false);
            match look(&app) {
                Ok(true) => return,
                Ok(false) => return say(&app, "Notepurr is up to date", true),
                Err(error) => error,
            }
        };
        eprintln!("The update did not work: {error}");
        *updates.problem.lock().unwrap() = Some(explain(&error));
        say(&app, "Update from the website", true);
    });
}

/// True when there is a newer version. The menu then offers it.
fn look(app: &AppHandle) -> Result<bool> {
    let mut tries = 1;
    let found = loop {
        match async_runtime::block_on(ask(app)) {
            Err(error) if tries < TRIES => {
                eprintln!("Could not check for updates, trying again: {error}");
                tries += 1;
                thread::sleep(Duration::from_secs(3));
            }
            result => break result?,
        }
    };
    let Some(update) = found else {
        return Ok(false);
    };
    let updates = app.state::<Updates>();
    let text = format!("Update to {}", update.version);
    *updates.found.lock().unwrap() = Some(update);
    *updates.problem.lock().unwrap() = None;
    say(app, &text, true);
    Ok(true)
}

async fn ask(app: &AppHandle) -> Result<Option<Update>> {
    let updater = app
        .updater_builder()
        .timeout(Duration::from_secs(30))
        // GitHub has four download servers that share this time. Without it, one that does not
        // answer uses up all the time, and the others are never tried.
        .configure_client(|client| client.connect_timeout(Duration::from_secs(12)))
        .build()?;
    let mut found = updater.check().await?;
    if let Some(update) = &mut found {
        update.timeout = None; // the download itself may take longer
    }
    Ok(found)
}

/// Says in simple words what went wrong, with the real reason after it.
fn explain(error: &Error) -> String {
    let mut reason: &dyn std::error::Error = error;
    while let Some(deeper) = reason.source() {
        reason = deeper;
    }
    let what = match error {
        Error::Reqwest(error) if error.is_timeout() => "GitHub took too long to answer.",
        Error::Reqwest(_) | Error::Network(_) => {
            "She could not reach GitHub. Your internet, VPN or antivirus may be blocking her."
        }
        Error::ReleaseNotFound => "GitHub is not ready yet. Try again in a few minutes.",
        _ => "The update did not work.",
    };
    format!("{what} ({reason})")
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn problems_are_explained_with_the_real_reason() {
        let text = explain(&Error::ReleaseNotFound);
        assert!(text.starts_with("GitHub is not ready yet."));
        let text = explain(&Error::Io(std::io::Error::other("disk is full")));
        assert!(text.contains("disk is full"));
    }
}
