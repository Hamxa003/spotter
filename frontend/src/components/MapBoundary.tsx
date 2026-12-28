import { Component, type ReactNode } from 'react'

/** Keeps the form and results usable if the map code cannot be loaded or started. */
export class MapBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false }

  static getDerivedStateFromError() {
    return { failed: true }
  }

  render() {
    if (!this.state.failed) return this.props.children
    return (
      <p className="map map-loading" role="alert">
        The map could not be shown. Reload the page to try again.
      </p>
    )
  }
}
