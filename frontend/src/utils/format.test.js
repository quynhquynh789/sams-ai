import { describe, expect, it } from 'vitest'
import { csvCell, dateRange, money } from './format'

describe('retail formatting', () => {
  it('uses the Ho Chi Minh City business date and inclusive range', () => {
    expect(dateRange(7, new Date('2026-12-06T18:00:00Z'))).toEqual({ start: '2026-12-01', end: '2026-12-07' })
  })
  it('quotes CSV values containing punctuation', () => {
    expect(csvCell('A, "B"')).toBe('"A, ""B"""')
  })
  it('formats integer VND amounts', () => {
    expect(money(25000)).toMatch(/25,000/)
  })
})
