// Extract Vision person segmentation alpha masks (single-channel L8 PNG) and
// measure per-frame head-top p5 coordinates for behind-person headline layout.
//
// Why single-channel L8 alpha + FFmpeg alphamerge (Bug #2 fix):
//   AVAssetImageGenerator outputs color-managed sRGB RGB, which is ~6.5 gray
//   levels brighter than original BT.709 YUV footage and causes a visible
//   brightness flash when entering/exiting the matte window. Exporting pure
//   8-bit alpha masks and merging them onto original BT.709 YUV via FFmpeg
//   `alphamerge` reduces the jump to ~0.33 gray levels (imperceptible).
//
// Compile:
//   swiftc -O person_matte.swift -o /tmp/person_matte
//
// Usage:
//   person_matte <input.mp4> <out_dir> <start_s> <duration_s> [options]
//
// Options:
//   --fps <float>               Frame rate to sample (default: 30.0)
//   --mode <alpha|rgba>         Output PNG mode (default: alpha = L8 grayscale)
//   --head-metrics <path>       Write head-top p5 & headline fit JSON
//                               (default: <out_dir>/head_metrics.json)
//   --no-head-metrics           Skip head-top measurement JSON
//   --max-cover <float>         Target max head intrusion into glyph height,
//                               typically 0.16..0.30 (default: 0.16)
//   --percentile <float>        Head-top percentile across frames (default: 5.0)
//   --top-margin <int>          Headline top ink margin in px (default: 56)
//   --max-width-ratio <float>   Max headline width / frame width (default: 0.88)
//   --char-count <int>          Approx CJK char count for width cap (default: 6)
//   --scan-x-ratio <a,b>        Horizontal scan band as width ratios (default: 0.25,0.75)
//   --min-width <int>           Min foreground px per row to count as head (default: 24)
//   --min-run <int>             Consecutive valid rows to reject stray hair (default: 8)
//   --alpha-thresh <int>        Alpha threshold 0..255 for head scan (default: 128)
//
// Standard BT.709 VP9 Alpha WebM pipeline (replace start_frame/end_frame):
//   # Example: start=4.5s, duration=5.0s, fps=30 -> frames 135..285 (150 frames)
//   ffmpeg -y -i input.mp4 -framerate 30 -i out_alpha/%06d.png \
//     -filter_complex "[0:v]trim=start_frame=135:end_frame=285,setpts=PTS-STARTPTS,format=yuv420p[rgb];[1:v]format=gray[a];[rgb][a]alphamerge,format=yuva420p[out]" \
//     -map "[out]" -c:v libvpx-vp9 -pix_fmt yuva420p -crf 18 -b:v 0 -auto-alt-ref 0 \
//     -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv \
//     matte.webm

import Foundation
import AVFoundation
import Vision
import CoreImage
import CoreGraphics

enum MatteMode: String {
    case alpha
    case rgba
}

enum MatteError: Error, CustomStringConvertible {
    case invalidArguments(String)
    case missingMask
    case bitmapCreationFailed

    var description: String {
        switch self {
        case .invalidArguments(let msg): return "Invalid arguments: \(msg)"
        case .missingMask: return "Vision returned no person segmentation mask"
        case .bitmapCreationFailed: return "Failed to create grayscale bitmap for head measurement"
        }
    }
}

struct Options {
    let inputPath: String
    let outputDir: String
    let startSeconds: Double
    let durationSeconds: Double
    var fps: Double = 30.0
    var mode: MatteMode = .alpha
    var headMetricsPath: String? = nil
    var skipHeadMetrics: Bool = false
    var maxCover: Double = 0.16
    var percentile: Double = 5.0
    var topMargin: Int = 56
    var maxWidthRatio: Double = 0.88
    var charCount: Int = 6
    var scanXStartRatio: Double = 0.25
    var scanXEndRatio: Double = 0.75
    var minWidth: Int = 24
    var minRun: Int = 8
    var alphaThresh: UInt8 = 128
}

