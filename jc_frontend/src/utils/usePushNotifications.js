import { useEffect, useState } from "react";
import { apiFetch } from "./APIFetcher";

export function usePushNotifications({ vapidPublicKey, backendUrl, token, email, role }) {
  const [isSubscribed, setIsSubscribed] = useState(false);
  const [subscription, setSubscription] = useState(null);

  useEffect(() => {
    if (!("serviceWorker" in navigator) || !("PushManager" in window)) {
      console.warn("Push notifications are not supported in this browser");
      return;
    }

    const registerPush = async () => {
      try {
        // 1️⃣ Register service worker
        const registration = await navigator.serviceWorker.register("/service-worker.js");
        console.log("Service Worker registered");

        // 2️⃣ Check existing subscription
        const existingSubscription = await registration.pushManager.getSubscription();
        if (existingSubscription) {
          console.log("User is already subscribed");
          setSubscription(existingSubscription);
          setIsSubscribed(true);
          return;
        }

        // 3️⃣ Handle permission
        if (Notification.permission === "denied") {
          alert(
            "You have blocked notifications for this site. " +
              "Please enable them in your browser settings to receive alerts."
          );
          return;
        }

        if (Notification.permission === "default") {
          const permission = await Notification.requestPermission();
          if (permission !== "granted") {
            console.warn("Notification permission denied or dismissed");
            return;
          }
        }

        // 4️⃣ Subscribe user
        const newSubscription = await registration.pushManager.subscribe({
          userVisibleOnly: true,
          applicationServerKey: urlBase64ToUint8Array(vapidPublicKey),
        });

        // 5️⃣ Send subscription to backend
        await apiFetch(`${backendUrl}/api/subscribe-for-notifications`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
            Key: JSON.stringify({ email, role }),
          },
          body: JSON.stringify({ newSubscription, platform: detectPlatform() }),
        });

        console.log("User subscribed and sent to backend");
        setSubscription(newSubscription);
        setIsSubscribed(true);

      } catch (err) {
        console.error("Error during push subscription", err);
      }
    };

    registerPush();
  }, [vapidPublicKey, backendUrl, token, email, role]);

  return { isSubscribed, subscription };
}

// Helper function to convert VAPID key
function urlBase64ToUint8Array(base64String) {
  const padding = "=".repeat((4 - (base64String.length % 4)) % 4);
  const base64 = (base64String + padding).replace(/\-/g, "+").replace(/_/g, "/");
  const rawData = atob(base64);
  return Uint8Array.from([...rawData].map((char) => char.charCodeAt(0)));
}

function detectPlatform() {
  const ua = navigator.userAgent;
  if (/iPhone|iPad|iPod/i.test(ua)) return "ios";
  if (/Android/i.test(ua)) return "android";
  if (/Chrome|Firefox|Edge|Safari/i.test(ua)) return "desktop";
  return "unknown";
}