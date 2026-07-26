# Product

## Product name

parkAI

## Platform

web

Phone-first Progressive Web App. Desktop browsers intentionally show the same centered, narrow phone experience instead of expanding into a dashboard.

## Users

Anyone who needs to scan a license plate and retain a private record. Each person has an email/password account and can access only their own scan history.

## Product purpose

Turn a phone photo into a traceable license-plate and parking-context review, save it to the signed-in person's history, and make that evidence easy to reopen later. A successful flow is: sign in, photograph the whole scene, analyze, review, and find again.

## Core journeys

### Account access

- Create an account with name, email, and password.
- Confirm email when required by the Supabase project.
- Return to an existing account by signing in.
- Review the signed-in identity or sign out from Settings.

### Scan

- Take or select a photo.
- Validate type and size before upload.
- Process only with a valid signed-in session.
- Review a confirmed plate, a possible unverified region, a vehicle-without-plate result, or a no-supported-vehicle result alongside parking-rule evidence, image metadata, and location.
- Save structured results and private image assets under the verified user ID.

### History

- Show newest scans first.
- Display date, plate text when readable, and an evidence thumbnail.
- Reopen the complete result.
- Explain the empty state and route directly back to Scan.

## Positioning

A friendly, trustworthy pocket scanner that remembers what its owner has seen. It reports only what the configured models and source image support.

## Brand personality

Focused, reassuring, and approachable. The interface should remain legible outdoors and calm under time pressure without feeling institutional.

## Product principles

- Keep the app phone-shaped everywhere.
- Make Scan, History, and Settings reachable with one thumb.
- Tie ownership to the verified session on the server and in database policies.
- Treat empty, warning, and offline states as clear next-step guidance.
- Never present detector confidence as proof that readable plate text exists; confirmation requires supported, unambiguous OCR.
- Treat pretrained vehicle detection as a scene aid, not proof that no vehicle exists; use “No supported vehicle detected” for a negative result.
- Let plate evidence override a vehicle-model miss, and never let vehicle-model failure disable plate scanning.
- Never imply that a reviewer-recorded parking violation was produced by a model.
- Ground the selectable parking violations in Section 46 of RA 4136 and retain the exact subsection with every selection.
- Prefer progressive disclosure for technical evidence details.

## Privacy promise

Every detection row has a required `user_id`. RLS restricts reads to `auth.uid()`, Storage files live under an owner-prefixed path, and the browser receives only short-lived signed URLs. The service-role key remains backend-only.

## Accessibility

Target WCAG 2.1 AA, 44 px minimum touch targets, visible focus, non-color status labels, reduced-motion support, semantic form labels, and strong daylight contrast.
