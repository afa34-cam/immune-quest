// Makes the patient image in several widths from patient_upscale.png, so
// the page can load only the size a screen needs. Each width is two files,
// about a quarter of the size of one transparent PNG:
//   patient-<w>.jpg       the colours (JPEG, no transparency)
//   patient-mask-<w>.png  the transparency (grey + alpha PNG), applied in
//                         index.html with CSS mask-image
// Run from this folder:  swift make-sizes.swift
import Foundation
import CoreGraphics
import ImageIO

let widths = [600, 900, 1200]
let jpegQuality = 0.8

let source = URL(fileURLWithPath: "patient_upscale.png")
guard let src = CGImageSourceCreateWithURL(source as CFURL, nil),
      let image = CGImageSourceCreateImageAtIndex(src, 0, nil) else {
  fatalError("Couldn't read patient_upscale.png")
}
let srgb = CGColorSpace(name: CGColorSpace.sRGB)!

func save(_ pixels: inout [UInt8], width: Int, height: Int, gray: Bool, to path: String, type: String, quality: Double?) {
  let info = gray ? CGImageAlphaInfo.premultipliedLast.rawValue : CGImageAlphaInfo.noneSkipLast.rawValue
  guard let ctx = CGContext(data: &pixels, width: width, height: height, bitsPerComponent: 8,
                            bytesPerRow: width * (gray ? 2 : 4),
                            space: gray ? CGColorSpaceCreateDeviceGray() : srgb, bitmapInfo: info),
        let img = ctx.makeImage(),
        let dest = CGImageDestinationCreateWithURL(URL(fileURLWithPath: path) as CFURL, type as CFString, 1, nil)
  else { fatalError("Couldn't write \(path)") }
  let props = quality.map { [kCGImageDestinationLossyCompressionQuality: $0] as CFDictionary }
  CGImageDestinationAddImage(dest, img, props)
  guard CGImageDestinationFinalize(dest) else { fatalError("Couldn't write \(path)") }
}

for width in widths {
  let height = Int((Double(width) * Double(image.height) / Double(image.width)).rounded())
  // Scale down (premultiplied RGBA).
  var rgba = [UInt8](repeating: 0, count: width * height * 4)
  guard let ctx = CGContext(data: &rgba, width: width, height: height, bitsPerComponent: 8, bytesPerRow: width * 4,
                            space: srgb, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else { fatalError("No context") }
  ctx.interpolationQuality = .high
  ctx.draw(image, in: CGRect(x: 0, y: 0, width: width, height: height))

  // Split: un-premultiplied colours for the JPEG, alpha for the mask.
  var color = [UInt8](repeating: 0, count: width * height * 4)
  var mask = [UInt8](repeating: 0, count: width * height * 2)
  for i in 0..<(width * height) {
    let alpha = Int(rgba[i * 4 + 3])
    for c in 0..<3 {
      color[i * 4 + c] = alpha > 0 ? UInt8(min(255, Int(rgba[i * 4 + c]) * 255 / alpha)) : 0
    }
    mask[i * 2] = UInt8(alpha)      // grey, premultiplied (white × alpha)
    mask[i * 2 + 1] = UInt8(alpha)  // alpha
  }
  save(&color, width: width, height: height, gray: false, to: "patient-\(width).jpg", type: "public.jpeg", quality: jpegQuality)
  save(&mask, width: width, height: height, gray: true, to: "patient-mask-\(width).png", type: "public.png", quality: nil)
  print("patient-\(width).jpg + patient-mask-\(width).png  \(width)x\(height)")
}
