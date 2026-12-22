import { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Download, Eye, Pencil, Plus, Search, Trash2 } from 'lucide-react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Empty, Field, Heading, Modal, notify, Pages, Panel, Result, Submit, Table } from '../components/common/UI'
import { archiveProduct, products, saveProduct } from '../services/productService'
import { categories, deleteCategory, saveCategory } from '../services/categoryService'
import { createSale, exportSales, sale, sales } from '../services/salesService'
import { adjust, inventory } from '../services/inventoryService'
import { money } from '../utils/format'

function useRetail() {
  const cache = useQueryClient()
  return async (action, success, finish) => {
    if (await notify(action, success)) {
      finish?.()
      await cache.invalidateQueries()
    }
  }
}

function SearchBox({ value, onChange, placeholder }) {
  return <label className="search"><Search size={16} /><input aria-label={placeholder} placeholder={placeholder} value={value} onChange={(e) => onChange(e.target.value)} /></label>
}

function CategorySelect({ values, ...props }) {
  return <select aria-label="Category" {...props}><option value="">All categories</option>
    {values.map((category) => <option key={category.id} value={category.id}>{category.name}</option>)}
  </select>
}

const productSchema = z.object({
  sku: z.string().trim().min(1).max(50), name: z.string().trim().min(1).max(150),
  category_id: z.coerce.number().int().positive(), cost_price: z.coerce.number().int().min(0).max(100000000),
  selling_price: z.coerce.number().int().min(0).max(100000000),
  minimum_stock: z.coerce.number().int().min(0).max(1000000), stock_quantity: z.coerce.number().int().min(0).max(1000000),
  image_url: z.string().regex(/^(https?:\/\/[^\s]+)?$/), status: z.enum(['active', 'inactive']),
})

function ProductEditor({ item, values, close }) {
  const run = useRetail()
  const { register, handleSubmit, formState } = useForm({
    resolver: zodResolver(productSchema), defaultValues: {
      sku: '', name: '', category_id: '', cost_price: 0, selling_price: 0, minimum_stock: 5,
      stock_quantity: 0, image_url: '', status: 'active', ...item,
    },
  })
  return <Modal title={item.id ? 'Edit product' : 'Add product'} close={close}>
    <form className="form-grid" onSubmit={handleSubmit((input) => run(() => saveProduct(input, item.id), 'Product saved', close))}>
      <Field title="Product name"><input required {...register('name')} /></Field>
      <Field title="SKU"><input required {...register('sku')} /></Field>
      <Field title="Category"><select required {...register('category_id')}><option value="">Select a category</option>
        {values.map((value) => <option key={value.id} value={value.id}>{value.name}</option>)}</select></Field>
      <Field title="Status"><select {...register('status')}><option value="active">Active</option><option value="inactive">Inactive</option></select></Field>
      <Field title="Cost price (VND)"><input type="number" min="0" required {...register('cost_price')} /></Field>
      <Field title="Selling price (VND)"><input type="number" min="0" required {...register('selling_price')} /></Field>
      <Field title="Minimum stock"><input type="number" min="0" required {...register('minimum_stock')} /></Field>
      {!item.id && <Field title="Opening stock"><input type="number" min="0" required {...register('stock_quantity')} /></Field>}
      <Field title="Image URL"><input type="url" {...register('image_url')} /></Field>
      {Object.keys(formState.errors).length > 0 && <p role="alert">Check these fields: {Object.keys(formState.errors).join(', ')}</p>}
      <div className="form-footer"><Submit busy={formState.isSubmitting}>Save product</Submit></div>
    </form>
  </Modal>
}

