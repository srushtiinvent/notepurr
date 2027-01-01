//! The parts of the cat that only Windows needs.

use std::{sync::OnceLock, sync::mpsc, thread, time::Duration};

use tauri::{Emitter, WebviewWindow};
use windows::Win32::{
    Foundation::{HWND, LPARAM, LRESULT, POINT, WPARAM},
    System::SystemInformation::GetTickCount,
    UI::{
        Input::KeyboardAndMouse::{GetAsyncKeyState, GetLastInputInfo, LASTINPUTINFO, VK_LBUTTON},
        Shell::{
            QUNS_BUSY, QUNS_PRESENTATION_MODE, QUNS_RUNNING_D3D_FULL_SCREEN,
            SHQueryUserNotificationState,
        },
        WindowsAndMessaging::{
            CallNextHookEx, GA_ROOT, GetAncestor, GetClassNameW, GetMessageW, HWND_BOTTOM,
            HWND_TOPMOST, MSG, MSLLHOOKSTRUCT, SWP_NOACTIVATE, SWP_NOMOVE, SWP_NOSIZE,
            SetWindowPos, SetWindowsHookExW, WH_MOUSE_LL, WM_LBUTTONDOWN, WindowFromPoint,
        },
    },
};

static CLICKS: OnceLock<mpsc::Sender<POINT>> = OnceLock::new();

/// Tells the cat when you click the empty desktop. Clicks in other apps are ignored.
pub fn watch_desktop_clicks(window: WebviewWindow) {
    let (sender, clicks) = mpsc::channel();
    if CLICKS.set(sender).is_err() {
        return;
    }
    // Windows waits for `on_mouse` before it moves the mouse, so that has a thread of its own
    // and only passes clicks on. The slower check happens here.
    thread::spawn(move || {
        for point in clicks {
            if is_desktop(point) {
                let scale = window.scale_factor().unwrap_or(1.0);
                let place = (f64::from(point.x) / scale, f64::from(point.y) / scale);
                let _ = window.emit("desktop-click", place);
            }
        }
    });
    thread::spawn(|| {
        // SAFETY: `on_mouse` has the right signature and lives as long as the app.
        if let Err(error) = unsafe { SetWindowsHookExW(WH_MOUSE_LL, Some(on_mouse), None, 0) } {
            eprintln!("She cannot hear desktop clicks: {error}");
            return;
        }
        let mut message = MSG::default();
        // SAFETY: `message` is valid for writing. Waiting here keeps the hook alive.
        while unsafe { GetMessageW(&mut message, None, 0, 0) }.0 > 0 {}
    });
}

unsafe extern "system" fn on_mouse(code: i32, kind: WPARAM, details: LPARAM) -> LRESULT {
    if code >= 0 && kind.0 == WM_LBUTTONDOWN as usize {
        // SAFETY: for mouse events Windows passes a pointer to this struct.
        let point = unsafe { (*(details.0 as *const MSLLHOOKSTRUCT)).pt };
        if let Some(sender) = CLICKS.get() {
            let _ = sender.send(point);
        }
    }
    // SAFETY: passes the event on unchanged.
    unsafe { CallNextHookEx(None, code, kind, details) }
}

/// True when the wallpaper or a desktop icon is under the point.
fn is_desktop(point: POINT) -> bool {
    let mut name = [0u16; 32];
    // SAFETY: these calls accept any point or window, and `name` is valid for writing.
    let length = unsafe { GetClassNameW(GetAncestor(WindowFromPoint(point), GA_ROOT), &mut name) };
    let name = String::from_utf16_lossy(&name[..length.max(0) as usize]);
    name == "Progman" || name == "WorkerW"
}

/// Keeps her behind full-screen videos, games and presentations.
pub fn stay_out_of_full_screen(window: WebviewWindow) {
    thread::spawn(move || {
        let mut behind = false;
        loop {
            thread::sleep(Duration::from_secs(1));
            if is_full_screen() != behind
                && let Ok(handle) = window.hwnd()
            {
                behind = !behind;
                let place = if behind { HWND_BOTTOM } else { HWND_TOPMOST };
                if let Err(error) = put(handle, place) {
                    eprintln!("She could not move behind or in front: {error}");
                }
            }
        }
    });
}

fn is_full_screen() -> bool {
    // SAFETY: this call has no requirements.
    unsafe { SHQueryUserNotificationState() }.is_ok_and(|state| {
        [
            QUNS_BUSY,
            QUNS_PRESENTATION_MODE,
            QUNS_RUNNING_D3D_FULL_SCREEN,
        ]
        .contains(&state)
    })
}

fn put(window: HWND, place: HWND) -> windows::core::Result<()> {
    let only_order = SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE;
    // SAFETY: changes only which windows are in front of the cat.
    unsafe { SetWindowPos(window, Some(place), 0, 0, 0, 0, only_order) }
}

/// Only asks how long ago the last input was, never what it was.
pub fn seconds_away() -> f64 {
    let mut last = LASTINPUTINFO {
        cbSize: size_of::<LASTINPUTINFO>() as u32,
        dwTime: 0,
    };
    // SAFETY: `last` is valid for writing and has its size set.
    if !unsafe { GetLastInputInfo(&mut last) }.as_bool() {
        return 0.0;
    }
    // Both clocks start again from zero after 49 days, which wrapping_sub allows for.
    f64::from(unsafe { GetTickCount() }.wrapping_sub(last.dwTime)) / 1000.0
}

pub fn mouse_is_down() -> bool {
    // SAFETY: this call has no requirements. A negative number means the button is down.
    unsafe { GetAsyncKeyState(i32::from(VK_LBUTTON.0)) < 0 }
}
