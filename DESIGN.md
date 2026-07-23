# Design system

## Direction

parkAI is a friendly field scanner: practical enough for evidence work, warm enough to feel personal. The app always renders as a phone-sized product, including on desktop.

## Signature

The recognizable element is the cobalt focus frame around the image surface. Four scanner corners appear on capture and account artwork, tying the brand directly to the act of bringing a plate into focus. Lime is reserved for the camera cue and small personal moments such as the user avatar.

## Color tokens

- Ink — `#17223B`: primary text and license-plate framing
- Signal — `#1F64F2`: actions, selection, focus frame
- Signal deep — `#174BC3`: active action state
- Sky — `#EDF3FF`: selected navigation and calm information surfaces
- Lime — `#DAFA76`: friendly capture cue and avatar
- Paper — `#FFFFFF`: phone workspace
- Mist — `#F4F6FA`: upload, form, and empty-state surfaces
- Line — `#DFE5EE`: quiet component boundaries

Status colors are always paired with text or an icon.

## Typography

- **Fredoka 600/700:** brand, page titles, section headings, and recognized plate emphasis. Its rounded construction makes the product friendly without making evidence copy playful.
- **Nunito 400/600/700/800:** body copy, forms, controls, metadata, and utility labels. It remains readable at compact phone sizes.

Font files are bundled through `@fontsource`; the interface does not depend on a remote font service.

## Layout

- Maximum app width: 430 px.
- Desktop: centered phone shell with a 34 px outer radius and restrained shadow.
- Phone: edge-to-edge, full-height shell with no decorative outer chrome.
- Content padding: 20 px, reduced to 15 px on very narrow devices.
- Persistent bottom navigation: `Scan`, `History`, `Settings`, matching the supplied mobile reference.
- Bottom spacing accounts for navigation and safe-area insets.

## Components

- Upload surface with four focus corners and a lime camera cue; tapping it opens an in-place camera/gallery source chooser.
- Cobalt primary buttons and bordered secondary buttons.
- Result cards with explicit `Plate confirmed`, `Possible plate region`, `Vehicle detected, but no plate found`, and `No supported vehicle detected` states plus an always-visible image metadata section.
- History rows with thumbnail, timestamp, and readable plate text when available.
- Settings cards for account identity and sign out.
- Account screen with a centered text-only parkAI wordmark and compact white access panel on a calm sky-blue canvas.

## Interaction

- Keep the primary scan action directly under the image.
- Label the primary action `Scan`; use `Detecting the plate…` only while processing.
- Scroll to a completed result after processing.
- Keep the bottom navigation available while moving between the three top-level views.
- Reuse the same result component for a fresh scan and a reopened history item.
- Use 180 ms state transitions; avoid decorative entrance sequences.
- Disable nonessential motion when `prefers-reduced-motion` is active.

## Content voice

Use short active instructions from the person's perspective: “Scan this photo” and “Start a scan.” Errors state what happened and what action to take. Empty history invites the first scan instead of presenting a dead end.

Use **Detector match** for the object detector percentage. Reserve the success treatment for a supported, unambiguous OCR result. An unverified detector match uses the amber warning treatment and explanatory text; it must not reuse the green confirmed-plate surface.
