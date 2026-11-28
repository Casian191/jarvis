import SwiftUI

struct ContentView: View {
    @EnvironmentObject var settings: ServerSettings
    @State private var showSetup = false

    var body: some View {
        ZStack(alignment: .topTrailing) {
            Color(red: 5/255, green: 15/255, blue: 36/255).ignoresSafeArea()
            if let url = settings.serverURL {
                JarvisWebView(server: url, voiceRequest: settings.voiceRequest)
                    .ignoresSafeArea(edges: .bottom)
                Button { showSetup = true } label: {
                    Image(systemName: "gearshape").font(.system(size: 15)).padding(10)
                        .foregroundColor(Color(red: 0.62, green: 0.82, blue: 1)).opacity(0.7)
                }
                .accessibilityLabel("Server-Adresse ändern")
            } else {
                SetupView()
            }
        }
        .sheet(isPresented: $showSetup) { SetupView(showCancel: true) }
    }
}

struct SetupView: View {
    @EnvironmentObject var settings: ServerSettings
    @Environment(\.dismiss) private var dismiss
    var showCancel = false
    @State private var address = ""
    @State private var error: String?

    var body: some View {
        VStack(alignment: .leading, spacing: 16) {
            Text("J.A.R.V.I.S.").font(.system(size: 34, weight: .light, design: .monospaced))
                .foregroundColor(Color(red: 0.62, green: 0.82, blue: 1))
            Text("Adresse Ihres JARVIS-Servers eingeben. Danach in JARVIS unter Einstellungen → Geräte koppeln den Code vom PC-Dashboard eintragen.")
                .font(.callout).foregroundColor(.secondary)
            TextField("https://jarvis.example.de", text: $address)
                .textInputAutocapitalization(.never).autocorrectionDisabled().keyboardType(.URL)
                .padding(12).background(Color.white.opacity(0.06)).cornerRadius(8)
            if let error { Text(error).font(.footnote).foregroundColor(.orange) }
            HStack {
                if showCancel { Button("Abbrechen") { dismiss() } }
                Spacer()
                Button("Verbinden") {
                    error = settings.save(address)
                    if error == nil { dismiss() }
                }.buttonStyle(.borderedProminent)
            }
            Spacer()
        }
        .padding(24)
        .onAppear { address = settings.serverURL?.absoluteString ?? "" }
    }
}
