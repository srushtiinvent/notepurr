//! The parts of the cat that only macOS needs.

use std::ptr::NonNull;

use block2::RcBlock;
use objc2::{
    AnyThread, DefinedClass, MainThreadMarker, MainThreadOnly, define_class, msg_send, rc::Retained,
};
use objc2_app_kit::{
    NSApplication, NSEvent, NSEventMask, NSImage, NSScreen, NSTrackingArea, NSTrackingAreaOptions,
    NSWindow, NSWindowCollectionBehavior,
};
use objc2_core_foundation::{
    CFDictionary, CFNumber, CFRetained, CFString, CGPoint, CGRect, CGSize,
};
use objc2_core_graphics::{
    CGEventSource, CGEventSourceStateID, CGEventType, CGRectContainsPoint,
    CGRectMakeWithDictionaryRepresentation, CGWindowListCopyWindowInfo, CGWindowListOption,
    kCGNullWindowID, kCGWindowAlpha, kCGWindowBounds, kCGWindowLayer, kCGWindowOwnerName,
};
use objc2_foundation::{NSData, NSObject};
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

/// macOS puts a grey box behind icons with a see-through background. An icon that the app
/// sets itself while running is shown as it is.
pub fn show_plain_dock_icon() {
    let Some(main_thread) = MainThreadMarker::new() else {
        return;
    };
    let data = NSData::with_bytes(include_bytes!("../icons/128x128@2x.png"));
    if let Some(icon) = NSImage::initWithData(NSImage::alloc(), &data) {
        // SAFETY: we are on the main thread and the image is valid.
        unsafe {
            NSApplication::sharedApplication(main_thread).setApplicationIconImage(Some(&icon))
        };
    }
}

/// Tells the cat when you click the empty desktop. Clicks in other apps are ignored.
pub fn watch_desktop_clicks(window: WebviewWindow) {
    let handler = RcBlock::new(move |_event: NonNull<NSEvent>| {
        if let Some(point) = mouse_position()
            && is_desktop(point, &screen_sizes())
        {
            let _ = window.emit("desktop-click", (point.x, point.y));
        }
    });
    let monitor = NSEvent::addGlobalMonitorForEventsMatchingMask_handler(
        NSEventMask::LeftMouseDown,
        &handler,
    );
    // Keep watching for as long as the app runs.
    std::mem::forget(monitor);
}

define_class!(
    // SAFETY: NSObject has no rules for subclasses, and this one does not implement Drop.
    #[unsafe(super(NSObject))]
    #[thread_kind = MainThreadOnly]
    #[ivars = WebviewWindow]
    struct MouseWatcher;

    impl MouseWatcher {
        #[unsafe(method(mouseMoved:))]
        fn mouse_moved(&self, event: &NSEvent) {
            let window = event.window(self.mtm());
            let Some(view) = window.and_then(|window| window.contentView()) else {
                return;
            };
            // macOS measures from the bottom, web pages from the top.
            let point = event.locationInWindow();
            let place = (point.x, view.frame().size.height - point.y);
            let _ = self.ivars().emit("mouse-over", place);
        }
    }
);

/// Tells the cat when the mouse moves over her, even while you use another app, so that you can
/// pet her. Nothing is sent when the mouse is anywhere else.
pub fn watch_mouse(window: &WebviewWindow) -> tauri::Result<()> {
    let ns_window = window.ns_window()?.cast::<NSWindow>();
    // SAFETY: Tauri gives us its live NSWindow, and setup runs on the main thread.
    let ns_window = unsafe { &*ns_window };
    let (Some(view), Some(main_thread)) = (ns_window.contentView(), MainThreadMarker::new()) else {
        return Ok(());
    };
    let watcher = MouseWatcher::alloc(main_thread).set_ivars(window.clone());
    // SAFETY: NSObject's init has this signature.
    let watcher: Retained<MouseWatcher> = unsafe { msg_send![super(watcher), init] };
    // SAFETY: the watcher answers `mouseMoved:`, the only message these options ask for.
    let area = unsafe {
        NSTrackingArea::initWithRect_options_owner_userInfo(
            NSTrackingArea::alloc(),
            CGRect::default(),
            NSTrackingAreaOptions::MouseMoved
                | NSTrackingAreaOptions::ActiveAlways
                | NSTrackingAreaOptions::InVisibleRect,
            Some(&watcher),
            None,
        )
    };
    view.addTrackingArea(&area);
    // The area does not keep its watcher alive, so it stays for as long as the app runs.
    std::mem::forget(watcher);
    Ok(())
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

fn screen_sizes() -> Vec<CGSize> {
    let Some(main_thread) = MainThreadMarker::new() else {
        return Vec::new();
    };
    NSScreen::screens(main_thread)
        .iter()
        .map(|screen| screen.frame().size)
        .collect()
}

/// True when no app window is under the point.
fn is_desktop(point: CGPoint, screens: &[CGSize]) -> bool {
    let Some(windows) =
        CGWindowListCopyWindowInfo(CGWindowListOption::OptionOnScreenOnly, kCGNullWindowID)
    else {
        return false;
    };
    // SAFETY: the list holds one dictionary per window, with string keys.
    let windows = unsafe {
        windows.cast_unchecked::<CFDictionary<CFString, objc2_core_foundation::CFType>>()
    };
    !windows.iter().any(|window| covers(&window, point, screens))
}

fn covers(
    window: &CFRetained<CFDictionary<CFString, objc2_core_foundation::CFType>>,
    point: CGPoint,
    screens: &[CGSize],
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

    // The Dock bar itself is already left out by `mouse_position`.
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
    readable
        && CGRectContainsPoint(rect, point)
        && is_app_window(
            layer.unwrap_or(0.0),
            alpha.unwrap_or(1.0),
            rect.size,
            screens,
        )
}

/// Tells real windows apart from the invisible ones macOS keeps on the screen.
fn is_app_window(layer: f64, alpha: f64, size: CGSize, screens: &[CGSize]) -> bool {
    // The wallpaper and the desktop icons sit on layers below zero.
    if layer < 0.0 || alpha == 0.0 {
        return false;
    }
    // Apps use layer zero. A higher window over a whole screen is a see-through cover, like
    // the one the Screenshot tool leaves behind for a while. Menus are higher but small.
    let whole_screen = screens
        .iter()
        .any(|screen| size.width >= screen.width && size.height >= screen.height);
    !(layer > 0.0 && whole_screen)
}

#[cfg(test)]
mod tests {
    use super::*;

    const SCREEN: CGSize = CGSize {
        width: 1470.0,
        height: 956.0,
    };

    fn counts(layer: f64, alpha: f64, width: f64, height: f64) -> bool {
        is_app_window(layer, alpha, CGSize { width, height }, &[SCREEN])
    }

    #[test]
    fn invisible_covers_do_not_block_desktop_clicks() {
        assert!(!counts(24.0, 1.0, 1470.0, 956.0)); // the Screenshot tool
        assert!(!counts(-2147483626.0, 1.0, 1470.0, 956.0)); // the wallpaper
        assert!(!counts(0.0, 0.0, 800.0, 600.0)); // fully transparent
    }

    #[test]
    fn real_windows_do_block_desktop_clicks() {
        assert!(counts(0.0, 1.0, 800.0, 600.0)); // a normal window
        assert!(counts(0.0, 1.0, 1470.0, 956.0)); // a full-screen app
        assert!(counts(101.0, 1.0, 200.0, 300.0)); // an open menu
    }
}
