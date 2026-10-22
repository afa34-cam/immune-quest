// Makes the patient image in several widths from patient_upscale.png
// (transparent PNGs), so the page can load only the size a screen needs.
// Run from this folder:  swift make-sizes.swift
import Foundation
import CoreGraphics
import ImageIO

let widths = [600, 900, 1200]

let source = URL(fileURLWithPath: "patient_upscale.png")
guard let src = CGImageSourceCreateWithURL(source as CFURL, nil),
      let image = CGImageSourceCreateImageAtIndex(src, 0, nil) else {
  fatalError("Couldn't read patient_upscale.png")
}

for width in widths {
  let height = Int((Double(width) * Double(image.height) / Double(image.width)).rounded())
  guard let ctx = CGContext(data: nil, width: width, height: height, bitsPerComponent: 8, bytesPerRow: 0,
                            space: CGColorSpace(name: CGColorSpace.sRGB)!,
                            bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else { fatalError("No context") }
  ctx.interpolationQuality = .high
  ctx.draw(image, in: CGRect(x: 0, y: 0, width: width, height: height))
  guard let scaled = ctx.makeImage(),
        let dest = CGImageDestinationCreateWithURL(URL(fileURLWithPath: "patient-\(width).png") as CFURL,
                                                   "public.png" as CFString, 1, nil) else { fatalError("Couldn't write") }
  CGImageDestinationAddImage(dest, scaled, nil)
  CGImageDestinationFinalize(dest)
  print("patient-\(width).png  \(width)x\(height)")
}
