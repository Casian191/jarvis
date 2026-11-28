import AppIntents

/// Siri / Kurzbefehle: „Hey Siri, JARVIS fragen“ öffnet die App direkt im Sprachmodus.
/// (iOS erlaubt Apps kein eigenes, dauerhaft lauschendes Wake Word – dafür ist Siri da.)
struct AskJarvisIntent: AppIntent {
    static var title: LocalizedStringResource = "JARVIS fragen"
    static var description = IntentDescription("Öffnet JARVIS und startet sofort das Sprachgespräch.")
    static var openAppWhenRun = true

    @MainActor
    func perform() async throws -> some IntentResult {
        UserDefaults.standard.set(true, forKey: "jarvis.pendingVoice")
        NotificationCenter.default.post(name: .jarvisVoice, object: nil)
        return .result()
    }
}

struct JarvisShortcuts: AppShortcutsProvider {
    static var appShortcuts: [AppShortcut] {
        AppShortcut(intent: AskJarvisIntent(),
                    phrases: ["\(.applicationName) fragen", "Frage \(.applicationName)", "Mit \(.applicationName) sprechen"],
                    shortTitle: "JARVIS fragen",
                    systemImageName: "waveform.circle")
    }
}

extension Notification.Name {
    static let jarvisVoice = Notification.Name("jarvis.voice")
}
