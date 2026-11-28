// JARVIS Service Worker: macht die Seite installierbar. Es wird bewusst NICHTS zwischengespeichert,
// damit Zugangscodes, Antworten und Gedächtnis nie im Offline-Speicher landen.
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', event => event.waitUntil(self.clients.claim()));
self.addEventListener('fetch', event => {
  if (event.request.mode !== 'navigate') return;
  event.respondWith(fetch(event.request).catch(() => new Response(
    '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><body style="background:#050f24;color:#cfe6ff;font-family:system-ui;padding:2em">' +
    '<h2>JARVIS ist nicht erreichbar</h2><p>Keine Verbindung zum JARVIS-Server. Internet bzw. Tailscale prüfen und erneut öffnen.</p>',
    {headers: {'Content-Type': 'text/html; charset=utf-8'}})));
});