function CategoryManager({ values, close }) {
  const [edit, setEdit] = useState(null)
  const [busy, setBusy] = useState(false)
  const run = useRetail()
  return <Modal title="Categories" close={close}>
    <Table rows={values} columns={[{ key: 'name' }, { key: 'description' }]} action={(row) =>
      <div className="actions"><button className="icon-button" aria-label={'Edit ' + row.name} onClick={() => setEdit(row)}><Pencil size={15} /></button>
      <button className="icon-button danger" disabled={busy} aria-label={'Delete ' + row.name} onClick={async () => {
        if (!window.confirm('Delete category ' + row.name + '?')) return
        setBusy(true); await run(() => deleteCategory(row.id), 'Category deleted'); setBusy(false)
      }}><Trash2 size={15} /></button></div>} />
    <form key={edit?.id || 'new'} className="form-grid" onSubmit={async (event) => {
      event.preventDefault(); const form = event.currentTarget; const data = Object.fromEntries(new FormData(form))
      setBusy(true); await run(() => saveCategory(data, edit?.id), 'Category saved', () => { setEdit(null); form.reset() }); setBusy(false)
    }}><Field title="Category name"><input required name="name" defaultValue={edit?.name} maxLength={100} /></Field>
      <Field title="Description"><input name="description" defaultValue={edit?.description} maxLength={300} /></Field>
      <Submit busy={busy}>{edit ? 'Update category' : 'Add category'}</Submit>
      {edit && <button type="button" className="button" onClick={() => setEdit(null)}>Cancel edit</button>}
    </form>
  </Modal>
}

export function Products({ user }) {
  const [filters, setFilters] = useState({ q: '', category_id: '', status: '', page: 1 })
  const [editor, setEditor] = useState(null)
  const [categoryManager, setCategoryManager] = useState(false)
  const run = useRetail()
  const filter = (key, value) => setFilters({ ...filters, page: 1, [key]: value })
  const groups = useQuery({ queryKey: ['categories'], queryFn: categories })
  const query = useQuery({ queryKey: ['products', filters], queryFn: () => products({ ...filters,
    category_id: filters.category_id || undefined, status: filters.status || undefined }) })
  return <><Heading title="Products" description="Manage your catalog, pricing and product availability.">
    {user.role === 'admin' && <button className="button" onClick={() => setCategoryManager(true)}>Categories</button>}
    <button className="button primary" onClick={() => setEditor({})}><Plus size={16} /> Add product</button>
  </Heading>
    <Panel><div className="filters"><SearchBox value={filters.q} onChange={(value) => filter('q', value)} placeholder="Search by product or SKU" />
      <CategorySelect value={filters.category_id} values={groups.data || []} onChange={(e) => filter('category_id', e.target.value)} />
      <select aria-label="Product status" value={filters.status} onChange={(e) => filter('status', e.target.value)}>
        <option value="">All statuses</option><option value="active">Active</option><option value="inactive">Inactive</option></select></div>
      <Result query={query}>{(data) => <><Table rows={data.items} columns={[
        { key: 'name', title: 'Product', render: (row) => <div className="product-name">{row.image_url &&
          <img src={row.image_url} alt="" loading="lazy" referrerPolicy="no-referrer" />}{row.name}</div> },
        { key: 'sku', title: 'SKU' }, { key: 'category' }, { key: 'selling_price', title: 'Selling price', render: (row) => money(row.selling_price) },
        { key: 'stock_quantity', title: 'Stock' }, { key: 'status', render: (row) => <span className="badge">{row.status}</span> },
      ]} action={(row) => <div className="actions"><button className="icon-button" aria-label={'Edit ' + row.name} onClick={() => setEditor(row)}><Pencil size={15} /></button>
        {user.role === 'admin' && row.status === 'active' && <button className="icon-button danger" aria-label={'Archive ' + row.name}
          onClick={() => window.confirm('Archive ' + row.name + '?') && run(() => archiveProduct(row.id), 'Product archived')}><Trash2 size={15} /></button>}
      </div>} /><Pages data={data} setPage={(value) => filter('page', value)} /></>}</Result>
    </Panel>
    {editor && <ProductEditor item={editor} values={groups.data || []} close={() => setEditor(null)} />}
    {categoryManager && <CategoryManager values={groups.data || []} close={() => setCategoryManager(false)} />}
  </>
}

