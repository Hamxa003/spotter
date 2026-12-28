import 'maplibre-gl/dist/maplibre-gl.css'

import {
  LngLatBounds,
  Map,
  NavigationControl,
  Popup,
  setWorkerUrl,
  type MapMouseEvent,
} from 'maplibre-gl'
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url'
import { useEffect, useEffectEvent, useRef, useState } from 'react'
import { createPortal } from 'react-dom'

import { CheckpointDetails } from '../components/CheckpointDetails'
import type { Point } from '../lib/geometry'
import type { Segment } from '../lib/segments'
import type { Checkpoint, Route } from '../types'
import {
  addRouteLayers,
  CHECKPOINT_LAYER,
  OTHER_ROUTE_HIT_LAYER,
  showRoutes,
  showSegments,
  showTruck,
} from './layers'
import { useWeatherOverlay, type Weather } from './useWeatherOverlay'

setWorkerUrl(workerUrl)

const STYLE_URL = 'https://tiles.openfreemap.org/styles/positron'
const PHONE_QUERY = '(max-width: 760px)'
const DATA_CREDITS =
  '<a href="https://open-meteo.com/">Weather by Open-Meteo.com</a> | Routes: Valhalla, OSRM'
// Extra reach around a tap, because the checkpoint circles are small for a finger.
const TAP_MARGIN = 6

interface Props {
  routes: Route[]
  selectedId: string
  segments: Segment[]
  onSelect: (id: string) => void
  weather: Weather | null
  truck: Point | null
}

interface Details {
  checkpoint: Checkpoint
  container: HTMLElement
}

export function RouteMap({ routes, selectedId, segments, onSelect, weather, truck }: Props) {
  const containerRef = useRef<HTMLDivElement>(null)
  const mapRef = useRef<Map>(null)
  const popupRef = useRef<Popup>(null)
  const [ready, setReady] = useState(false)
  const [failed, setFailed] = useState(false)
  const [details, setDetails] = useState<Details | null>(null)

  function openDetails(map: Map, checkpoint: Checkpoint) {
    popupRef.current?.remove()
    const container = document.createElement('div')
    const popup = new Popup({ maxWidth: '280px' })
      .setLngLat([checkpoint.lon, checkpoint.lat])
      .setDOMContent(container)
      .addTo(map)
    popup.on('close', () =>
      setDetails((current) => (current?.container === container ? null : current)),
    )
    popupRef.current = popup
    setDetails({ checkpoint, container })
  }

  const handleClick = useEffectEvent((map: Map, event: MapMouseEvent) => {
    const { x, y } = event.point
    const [hit] = map.queryRenderedFeatures(
      [
        [x - TAP_MARGIN, y - TAP_MARGIN],
        [x + TAP_MARGIN, y + TAP_MARGIN],
      ],
      { layers: [CHECKPOINT_LAYER] },
    )
    if (hit) {
      const route = routes.find((candidate) => candidate.id === selectedId)
      const checkpoint = route?.checkpoints[hit.properties.index]
      if (checkpoint) openDetails(map, checkpoint)
      return
    }
    const [other] = map.queryRenderedFeatures(event.point, { layers: [OTHER_ROUTE_HIT_LAYER] })
    if (other) onSelect(other.properties.id)
  })

  useEffect(() => {
    const map = new Map({
      container: containerRef.current!,
      style: STYLE_URL,
      center: [-96, 38],
      zoom: 3,
      cooperativeGestures: window.matchMedia(PHONE_QUERY).matches,
      attributionControl: { customAttribution: DATA_CREDITS },
    })
    map.addControl(new NavigationControl({ showCompass: false }))
    map.on('load', () => {
      addRouteLayers(map)
      setReady(true)
    })
    map.on('error', () => {
      if (!map.isStyleLoaded()) setFailed(true)
    })
    map.on('idle', () => setFailed(false))
    map.on('click', (event) => handleClick(map, event))
    for (const layer of [CHECKPOINT_LAYER, OTHER_ROUTE_HIT_LAYER]) {
      map.on('mouseenter', layer, () => (map.getCanvas().style.cursor = 'pointer'))
      map.on('mouseleave', layer, () => (map.getCanvas().style.cursor = ''))
    }
    mapRef.current = map
    return () => {
      map.remove()
      setReady(false)
    }
  }, [])

  useEffect(() => {
    if (!ready) return
    popupRef.current?.remove()
    showRoutes(mapRef.current!, routes, selectedId)
  }, [ready, routes, selectedId])

  useEffect(() => {
    if (ready) showSegments(mapRef.current!, segments)
  }, [ready, segments])

  useEffect(() => {
    if (!ready || !routes.length) return
    const bounds = new LngLatBounds()
    for (const route of routes) {
      for (const point of route.geometry) bounds.extend(point)
    }
    mapRef.current!.fitBounds(bounds, {
      // Leaves room for the controls that float over the bottom of a wide map.
      padding: {
        top: 40,
        left: 40,
        right: 60,
        bottom: window.matchMedia(PHONE_QUERY).matches ? 40 : 250,
      },
      duration: 600,
    })
  }, [ready, routes])

  useEffect(() => {
    if (ready) showTruck(mapRef.current!, truck)
  }, [ready, truck])

  useWeatherOverlay(mapRef, ready, routes, weather)

  return (
    <div className="map">
      <div ref={containerRef} className="map-canvas" />
      {failed && (
        <p className="message error map-error" role="alert">
          The background map could not be loaded. Reload the page to try again.
        </p>
      )}
      {details &&
        createPortal(<CheckpointDetails checkpoint={details.checkpoint} />, details.container)}
    </div>
  )
}
