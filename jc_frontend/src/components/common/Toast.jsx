import React, { useCallback, useMemo, useState } from "react";
import { Toast, ToastContainer } from "react-bootstrap";
import { ToastContext } from "./toastContext";

const VARIANT_TITLES = {
  success: "Success",
  danger: "Error",
  info: "Notice",
  warning: "Heads up",
};

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([]);

  const remove = useCallback((id) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const show = useCallback((message, variant = "info") => {
    const id =
      typeof crypto !== "undefined" && crypto.randomUUID
        ? crypto.randomUUID()
        : `${Date.now()}-${Math.random()}`;
    setToasts((prev) => [...prev, { id, message, variant }]);
  }, []);

  const value = useMemo(() => ({ show }), [show]);

  return (
    <ToastContext.Provider value={value}>
      {children}
      <ToastContainer
        position="top-end"
        className="p-3"
        style={{ zIndex: 1080, position: "fixed" }}
      >
        {toasts.map((t) => (
          <Toast
            key={t.id}
            onClose={() => remove(t.id)}
            show
            delay={4000}
            autohide
            bg={t.variant}
            className="text-white shadow"
          >
            <Toast.Header closeButton closeVariant="white" className="text-dark">
              <strong className="me-auto">
                {VARIANT_TITLES[t.variant] || "Notice"}
              </strong>
            </Toast.Header>
            <Toast.Body>{t.message}</Toast.Body>
          </Toast>
        ))}
      </ToastContainer>
    </ToastContext.Provider>
  );
}

