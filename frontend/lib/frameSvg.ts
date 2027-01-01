// Generates high-fidelity transparent SVG spectacle frame assets for canvas try-on and catalog display
export function getFrameSvgDataUri(shape: string, colorHex: string = "#111111", highlightColor: string = "#D4AF37"): string {
  const normShape = shape.toLowerCase();
  let framePath = "";
  let bridgePath = "M 130 50 Q 150 42 170 50";
  let leftRim = "";
  let rightRim = "";

  if (normShape.includes("round")) {
    leftRim = '<circle cx="75" cy="55" r="45" stroke="currentColor" stroke-width="8" fill="none"/>';
    rightRim = '<circle cx="225" cy="55" r="45" stroke="currentColor" stroke-width="8" fill="none"/>';
    bridgePath = "M 120 50 Q 150 42 180 50";
  } else if (normShape.includes("oval")) {
    leftRim = '<ellipse cx="75" cy="55" rx="48" ry="38" stroke="currentColor" stroke-width="8" fill="none"/>';
    rightRim = '<ellipse cx="225" cy="55" rx="48" ry="38" stroke="currentColor" stroke-width="8" fill="none"/>';
    bridgePath = "M 123 52 Q 150 44 177 52";
  } else if (normShape.includes("square")) {
    leftRim = '<rect x="30" y="16" width="90" height="78" rx="14" stroke="currentColor" stroke-width="9" fill="none"/>';
    rightRim = '<rect x="180" y="16" width="90" height="78" rx="14" stroke="currentColor" stroke-width="9" fill="none"/>';
    bridgePath = "M 120 48 L 180 48";
  } else if (normShape.includes("rectangle")) {
    leftRim = '<rect x="25" y="24" width="98" height="62" rx="10" stroke="currentColor" stroke-width="8" fill="none"/>';
    rightRim = '<rect x="177" y="24" width="98" height="62" rx="10" stroke="currentColor" stroke-width="8" fill="none"/>';
    bridgePath = "M 123 48 L 177 48";
  } else if (normShape.includes("wayfarer")) {
    leftRim = '<path d="M 28 20 L 122 25 C 120 70 106 90 75 92 C 45 90 32 68 28 20 Z" stroke="currentColor" stroke-width="9" stroke-linejoin="round" fill="none"/>';
    rightRim = '<path d="M 178 25 L 272 20 C 268 68 255 90 225 92 C 194 90 180 70 178 25 Z" stroke="currentColor" stroke-width="9" stroke-linejoin="round" fill="none"/>';
    bridgePath = "M 122 28 Q 150 36 178 28";
  } else if (normShape.includes("aviator") || normShape.includes("pilot")) {
    leftRim = '<path d="M 32 25 L 120 25 C 122 65 110 94 75 94 C 40 94 30 65 32 25 Z" stroke="currentColor" stroke-width="6" fill="none"/>';
    rightRim = '<path d="M 180 25 L 268 25 C 270 65 260 94 225 94 C 190 94 178 65 180 25 Z" stroke="currentColor" stroke-width="6" fill="none"/>';
    bridgePath = "M 120 25 L 180 25 M 120 40 Q 150 48 180 40";
  } else if (normShape.includes("cat")) {
    leftRim = '<path d="M 20 18 C 50 14 110 24 122 34 C 118 78 95 90 70 90 C 40 90 22 62 20 18 Z" stroke="currentColor" stroke-width="9" stroke-linejoin="round" fill="none"/>';
    rightRim = '<path d="M 178 34 C 190 24 250 14 280 18 C 278 62 260 90 230 90 C 205 90 182 78 178 34 Z" stroke="currentColor" stroke-width="9" stroke-linejoin="round" fill="none"/>';
    bridgePath = "M 122 34 Q 150 42 178 34";
  } else if (normShape.includes("browline")) {
    leftRim = '<path d="M 28 20 Q 75 14 122 25 L 120 86 C 95 88 45 88 32 86 Z" stroke="currentColor" stroke-width="12" stroke-linecap="round" fill="none"/>' +
              '<rect x="32" y="26" width="88" height="60" rx="8" stroke="#888888" stroke-width="3" fill="none"/>';
    rightRim = '<path d="M 178 25 Q 225 14 272 20 L 268 86 C 255 88 205 88 180 86 Z" stroke="currentColor" stroke-width="12" stroke-linecap="round" fill="none"/>' +
               '<rect x="180" y="26" width="88" height="60" rx="8" stroke="#888888" stroke-width="3" fill="none"/>';
    bridgePath = "M 122 32 Q 150 25 178 32";
  } else if (normShape.includes("rimless")) {
    leftRim = '<ellipse cx="75" cy="55" rx="46" ry="34" stroke="#cccccc" stroke-width="2" stroke-dasharray="2 1" fill="none"/>' +
              '<circle cx="120" cy="50" r="3" fill="' + highlightColor + '"/>';
    rightRim = '<ellipse cx="225" cy="55" rx="46" ry="34" stroke="#cccccc" stroke-width="2" stroke-dasharray="2 1" fill="none"/>' +
               '<circle cx="180" cy="50" r="3" fill="' + highlightColor + '"/>';
    bridgePath = "M 120 50 Q 150 40 180 50";
  } else {
    // Geometric / Octagonal
    leftRim = '<polygon points="50,18 100,18 124,42 124,75 100,92 50,92 26,75 26,42" stroke="currentColor" stroke-width="7" stroke-linejoin="round" fill="none"/>';
    rightRim = '<polygon points="200,18 250,18 274,42 274,75 250,92 200,92 176,75 176,42" stroke="currentColor" stroke-width="7" stroke-linejoin="round" fill="none"/>';
    bridgePath = "M 124 45 L 176 45";
  }

  // End temples
  const leftTemple = '<path d="M 28 32 L 8 36" stroke="currentColor" stroke-width="6" stroke-linecap="round"/>';
  const rightTemple = '<path d="M 272 32 L 292 36" stroke="currentColor" stroke-width="6" stroke-linecap="round"/>';

  const svg = `
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 110" width="300" height="110" color="${colorHex}">
      <g>
        ${leftRim}
        ${rightRim}
        <path d="${bridgePath}" stroke="currentColor" stroke-width="6" stroke-linecap="round" fill="none"/>
        ${leftTemple}
        ${rightTemple}
      </g>
    </svg>
  `.trim();

  return `data:image/svg+xml;utf8,${encodeURIComponent(svg)}`;
}