func printUsage() {
    let text = """
    Usage: person_matte <input.mp4> <out_dir> <start_s> <duration_s> [options]

    Options:
      --fps <float>               Sampling FPS (default: 30.0)
      --mode <alpha|rgba>         alpha = single-channel L8 PNG (default, for FFmpeg alphamerge)
                                  rgba  = legacy sRGB RGBA PNG (not recommended for BT.709 overlay)
      --head-metrics <path>       Output JSON path (default: <out_dir>/head_metrics.json)
      --no-head-metrics           Disable head-top p5 measurement
      --max-cover <float>         Max head occlusion ratio of glyph height, 0.05..0.50 (default: 0.16)
      --percentile <float>        Head-top percentile across frames (default: 5.0)
      --top-margin <int>          Top margin in px (default: 56)
      --max-width-ratio <float>   Max headline width / frame width (default: 0.88)
      --char-count <int>          Headline char count estimate for width cap (default: 6)
      --scan-x-ratio <a,b>        Horizontal scan band ratio, e.g. 0.25,0.75
      --min-width <int>           Min foreground width per row in px (default: 24)
      --min-run <int>             Consecutive valid rows to reject stray hair (default: 8)
      --alpha-thresh <int>        Alpha threshold 0..255 (default: 128)
      -h, --help                  Show this help
    """
    FileHandle.standardError.write(Data((text + "\n").utf8))
}

func parseOptions(_ args: [String]) throws -> Options {
    if args.contains("-h") || args.contains("--help") {
        printUsage()
        exit(0)
    }
    var positional: [String] = []
    var i = 1
    var fps = 30.0
    var mode = MatteMode.alpha
    var headMetricsPath: String? = nil
    var skipHeadMetrics = false
    var maxCover = 0.16
    var percentile = 5.0
    var topMargin = 56
    var maxWidthRatio = 0.88
    var charCount = 6
    var scanXStartRatio = 0.25
    var scanXEndRatio = 0.75
    var minWidth = 24
    var minRun = 8
    var alphaThresh: UInt8 = 128

    func nextValue(_ flag: String) throws -> String {
        i += 1
        guard i < args.count else { throw MatteError.invalidArguments("Missing value for \(flag)") }
        return args[i]
    }

    while i < args.count {
        let a = args[i]
        switch a {
        case "--fps":
            guard let v = Double(try nextValue(a)), v > 0 else {
                throw MatteError.invalidArguments("--fps must be > 0")
            }
            fps = v
        case "--mode":
            let raw = try nextValue(a)
            guard let m = MatteMode(rawValue: raw) else {
                throw MatteError.invalidArguments("--mode must be 'alpha' or 'rgba'")
            }
            mode = m
        case "--head-metrics":
            headMetricsPath = try nextValue(a)
        case "--no-head-metrics":
            skipHeadMetrics = true
        case "--max-cover":
            guard let v = Double(try nextValue(a)), v >= 0.0, v < 0.8 else {
                throw MatteError.invalidArguments("--max-cover must be in [0.0, 0.8)")
            }
            maxCover = v
        case "--percentile":
            guard let v = Double(try nextValue(a)), v >= 0.0, v <= 100.0 else {
                throw MatteError.invalidArguments("--percentile must be in [0, 100]")
            }
            percentile = v
        case "--top-margin":
            guard let v = Int(try nextValue(a)), v >= 0 else {
                throw MatteError.invalidArguments("--top-margin must be >= 0")
            }
            topMargin = v
        case "--max-width-ratio":
            guard let v = Double(try nextValue(a)), v > 0.1, v <= 1.0 else {
                throw MatteError.invalidArguments("--max-width-ratio must be in (0.1, 1.0]")
            }
            maxWidthRatio = v
        case "--char-count":
            guard let v = Int(try nextValue(a)), v >= 1 else {
                throw MatteError.invalidArguments("--char-count must be >= 1")
            }
            charCount = v
        case "--scan-x-ratio":
            let parts = (try nextValue(a)).split(separator: ",")
            guard parts.count == 2,
                  let r0 = Double(parts[0]), let r1 = Double(parts[1]),
                  r0 >= 0.0, r1 <= 1.0, r0 < r1 else {
                throw MatteError.invalidArguments("--scan-x-ratio expects 'a,b' with 0 <= a < b <= 1")
            }
            scanXStartRatio = r0
            scanXEndRatio = r1
        case "--min-width":
            guard let v = Int(try nextValue(a)), v >= 1 else {
                throw MatteError.invalidArguments("--min-width must be >= 1")
            }
            minWidth = v
        case "--min-run":
            guard let v = Int(try nextValue(a)), v >= 1 else {
                throw MatteError.invalidArguments("--min-run must be >= 1")
            }
            minRun = v
        case "--alpha-thresh":
            guard let v = Int(try nextValue(a)), v >= 0, v <= 255 else {
                throw MatteError.invalidArguments("--alpha-thresh must be in 0..255")
            }
            alphaThresh = UInt8(v)
        default:
            if a.hasPrefix("-") {
                throw MatteError.invalidArguments("Unknown option \(a)")
            }
            positional.append(a)
        }
        i += 1
    }

    guard positional.count == 4,
          let start = Double(positional[2]),
          let duration = Double(positional[3]),
          start >= 0, duration > 0 else {
        throw MatteError.invalidArguments("Expected <input.mp4> <out_dir> <start_s> <duration_s>")
    }

    var opts = Options(
        inputPath: positional[0],
        outputDir: positional[1],
        startSeconds: start,
        durationSeconds: duration
    )
    opts.fps = fps
    opts.mode = mode
    opts.headMetricsPath = headMetricsPath
    opts.skipHeadMetrics = skipHeadMetrics
    opts.maxCover = maxCover
    opts.percentile = percentile
    opts.topMargin = topMargin
    opts.maxWidthRatio = maxWidthRatio
    opts.charCount = charCount
    opts.scanXStartRatio = scanXStartRatio
    opts.scanXEndRatio = scanXEndRatio
    opts.minWidth = minWidth
    opts.minRun = minRun
    opts.alphaThresh = alphaThresh
    return opts
}

