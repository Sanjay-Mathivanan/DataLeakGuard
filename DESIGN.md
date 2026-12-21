# Design System: DataLeakGuard-CV

---
name: DataLeakGuard-CV
description: AI assurance platform for trustworthy ML/CV pipelines - end-to-end leakage detection, remediation, and qualified comparison
colors:
  canvas: "#f5f7fb"
  surface: "#ffffff"
  surfaceSoft: "#f8fafc"
  ink: "#101525"
  muted: "#667085"
  line: "#e1e5ee"
  brand: "#5145cd"
  brandHover: "#4338ae"
  brandDark: "#101525"
  sidebar: "#101525"
  sidebarRaised: "#1c2436"
  chartAccent: "#a79af5"
  success: "#15803d"
  warning: "#b45309"
  danger: "#dc2626"
  info: "#2563eb"
  sidebarText: "#f1f5f9"
  sidebarMuted: "#98a3b8"
  sidebarActive: "#a79af5"
  inputBorder: "#8994a8"
  inputFocus: "#5145cd"
  hoverViolet: "#ede9fe"
  amberBg: "#fff7ed"
  redBg: "#fef2f2"
  greenBg: "#f0fdf4"
  violetBg: "#ede9fe"
typography:
  display:
    fontFamily: "Instrument Sans, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif"
    fontSize: "clamp(1.75rem, 2.5vw, 2rem)"
    fontWeight: 700
    lineHeight: 1.2
    letterSpacing: "-0.04em"
  headline:
    fontFamily: "Instrument Sans, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif"
    fontSize: "1.125rem"
    fontWeight: 650
    lineHeight: 1.35
    letterSpacing: "-0.02em"
  title:
    fontFamily: "Instrument Sans, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif"
    fontSize: "1rem"
    fontWeight: 650
    lineHeight: 1.4
    letterSpacing: "-0.02em"
  body:
    fontFamily: "Instrument Sans, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif"
    fontSize: "0.875rem"
    fontWeight: 400
    lineHeight: 1.5
    letterSpacing: "0em"
  label:
    fontFamily: "Instrument Sans, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif"
    fontSize: "0.75rem"
    fontWeight: 600
    lineHeight: 1.5
    letterSpacing: "0.04em"
  mono:
    fontFamily: "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
    fontSize: "0.875rem"
    fontWeight: 400
    lineHeight: 1.5
    letterSpacing: "0em"
rounded:
  sm: "6px"
  md: "8px"
  lg: "12px"
  xl: "14px"
  full: "9999px"
spacing:
  xs: "4px"
  sm: "8px"
  md: "16px"
  lg: "24px"
  xl: "32px"
  "2xl": "48px"
components:
  buttonPrimary:
    backgroundColor: "{colors.brand}"
    textColor: "#ffffff"
    rounded: "{rounded.md}"
    padding: "0.55rem 1rem"
  buttonPrimaryHover:
    backgroundColor: "{colors.brandHover}"
  buttonSecondary:
    backgroundColor: "#ffffff"
    textColor: "#273248"
    rounded: "{rounded.md}"
    padding: "0.55rem 0.9rem"
  buttonSecondaryHover:
    backgroundColor: "#f8fafc"
  buttonDanger:
    backgroundColor: "#b42318"
    textColor: "#ffffff"
    rounded: "{rounded.md}"
    padding: "0.55rem 0.9rem"
  buttonDangerHover:
    backgroundColor: "#912018"
  panel:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.lg}"
    padding: "clamp(1rem, 2vw, 1.4rem)"
  summaryCard:
    backgroundColor: "#ffffff"
    rounded: "{rounded.xl}"
    padding: "1.1rem"
  iconButton:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.muted}"
    rounded: "{rounded.md}"
    padding: "7px"
  iconButtonHover:
    backgroundColor: "{colors.hoverViolet}"
  input:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
  statusBadge:
    backgroundColor: "{colors.surfaceSoft}"
    textColor: "{colors.ink}"
    rounded: "{rounded.sm}"
    padding: "2px 8px"
---

## Overview

**Creative North Star: “The Lab Notebook”**

DataLeakGuard-CV is a scientific workspace, not a marketing surface. Its visual language prioritizes an orderly reading path through real evidence: a stable shell, compact technical tables, consistent measurement typography, and restrained accents. Keep historical evidence and its qualification visible without implying that descriptive similarity proves safety or causality.

Operate with calm precision. Existing route structure, workflows, backend wording, calculations, data, and qualification semantics outrank visual embellishment. Prefer small shared-style corrections to page rewrites.

**Key characteristics:** one violet action accent, semantic evidence states, compact readable density, gently rounded controls, tabular figures, and durable light/dark contrast.

## Colors

The light palette and tokens in the frontmatter are the canonical reference. Dark mode remaps these semantic roles to deeper surfaces and readable foregrounds rather than inverting every pixel.

