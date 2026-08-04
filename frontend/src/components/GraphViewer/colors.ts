/** Categorical palette (validated order — see dataviz skill reference
 * palette). Identity encoding for graph communities: hues are assigned in
 * this fixed order, never cycled. Past the 8th community (by node count),
 * entities fold into a shared muted "Other" bucket rather than reusing a
 * hue — this project's graphs are small, so 8 real communities plus an
 * Other bucket covers the practical case.
 */
const CATEGORICAL_LIGHT = [
  '#2a78d6', // blue
  '#eb6834', // orange
  '#1baf7a', // aqua
  '#eda100', // yellow
  '#e87ba4', // magenta
  '#008300', // green
  '#4a3aa7', // violet
  '#e34948', // red
]

const CATEGORICAL_DARK = [
  '#3987e5',
  '#d95926',
  '#199e70',
  '#c98500',
  '#d55181',
  '#008300',
  '#9085e9',
  '#e66767',
]

export const MUTED_OTHER = { light: '#898781', dark: '#898781' }

/** Chart chrome & ink — same reference palette, applied to the graph canvas
 * so it reads as one surface with the rest of the UI instead of a bare
 * default-white/black canvas dropped into a dark or light page. */
export const CHART_SURFACE = { light: '#fcfcfb', dark: '#1a1a19' }
export const PRIMARY_INK = { light: '#0b0b0b', dark: '#ffffff' }
export const MUTED_INK = { light: '#52514e', dark: '#c3c2b7' }
export const LINK_INK = { light: '#89877f', dark: '#8f8d86' }

export function prefersDark(): boolean {
  return typeof window !== 'undefined' && window.matchMedia('(prefers-color-scheme: dark)').matches
}

/** Applies an alpha channel to a `#rrggbb` hex color (used to dim
 * non-highlighted nodes/links without changing their identity color). */
export function withAlpha(hex: string, alpha: number): string {
  const a = Math.round(Math.max(0, Math.min(1, alpha)) * 255)
    .toString(16)
    .padStart(2, '0')
  return `${hex}${a}`
}

/** Ranks communities by size (largest first) and returns a community_id ->
 * hex color map, using the validated 8-slot order and folding the rest
 * into the muted "Other" color. */
export function buildCommunityColorMap(
  communities: { id: number; node_ids: string[] }[],
  isDark: boolean,
): Map<number, string> {
  const palette = isDark ? CATEGORICAL_DARK : CATEGORICAL_LIGHT
  const ranked = [...communities].sort((a, b) => b.node_ids.length - a.node_ids.length)
  const map = new Map<number, string>()
  ranked.forEach((c, i) => {
    map.set(c.id, i < palette.length ? palette[i] : isDark ? MUTED_OTHER.dark : MUTED_OTHER.light)
  })
  return map
}
