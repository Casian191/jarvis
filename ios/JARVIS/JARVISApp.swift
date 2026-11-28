import SwiftUI

@main
struct JARVISApp: App {
    @StateObject private var settings = ServerSettings()

    var body: some Scene {
        WindowGroup {
            ContentView()
                .environmentObject(settings)
                .preferredColorScheme(.dark)
                .onOpenURL { url in
                    // jarvis://sprechen startet sofort den Sprachmodus (auch aus Kurzbefehlen).
                    if url.scheme == "jarvis" { settings.requestVoice() }
                }
        }
    }
}

/// Speichert die Adresse des eigenen JARVIS-Servers (nur HTTPS).
final class ServerSettings: ObservableObject {
    @Published var serverURL: URL?
    @Published var voiceRequest = 0
    private let key = "jarvis.server"

    init() {
        if let text = UserDefaults.standard.string(forKey: key) { serverURL = URL(string: text) }
        if UserDefaults.standard.bool(forKey: "jarvis.pendingVoice") {
            UserDefaults.standard.set(false, forKey: "jarvis.pendingVoice")
            voiceRequest = 1
        }
        // Siri-Kurzbefehl, während die App schon läuft.
        NotificationCenter.default.addObserver(forName: .jarvisVoice, object: nil, queue: .main) { [weak self] _ in
            UserDefaults.standard.set(false, forKey: "jarvis.pendingVoice")
            self?.requestVoice()
        }
    }

    /// Prüft und speichert die Adresse. Liefert eine Fehlermeldung oder nil.
    func save(_ text: String) -> String? {
        var value = text.trimmingCharacters(in: .whitespacesAndNewlines)
        if !value.contains("://") { value = "https://" + value }
        guard let url = URL(string: value), url.scheme == "https", let host = url.host, !host.isEmpty else {
            return "Bitte eine HTTPS-Adresse eingeben, z. B. https://jarvis.example.de"
        }
        var parts = URLComponents()
        parts.scheme = "https"; parts.host = host; parts.port = url.port
        guard let clean = parts.url else { return "Ungültige Adresse." }
        UserDefaults.standard.set(clean.absoluteString, forKey: key)
        serverURL = clean
        return nil
    }

    func reset() {
        UserDefaults.standard.removeObject(forKey: key)
        serverURL = nil
    }

    func requestVoice() { voiceRequest += 1 }
}
