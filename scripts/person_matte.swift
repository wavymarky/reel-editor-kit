// Person matte with Apple Vision (macOS built-in, no model download). Better than `hyperframes remove-background`
// (u2net) on busy warm backgrounds, where u2net grabs whole slabs of wall.
//
//   ffmpeg -i clip.mp4 -vf fps=30 frames/%05d.png
//   swiftc -O scripts/person_matte.swift -o work/_bin/person_matte
//   work/_bin/person_matte frames/ masks/        # one gray PNG per frame, same size, 255 = person
import CoreImage
import Foundation
import ImageIO
import UniformTypeIdentifiers
import Vision

let args = CommandLine.arguments
guard args.count >= 3 else { print("usage: person_matte <in-dir> <out-dir>"); exit(1) }
let inDir = URL(fileURLWithPath: args[1]), outDir = URL(fileURLWithPath: args[2])
try? FileManager.default.createDirectory(at: outDir, withIntermediateDirectories: true)
let files = try FileManager.default.contentsOfDirectory(atPath: inDir.path).filter { $0.hasSuffix(".png") }.sorted()
let ctx = CIContext()
let seq = VNSequenceRequestHandler()
let req = VNGeneratePersonSegmentationRequest()
req.qualityLevel = .accurate
req.outputPixelFormat = kCVPixelFormatType_OneComponent8

for name in files {
    let url = inDir.appendingPathComponent(name)
    guard let src = CGImageSourceCreateWithURL(url as CFURL, nil),
          let img = CGImageSourceCreateImageAtIndex(src, 0, nil) else { continue }
    try seq.perform([req], on: img)
    guard let buf = req.results?.first?.pixelBuffer else { print("no mask", name); continue }
    let m = CIImage(cvPixelBuffer: buf)
    let sx = CGFloat(img.width) / m.extent.width, sy = CGFloat(img.height) / m.extent.height
    let scaled = m.transformed(by: CGAffineTransform(scaleX: sx, y: sy))
    guard let out = ctx.createCGImage(scaled, from: CGRect(x: 0, y: 0, width: img.width, height: img.height),
                                      format: .L8, colorSpace: CGColorSpaceCreateDeviceGray()) else { continue }
    let dst = CGImageDestinationCreateWithURL(outDir.appendingPathComponent(name) as CFURL, UTType.png.identifier as CFString, 1, nil)!
    CGImageDestinationAddImage(dst, out, nil)
    CGImageDestinationFinalize(dst)
}
print("masks:", files.count)
