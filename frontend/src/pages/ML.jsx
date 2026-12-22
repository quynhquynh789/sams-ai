import { useEffect, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Database, Download, FlaskConical, Play, Upload } from 'lucide-react'
import { Bars, LineChart } from '../components/charts/Charts'
import { Empty, ErrorState, Field, Heading, Loading, notify, Panel, Result, Submit, Table } from '../components/common/UI'
import { saveFile } from '../services/api'
import { datasetAction, exportDataset, overview, preview } from '../services/datasetService'
import { artifact, job, metrics, models, predict, train } from '../services/machineLearningService'
import { csvCell, label, money, number } from '../utils/format'

function metricColumns(kind) {
  return (kind === 'regression' ? ['mae', 'mse', 'rmse', 'r2'] : ['accuracy', 'precision', 'recall', 'f1'])
    .map((key) => ({ key, title: key.toUpperCase(), render: (row) => number(row[key]) }))
}

function MetricTable({ data, kind }) {
  return <Table rows={[
    { name: 'Random Forest', ...data.test },
    { name: kind === 'regression' ? '7-day seasonal baseline' : 'Decision Tree', ...data.baseline },
    ...(data.recursive_holdout ? [{ name: 'Recursive holdout', ...data.recursive_holdout }] : []),
  ]} columns={[{ key: 'name', title: 'Evaluation' }, ...metricColumns(kind)]} />
}

function Importance({ data }) {
  return <Bars value="importance" format={number} rows={Object.entries(data.feature_importance)
    .map(([name, importance]) => ({ name: label(name), importance })).sort((a, b) => b.importance - a.importance)} />
}

function DatasetStats({ data }) {
  return <div className="inline-stats">
    <div><span>Valid records</span><strong>{number(data.valid_rows)}</strong></div>
    <div><span>Products</span><strong>{number(data.products)}</strong></div>
    <div><span>Calendar days</span><strong>{number(data.days)}</strong></div>
    <div><span>Pipeline</span><strong>{label(data.pipeline || 'validated')}</strong></div>
  </div>
}

export function Datasets({ user }) {
  const cache = useQueryClient()
  const query = useQuery({ queryKey: ['datasets'], queryFn: overview })
  const rows = useQuery({ queryKey: ['dataset-preview'], queryFn: preview, enabled: query.isSuccess })
  const action = useMutation({ mutationFn: ({ name, body }) => datasetAction(name, body),
    onSuccess: () => { cache.invalidateQueries({ queryKey: ['datasets'] }); cache.invalidateQueries({ queryKey: ['dataset-preview'] }) } })
  const [file, setFile] = useState(null)
  const upload = (name) => {
    const body = new FormData()
    if (file) body.append('file', file)
    return notify(() => action.mutateAsync({ name, body: file ? body : undefined }), name === 'upload' ? 'Dataset uploaded' : 'Dataset validated')
  }
  return <><Heading title="Datasets" description="Inspect, validate and prepare transaction data for model training.">
    <button className="button" disabled={!query.isSuccess} onClick={() => notify(exportDataset)}><Download size={16} /> Download CSV</button>
  </Heading>
    {user.role === 'admin' && <Panel title="Dataset controls" description="Synthetic generation creates 730 days of simulated sales and requires an empty sales database.">
      <div className="filters"><input type="file" aria-label="Dataset CSV" accept=".csv,text/csv" onChange={(e) => setFile(e.target.files[0])} />
        <button className="button" disabled={!file || action.isPending} onClick={() => upload('upload')}><Upload size={16} /> Upload CSV</button>
        <button className="button" disabled={(!file && !query.isSuccess) || action.isPending} onClick={() => upload('validate')}>Validate</button>
        <button className="button" disabled={action.isPending} onClick={() => notify(() => action.mutateAsync({ name: 'generate' }), 'Synthetic dataset created')}><Database size={16} /> Generate synthetic dataset</button>
        <button className="button primary" disabled={!query.isSuccess || action.isPending} onClick={() => notify(() => action.mutateAsync({ name: 'pipeline' }), 'Pipeline completed')}><Play size={16} /> Run pipeline</button>
      </div>
      {action.data && <p className="muted">{number(action.data.valid_rows)} valid rows, {number(action.data.removed_rows)} removed.</p>}
    </Panel>}
    <Result query={query}>{(data) => <>
      <Panel title="Dataset overview" description={data.first_date + ' through ' + data.last_date}><DatasetStats data={data} />
        <p className="muted">{number(data.duplicates)} duplicate rows · {number(data.invalid_rows)} invalid rows · {money(data.total_revenue)} recorded revenue</p>
      </Panel><Panel title="Missing values"><Table rows={Object.entries(data.missing_values).map(([field, count]) => ({ field, count }))} /></Panel>
    </>}</Result>
    {query.isSuccess && <Panel title="Dataset preview"><Result query={rows}>{(data) => <Table rows={data.rows} />}</Result></Panel>}
  </>
}

