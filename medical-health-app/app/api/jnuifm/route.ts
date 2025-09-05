import { type NextRequest, NextResponse } from "next/server"

export async function POST(request: NextRequest) {
  try {
    const formData = await request.formData()
    const files = formData.getAll("images") as File[]

    if (files.length === 0) {
      return NextResponse.json({ success: false, error: "No images provided" }, { status: 400 })
    }

    // Simulate JNUIFM API structure and orientation analysis
    const structureTypes = [
      "Only Fetal Head",
      "Fetal Head + Body",
      "Multiple Structures",
      "Unclear Structure",
      "Background Only",
      "Partial View",
    ]

    const predLabel = structureTypes[Math.floor(Math.random() * structureTypes.length)]
    const predKey = predLabel.replace(/\s+/g, "").replace(/\+/g, "And")
    const qualityScore = 0.6 + Math.random() * 0.4

    // Generate PNG with GradCAM heatmap overlay and contours
    const canvas = new OffscreenCanvas(400, 300)
    const ctx = canvas.getContext("2d")

    if (ctx) {
      // Create grayscale ultrasound background
      ctx.fillStyle = "#2a2a2a"
      ctx.fillRect(0, 0, 400, 300)

      // Add noise pattern to simulate ultrasound texture
      for (let i = 0; i < 1000; i++) {
        const x = Math.random() * 400
        const y = Math.random() * 300
        const brightness = Math.random() * 100 + 50
        ctx.fillStyle = `rgb(${brightness}, ${brightness}, ${brightness})`
        ctx.fillRect(x, y, 1, 1)
      }

      // Create GradCAM heatmap overlay (jet colormap simulation)
      const gradient = ctx.createRadialGradient(200, 150, 0, 200, 150, 100)
      gradient.addColorStop(0, "rgba(255, 0, 0, 0.7)") // Red center (high activation)
      gradient.addColorStop(0.3, "rgba(255, 255, 0, 0.5)") // Yellow
      gradient.addColorStop(0.6, "rgba(0, 255, 0, 0.3)") // Green
      gradient.addColorStop(1, "rgba(0, 0, 255, 0.1)") // Blue edges

      ctx.fillStyle = gradient
      ctx.fillRect(0, 0, 400, 300)

      // Draw structure contours based on predicted label
      ctx.strokeStyle = "#00ffff" // Cyan contours
      ctx.lineWidth = 2

      if (predLabel === "Only Fetal Head") {
        // Draw fetal head contour
        ctx.beginPath()
        ctx.arc(200, 150, 60, 0, 2 * Math.PI)
        ctx.stroke()

        // Add smaller features
        ctx.beginPath()
        ctx.arc(185, 140, 8, 0, 2 * Math.PI) // Eye socket
        ctx.stroke()
        ctx.beginPath()
        ctx.arc(215, 140, 8, 0, 2 * Math.PI) // Eye socket
        ctx.stroke()
      } else if (predLabel === "Fetal Head + Body") {
        // Draw head
        ctx.beginPath()
        ctx.arc(200, 120, 40, 0, 2 * Math.PI)
        ctx.stroke()

        // Draw body outline
        ctx.beginPath()
        ctx.ellipse(200, 200, 50, 80, 0, 0, 2 * Math.PI)
        ctx.stroke()
      } else {
        // Generic structure outline
        ctx.beginPath()
        ctx.rect(150, 100, 100, 100)
        ctx.stroke()
      }

      // Add title text
      ctx.fillStyle = "#ffffff"
      ctx.font = "bold 16px Arial"
      ctx.fillText(`Predicted: ${predLabel}`, 10, 25)

      // Add confidence score
      ctx.font = "12px Arial"
      ctx.fillText(`Quality Score: ${(qualityScore * 100).toFixed(1)}%`, 10, 280)
    }

    const blob = await canvas.convertToBlob({ type: "image/png" })
    const arrayBuffer = await blob.arrayBuffer()
    const uint8Array = new Uint8Array(arrayBuffer)

    // Return PNG image with structure analysis metadata
    return new NextResponse(uint8Array, {
      status: 200,
      headers: {
        "Content-Type": "image/png",
        "X-Predicted-Label": predLabel,
        "X-Predicted-Key": predKey,
        "X-Quality-Score": qualityScore.toFixed(3),
        "X-Structure-Visibility": qualityScore > 0.75 ? "Clear" : qualityScore > 0.5 ? "Moderate" : "Unclear",
        "X-Image-Quality": qualityScore > 0.8 ? "Excellent" : qualityScore > 0.6 ? "Good" : "Poor",
        "X-Analysis-Type": "GradCAM-Heatmap-Contours",
      },
    })
  } catch (error) {
    return NextResponse.json({ success: false, error: "Failed to process JNUIFM structure analysis" }, { status: 500 })
  }
}