export function getColorHex(colorName: string): string {
  const c = colorName.toLowerCase();
  if (c.includes("tortoise") || c.includes("havana") || c.includes("amber")) return "#8B4513";
  if (c.includes("gold") || c.includes("champagne") || c.includes("bronze")) return "#D4AF37";
  if (c.includes("silver") || c.includes("platinum")) return "#C0C0C0";
  if (c.includes("blue") || c.includes("cobalt")) return "#1E3A8A";
  if (c.includes("grey") || c.includes("gunmetal") || c.includes("slate")) return "#4B5563";
  if (c.includes("crystal") || c.includes("clear") || c.includes("transparent")) return "#94A3B8";
  if (c.includes("rose")) return "#B76E79";
  if (c.includes("bordeaux") || c.includes("burgundy") || c.includes("crimson")) return "#800020";
  if (c.includes("olive")) return "#556B2F";
  return "#111827"; // Default deep black
}

/**
 * Resolve the display image URL for a frame/lens.
 * Uses uploaded /storage/... or external URLs directly, and falls back to
 * the vector SVG generator for legacy placeholder paths.
 */
export function resolveFrameImageSrc(
  imageUrl?: string | null,
  shape: string = "Wayfarer",
  color: string = "Black"
): string {
  if (imageUrl) {
    if (
      imageUrl.startsWith("http://") ||
      imageUrl.startsWith("https://") ||
      imageUrl.startsWith("data:")
    ) {
      return imageUrl;
    }
    if (imageUrl.startsWith("/storage/")) {
      if (typeof window !== "undefined" && window.location.port !== "3000" && window.location.protocol !== "https:") {
        const apiBase = process.env.NEXT_PUBLIC_API_URL || `${window.location.protocol}//${window.location.hostname}:8000/api/v1`;
        const origin = apiBase.replace(/\/api\/v1\/?$/, "");
        return `${origin}${imageUrl}`;
      }
      return imageUrl;
    }
  }
  return getFrameSvgDataUri(shape, getColorHex(color || "Black"));
}