/// Find the first top-down row that begins `minRun` consecutive rows having at least
/// `minWidth` foreground pixels inside `[x0, x1)`. Stray hair strands and isolated
/// noise pixels are ignored.
func measureHeadTop(
    cgMask: CGImage,
    x0: Int,
    x1: Int,
    minWidth: Int,
    minRun: Int,
    thresh: UInt8
) throws -> Int? {
    let width = cgMask.width
    let height = cgMask.height
    var bytes = [UInt8](repeating: 0, count: width * height)
    let graySpace = CGColorSpaceCreateDeviceGray()
    guard let ctx = CGContext(
        data: &bytes,
        width: width,
        height: height,
        bitsPerComponent: 8,
        bytesPerRow: width,
        space: graySpace,
        bitmapInfo: CGImageAlphaInfo.none.rawValue
    ) else {
        throw MatteError.bitmapCreationFailed
    }
    ctx.interpolationQuality = .none
    // CGContext draws CGImage right-side up into top-down memory rows (row 0 = top).
    ctx.draw(cgMask, in: CGRect(x: 0, y: 0, width: width, height: height))

    let clampedX0 = max(0, min(width, x0))
    let clampedX1 = max(clampedX0, min(width, x1))
    var run = 0
    for y in 0..<height {
        let rowStart = y * width
        var fgCount = 0
        for x in clampedX0..<clampedX1 {
            if bytes[rowStart + x] >= thresh {
                fgCount += 1
            }
        }
        if fgCount >= minWidth {
            run += 1
            if run >= minRun {
                return y - minRun + 1
            }
        } else {
            run = 0
        }
    }
    return nil
}

func computePercentile(_ sortedValues: [Int], _ p: Double) -> Double {
    guard !sortedValues.isEmpty else { return 0.0 }
    if sortedValues.count == 1 { return Double(sortedValues[0]) }
    let clamped = max(0.0, min(100.0, p))
    let pos = (clamped / 100.0) * Double(sortedValues.count - 1)
    let lo = Int(floor(pos))
    let hi = Int(ceil(pos))
    if lo == hi { return Double(sortedValues[lo]) }
    let frac = pos - Double(lo)
    return Double(sortedValues[lo]) * (1.0 - frac) + Double(sortedValues[hi]) * frac
}

