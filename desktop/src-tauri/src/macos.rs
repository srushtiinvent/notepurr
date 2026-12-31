//! The parts of the cat that only macOS needs.

use std::ptr::NonNull;

use block2::RcBlock;
use objc2::MainThreadMarker;
use objc2_app_kit::{NSEvent, NSEventMask, NSScreen, NSWindow, NSWindowCollectionBehavior};
use objc2_core_foundation::{CFDictionary, CFNumber, CFRetained, CFString, CGPoint, CGRect};
use objc2_core_graphics::{
    CGEventSource, CGEventSourceStateID, CGEventType, CGRectContainsPoint,
    CGRectMakeWithDictionaryRepresentation, CGWindowListCopyWindowInfo, CGWindowListOption,
    kCGNullWindowID, kCGWindowAlpha, kCGWindowBounds, kCGWindowLayer, kCGWindowOwnerName,
};
use tauri::{Emitter, WebviewWindow};

/// Clicking the wallpaper slides every window off the screen. This keeps the cat where she is.
pub fn stay_on_desktop(window: &WebviewWindow) -> tauri::Result<()> {
    let ns_window = window.ns_window()?.cast::<NSWindow>();
    // SAFETY: Tauri gives us its live NSWindow, and setup runs on the main thread.
    let ns_window = unsafe { &*ns_window };
    ns_window.setCollectionBehavior(
        ns_window.collectionBehavior()
            | NSWindowCollectionBehavior::Stationary
            | NSWindowCollectionBehavior::IgnoresCycle,
    );
    Ok(())
}

/// Tells the cat when you click the empty desktop. Clicks in other apps are ignored.
pub fn watch_desktop_clicks(window: WebviewWindow) {
    let handler = RcBlock::new(move |_event: NonNull<NSEvent>| {
        if let Some(point) = mouse_position() {
            if is_desktop(point) {
                let _ = window.emit("desktop-click", (point.x, point.y));
            }
        }
    });
    let monitor = NSEvent::addGlobalMonitorForEventsMatchingMask_handler(
        NSEventMask::LeftMouseDown,
        &handler,
    );
    // Keep watching for as long as the app runs.
    std::mem::forget(monitor);
}

/// Only asks how long ago the last input was, never what it was.
pub fn seconds_away() -> f64 {
    const ANY_INPUT: CGEventType = CGEventType(u32::MAX);
    CGEventSource::seconds_since_last_event_type(CGEventSourceStateID::HIDSystemState, ANY_INPUT)
}

pub fn mouse_is_down() -> bool {
    NSEvent::pressedMouseButtons() & 1 == 1
}

/// The mouse position, measured from the top left of the main screen.
/// Nothing when the mouse is over the Dock or the menu bar.
fn mouse_position() -> Option<CGPoint> {
    let screens = NSScreen::screens(MainThreadMarker::new()?);
    let height = screens.firstObject()?.frame().size.height;
    let mouse = NSEvent::mouseLocation();
    screens
        .iter()
        .any(|screen| CGRectContainsPoint(screen.visibleFrame(), mouse))
        .then(|| CGPoint::new(mouse.x, height - mouse.y))
}

/// True when no app window is under the point.
fn is_desktop(point: CGPoint) -> bool {
    let Some(windows) =
        CGWindowListCopyWindowInfo(CGWindowListOption::OptionOnScreenOnly, kCGNullWindowID)
    else {
        return false;
    };
    // SAFETY: the list holds one dictionary per window, with string keys.
    let windows = unsafe {
        windows.cast_unchecked::<CFDictionary<CFString, objc2_core_foundation::CFType>>()
    };
    !windows.iter().any(|window| covers(&window, point))
}

fn covers(
    window: &CFRetained<CFDictionary<CFString, objc2_core_foundation::CFType>>,
    point: CGPoint,
) -> bool {
    let number = |key: &CFString| {
        window
            .get(key)
            .and_then(|v| v.downcast::<CFNumber>().ok())
            .and_then(|n| n.as_f64())
    };
    // SAFETY: these are constant strings provided by macOS.
    let (layer, alpha, bounds) = unsafe {
        (
            number(kCGWindowLayer),
            number(kCGWindowAlpha),
            window.get(kCGWindowBounds),
        )
    };

    // The wallpaper and the desktop icons sit on layers below zero.
    if layer.unwrap_or(0.0) < 0.0 || alpha.unwrap_or(1.0) == 0.0 {
        return false;
    }
    // The Dock keeps an invisible window over the whole screen.
    // SAFETY: a constant string provided by macOS.
    let owner =
        unsafe { window.get(kCGWindowOwnerName) }.and_then(|v| v.downcast::<CFString>().ok());
    if owner.is_some_and(|name| name.to_string() == "Dock") {
        return false;
    }
    let Some(bounds) = bounds.and_then(|v| v.downcast::<CFDictionary>().ok()) else {
        return false;
    };
    let mut rect = CGRect::default();
    // SAFETY: `rect` is valid for writing.
    let readable = unsafe { CGRectMakeWithDictionaryRepresentation(Some(&bounds), &mut rect) };
    readable && CGRectContainsPoint(rect, point)
}
