import { all, latest, size } from '../.vitepress/datasets'

const row = (d: (typeof all)[number]) => ({
  layer: d.layer, product: d.product, title: d.title, description: d.description, year: d.year,
  rows: d.rows.toLocaleString('en-US'), size: size(d.bytes), built: d.built_at.slice(0, 10),
  source: d.sources.map((s) => s.modified.slice(0, 10)).sort().at(-1),
})
export default { watch: ['../metadata/**/*.json'], load: () => ({ latest: latest.map(row), all: all.map(row) }) }