export function MachineLearning({ user }) {
  const cache = useQueryClient()
  const [kind, setKind] = useState('regression')
  const [trees, setTrees] = useState(80)
  const [jobId, setJobId] = useState(null)
  const source = useQuery({ queryKey: ['datasets'], queryFn: overview })
  const registry = useQuery({ queryKey: ['models'], queryFn: models })
  const status = useQuery({ queryKey: ['training-job', jobId], queryFn: () => job(jobId), enabled: Boolean(jobId),
    refetchInterval: (query) => ['completed', 'failed'].includes(query.state.data?.status) ? false : 800 })
  const run = useMutation({ mutationFn: () => train(kind, trees), onSuccess: ({ id }) => setJobId(id) })
  const jobState = status.data?.status
  useEffect(() => {
    if (jobState === 'completed') {
      cache.invalidateQueries({ queryKey: ['models'] })
      cache.invalidateQueries({ queryKey: ['metrics'] })
    }
  }, [cache, jobState, jobId])
  const entry = registry.data?.find((item) => item.model_type === kind)
  return <><Heading title="Machine learning center" description="Train and evaluate models using reproducible, chronological experiments." />
    <Panel title="Dataset and pipeline"><Result query={source}>{(data) => <DatasetStats data={data} />}</Result></Panel>
    <Panel title="Training configuration" action={<FlaskConical size={19} className="positive" />}>
      <form className="filters" onSubmit={(e) => { e.preventDefault(); notify(() => run.mutateAsync(), 'Training queued') }}>
        <Field title="Model type"><select value={kind} onChange={(e) => setKind(e.target.value)}>
          <option value="regression">Revenue regression</option><option value="classification">Product classification</option></select></Field>
        <Field title="Number of trees"><input type="number" min="20" max="300" value={trees} onChange={(e) => setTrees(+e.target.value)} required /></Field>
        {user.role === 'admin' && <Submit busy={!source.isSuccess || run.isPending || (jobId && !['completed', 'failed'].includes(jobState))}>
          {entry ? 'Retrain model' : 'Train model'}</Submit>}
      </form>
      {jobId && <Result query={status}>{(data) => <div className="training-progress"><progress value={data.progress} max="100" />
        <strong>{label(data.status)} · {data.progress}%</strong>{data.error_message && <p role="alert">{data.error_message}</p>}</div>}</Result>}
    </Panel>
    <Result query={registry}>{() => entry ? <>
      <Panel title="Model evaluation" description={entry.version + ' · ' + entry.trained_at.slice(0, 10)}
        action={<button className="button" onClick={() => notify(() => artifact(kind + '_metrics.json', kind))}><Download size={16} /> Evaluation JSON</button>}>
        <p className="muted">{number(entry.metrics.train_samples)} training samples · {number(entry.metrics.test_samples)} test samples · {number(entry.metrics.dataset.valid_rows)} dataset lines</p>
        <MetricTable data={entry.metrics} kind={kind} />
      </Panel><Panel title="Feature importance"><Importance data={entry.metrics} /></Panel>
    </> : <Panel><Empty title="No model trained">Train this model to see holdout and baseline results.</Empty></Panel>}</Result>
  </>
}

