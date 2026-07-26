import { MapContainer, Marker, TileLayer } from 'react-leaflet'
import { ExternalLink, MapPin } from 'lucide-react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'

const icon = L.divIcon({
  className: 'map-marker',
  html: '<span></span>',
  iconSize: [28, 34],
  iconAnchor: [14, 32],
})

export function LocationMap({ latitude, longitude }: { latitude: number | null; longitude: number | null }) {
  if (latitude == null || longitude == null) {
    return <div className="empty-detail"><MapPin /><div><strong>No GPS coordinates</strong></div></div>
  }

  return <div>
    <div className="coordinates">
      <span>{latitude.toFixed(6)}, {longitude.toFixed(6)}</span>
      <a href={`https://www.openstreetmap.org/?mlat=${latitude}&mlon=${longitude}#map=17/${latitude}/${longitude}`} target="_blank" rel="noreferrer">Open map <ExternalLink size={15} /></a>
    </div>
    <MapContainer
      center={[latitude, longitude]}
      zoom={17}
      className="map"
      dragging={false}
      doubleClickZoom={false}
      scrollWheelZoom={false}
      touchZoom={false}
      keyboard={false}
      zoomControl={false}
    >
      <TileLayer attribution="&copy; OpenStreetMap contributors" url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
      <Marker position={[latitude, longitude]} icon={icon} />
    </MapContainer>
  </div>
}
