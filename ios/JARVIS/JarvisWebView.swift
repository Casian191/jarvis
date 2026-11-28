import SwiftUI
import WebKit
import AVFoundation

/// Zeigt die JARVIS-Oberfläche des eigenen Servers. Mikrofon nur für genau diesen Server,
/// fremde Links öffnen sich in Safari.
struct JarvisWebView: UIViewRepresentable {
    let server: URL
    let voiceRequest: Int

    func makeCoordinator() -> Coordinator { Coordinator(server: server) }

    func makeUIView(context: Context) -> WKWebView {
        let config = WKWebViewConfiguration()
        config.allowsInlineMediaPlayback = true
        config.mediaTypesRequiringUserActionForPlayback = []   // JARVIS darf antworten, ohne erneutes Tippen
        config.websiteDataStore = .default()                   // gekoppelter Gerätezugang bleibt gespeichert
        let view = WKWebView(frame: .zero, configuration: config)
        view.isOpaque = false
        view.backgroundColor = UIColor(red: 5/255, green: 15/255, blue: 36/255, alpha: 1)
        view.scrollView.contentInsetAdjustmentBehavior = .never
        view.navigationDelegate = context.coordinator
        view.uiDelegate = context.coordinator
        try? AVAudioSession.sharedInstance().setCategory(.playAndRecord, mode: .voiceChat, options: [.defaultToSpeaker, .allowBluetooth])
        context.coordinator.lastVoice = voiceRequest
        view.load(URLRequest(url: address(voice: voiceRequest > 0)))
        return view
    }

    func updateUIView(_ view: WKWebView, context: Context) {
        if context.coordinator.server != server {
            context.coordinator.server = server
            view.load(URLRequest(url: address(voice: false)))
        } else if voiceRequest != context.coordinator.lastVoice {
            context.coordinator.lastVoice = voiceRequest
            view.load(URLRequest(url: address(voice: true)))
        }
    }

    private func address(voice: Bool) -> URL {
        var parts = URLComponents(url: server, resolvingAgainstBaseURL: false)!
        parts.path = "/"
        parts.queryItems = [URLQueryItem(name: "app", value: "ios")] + (voice ? [URLQueryItem(name: "voice", value: "1")] : [])
        return parts.url!
    }

    final class Coordinator: NSObject, WKNavigationDelegate, WKUIDelegate {
        var server: URL
        var lastVoice = 0
        init(server: URL) { self.server = server }

        private func isOwnServer(_ host: String?) -> Bool {
            host?.lowercased() == server.host?.lowercased()
        }

        func webView(_ webView: WKWebView, decidePolicyFor action: WKNavigationAction,
                     decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
            guard let url = action.request.url else { return decisionHandler(.cancel) }
            if url.scheme == "https" && isOwnServer(url.host) { return decisionHandler(.allow) }
            if url.scheme == "about" || url.scheme == "blob" || url.scheme == "data" { return decisionHandler(.allow) }
            // Kurzbefehl-Links und fremde Seiten außerhalb der App öffnen.
            UIApplication.shared.open(url)
            decisionHandler(.cancel)
        }

        // Mikrofonfreigabe nur für den eigenen JARVIS-Server.
        func webView(_ webView: WKWebView, requestMediaCapturePermissionFor origin: WKSecurityOrigin,
                     initiatedByFrame frame: WKFrameInfo, type: WKMediaCaptureType,
                     decisionHandler: @escaping (WKPermissionDecision) -> Void) {
            decisionHandler(origin.protocol == "https" && isOwnServer(origin.host) && type == .microphone ? .grant : .deny)
        }

        func webView(_ webView: WKWebView, runJavaScriptConfirmPanelWithMessage message: String,
                     initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping (Bool) -> Void) {
            let alert = UIAlertController(title: nil, message: message, preferredStyle: .alert)
            alert.addAction(UIAlertAction(title: "Abbrechen", style: .cancel) { _ in completionHandler(false) })
            alert.addAction(UIAlertAction(title: "OK", style: .default) { _ in completionHandler(true) })
            UIApplication.shared.connectedScenes.compactMap { ($0 as? UIWindowScene)?.keyWindow?.rootViewController }
                .first?.present(alert, animated: true)
        }

        func webView(_ webView: WKWebView, didFail navigation: WKNavigation!, withError error: Error) { showOffline(webView) }
        func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) { showOffline(webView) }

        private func showOffline(_ webView: WKWebView) {
            webView.loadHTMLString("""
            <meta name=viewport content="width=device-width"><body style="background:#050f24;color:#cfe6ff;font-family:-apple-system;padding:2em">
            <h2>JARVIS ist nicht erreichbar</h2><p>Server-Adresse, Internet bzw. Tailscale prüfen. Zum erneuten Versuch App neu öffnen.</p>
            """, baseURL: nil)
        }
    }
}