function ProductPicker({ onChoose, chosen }) {
  const [q, setQ] = useState('')
  const found = useQuery({ queryKey: ['product-picker', q], queryFn: () => products({ q, status: 'active', limit: 15 }) })
  return <div className="field"><SearchBox value={q} onChange={setQ} placeholder="Find an active product" />
    <select aria-label="Select product" value={chosen?.id || ''} onChange={(e) =>
      onChoose(found.data?.items.find((item) => item.id === +e.target.value) || null)}>
      <option value="">Select product</option>
      {chosen && !found.data?.items.some((item) => item.id === chosen.id) && <option value={chosen.id}>{chosen.name}</option>}
      {found.data?.items.map((item) => <option key={item.id} value={item.id}>{item.name} · {item.stock_quantity} in stock</option>)}
    </select></div>
}

function SaleEditor({ close }) {
  const [lines, setLines] = useState([{ key: crypto.randomUUID(), product: null, quantity: 1, discount: 0 }])
  const [busy, setBusy] = useState(false)
  const run = useRetail()
  const change = (key, update) => setLines(lines.map((line) => line.key === key ? { ...line, ...update } : line))
  return <Modal title="New transaction" close={close}>
    <form className="stack" onSubmit={async (event) => {
      event.preventDefault()
      const date = new FormData(event.currentTarget).get('date')
      setBusy(true)
      await run(() => createSale({ transaction_date: date || null, items: lines.map(({ product, quantity, discount }) =>
        ({ product_id: product.id, quantity, discount })) }), 'Transaction saved', close)
      setBusy(false)
    }}>
      <Field title="Transaction date (optional)"><input name="date" type="date" /></Field>
      {lines.map((line) => <div className="sale-line" key={line.key}>
        <ProductPicker chosen={line.product} onChoose={(product) => change(line.key, { product })} />
        <Field title="Quantity"><input type="number" min="1" max={line.product?.stock_quantity || 1} required value={line.quantity}
          onChange={(e) => change(line.key, { quantity: +e.target.value })} /></Field>
        <Field title="Discount (VND)"><input type="number" min="0" required value={line.discount}
          onChange={(e) => change(line.key, { discount: +e.target.value })} /></Field>
        {lines.length > 1 && <button type="button" className="icon-button danger" aria-label="Remove line"
          onClick={() => setLines(lines.filter((value) => value.key !== line.key))}><Trash2 size={16} /></button>}
      </div>)}
      <div className="actions"><button className="button" type="button" onClick={() =>
        setLines([...lines, { key: crypto.randomUUID(), product: null, quantity: 1, discount: 0 }])}><Plus size={16} /> Add line</button>
        <Submit busy={busy || lines.some((line) => !line.product)}>Save transaction</Submit></div>
    </form>
  </Modal>
}

function SaleDetails({ id, close }) {
  const query = useQuery({ queryKey: ['sale', id], queryFn: () => sale(id) })
  return <Modal title="Transaction details" close={close}><Result query={query}>{(data) => <>
    <p className="muted">{data.transaction_code} · {data.transaction_date}</p>
    <Table rows={data.items} columns={[
      { key: 'product_name' }, { key: 'quantity' }, { key: 'unit_price', render: (row) => money(row.unit_price) },
      { key: 'discount', render: (row) => money(row.discount) }, { key: 'subtotal', render: (row) => money(row.subtotal) },
    ]} /><p><strong>Total {money(data.total_amount)}</strong></p>
  </>}</Result></Modal>
}

