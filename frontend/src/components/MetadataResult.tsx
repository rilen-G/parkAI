import { CalendarDays, Camera, MapPin, Ruler } from 'lucide-react'
import type { Metadata } from '../types/detection'
import { LocationMap } from './LocationMap'

const Row = ({ icon, label, value }: { icon: React.ReactNode; label: string; value: string }) => <div className="meta-row"><span>{icon}</span><div><small>{label}</small><strong>{value}</strong></div></div>

export function MetadataResult({ metadata }: { metadata: Metadata }) {
  return <section className="result-section"><div className="section-heading"><h2>Image details</h2><span className={`status ${Object.keys(metadata.exif).length ? 'info' : 'neutral'}`}>{Object.keys(metadata.exif).length ? 'EXIF found' : 'No EXIF'}</span></div><div className="metadata-grid"><Row icon={<CalendarDays />} label="Captured" value={metadata.captured_at || 'Not available'} /><Row icon={<Camera />} label="Camera" value={[metadata.camera_make, metadata.camera_model].filter(Boolean).join(' ') || 'Not available'} /><Row icon={<Ruler />} label="Dimensions" value={metadata.image_width && metadata.image_height ? `${metadata.image_width} × ${metadata.image_height}` : 'Not available'} /><Row icon={<MapPin />} label="Location" value={metadata.gps_available ? 'GPS available' : 'No GPS data'} /></div><div className="map-wrap"><h3>Photo location</h3><LocationMap latitude={metadata.latitude} longitude={metadata.longitude} /></div></section>
}
