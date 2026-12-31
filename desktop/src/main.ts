import { getCurrentWindow } from "@tauri-apps/api/window";

// Dragging the cat moves her whole window.
document.querySelector("#cat")?.addEventListener("mousedown", (event) => {
  if ((event as MouseEvent).button === 0) {
    void getCurrentWindow().startDragging();
  }
});
