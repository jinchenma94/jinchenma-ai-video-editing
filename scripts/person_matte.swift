// Print the alpha frames of a scene from the approved clean edit as RGBA PNGs.
import Foundation
import AVFoundation
import Vision
import CoreImage

enum MatteError: Error { case invalidArguments, missingMask }

func extract() throws {
    let args = CommandLine.arguments
    guard args.count == 5, let start = Double(args[3]), let duration = Double(args[4]),
          start >= 0, duration > 0 else { throw MatteError.invalidArguments }
    let generator = AVAssetImageGenerator(asset: AVURLAsset(url: URL(fileURLWithPath: args[1])))
    generator.appliesPreferredTrackTransform = true
    generator.requestedTimeToleranceBefore = .zero
    generator.requestedTimeToleranceAfter = .zero
    let context = CIContext()
    let request = VNGeneratePersonSegmentationRequest()
    request.qualityLevel = .accurate
    request.outputPixelFormat = kCVPixelFormatType_OneComponent8
    let folder = URL(fileURLWithPath: args[2], isDirectory: true)
    try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
    for frame in 0..<Int(ceil(duration * 30)) {
        try autoreleasepool {
            let time = CMTime(seconds: start + Double(frame)/30, preferredTimescale: 60000)
            let image = try generator.copyCGImage(at: time, actualTime: nil)
            try VNImageRequestHandler(cgImage: image).perform([request])
            guard let buffer = request.results?.first?.pixelBuffer else { throw MatteError.missingMask }
            let input = CIImage(cgImage: image)
            let mask = CIImage(cvPixelBuffer: buffer)
            let scaled = mask.transformed(by: CGAffineTransform(
                scaleX: input.extent.width/mask.extent.width, y: input.extent.height/mask.extent.height))
            let clear = CIImage(color: .clear).cropped(to: input.extent)
            let matte = input.applyingFilter("CIBlendWithMask", parameters: [
                kCIInputMaskImageKey: scaled, kCIInputBackgroundImageKey: clear])
            let output = folder.appendingPathComponent(String(format: "%06d.png", frame))
            try context.writePNGRepresentation(of: matte, to: output, format: .RGBA8,
                                                colorSpace: CGColorSpace(name: CGColorSpace.sRGB)!)
        }
    }
}
try extract()