### Primary
- **Violet** (`brand`, `brandHover`): primary action, keyboard focus, current navigation, and the primary chart series.
- **Neutral surfaces** (`canvas`, `surface`, `surfaceSoft`, `line`): page ground, content surfaces, quiet table rows, and boundaries.

### Semantic
- **Success**, **warning**, **danger**, and **information** use their corresponding semantic token and a text label or icon. Never convey evidence state by color alone.
- **Dark theme:** use the application’s dark-token mapping for canvas, surfaces, text, borders, status, controls, and chart series. A dimmed light surface is not a dark theme.
- Charts use the shared `--chart-series-*` and `--line`/`--muted` roles. Do not invent a metric, threshold, series, or interpolated value for a chart.

**The Evidence-State Rule.** Keep measured zero, unavailable, unsupported, stale, and descriptive-only visually and textually distinct. Only render a quantitative value when the persisted evidence contains it.

## Typography

**Interface:** locally served Instrument Sans with a system sans-serif fallback. **Measurements and identifiers:** monospace only where it improves scanning or exact copying.

### Hierarchy
- **Display:** one responsive page title, approximately 28–32px, strong weight, restrained tracking.
- **Section:** 18px / 1.35; use for sections and high-level panels.
- **Title:** 16px / 1.4; use for cards and subsections.
- **Body:** 14px / 1.5; use for controls, descriptions, and dense evidence.
- **Label:** 12px or larger; use for field names, table headings, and short supporting context.
- **Data:** tabular numerals for counts, shares, scores, and measurements. Do not reduce essential text to fit a card.

## Layout

Use the established 4/8/16/24/32/48px spacing rhythm and a fluid, min-width-safe content column. The desktop workspace keeps its collapsible 240px/72px sidebar and sticky header; narrow workspaces move navigation behind its menu control. Breakpoints follow existing layout rules around 64rem, 49rem, and 41rem, plus component-specific wrapping—not a promise of exact rendering at every viewport.

Use grid columns with `minmax(0, …)` and `auto-fit` for variable data. Scroll wide tables within a named, keyboard-focusable table region; avoid document-wide horizontal scrolling. Keep title, scope, result, limitation, and next action in a clear order.

## Elevation & Depth

Use a full semantic border and a surface shift to group information. Quiet panel grounding is limited to `--depth`; transient popovers, menus, and dialogs use `--popup-depth`. No decorative glow, glass, gradients, or shadows that imply importance or status. Respect reduced-motion preferences; charts remain legible without entrance animation.

## Shapes

Use the documented 6/8/12/14px corner scale and 9999px only for genuine circular controls. Use consistent full borders for panels and inputs. Focus indicators are clearly visible, offset where space allows, and distinct from selection styling.

## Components

- **Navigation:** existing links and routes remain unchanged. Use a dark, compact sidebar with text and icon labels, a persistent active indicator, an expanded/collapsed desktop control, a labelled mobile menu, Escape-to-close, and a visible focus target.
- **Buttons:** primary, secondary, and destructive actions are visually distinct. Preserve explicit disabled state and action copy; do not imply that a request completed before its response arrives.
- **Inputs:** persistent programmatic labels, a 40px minimum control height, semantic error text, and a visible keyboard focus state. Keep selected schema values and custom partition labels exact.
- **Panels:** use the shared surface and border tokens. Do not wrap every sentence or metric in a nested card.
- **Tables:** semantic headers and captions, aligned measurements, wrapping for long labels, and horizontal overflow contained in a labelled focusable region.
- **Charts:** responsive Recharts containers, axis/unit context, theme-derived grids and tooltips, meaningful series names, and explicit unavailable states. Avoid motion that obscures data.
- **Dialogs:** use native modal semantics, an accessible title and description, safe initial focus, Escape cancellation, and clearly labelled actions. Destructive confirmation remains distinct.
- **Feedback:** announce loading and outcomes, distinguish alert from routine status, and make empty states informational rather than optimistic.
- **Tabs and filters:** retain labels, keyboard-operable controls, and the existing URL/API semantics. Do not change scientific compatibility or comparison qualification.

## Do’s and Don’ts

### Do:
- Do use the frontmatter tokens for shared surfaces, control shapes, spacing, and typography.
- Do preserve all original values, denominators, category labels, provenance, limitations, and unavailable states.
- Do provide visible focus and accessible names for icon-only actions and scrollable evidence.
- Do keep overlays and charts usable in both theme modes.
- Do use local, licensed assets; the Instrument Sans OFL notice ships with its font file.

### Don’t:
- Don’t infer verification, compliance, leakage absence, causal impact, or model quality from presentation.
- Don’t bind a chart’s internal data keys to arbitrary user-controlled labels.
- Don’t clip evidence names solely to keep a card uniform.
- Don’t add mock records, decorative metrics, external font fetches, or new navigation destinations.
- Don’t claim viewport, browser, or WCAG conformance without corresponding test evidence.
