import { useApiHealth } from '../hooks/useApiHealth'

export function ConnectionStatus() {
  const state = useApiHealth()
  const connected = state === 'connected' || state === 'demo'
  const label = state === 'checking' ? 'Checking API' : state === 'demo' ? 'Demo API · temporary data' : connected ? 'API connected' : 'API unavailable'

  return <span title={state === 'demo' ? 'Demo data is stored temporarily and may reset or differ between Vercel instances.' : undefined} className="inline-flex items-center gap-2 rounded-full border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-600" role="status"><span className={`size-2 rounded-full ${state === 'checking' ? 'animate-pulse bg-amber-400' : state === 'demo' ? 'bg-amber-500' : connected ? 'bg-emerald-500' : 'bg-rose-400'}`} />{label}</span>
}