export function Sales() {
  const [filters, setFilters] = useState({ q: '', start: '', end: '', category_id: '', page: 1 })
  const [creating, setCreating] = useState(false)
  const [detail, setDetail] = useState(null)
  const values = Object.fromEntries(Object.entries(filters).filter(([, value]) => value !== ''))
  const filter = (key, value) => setFilters({ ...filters, page: 1, [key]: value })
  const groups = useQuery({ queryKey: ['categories'], queryFn: categories })
  const query = useQuery({ queryKey: ['sales', values], queryFn: () => sales(values) })
  return <><Heading title="Sales" description="Review transactions and record in-store purchases.">
    <button className="button" onClick={() => notify(() => exportSales(values))}><Download size={16} /> Export CSV</button>
    <button className="button primary" onClick={() => setCreating(true)}><Plus size={16} /> New transaction</button>
  </Heading><Panel><div className="filters">
    <SearchBox value={filters.q} onChange={(value) => filter('q', value)} placeholder="Search transaction references" />
    <CategorySelect values={groups.data || []} value={filters.category_id} onChange={(e) => filter('category_id', e.target.value)} />
    <input aria-label="From date" type="date" value={filters.start} onChange={(e) => filter('start', e.target.value)} />
    <input aria-label="To date" type="date" value={filters.end} onChange={(e) => filter('end', e.target.value)} />
  </div><Result query={query}>{(data) => <><Table rows={data.items} columns={[
    { key: 'transaction_code', title: 'Reference' }, { key: 'transaction_date', title: 'Date' },
    { key: 'total_amount', title: 'Revenue', render: (row) => money(row.total_amount) },
    { key: 'total_cost', title: 'Cost', render: (row) => money(row.total_cost) },
    { key: 'total_profit', title: 'Profit', render: (row) => money(row.total_profit) },
  ]} action={(row) => <button className="icon-button" aria-label="View transaction" onClick={() => setDetail(row.id)}><Eye size={16} /></button>} />
    <Pages data={data} setPage={(page) => filter('page', page)} /></>}</Result></Panel>
    {creating && <SaleEditor close={() => setCreating(false)} />}
    {detail && <SaleDetails id={detail} close={() => setDetail(null)} />}
  </>
}

function StockEditor({ direction, close }) {
  const [product, setProduct] = useState(null)
  const [busy, setBusy] = useState(false)
  const run = useRetail()
  return <Modal title={direction === 'stock-in' ? 'Stock in' : 'Stock out'} close={close}>
    <form className="stack" onSubmit={async (event) => {
      event.preventDefault(); const values = new FormData(event.currentTarget)
      setBusy(true)
      await run(() => adjust(direction, { product_id: product.id, quantity: +values.get('quantity'), note: values.get('note') }), 'Stock movement recorded', close)
      setBusy(false)
    }}><ProductPicker chosen={product} onChoose={setProduct} />
      <Field title="Quantity"><input name="quantity" type="number" min="1" required /></Field>
      <Field title="Note"><input name="note" maxLength={300} /></Field>
      <Submit busy={busy || !product}>Record movement</Submit>
    </form>
  </Modal>
}

export function Inventory() {
  const [path, setPath] = useState('')
  const [page, setPage] = useState(1)
  const [direction, setDirection] = useState(null)
  const query = useQuery({ queryKey: ['inventory', path, page], queryFn: () => inventory(path, { page }) })
  return <><Heading title="Inventory" description="Track stock levels and audit every movement.">
    <button className="button" onClick={() => setDirection('stock-out')}>Stock out</button>
    <button className="button primary" onClick={() => setDirection('stock-in')}><Plus size={16} /> Stock in</button>
  </Heading><Panel><div className="tab-list">{Object.entries({ '': 'Current stock', '/low-stock': 'Low stock', '/out-of-stock': 'Out of stock',
    '/recommendations': 'Restock recommendations', '/movements': 'Movements' }).map(([value, name]) =>
    <button key={value} className={value === path ? 'selected' : ''} onClick={() => { setPath(value); setPage(1) }}>{name}</button>)}</div>
    <Result query={query}>{(data) => <><Table rows={data.items} columns={path === '/movements'
      ? [{ key: 'created_at' }, { key: 'product_id', title: 'Product ID' }, { key: 'movement_type', title: 'Direction' }, { key: 'quantity' }, { key: 'note' }]
      : [{ key: 'name', title: 'Product' }, { key: 'sku', title: 'SKU' }, { key: 'category' }, { key: 'stock_quantity', title: 'Current stock' },
        { key: 'minimum_stock' }, ...(path === '/recommendations' ? [{ key: 'recommended_quantity' }] : [])]} />
      <Pages data={data} setPage={setPage} /></>}</Result>
  </Panel>{direction && <StockEditor direction={direction} close={() => setDirection(null)} />}</>
}
