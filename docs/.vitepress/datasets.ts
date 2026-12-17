// Every dataset page, menu entry and release row comes from docs/metadata, the JSON the build writes for each file
import { readdirSync, readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { join } from 'node:path'

export const BASE = 'https://tiger-parquet-pilot.s3.us-west-2.amazonaws.com'

export interface Dataset {
  layer: string; product: string; year: number; title: string; description: string; id: string; key: string
  rows: number; bytes: number; sha256: string; built_at: string
  columns: { name: string; type: string; description: string }[]
  example: Record<string, string | number | null>
  sources: { name: string; url: string; modified: string }[]
}

const root = fileURLToPath(new URL('../metadata', import.meta.url))

export const all: Dataset[] = readdirSync(root, { recursive: true, encoding: 'utf8' })
  .filter((f) => f.endsWith('.json'))
  .map((f) => JSON.parse(readFileSync(join(root, f), 'utf8')) as Dataset)
  .sort((a, b) => b.year - a.year || a.title.localeCompare(b.title))

/** The newest year of each dataset. */
export const latest = all.filter((d, i) => all.findIndex((o) => o.product === d.product && o.layer === d.layer) === i)

export const size = (bytes: number) => bytes < 1e9 ? `${(bytes / 1e6).toFixed(1)} MB` : `${(bytes / 1e9).toFixed(2)} GB`
/** Text from the source, safe in a Markdown table cell that Vue compiles. */
export const cell = (text: unknown) => String(text ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/\|/g, '\\|')
  .replace(/\{\{/g, '&#123;&#123;')
