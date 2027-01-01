import { all, latest, size } from '../.vitepress/datasets'

const row = (d: (typeof all)[number]) => ({
  layer: d.layer, title: d.title, description: d.description, year: d.year,
  rows: d.rows.toLocaleString('en-US'), size: size(d.bytes), built: d.built, source: d.modified,
  files: d.files.length === d.expected_files ? `${d.expected_files}` : `${d.files.length} of ${d.expected_files}`,
})
export default { watch: ['../metadata/**/*.json'], load: () => ({ latest: latest.map(row), all: all.map(row) }) }
