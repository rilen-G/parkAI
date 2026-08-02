import { useEffect, useRef, useState } from 'react'
import { Scale, X } from 'lucide-react'
import type { ParkingViolation } from '../types/detection'

interface Guidance {
  tips: string[]
  mayNotCount: string
  sprite: [column: number, row: number]
  image?: string
}

const guidanceByCode: Record<string, Guidance> = {
  intersection: {
    tips: [
      'The vehicle is stationary inside the area where two roadways cross.',
      'Its position occupies the path normally used by through or turning traffic.',
    ],
    mayNotCount: 'A vehicle moving with traffic or temporarily held by a signal, an officer, or congestion is not parked.',
    sprite: [0, 0],
  },
  crosswalk: {
    tips: [
      'Any part of the parked vehicle overlaps the pedestrian crossing.',
      'The vehicle forces people to walk around it or leave the marked crossing.',
    ],
    mayNotCount: 'A vehicle that pauses only to yield to pedestrians or obey a traffic signal is not parked.',
    sprite: [1, 0],
  },
  near_intersection: {
    tips: [
      'Find the point where the two nearest curb lines would meet.',
      'Measure from that point to the closest part of the parked vehicle; the rule uses a six-metre limit.',
    ],
    mayNotCount: 'Do not estimate from the center of the intersection. Confirm the curb-line distance on site before recording this rule.',
    sprite: [2, 0],
    image: 'violation-examples/near-intersection.webp',
  },
  fire_station_driveway: {
    tips: [
      'Identify the driveway used by emergency vehicles to enter or leave the fire station.',
      'Measure to the closest part of the parked vehicle; the rule uses a four-metre limit.',
    ],
    mayNotCount: 'A brief traffic stop is different from parking, but any obstruction to emergency access should be treated with immediate caution.',
    sprite: [3, 0],
  },
  fire_hydrant: {
    tips: [
      'Locate the hydrant nearest the parked vehicle.',
      'Measure from the hydrant to the closest part of the vehicle; the rule uses a four-metre limit.',
    ],
    mayNotCount: 'A passing vehicle or one briefly held in traffic is not parked. Confirm the distance instead of relying on the photo alone.',
    sprite: [0, 1],
    image: 'violation-examples/fire-hydrant.webp',
  },
  private_driveway: {
    tips: [
      'Confirm that the opening is an active driveway for vehicles, not only a gate or walkway.',
      'The parked vehicle sits across the driveway and restricts entry or exit.',
    ],
    mayNotCount: 'A vehicle beside the driveway that leaves the full entrance usable may not be blocking it. Check the driveway edges on site.',
    sprite: [1, 1],
  },
  double_parking: {
    tips: [
      'Another vehicle is already stopped or parked at the curb or highway edge.',
      'The recorded vehicle is stationary on the roadway side of that vehicle.',
    ],
    mayNotCount: 'Vehicles occupying separate marked side-by-side bays are not double parked under this description.',
    sprite: [2, 1],
  },
  no_parking_sign: {
    tips: [
      'The sign is official, visible, and applies to the side of the road where the vehicle is parked.',
      'Check arrows, stated hours, curb markings, and the beginning or end of the signed zone.',
    ],
    mayNotCount: 'A sign facing another direction, outside its stated hours, or beyond its marked coverage may not apply to this vehicle.',
    sprite: [3, 1],
    image: 'violation-examples/no-parking-sign.webp',
  },
  sidewalk: {
    tips: [
      'The vehicle is parked on or along the pedestrian sidewalk or path, blocking the usable walking space.',
      'Confirm that the area is not designed or authorized for vehicle traffic or parking.',
    ],
    mayNotCount: 'A driveway or a sidewalk segment specifically intended for vehicle access may not count. Confirm the boundary and any applicable local rule on site.',
    sprite: [0, 0],
    image: 'violation-examples/sidewalk.webp',
  },
}

const exampleImageUrl = `${import.meta.env.BASE_URL}parking-rule-examples.webp`
const guideExitDurationMs = 180

export function ViolationGuideSheet({ violation, onDismiss }: { violation: ParkingViolation | null; onDismiss: () => void }) {
  const dialogRef = useRef<HTMLDialogElement | null>(null)
  const closeTimerRef = useRef<number | null>(null)
  const closingRef = useRef(false)
  const [closing, setClosing] = useState(false)

  useEffect(() => {
    const dialog = dialogRef.current
    if (!dialog) return
    if (violation && !dialog.open) {
      closingRef.current = false
      setClosing(false)
      dialog.showModal()
    }
    if (!violation && dialog.open) dialog.close()
  }, [violation])

  useEffect(() => () => {
    if (closeTimerRef.current != null) window.clearTimeout(closeTimerRef.current)
  }, [])

  if (!violation) return null

  const guidance = guidanceByCode[violation.code] || {
    tips: [violation.description],
    mayNotCount: 'Confirm the vehicle is parked and check the scene against the applicable signs and local rules.',
    sprite: [0, 0] as [number, number],
  }
  const [column, row] = guidance.sprite
  const imageTransform = `translate(${-(12.5 + column * 25)}%, ${-(25 + row * 50)}%)`
  const dedicatedImageUrl = guidance.image ? `${import.meta.env.BASE_URL}${guidance.image}` : null
  const titleId = `violation-guide-${violation.code}`
  const finishClose = () => {
    closeTimerRef.current = null
    dialogRef.current?.close()
  }
  const requestClose = () => {
    if (closingRef.current) return
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      finishClose()
      return
    }
    closingRef.current = true
    setClosing(true)
    closeTimerRef.current = window.setTimeout(finishClose, guideExitDurationMs)
  }
  const handleClosed = () => {
    if (closeTimerRef.current != null) window.clearTimeout(closeTimerRef.current)
    closeTimerRef.current = null
    closingRef.current = false
    setClosing(false)
    onDismiss()
  }

  return <dialog
    ref={dialogRef}
    className={`violation-guide${closing ? ' is-closing' : ''}`}
    aria-labelledby={titleId}
    onClose={handleClosed}
    onCancel={event => { event.preventDefault(); requestClose() }}
    onClick={event => { if (event.target === event.currentTarget) requestClose() }}
  >
    <div className="violation-guide-content">
      <header className="violation-guide-header">
        <h2 id={titleId}>{violation.label}</h2>
        <button type="button" className="guide-close" onClick={requestClose} aria-label="Close rule explanation"><X /></button>
      </header>

      <figure className={`rule-example-media${dedicatedImageUrl ? ' standalone-media' : ''}`}>
        <img
          className={dedicatedImageUrl ? 'standalone-example' : undefined}
          src={dedicatedImageUrl || exampleImageUrl}
          alt={`Illustrative example of: ${violation.label}`}
          style={dedicatedImageUrl ? undefined : { transform: imageTransform }}
        />
      </figure>

      <div className="guide-sections">
        <section className="guide-section">
          <div><h3>What this means</h3><p>{violation.description}</p></div>
        </section>
        <section className="guide-section">
          <div><h3>How to identify it</h3><ul>{guidance.tips.map(tip => <li key={tip}>{tip}</li>)}</ul></div>
        </section>
        <section className="guide-section">
          <div><h3>What may not count</h3><p>{guidance.mayNotCount}</p></div>
        </section>
      </div>

      <div className="guide-source">
        <Scale />
        <div><strong>{violation.legal_basis}</strong><p>Use this guide to review the scene, then confirm distances, signs, and any applicable local rule.</p></div>
      </div>
      <button type="button" className="primary guide-done" onClick={requestClose}>Got it</button>
    </div>
  </dialog>
}
