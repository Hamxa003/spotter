import type { Feature, FeatureCollection, Geometry, LineString } from 'geojson'
import type { ExpressionSpecification, GeoJSONSource, Map } from 'maplibre-gl'

import { LEVELS } from '../lib/risk'
import type { Point } from '../lib/geometry'
import { riskSegments } from '../lib/segments'
import type { Route } from '../types'

export const CHECKPOINT_LAYER = 'checkpoints'
export const OTHER_ROUTE_HIT_LAYER = 'other-routes-hit'

const SOURCES = ['other-routes', 'segments', 'checkpoints', 'truck'] as const

const levelColor = [
  'match',
  ['get', 'level'],
  ...LEVELS.flatMap((level) => [level.key, level.color]),
  '#52606d',
] as unknown as ExpressionSpecification

const roundLine = { 'line-cap': 'round', 'line-join': 'round' } as const

export function addRouteLayers(map: Map) {
  for (const id of SOURCES) {
    map.addSource(id, { type: 'geojson', data: collection([]) })
  }
  map.addLayer({
    id: 'other-routes',
    type: 'line',
    source: 'other-routes',
    layout: roundLine,
    paint: { 'line-color': '#7b8794', 'line-width': 5, 'line-opacity': 0.8 },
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
    paint: { 'line-color': '#1f2933', 'line-width': 10 },
  })
  map.addLayer({
    id: 'selected-route',
    type: 'line',
    source: 'segments',
    layout: roundLine,
    paint: { 'line-color': levelColor, 'line-width': 6 },
  })
  map.addLayer({
    id: CHECKPOINT_LAYER,
    type: 'circle',
    source: 'checkpoints',
    paint: {
      'circle-color': levelColor,
      'circle-radius': ['interpolate', ['linear'], ['zoom'], 3, 2.5, 8, 7],
      'circle-stroke-color': '#ffffff',
      'circle-stroke-width': ['interpolate', ['linear'], ['zoom'], 4, 0, 8, 2],
    },
  })
  map.addLayer({
    id: 'truck',
    type: 'circle',
    source: 'truck',
    paint: {
      'circle-color': '#ffffff',
      'circle-radius': 7,
      'circle-stroke-color': '#1f4fa3',
      'circle-stroke-width': 5,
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
    'segments',
    selected
      ? riskSegments(selected).map(({ level, points }) => feature(line(points), { level }))
      : [],
  )
  setData(
    map,
    'checkpoints',
    selected?.checkpoints.map(({ lon, lat, level }, index) =>
      feature({ type: 'Point', coordinates: [lon, lat] }, { index, level }),
    ) ?? [],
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
