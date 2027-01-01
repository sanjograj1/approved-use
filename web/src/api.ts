export type Status = 'open' | 'still_happening' | 'stopped' | 'review'
export interface Finding { id: string; title: string; detail: string; count: number; quote: string; section: string; rule: { title: string; summary: string; url: string }; status: Status; note: string; person: string }
export interface Model { id: string; name: string; uses: number; open: number; findings: Finding[]; not_checked: string[]; rejected: string[]; memo: { title: string; text: string }[] }
export interface Overview { today: string; models: Model[]; questions: string[]; live: boolean }
export interface Use { id: string; at: string; purpose: string; province: string; customer_group: string; amount: number | null; decided_by: string; score: number | null; settings: string; data_sources: string[] }
export interface Reply { answer: string; settled: boolean; quotes: { source: string; title: string; quote: string }[] }

export async function call<T>(path: string, body?: unknown): Promise<T> {
  const response = await fetch(`/api${path}`, body ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) } : undefined)
  const data = await response.json()
  if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'That did not work. Try again.')
  return data
}
