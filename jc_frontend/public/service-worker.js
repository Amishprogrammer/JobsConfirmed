// Listen for push events
self.addEventListener("push", function (event) {
  if (!event.data) {
    console.warn("Push event but no data");
    return;
  }

  const data = event.data.json(); // Expect JSON from backend: { title, body, icon, url }
  const options = {
    body: data.body || "You have a new notification",
    icon: data.icon || "/logo192.png",
    badge: data.badge || "/favicon.ico",
    data: {
      url: data.url || "/", // URL to open when notification is clicked
    },
  };

  event.waitUntil(self.registration.showNotification(data.title || "Notification", options));
});

// Handle notification click
self.addEventListener("notificationclick", function (event) {
  event.notification.close();

  event.waitUntil(
    clients.matchAll({ type: "window", includeUncontrolled: true }).then((clientList) => {
      // If any window/tab is already open, focus it
      for (const client of clientList) {
        if (client.url === event.notification.data.url && "focus" in client) {
          return client.focus();
        }
      }
      // Otherwise open a new tab/window
      if (clients.openWindow) {
        return clients.openWindow(event.notification.data.url);
      }
    })
  );
});