func recommendHeadline(
    headTopP5: Double,
    frameWidth: Int,
    topMargin: Int,
    maxCover: Double,
    maxWidthRatio: Double,
    charCount: Int,
    inkHeightRatio: Double = 0.96
) -> [String: Any] {
    let available = max(16.0, headTopP5 - Double(topMargin))
    let byHead = available / (inkHeightRatio * max(0.2, 1.0 - maxCover))
    let byWidth = (Double(frameWidth) * maxWidthRatio) / Double(max(1, charCount))
    let fontSize = max(24, Int(floor(min(byHead, byWidth))))
    let estInkHeight = Double(fontSize) * inkHeightRatio
    let inkBottom = Double(topMargin) + estInkHeight
    let actualCover = max(0.0, (inkBottom - headTopP5) / max(1.0, estInkHeight))
    return [
        "max_cover": maxCover,
        "font_size_px": fontSize,
        "top_px": topMargin,
        "estimated_ink_height_px": (estInkHeight * 10).rounded() / 10,
        "estimated_ink_bottom_px": (inkBottom * 10).rounded() / 10,
        "vertical_cover_at_p5": (actualCover * 10000).rounded() / 10000,
        "limited_by": byHead <= byWidth ? "head" : "width",
    ]
}

func extract(_ opts: Options) throws {
    let asset = AVURLAsset(url: URL(fileURLWithPath: opts.inputPath))
    let generator = AVAssetImageGenerator(asset: asset)
    generator.appliesPreferredTrackTransform = true
    generator.requestedTimeToleranceBefore = .zero
    generator.requestedTimeToleranceAfter = .zero

    let context = CIContext()
    let graySpace = CGColorSpaceCreateDeviceGray()
    let srgbSpace = CGColorSpace(name: CGColorSpace.sRGB)!
    let request = VNGeneratePersonSegmentationRequest()
    request.qualityLevel = .accurate
    request.outputPixelFormat = kCVPixelFormatType_OneComponent8

    let folder = URL(fileURLWithPath: opts.outputDir, isDirectory: true)
    try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)

    let frameCount = Int(ceil(opts.durationSeconds * opts.fps))
    let startFrame = Int(round(opts.startSeconds * opts.fps))
    var frameWidth = 0
    var frameHeight = 0
    var perFrame: [[String: Any]] = []
    var validTops: [Int] = []

    for frame in 0..<frameCount {
        try autoreleasepool {
            let t = opts.startSeconds + Double(frame) / opts.fps
            let time = CMTime(seconds: t, preferredTimescale: 60000)
            let image = try generator.copyCGImage(at: time, actualTime: nil)
            try VNImageRequestHandler(cgImage: image).perform([request])
            guard let buffer = request.results?.first?.pixelBuffer else {
                throw MatteError.missingMask
            }
            let input = CIImage(cgImage: image)
            let mask = CIImage(cvPixelBuffer: buffer)
            let scaledMask = mask.transformed(by: CGAffineTransform(
                scaleX: input.extent.width / mask.extent.width,
                y: input.extent.height / mask.extent.height
            )).cropped(to: input.extent)

            frameWidth = Int(input.extent.width)
            frameHeight = Int(input.extent.height)
            let output = folder.appendingPathComponent(String(format: "%06d.png", frame))

            switch opts.mode {
            case .alpha:
                try context.writePNGRepresentation(
                    of: scaledMask,
                    to: output,
                    format: .L8,
                    colorSpace: graySpace
                )
            case .rgba:
                let clear = CIImage(color: .clear).cropped(to: input.extent)
                let matte = input.applyingFilter("CIBlendWithMask", parameters: [
                    kCIInputMaskImageKey: scaledMask,
                    kCIInputBackgroundImageKey: clear,
                ])
                try context.writePNGRepresentation(
                    of: matte,
                    to: output,
                    format: .RGBA8,
                    colorSpace: srgbSpace
                )
            }

            if !opts.skipHeadMetrics {
                guard let cgMask = context.createCGImage(
                    scaledMask,
                    from: input.extent,
                    format: .L8,
                    colorSpace: graySpace
                ) else {
                    throw MatteError.bitmapCreationFailed
                }
                let x0 = Int(Double(frameWidth) * opts.scanXStartRatio)
                let x1 = Int(Double(frameWidth) * opts.scanXEndRatio)
                let top = try measureHeadTop(
                    cgMask: cgMask,
                    x0: x0,
                    x1: x1,
                    minWidth: opts.minWidth,
                    minRun: opts.minRun,
                    thresh: opts.alphaThresh
                )
                if let top = top {
                    validTops.append(top)
                }
                perFrame.append([
                    "frame": frame,
                    "t": (t * 1000).rounded() / 1000,
                    "head_top_px": top.map { $0 as Any } ?? NSNull(),
                ])
            }
        }
    }

    let endFrame = startFrame + frameCount
    let alphamergeCmd =
        "ffmpeg -y -i \"\(opts.inputPath)\" -framerate \(opts.fps) -i \"\(opts.outputDir)/%06d.png\" " +
        "-filter_complex \"[0:v]trim=start_frame=\(startFrame):end_frame=\(endFrame),setpts=PTS-STARTPTS,format=yuv420p[rgb];" +
        "[1:v]format=gray[a];[rgb][a]alphamerge,format=yuva420p[out]\" " +
        "-map \"[out]\" -c:v libvpx-vp9 -pix_fmt yuva420p -crf 18 -b:v 0 -auto-alt-ref 0 " +
        "-color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv matte.webm"

    if !opts.skipHeadMetrics {
        let sorted = validTops.sorted()
        let p5 = computePercentile(sorted, opts.percentile)
        let median = computePercentile(sorted, 50.0)
        let x0 = Int(Double(frameWidth) * opts.scanXStartRatio)
        let x1 = Int(Double(frameWidth) * opts.scanXEndRatio)

        var presets: [[String: Any]] = []
        for ratio in [0.16, 0.22, 0.30] {
            presets.append(recommendHeadline(
                headTopP5: p5,
                frameWidth: frameWidth,
                topMargin: opts.topMargin,
                maxCover: ratio,
                maxWidthRatio: opts.maxWidthRatio,
                charCount: opts.charCount
            ))
        }

        let metrics: [String: Any] = [
            "source": URL(fileURLWithPath: opts.inputPath).path,
            "output_dir": folder.path,
            "mode": opts.mode.rawValue,
            "size": [frameWidth, frameHeight],
            "fps": opts.fps,
            "frames": frameCount,
            "frame_range": [startFrame, endFrame],
            "window_s": [opts.startSeconds, opts.startSeconds + Double(frameCount) / opts.fps],
            "scan_band_x": [x0, x1],
            "min_width_px": opts.minWidth,
            "min_run_rows": opts.minRun,
            "head_top_px": sorted.isEmpty ? [:] : [
                "min": sorted.first!,
                "p5": (p5 * 10).rounded() / 10,
                "median": (median * 10).rounded() / 10,
                "max": sorted.last!,
                "percentile": opts.percentile,
                "valid_frames": sorted.count,
            ],
            "recommend": sorted.isEmpty ? [:] : recommendHeadline(
                headTopP5: p5,
                frameWidth: frameWidth,
                topMargin: opts.topMargin,
                maxCover: opts.maxCover,
                maxWidthRatio: opts.maxWidthRatio,
                charCount: opts.charCount
            ),
            "cover_presets": sorted.isEmpty ? [] : presets,
            "alphamerge_command": alphamergeCmd,
            "per_frame": perFrame,
        ]

        let metricsURL = URL(fileURLWithPath: opts.headMetricsPath ?? folder.appendingPathComponent("head_metrics.json").path)
        let data = try JSONSerialization.data(withJSONObject: metrics, options: [.prettyPrinted, .sortedKeys])
        try data.write(to: metricsURL)
    }

    let summary = "Extracted \(frameCount) \(opts.mode.rawValue) frames (\(frameWidth)x\(frameHeight) @ \(opts.fps)fps) -> \(folder.path)\n"
    FileHandle.standardError.write(Data(summary.utf8))
    if opts.mode == .alpha {
        FileHandle.standardError.write(Data("Next (BT.709 color-accurate VP9 Alpha WebM):\n  \(alphamergeCmd)\n".utf8))
    }
}

do {
    let opts = try parseOptions(CommandLine.arguments)
    try extract(opts)
} catch {
    FileHandle.standardError.write(Data("Error: \(error)\n".utf8))
    exit(2)
}
