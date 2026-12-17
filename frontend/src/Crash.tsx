import { Component, type ReactNode } from 'react'

// If a part of the page fails, show a way out instead of a blank screen.
export default class Crash extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false }

  static getDerivedStateFromError() {
    return { failed: true }
  }

  render() {
    if (!this.state.failed) return this.props.children
    return (
      <div className="crash" role="alert">
        <h1>This page stopped working.</h1>
        <p>Nothing you saved is lost. Until it loads again, please use the patient’s file.</p>
        <button className="primary" onClick={() => location.reload()}>Reload the page</button>
      </div>
    )
  }
}
