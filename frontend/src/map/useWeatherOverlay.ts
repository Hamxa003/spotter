import type { CanvasSource, Map } from 'maplibre-gl'
import { useEffect, useMemo, useRef, type RefObject } from 'react'

import { buildCorridor, paintCorridor } from '../lib/corridor'
import type { Heatmap, Route, WeatherVariable } from '../types'

const ID = 'weather'

export interface Weather {
  data: Heatmap
  variable: WeatherVariable
  hour: number
}

export function useWeatherOverlay(
  mapRef: RefObject<Map | null>,
  ready: boolean,
  routes: Route[],
  weather: Weather | null,
) {
  const data = weather?.data
  const corridor = useMemo(
    () =>
      data && routes.length
        ? buildCorridor(
            routes.map((route) => route.geometry),
            data,
          )
        : null,
    [routes, data],
  )
  const canvasRef = useRef<{ context: CanvasRenderingContext2D; image: ImageData }>(null)

  useEffect(() => {
    const map = mapRef.current
    if (!ready || !map || !corridor) return
    const canvas = document.createElement('canvas')
    canvas.width = corridor.width
    canvas.height = corridor.height
    const context = canvas.getContext('2d')!
    canvasRef.current = { context, image: context.createImageData(canvas.width, canvas.height) }

    map.addSource(ID, {
      type: 'canvas',
      canvas,
      coordinates: corridor.coordinates,
      animate: false,
    })
    map.addLayer(
      {
        id: ID,
        type: 'raster',
        source: ID,
        paint: { 'raster-fade-duration': 0 },
      },
      'other-routes',
    )
    return () => {
      canvasRef.current = null
      // The map may already be gone when the whole component unmounts.
      if (map.getLayer?.(ID)) map.removeLayer(ID)
      if (map.getSource?.(ID)) map.removeSource(ID)
    }
  }, [mapRef, ready, corridor])

  const variable = weather?.variable
  const hour = weather?.hour

  useEffect(() => {
    const canvas = canvasRef.current
    if (!ready || !corridor || !canvas || variable === undefined || hour === undefined) return
    const frame = requestAnimationFrame(() => {
      paintCorridor(corridor, variable, hour, new Uint32Array(canvas.image.data.buffer))
      canvas.context.putImageData(canvas.image, 0, 0)
      // A still canvas source only reads its pixels again while it is playing.
      const source = mapRef.current?.getSource<CanvasSource>(ID)
      source?.play()
      source?.pause()
    })
    return () => cancelAnimationFrame(frame)
  }, [mapRef, ready, corridor, variable, hour])
}
