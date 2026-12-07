// swiftc -parse-as-library -framework FoundationModels -o /tmp/rl001-apple evals/rl-001/capture/apple_on_device.swift
import Foundation
import FoundationModels

@main
struct AppleCapture {
    static func main() async {
        guard CommandLine.arguments.count == 4 else {
            fputs("usage: apple_on_device prompt.txt notes.json outdir\n", stderr)
            exit(2)
        }
        let promptURL = URL(fileURLWithPath: CommandLine.arguments[1])
        let notesURL = URL(fileURLWithPath: CommandLine.arguments[2])
        let outURL = URL(fileURLWithPath: CommandLine.arguments[3], isDirectory: true)
        let model = SystemLanguageModel.default
        try? FileManager.default.createDirectory(at: outURL, withIntermediateDirectories: true)
        let identity = ModelIdentity(model)
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
        if let data = try? encoder.encode(identity) {
            try? data.write(to: outURL.appendingPathComponent("identity.json"))
        }
        if !model.isAvailable {
            let message = "unavailable \(model.availability)\n"
            try? message.write(to: outURL.appendingPathComponent("availability.txt"), atomically: true, encoding: .utf8)
            print(message, terminator: "")
            exit(1)
        }
        let prompt = (try? String(contentsOf: promptURL, encoding: .utf8)) ?? ""
        let notes = (try? JSONDecoder().decode([Note].self, from: Data(contentsOf: notesURL))) ?? []
        for note in notes {
            print("\(note.id) …")
            let started = ContinuousClock.now
            let session = LanguageModelSession(model: model, instructions: prompt)
            do {
                let response = try await session.respond(to: "Note:\n\(note.text)")
                let elapsed = started.duration(to: .now)
                let body = response.content
                try body.write(to: outURL.appendingPathComponent("\(note.id).txt"), atomically: true, encoding: .utf8)
                print("\(note.id) \(elapsed)")
            } catch {
                let message = "ERROR: \(error)\n"
                try? message.write(to: outURL.appendingPathComponent("\(note.id).txt"), atomically: true, encoding: .utf8)
                print("\(note.id) error \(error)")
            }
        }
    }
}

struct Note: Decodable {
    let id: String
    let text: String
}

struct ModelIdentity: Encodable {
    var available: Bool
    var availability: String
    var variant: String?
    var variantCore3: Bool?
    var variantCoreAdvanced3: Bool?
    var contextSize: Int?

    enum CodingKeys: String, CodingKey {
        case available, availability, variant
        case variantCore3 = "variant_core3"
        case variantCoreAdvanced3 = "variant_core_advanced3"
        case contextSize = "context_size"
    }

    init(_ model: SystemLanguageModel) {
        available = model.isAvailable
        availability = String(describing: model.availability)
        guard model.isAvailable else { return }
        variant = model.variant.displayName
        variantCore3 = model.variant == .core3
        variantCoreAdvanced3 = model.variant == .coreAdvanced3
        contextSize = model.contextSize
    }
}
