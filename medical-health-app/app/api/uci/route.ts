import { type NextRequest, NextResponse } from "next/server"

export async function POST(request: NextRequest) {
  try {
    const data = await request.json()
    const { age, systolicBP, diastolicBP, bloodSugar, bodyTemp, heartRate } = data

    // Simulate UCI API maternal health risk prediction logic
    let riskScore = 0

    // Age factor
    if (age > 35) riskScore += 2
    else if (age < 18) riskScore += 1

    // Blood pressure factors
    if (systolicBP > 140 || diastolicBP > 90) riskScore += 3
    else if (systolicBP > 130 || diastolicBP > 80) riskScore += 1

    // Blood sugar factor
    if (bloodSugar > 10) riskScore += 2
    else if (bloodSugar > 8) riskScore += 1

    // Body temperature factor
    if (bodyTemp > 100 || bodyTemp < 96) riskScore += 1

    // Heart rate factor
    if (heartRate > 100 || heartRate < 60) riskScore += 1

    let riskLevel = "low risk"
    if (riskScore >= 4) riskLevel = "high risk"
    else if (riskScore >= 2) riskLevel = "medium risk"

    return NextResponse.json({
      success: true,
      data: {
        riskLevel,
        riskScore,
        factors: {
          age: age > 35 || age < 18,
          bloodPressure: systolicBP > 130 || diastolicBP > 80,
          bloodSugar: bloodSugar > 8,
          bodyTemp: bodyTemp > 100 || bodyTemp < 96,
          heartRate: heartRate > 100 || heartRate < 60,
        },
      },
    })
  } catch (error) {
    return NextResponse.json({ success: false, error: "Failed to analyze maternal health data" }, { status: 500 })
  }
}
