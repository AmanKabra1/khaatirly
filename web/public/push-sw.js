// Shows a notification sent by the server, also when the app is closed.
self.addEventListener("push", (event) => {
  const data = event.data ? event.data.json() : { title: "Khaatirly" };
  event.waitUntil(
    self.clients.matchAll({ type: "window", includeUncontrolled: true }).then((open) => {
      // An open screen plays its own sound, so stay quiet there.
      const watching = open.some((client) => client.visibilityState === "visible");
      return self.registration.showNotification(data.title, {
        body: data.body,
        tag: data.tag,
        renotify: true,
        icon: "/icon-192.png",
        badge: "/icon-192.png",
        data: { url: data.url || "/" },
        silent: watching,
        ...(!watching && { vibrate: data.vibrate, requireInteraction: data.tag !== "test" }),
      });
    }),
  );
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const url = new URL(event.notification.data.url, self.location.origin).href;
  event.waitUntil(
    self.clients.matchAll({ type: "window" }).then((open) => {
      const same = open.find((client) => client.url === url);
      return same ? same.focus() : self.clients.openWindow(url);
    }),
  );
});
