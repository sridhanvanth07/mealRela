import { useEffect, useState } from 'react'
import { getHealth } from '../services/health'

export type ApiHealthState = 'checking' | 'connected' | 'demo' | 'unavailable'

export function useApiHealth(): ApiHealthState {
  const [state, setState] = useState<ApiHealthState>('checking')

  useEffect(() => {
    const controller = new AbortController()
    getHealth(controller.signal)
      .then((health) => {
        if (health.status !== 'ok' || health.database !== 'connected' || !['persistent', 'ephemeral_demo'].includes(health.storage_mode)) {
          throw new Error('Unexpected API health response')
        }
        setState(health.storage_mode === 'ephemeral_demo' ? 'demo' : 'connected')
      })
      .catch(() => {
        if (!controller.signal.aborted) setState('unavailable')
      })
    return () => controller.abort()
  }, [])

  return state
}