export function Forecast() {
  const [days, setDays] = useState(7)
  const results = useMutation({ mutationFn: (days) => predict('sales', { days }) })
  const evaluated = useQuery({ queryKey: ['metrics', 'regression'], queryFn: () => metrics('regression') })
  function exportRows() {
    const lines = results.data.rows.map((row) => [row.date, row.predicted].map(csvCell).join(','))
    saveFile(new Blob([['date,predicted', ...lines].join('\n')], { type: 'text/csv' }), 'forecast.csv')
  }
  return <><Heading title="Sales prediction" description="Forecast future revenue from the latest trained model.">
    <button className="button" disabled={!results.data} onClick={exportRows}><Download size={16} /> Export CSV</button>
  </Heading>
    <Panel title="Forecast horizon" description="The forecast starts after the final date in the model’s dataset.">
      <form className="filters" onSubmit={(e) => { e.preventDefault(); results.mutate(days) }}>
        <div className="segments">{[1, 7, 14, 30].map((value) => <button type="button" key={value}
          onClick={() => setDays(value)} className={days === value ? 'selected' : ''}>{value}d</button>)}</div>
        <Field title="Days"><input type="number" min="1" max="30" value={days} onChange={(e) => setDays(+e.target.value)} required /></Field>
        <Submit busy={results.isPending}><Play size={16} /> Run forecast</Submit>
      </form>
      {results.isError && <ErrorState error={results.error} />}
    </Panel>
    {results.data && <><div className="metric-grid two"><Panel title="Predicted total"><strong className="value">{money(results.data.total)}</strong></Panel>
      <Panel title="Predicted daily average"><strong className="value">{money(results.data.average)}</strong></Panel></div>
      <Panel title="Forecast" description={results.data.version}>
        {results.data.rows.length === 1 ? <Table rows={results.data.rows} columns={[{ key: 'date' }, { key: 'predicted', render: (row) => money(row.predicted) }]} /> :
          <LineChart rows={results.data.rows} series={['predicted']} />}</Panel></>}
    <Result query={evaluated}>{(data) => <><Panel title="Actual vs. predicted" description="One-step predictions on the chronological holdout">
      <LineChart rows={data.actual_vs_predicted} series={['actual', 'predicted']} /></Panel>
      <Panel title="Evaluation metrics"><MetricTable data={data} kind="regression" /></Panel></>}</Result>
  </>
}

export function Classification() {
  const [id, setId] = useState('')
  const [filter, setFilter] = useState('')
  const results = useMutation({ mutationFn: () => predict('classification', { product_id: id ? +id : null }) })
  const evaluated = useQuery({ queryKey: ['metrics', 'classification'], queryFn: () => metrics('classification') })
  return <><Heading title="Product classification" description="Estimate next-period product movement from historical sales." />
    <Panel title="Classification run"><form className="filters" onSubmit={(e) => { e.preventDefault(); results.mutate() }}>
      <Field title="Product ID (optional)"><input type="number" min="1" value={id} onChange={(e) => setId(e.target.value)} /></Field>
      <Submit busy={results.isPending}><Play size={16} /> Classify products</Submit>
    </form>{results.isError && <ErrorState error={results.error} />}</Panel>
    {results.data && <Panel title="Prediction results" description={results.data.version} action={<select aria-label="Movement class" value={filter}
      onChange={(e) => setFilter(e.target.value)}>{['', 'Fast Moving', 'Medium Moving', 'Slow Moving'].map((value) =>
        <option key={value} value={value}>{value || 'All classes'}</option>)}</select>}>
      <Table rows={results.data.rows.filter((row) => !filter || row.prediction === filter)} columns={[
        { key: 'product_id', title: 'ID' }, { key: 'product_name', title: 'Product' }, { key: 'prediction', title: 'Movement' },
        { key: 'probability', render: (row) => number(row.probability * 100) + '%' },
      ]} />
    </Panel>}
    <Result query={evaluated}>{(data) => <>
      <Panel title="Evaluation metrics"><MetricTable data={data} kind="classification" /></Panel>
      <div className="split"><Panel title="Confusion matrix" description="Rows are actual classes. Columns are predicted classes.">
        <Table rows={data.test.confusion_matrix.map((scores, i) => ({ actual: data.test.labels[i],
          ...Object.fromEntries(scores.map((score, j) => [data.test.labels[j], score])) }))} />
      </Panel><Panel title="Feature importance"><Importance data={data} /></Panel></div>
      <Panel title="Classification report" action={<button className="button" onClick={() => notify(() => artifact('classification_report.csv'))}><Download size={16} /> Report CSV</button>}>
        <Table rows={data.test.labels.map((name) => ({ name, ...data.test.report[name] }))} columns={[{ key: 'name', title: 'Class' },
          ...['precision', 'recall', 'f1-score', 'support'].map((key) => ({ key, render: (row) => number(row[key]) }))]} />
      </Panel>
    </>}</Result>
  </>
}
