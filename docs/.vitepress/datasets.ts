// Every dataset page, menu entry and release row comes from docs/metadata, the JSON the build writes for each file
import { readdirSync, readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { join } from 'node:path'

const OWNER = 'hoja4090' // the Hugging Face account, with a dataset for each year
export const hf = (year: number) => `hf://datasets/${OWNER}/TIGER${year}`
export const https = (year: number) => `https://huggingface.co/datasets/${OWNER}/TIGER${year}/resolve/main`

interface Metadata {
  layer: string; year: number; title: string; description: string; key: string[]; source: string; expected_files: number
  columns: { name: string; type: string; description: string }[]
  example: Record<string, string | number | null>
  files: { area: string; path: string; rows: number; bytes: number; sha256: string; built_at: string; source: string; modified: string }[]
}
export type Dataset = Metadata & { rows: number; bytes: number; built: string; modified: string; glob: string }

const root = fileURLToPath(new URL('../metadata', import.meta.url))
const newest = (dates: string[]) => dates.reduce((a, b) => (a > b ? a : b)).slice(0, 10)

export const all: Dataset[] = readdirSync(root, { recursive: true, encoding: 'utf8' })
  .filter((f) => f.endsWith('.json'))
  .map((f) => JSON.parse(readFileSync(join(root, f), 'utf8')) as Metadata)
  .map((d) => ({
    ...d,
    rows: d.files.reduce((n, f) => n + f.rows, 0),
    bytes: d.files.reduce((n, f) => n + f.bytes, 0),
    built: newest(d.files.map((f) => f.built_at)),
    modified: newest(d.files.map((f) => f.modified)),
    // COUNTY/tl_2026_us_county.parquet, TRACT/*/*.parquet or ROADS/*/*/*.parquet
    glob: d.files[0].area === 'us' ? d.files[0].path : `${d.layer}/${'*/'.repeat(d.files[0].area.length === 2 ? 1 : 2)}*.parquet`,
  }))
  .sort((a, b) => b.year - a.year || a.title.localeCompare(b.title))

/** The newest year of each layer. */
export const latest = all.filter((d, i) => all.findIndex((o) => o.layer === d.layer) === i)

export const size = (bytes: number) => bytes < 1e9 ? `${(bytes / 1e6).toFixed(1)} MB` : `${(bytes / 1e9).toFixed(2)} GB`
/** Text from the source, safe in a Markdown table cell that Vue compiles. */
export const cell = (text: unknown) => String(text ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/\|/g, '\\|')
  .replace(/\{\{/g, '&#123;&#123;')
