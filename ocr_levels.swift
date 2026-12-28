import Foundation
import Vision
import AppKit

// Usage: ocr_levels img1.png img2.png ...
// Outputs one JSON object per line: {"path": ..., "text": ...}
let args = Array(CommandLine.arguments.dropFirst())
var results: [[String: String]] = []

for path in args {
    let url = URL(fileURLWithPath: path)
    guard let img = NSImage(contentsOf: url),
          let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
        results.append(["path": path, "text": ""])
        continue
    }
    var lines: [String] = []
    let req = VNRecognizeTextRequest { req, _ in
        if let obs = req.results as? [VNRecognizedTextObservation] {
            for o in obs {
                if let top = o.topCandidates(1).first {
                    lines.append(top.string)
                }
            }
        }
    }
    req.recognitionLevel = .accurate
    req.usesLanguageCorrection = false
    let handler = VNImageRequestHandler(cgImage: cg, options: [:])
    try? handler.perform([req])
    results.append(["path": path, "text": lines.joined(separator: " ")])
}

if let data = try? JSONSerialization.data(withJSONObject: results),
   let str = String(data: data, encoding: .utf8) {
    print(str)
}
