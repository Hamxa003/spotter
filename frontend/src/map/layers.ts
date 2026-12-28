import type { Feature, FeatureCollection, Geometry, LineString } from 'geojson'
import type { ExpressionSpecification, GeoJSONSource, Map } from 'maplibre-gl'

import { LEVELS, NO_FORECAST_COLOR } from '../lib/risk'
import type { Point } from '../lib/geometry'
import type { Segment } from '../lib/segments'
import type { Route } from '../types'

export const CHECKPOINT_LAYER = 'checkpoints'
export const OTHER_ROUTE_HIT_LAYER = 'other-routes-hit'

const SOURCES = ['other-routes', 'segments', 'checkpoints', 'ends', 'truck'] as const

const levelColor = [
  'match',
  ['get', 'level'],
  ...LEVELS.flatMap((level) => [level.key, level.color]),
  NO_FORECAST_COLOR,
] as unknown as ExpressionSpecification

const roundLine = { 'line-cap': 'round', 'line-join': 'round' } as const

export function addRouteLayers(map: Map) {
  for (const id of SOURCES) {
    map.addSource(id, { type: 'geojson', data: collection([]) })
  }
  map.addLayer({
    id: 'other-casing',
    type: 'line',
    source: 'other-routes',
    layout: roundLine,
    paint: { 'line-color': '#7d8aa3', 'line-width': 8 },
  })
  map.addLayer({
    id: 'other-routes',
    type: 'line',
    source: 'other-routes',
    layout: roundLine,
    paint: { 'line-color': '#c5cddc', 'line-width': 5 },
  })
  map.addLayer({
    id: OTHER_ROUTE_HIT_LAYER,
    type: 'line',
    source: 'other-routes',
    paint: { 'line-width': 18, 'line-opacity': 0 },
  })
  map.addLayer({
    id: 'selected-casing',
    type: 'line',
    source: 'segments',
    layout: roundLine,
    paint: { 'line-color': '#1c2b4a', 'line-width': 11 },
  })
  map.addLayer({
    id: 'selected-route',
    type: 'line',
    source: 'segments',
    layout: roundLine,
    paint: { 'line-color': levelColor, 'line-width': 7 },
  })
  map.addLayer({
    id: CHECKPOINT_LAYER,
    type: 'circle',
    source: 'checkpoints',
    paint: {
      'circle-color': '#ffffff',
      'circle-radius': ['interpolate', ['linear'], ['zoom'], 3, 1.5, 8, 4],
      'circle-stroke-color': '#1c2b4a',
      'circle-stroke-width': ['interpolate', ['linear'], ['zoom'], 3, 0.5, 8, 1.5],
    },
  })
  map.addLayer({
    id: 'ends',
    type: 'circle',
    source: 'ends',
    paint: {
      'circle-color': ['match', ['get', 'end'], 'origin', '#ffffff', '#d93025'],
      'circle-radius': 7,
      'circle-stroke-color': ['match', ['get', 'end'], 'origin', '#1c2b4a', '#ffffff'],
      'circle-stroke-width': 3,
    },
  })
  map.addLayer({
    id: 'truck-halo',
    type: 'circle',
    source: 'truck',
    paint: { 'circle-color': '#1a73e8', 'circle-radius': 18, 'circle-opacity': 0.2 },
  })
  map.addLayer({
    id: 'truck',
    type: 'circle',
    source: 'truck',
    paint: {
      'circle-color': '#1a73e8',
      'circle-radius': 7,
      'circle-stroke-color': '#ffffff',
      'circle-stroke-width': 3,
    },
  })
}

export function showTruck(map: Map, point: Point | null) {
  setData(map, 'truck', point ? [feature({ type: 'Point', coordinates: point }, {})] : [])
}

export function showRoutes(map: Map, routes: Route[], selectedId: string) {
  const selected = routes.find((route) => route.id === selectedId)

  setData(
    map,
    'other-routes',
    routes
      .filter((route) => route !== selected)
      .map((route) => feature(line(route.geometry), { id: route.id })),
  )
  setData(
    map,
    'checkpoints',
    selected?.checkpoints.map(({ lon, lat }, index) =>
      feature({ type: 'Point', coordinates: [lon, lat] }, { index }),
    ) ?? [],
  )
  setData(
    map,
    'ends',
    selected
      ? [
          feature({ type: 'Point', coordinates: selected.geometry[0] }, { end: 'origin' }),
          feature(
            { type: 'Point', coordinates: selected.geometry[selected.geometry.length - 1] },
            { end: 'destination' },
          ),
        ]
      : [],
  )
}

export function showSegments(map: Map, segments: Segment[]) {
  setData(
    map,
    'segments',
    segments.map(({ level, points }) => feature(line(points), { level })),
  )
}

function setData(map: Map, source: (typeof SOURCES)[number], features: Feature[]) {
  map.getSource<GeoJSONSource>(source)?.setData(collection(features))
}

function collection(features: Feature[]): FeatureCollection {
  return { type: 'FeatureCollection', features }
}

function feature(geometry: Geometry, properties: object): Feature {
  return { type: 'Feature', geometry, properties }
}

function line(coordinates: [number, number][]): LineString {
  return { type: 'LineString', coordinates }
}
