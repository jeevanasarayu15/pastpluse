export interface Point { x: number; y: number }

// A smooth line through every reading. It never rises above or falls below the
// readings on either side, so the curve cannot suggest a value nobody measured.
// Returns one piece for each gap, so part of a line can be drawn differently.
export function curve(points: Point[]): string[] {
  const n = points.length
  const slope = points.slice(1).map((p, i) => (p.y - points[i].y) / (p.x - points[i].x))
  const tangent = points.map((_, i) => {
    if (i === 0) return slope[0] ?? 0
    if (i === n - 1) return slope[n - 2]
    const [before, after] = [slope[i - 1], slope[i]]
    if (before * after <= 0) return 0
    return (2 * before * after) / (before + after)
  })
  return points.slice(1).map((end, i) => {
    const start = points[i]
    const third = (end.x - start.x) / 3
    return `C${start.x + third},${start.y + tangent[i] * third} `
      + `${end.x - third},${end.y - tangent[i + 1] * third} ${end.x},${end.y}`
  })
}

export const line = (points: Point[], pieces = curve(points), from = 0) =>
  `M${points[from].x},${points[from].y}${pieces.slice(from).join('')}`
