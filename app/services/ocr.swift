import Foundation
import Vision
import AppKit

// Check arguments
guard CommandLine.arguments.count > 1 else {
    print("Usage: swift ocr.swift <image-path>")
    exit(1)
}

let imagePath = CommandLine.arguments[1]
let imageUrl = URL(fileURLWithPath: imagePath)

guard let image = NSImage(contentsOf: imageUrl) else {
    print("Error: Could not load image at \(imagePath)")
    exit(1)
}

guard let cgImage = image.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
    print("Error: Could not get CGImage from NSImage")
    exit(1)
}

let requestHandler = VNImageRequestHandler(cgImage: cgImage, options: [:])
let request = VNRecognizeTextRequest { (request, error) in
    if let error = error {
        print("Vision OCR Error: \(error.localizedDescription)")
        return
    }
    
    guard let observations = request.results as? [VNRecognizedTextObservation] else {
        return
    }
    
    var ocrText = ""
    for observation in observations {
        guard let topCandidate = observation.topCandidates(1).first else { continue }
        ocrText += topCandidate.string + "\n"
    }
    print(ocrText)
}

request.recognitionLevel = .accurate

do {
    try requestHandler.perform([request])
} catch {
    print("Error performing VNRecognizeTextRequest: \(error)")
    exit(1)
}
