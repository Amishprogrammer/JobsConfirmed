import { useContext } from "react";
import { ToastContext } from "./toastContext";

export function useToast() {
  const ctx = useContext(ToastContext);
  if (!ctx) {
    return {
      show: () => {
        // Outside provider — silently no-op so components don't crash.
      },
    };
  }
  return ctx;
}
